"""Simulation-based optimisation of the recuperative trigger Y/X with Bayesian optimisation.

Reused from the group's earlier stockpile project: Mining-Project/bayesian_stockout_regression.py
(Gaussian-process surrogate + expected improvement over controlVariable_CriticalOre2Level).
Ref04 lists simulation-based optimisation of the mode-changing conditions as the logical
next step; this module applies the earlier optimiser to the SGS-DRS.

What changes compared with the original:
  * Decision variable: Y/X of one stage, in [0, 1] (the original searched the critical
    Ore 2 level in tonnes).
  * Evaluation: the DRS is replayed on a fixed set of SGS realizations (common random
    numbers) instead of reseeded DRS replications.
  * Objective (minimised): -(mean throughput) + penalty x max(0, P(campaign Ore 2 stockout)
    - tolerated risk). The original minimised -(throughput) only, which here would always
    pick Y = 0. The tolerated risk follows Ref04: "some stockout risk should be tolerated".
  * Fixes to the original: the GP kernel matrix used ``x_train - y_train`` instead of
    ``x_train - x_train``, and expected improvement assumed a posterior standard deviation
    of 1 ("For simplicity set variance to 1"). The GP now returns its mean and standard
    deviation, and the targets are standardised.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from math import erf, exp, pi, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .drs.engine import MiningSystemDRS
from .kpi import run_kpis
from .mine_plan import ParcelTable


# [Mining-Project reuse begin: bayesian_stockout_regression.py, normal_pdf, normal_cdf,
#  rbf_kernel (verbatim)]
def normal_pdf(z: float) -> float:
    return exp(-0.5 * z * z) / sqrt(2.0 * pi)


def normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + erf(z / sqrt(2.0)))


def rbf_kernel(x1: float, x2: float, length_scale: float) -> float:
    delta = x1 - x2
    return exp(-0.5 * (delta * delta) / (length_scale * length_scale))
# [Mining-Project reuse end]


# [Mining-Project reuse begin: bayesian_stockout_regression.py, expected_improvement.
#  Adapted: uses the GP standard deviation instead of assuming it is 1]
def expected_improvement(mean: float, std: float, best_y: float, xi: float = 0.01) -> float:
    if std <= 1e-12:
        return max(best_y - mean - xi, 0.0)
    improvement = best_y - mean - xi
    z = improvement / std
    return improvement * normal_cdf(z) + std * normal_pdf(z)
# [Mining-Project reuse end]


# [Mining-Project reuse begin: bayesian_stockout_regression.py, gp_posterior_predictive.
#  Adapted: kernel built from x_train - x_train (bug fix), returns mean and standard deviation,
#  targets standardised before fitting]
def gp_posterior_predictive(x_train: list[float], y_train: list[float], x_query: float,
                            length_scale: float, noise: float) -> tuple[float, float]:
    n = len(x_train)
    if n == 0:
        return 0.0, 1.0

    x_train = np.array(x_train)
    y_raw = np.array(y_train)
    y_mu, y_sd = y_raw.mean(), y_raw.std() or 1.0
    y_train = (y_raw - y_mu) / y_sd

    diff = x_train[:, None] - x_train[None, :]
    k_mat = np.exp(-0.5 * diff ** 2 / length_scale ** 2)

    np.fill_diagonal(k_mat, k_mat.diagonal() + noise)

    k_star = np.exp(-0.5 * (x_train - x_query) ** 2 / length_scale ** 2)

    alpha = np.linalg.solve(k_mat, y_train)
    v = np.linalg.solve(k_mat, k_star)
    mean = float(k_star @ alpha)
    var = max(1.0 - float(k_star @ v), 1e-12)
    return mean * y_sd + y_mu, sqrt(var) * y_sd
# [Mining-Project reuse end]


@dataclass
class OptimizerSettings:
    """Search settings; defaults follow Mining-Project's optimize_critical_ore2_level."""

    initial_points: int = 5
    optimization_steps: int = 15
    candidate_grid_size: int = 250
    length_scale: float = 0.15         # in Y/X units (the original used 8,000 t on a ~55 kt range)
    observation_noise: float = 1e-4
    tolerated_stockout_risk: float = 0.25   # share of campaigns with an Ore 2 stockout
    risk_penalty_tpd: float = 4000.0         # t/d of throughput per unit of excess risk
    n_realizations: int = 20
    other_stage_yx: float = 0.5        # Y/X kept on the stage that is not being optimised


def _drs_config(cfg: ProjectConfig, stage: int, yx: float, other_yx: float):
    d = copy.deepcopy(cfg.drs)
    for s, st in ((1, d.stage1), (2, d.stage2)):
        st.critical_ore2 = (yx if s == stage else other_yx) * st.target_stock
    return d


# [Mining-Project reuse begin: bayesian_stockout_regression.py, eval_candidate. Adapted: averages
#  over SGS realizations (common random numbers) instead of reseeded replications, and returns
#  the risk-penalised objective plus the KPIs behind it]
def eval_candidate(cfg: ProjectConfig, parcels: list[ParcelTable], stage: int, yx: float,
                   settings: OptimizerSettings) -> tuple[float, dict]:
    d = _drs_config(cfg, stage, yx, settings.other_stage_yx)
    rows = []
    for p in parcels:
        result = MiningSystemDRS(p, d, cfg.economics).run()
        rows.append(next(k for k in run_kpis(result, d, cfg.economics) if k["stage"] == stage))
    df = pd.DataFrame(rows)
    throughput = float(df.throughput_tpd.mean())
    risk = float(df.p_campaign_ore2_stockout.mean())
    objective = -throughput + settings.risk_penalty_tpd * max(0.0, risk - settings.tolerated_stockout_risk)
    return objective, {"throughput_tpd": throughput, "p_campaign_ore2_stockout": risk,
                       "ore2_stockout_days": float(df.ore2_stockout_days.mean()),
                       "nacn_kgpt": float(df.nacn_kgpt.mean())}
# [Mining-Project reuse end]


# [Mining-Project reuse begin: bayesian_stockout_regression.py, optimize_critical_ore2_level:
#  evenly spaced initial points, then repeatedly pick the grid point with the highest expected
#  improvement (skipping sampled points), evaluate it, and return the best sample.
#  Adapted: Y/X in [0, 1] per stage, objective from eval_candidate above]
def optimize_trigger(cfg: ProjectConfig, parcels: list[ParcelTable], stage: int,
                     settings: OptimizerSettings | None = None, verbose: bool = True) -> dict:
    s = settings or OptimizerSettings()
    low, high = 0.0, 1.0
    x_samples: list[float] = []
    y_samples: list[float] = []
    details: list[dict] = []

    def evaluate(x: float) -> None:
        y, info = eval_candidate(cfg, parcels, stage, x, s)
        x_samples.append(x)
        y_samples.append(y)
        details.append({"y_over_x": x, "objective": y, **info})
        if verbose:
            print(f"  stage {stage}: Y/X = {x:5.3f}  throughput {info['throughput_tpd']:7.1f} t/d  "
                  f"P(stockout campaign) {info['p_campaign_ore2_stockout']:.3f}  objective {y:8.1f}", flush=True)

    for i in range(s.initial_points):
        evaluate(low + (high - low) * (i / float(s.initial_points - 1)))

    for _ in range(s.optimization_steps):
        best_observed = min(y_samples)
        candidate_x, candidate_ei = None, -1.0
        for grid_i in range(s.candidate_grid_size):
            xq = low + (high - low) * (grid_i / float(s.candidate_grid_size - 1))
            if any(abs(xq - x_prev) < 1e-9 for x_prev in x_samples):
                continue
            mean, std = gp_posterior_predictive(x_samples, y_samples, xq, s.length_scale, s.observation_noise)
            ei = expected_improvement(mean, std, best_observed)
            if ei > candidate_ei:
                candidate_ei, candidate_x = ei, xq
        if candidate_x is None or candidate_ei <= 1e-9:
            break
        evaluate(candidate_x)

    best_idx = min(range(len(y_samples)), key=lambda i: y_samples[i])
    return {"stage": stage, "best_y_over_x": x_samples[best_idx], "best": details[best_idx],
            "samples": details, "settings": s}
# [Mining-Project reuse end]


def surrogate_curve(result: dict, n: int = 200) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """GP mean and standard deviation over Y/X, for plotting."""
    s = result["settings"]
    xs = [d["y_over_x"] for d in result["samples"]]
    ys = [d["objective"] for d in result["samples"]]
    grid = np.linspace(0, 1, n)
    out = np.array([gp_posterior_predictive(xs, ys, x, s.length_scale, s.observation_noise) for x in grid])
    return grid, out[:, 0], out[:, 1]


def save_results(results: list[dict], out: Path) -> pd.DataFrame:
    rows = []
    for r in results:
        for d in r["samples"]:
            rows.append({"stage": r["stage"], **d, "is_best": d is r["best"]})
    df = pd.DataFrame(rows)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "optimization_samples.csv", index=False)
    return df
