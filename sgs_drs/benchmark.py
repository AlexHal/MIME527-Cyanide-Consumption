"""Benchmark: expanding Cholesky factor vs. refactorising at every SGS step.

Both methods run the same sequential simulation on the same points with the same random
numbers, so they must give the same values; only the cost differs.

  * Expanding (``ExpandingCholeskySK``, what the SGS uses): one Cholesky row is appended per
    simulated node. Total cost O(P^3 / 6) for P nodes.
  * Refactorise: at step m the m x m covariance matrix of every point added so far is
    factorised from scratch with LAPACK (``np.linalg.cholesky``) and the SK system is solved
    with two triangular solves. Total cost O(P^4 / 12).

The covariance matrix is computed once beforehand and shared by both methods, so the timing
compares only the linear algebra. Refactorising is timed up to ``max_refactor`` points and
extrapolated with a fitted power law to the largest factor of the SGS: one panel plus its
conditioning data (60 x 40 nodes + up to 64 hard data + up to 160 border nodes = 2,624 points).
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular

from .config import ProjectConfig
from .kriging import ExpandingCholeskySK
from .random_utils import fisher_yates_shuffle, make_rng
from .variogram import VariogramModel


def panel_points(n: int, spacing: float, seed: int) -> np.ndarray:
    """``n`` grid nodes of a square panel at the SGS node spacing, in a random path order."""
    side = int(np.ceil(np.sqrt(n)))
    gx, gz = np.meshgrid(np.arange(side) * spacing, np.arange(side) * spacing)
    pts = np.column_stack([gx.ravel(), gz.ravel()])
    order = fisher_yates_shuffle(np.arange(len(pts)), make_rng(seed))
    return pts[order[:n]]


def covariance_matrix(points: np.ndarray, vario: VariogramModel) -> np.ndarray:
    return np.vstack([vario.covariance_to_point(p, points) for p in points])


def simulate_expanding(C: np.ndarray, vario: VariogramModel, seed: int) -> np.ndarray:
    n = len(C)
    sk = ExpandingCholeskySK(np.zeros((n, 2)), vario, dtype=np.float64, covariance_row=lambda m: C[m, m + 1:])
    rng = make_rng(seed)
    return np.array([sk.add_simulated(rng) for _ in range(n)])


def simulate_refactorising(C: np.ndarray, seed: int) -> np.ndarray:
    n = len(C)
    rng = make_rng(seed)
    z = np.zeros(n)
    for m in range(n):
        if m == 0:
            mu, var = 0.0, C[0, 0]
        else:
            L = np.linalg.cholesky(C[:m, :m])           # full refactorisation every step
            y = solve_triangular(L, C[:m, m], lower=True)
            v = solve_triangular(L, z[:m], lower=True)
            mu, var = y @ v, C[m, m] - y @ y
        z[m] = mu + np.sqrt(max(var, 1e-10)) * rng.standard_normal()
    return z


def _time(fn, *args) -> tuple[float, np.ndarray]:
    t0 = time.perf_counter()
    out = fn(*args)
    return time.perf_counter() - t0, out


def run_benchmark(cfg: ProjectConfig, sizes=(100, 200, 400, 800, 1200, 1600), max_refactor: int = 1200,
                  seed: int = 527) -> pd.DataFrame:
    vario = VariogramModel(cfg.variogram)
    panel = cfg.grid.panel_nx * cfg.grid.panel_nz + cfg.sgs.max_hard_data + cfg.sgs.max_border_nodes
    sizes = tuple(sizes) + (panel,)
    rows = []
    for n in sizes:
        C = covariance_matrix(panel_points(n, cfg.grid.node_spacing, seed), vario)
        t_exp, z_exp = _time(simulate_expanding, C, vario, seed)
        row = {"points": n, "expanding_s": t_exp, "refactor_s": np.nan, "max_abs_diff": np.nan}
        if n <= max_refactor:
            t_ref, z_ref = _time(simulate_refactorising, C, seed)
            row.update(refactor_s=t_ref, max_abs_diff=float(np.max(np.abs(z_exp - z_ref))))
        rows.append(row)
        print(f"  {n:5d} points: expanding {t_exp:7.2f} s, refactorising "
              f"{row['refactor_s']:7.2f} s, max |difference| {row['max_abs_diff']:.1e}", flush=True)
    df = pd.DataFrame(rows)
    # Power-law fit t = a n^b of the refactorising times, to extrapolate to larger panels.
    timed = df.dropna(subset=["refactor_s"])
    timed = timed[timed.points >= 400]
    b, log_a = np.polyfit(np.log(timed.points), np.log(timed.refactor_s), 1)
    df["refactor_fit_s"] = np.exp(log_a) * df.points ** b
    df["speedup"] = df.refactor_s.fillna(df.refactor_fit_s) / df.expanding_s
    df.attrs["refactor_exponent"] = b
    return df
