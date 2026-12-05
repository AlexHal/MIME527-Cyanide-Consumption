"""End-to-end pipeline: geostatistical setup -> SGS realizations -> parcels -> DRS sweep.

The SGS -> DRS link is one-way (Ref04 Fig. 12). Every realization is simulated and saved
before any DRS run, then each realization's parcel sequence is replayed under every
(X, Y/X) policy.
"""

from __future__ import annotations

import copy
import hashlib
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .declustering import DeclusterResult, decluster
from .drs import MiningSystemDRS
from .grid import Grid
from .hard_data import generate_hard_data
from .kpi import run_kpis
from .mine_plan import BlendTargets, MiningSequence, ParcelTable, build_mining_sequence, build_parcels
from .normal_score import NormalScoreTransform
from .sgs import SGSInputs, prepare_inputs, simulate_realization, zone_sk_means
from .synthetic_geology import TrueOrebody, build_true_orebody
from .variogram import VariogramModel, scaled_variogram


@dataclass
class Setup:
    """Everything that is fixed across realizations."""

    cfg: ProjectConfig
    grid: Grid
    truth: TrueOrebody
    hard: pd.DataFrame
    decl: DeclusterResult
    transform: NormalScoreTransform
    vario: VariogramModel
    sgs_inputs: SGSInputs
    sequence: MiningSequence


def build_setup(cfg: ProjectConfig) -> Setup:
    """Synthetic orebody -> hard data -> declustering -> normal scores -> SGS inputs -> mine plan."""
    grid = Grid(cfg.grid)
    truth = build_true_orebody(grid, cfg.geology, cfg.variogram)
    hard = generate_hard_data(grid, truth, cfg.hard_data, cfg.geology.seed, cfg.geology)
    xy = hard[["x", "z"]].to_numpy()
    decl = decluster(xy, hard["nacn"].to_numpy(), cfg.decluster)
    g = cfg.geology
    transform = NormalScoreTransform(hard["nacn"].to_numpy(), decl.weights,
                                     tail_min=min(g.oxide_nacn_min, g.sulphide_nacn_min),
                                     tail_max=max(g.oxide_nacn_max, g.sulphide_nacn_max))
    vario = VariogramModel(cfg.variogram)
    node_mean, vario_sk = None, vario
    if cfg.sgs.zone_means:
        # The zones come from the paleo water table, which is interpreted from drilling and
        # mapping (Ref04: such features are identified early); here we use the synthetic one.
        data_zone = truth.zone[grid.node_at(hard["x"].to_numpy(), hard["z"].to_numpy())]
        scores = transform.forward(hard["nacn"].to_numpy())
        means, resid_var = zone_sk_means(data_zone, scores, decl.weights, 3)
        node_mean = means[truth.zone]
        vario_sk = VariogramModel(scaled_variogram(cfg.variogram, resid_var))
    inputs = prepare_inputs(grid, hard["x"].to_numpy(), hard["z"].to_numpy(), hard["nacn"].to_numpy(),
                            transform, vario_sk, cfg.sgs,
                            active=None if cfg.sgs.simulate_full_rectangle else truth.vein,
                            node_mean=node_mean)
    sequence = build_mining_sequence(grid, truth, cfg.mine)
    return Setup(cfg, grid, truth, hard, decl, transform, vario, inputs, sequence)


def _workers(cfg: ProjectConfig, n_tasks: int) -> int:
    """Number of worker processes. Each worker runs single-threaded BLAS (set through the
    environment, which spawned workers inherit) so they do not oversubscribe the cores.

    Same idea as Mining-Project/run_concurrently.java (independent DRS runs on a pool of
    worker threads), done here with Python's ProcessPoolExecutor instead of a Java launcher."""
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[var] = "1"
    n = cfg.experiment.n_workers or max(1, (os.cpu_count() or 2) - 1)
    return max(1, min(n, n_tasks))


# ---------------------------------------------------------------------- SGS stage
_SETUP: Setup | None = None   # per-process cache for worker processes


def _init_worker(cfg: ProjectConfig) -> None:
    global _SETUP
    _SETUP = build_setup(cfg)


def _simulate_one(realization: int) -> tuple[int, np.ndarray]:
    assert _SETUP is not None
    return realization, simulate_realization(_SETUP.sgs_inputs, realization).astype(np.float32)


# Modules whose code changes the realizations (from the synthetic orebody to the SGS itself).
_SGS_SOURCES = ("grid.py", "synthetic_geology.py", "hard_data.py", "declustering.py", "normal_score.py",
                "variogram.py", "kriging.py", "sgs.py", "random_utils.py", "pipeline.py")


def realizations_path(cfg: ProjectConfig) -> Path:
    """Cache file for the SGS realizations, named with a fingerprint of every setting that
    changes them (grid, synthetic geology, hard data, declustering, variogram, SGS) and of
    the code that produces them, so a changed setting or a code change never reuses a stale
    cache."""
    sgs = copy.deepcopy(cfg.sgs)
    sgs.n_realizations = 0
    key = repr((cfg.grid, cfg.geology, cfg.hard_data, cfg.decluster, cfg.variogram, sgs))
    here = Path(__file__).parent
    code = "".join((here / name).read_text(encoding="utf-8") for name in _SGS_SOURCES)
    digest = hashlib.sha1((key + code).encode()).hexdigest()[:10]
    return Path(cfg.output_dir) / f"sgs_realizations_{digest}.npz"


def run_sgs(cfg: ProjectConfig, n_realizations: int, verbose: bool = True) -> np.ndarray:
    """Simulate (or load from the cache) ``n_realizations`` realizations, shape (n, n_nodes).

    Realization i always uses the same seed, so the cache can be extended later and a run
    with fewer realizations reuses the first ones.
    """
    path = realizations_path(cfg)
    have = np.zeros((0, cfg.grid.nx * cfg.grid.nz), np.float32)
    if path.exists():
        have = np.load(path)["nacn"]
    if len(have) >= n_realizations:
        return have[:n_realizations]
    todo = list(range(len(have), n_realizations))
    if verbose:
        print(f"SGS: simulating {len(todo)} realization(s) "
              f"({len(have)} cached) on {_workers(cfg, len(todo))} worker(s)...", flush=True)
    out = np.zeros((len(todo), have.shape[1]), np.float32)
    t0 = time.time()
    with ProcessPoolExecutor(_workers(cfg, len(todo)), initializer=_init_worker, initargs=(cfg,)) as ex:
        for done, (r, values) in enumerate(ex.map(_simulate_one, todo), 1):
            out[r - len(have)] = values
            if verbose:
                print(f"  realization {r:3d} done ({done}/{len(todo)}, {time.time() - t0:6.0f} s)", flush=True)
    allr = np.concatenate([have, out])
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, nacn=allr)
    return allr


# ---------------------------------------------------------------------- DRS stage
def plan_mine(setup: Setup, reals: np.ndarray) -> None:
    """Replace the fixed mine plan by one planned on the E-type map of ``reals``.

    The E-type map here is the expected Ore 1 share of each block: the share of realizations
    in which it is Ore 1. One plan is made and used for every realization (Ref04: the plan is
    fixed in advance). The target blend is set by ``cfg.mine.plan_target``.
    """
    cfg = setup.cfg
    if not cfg.mine.blend_plan:
        return
    d = cfg.drs
    p_ore1 = (np.asarray(reals) >= cfg.mine.ore_type_threshold).mean(axis=0)
    stage1_t = d.stage2_start_day * cfg.mine.plan_stage1_tpd
    if cfg.mine.plan_target == "productive":
        share = (d.stage1.productive.sulphide_fraction, d.stage2.productive.sulphide_fraction)
    else:
        # Expected Ore 1 share of the ore each stage reaches in the fixed order (Stage 2 up to
        # the end of the horizon at the C rate): the plan holds the feed steady at this share.
        seq = build_mining_sequence(setup.grid, setup.truth, cfg.mine)
        t = np.where(seq.is_ore, seq.tonnes, 0.0)
        cum = np.cumsum(t)
        stage2_t = (d.horizon_days - d.stage2_start_day) * d.stage2.productive.throughput
        in1, in2 = cum <= stage1_t, (cum > stage1_t) & (cum <= stage1_t + stage2_t)
        e1 = t * p_ore1[seq.nodes]
        share = (e1[in1].sum() / t[in1].sum(), e1[in2].sum() / t[in2].sum())
    targets = BlendTargets(
        sulphide=share,
        stage1_ore_t=stage1_t,
        window_t=(d.campaign_days * d.stage1.productive.throughput, d.campaign_days * d.stage2.productive.throughput))
    setup.sequence = build_mining_sequence(setup.grid, setup.truth, cfg.mine, p_ore1, targets)


def parcels_for(setup: Setup, nacn: np.ndarray) -> ParcelTable:
    return build_parcels(setup.sequence, setup.grid, nacn, setup.cfg.mine.ore_type_threshold)


def policy_grid(cfg: ProjectConfig) -> list[dict]:
    """Policies of the sweep. X levels are paired by index (low/base/high in both stages)."""
    e = cfg.experiment
    out = []
    for xi, (x1, x2) in enumerate(zip(e.stage1_targets, e.stage2_targets)):
        for yx in e.y_over_x:
            out.append({"x_level": xi, "x1": x1, "x2": x2, "y_over_x": yx})
    return out


def drs_config_for(cfg: ProjectConfig, policy: dict):
    d = copy.deepcopy(cfg.drs)
    d.stage1.target_stock, d.stage1.critical_ore2 = policy["x1"], policy["y_over_x"] * policy["x1"]
    d.stage2.target_stock, d.stage2.critical_ore2 = policy["x2"], policy["y_over_x"] * policy["x2"]
    return d


def run_policy(setup: Setup, parcels: ParcelTable, policy: dict, record_trace: bool = False):
    d = drs_config_for(setup.cfg, policy)
    result = MiningSystemDRS(parcels, d, setup.cfg.economics, record_trace).run()
    return result, run_kpis(result, d, setup.cfg.economics)


_REALIZATIONS: np.ndarray | None = None


def _init_drs_worker(cfg: ProjectConfig, real_path: str, n: int) -> None:
    global _SETUP, _REALIZATIONS
    _SETUP = build_setup(cfg)
    _REALIZATIONS = np.load(real_path)["nacn"][:n]
    plan_mine(_SETUP, _REALIZATIONS)


def _sweep_one(realization: int) -> list[dict]:
    assert _SETUP is not None and _REALIZATIONS is not None
    parcels = parcels_for(_SETUP, _REALIZATIONS[realization].astype(float))
    rows = []
    for policy in policy_grid(_SETUP.cfg):
        _, kpis = run_policy(_SETUP, parcels, policy)
        for k in kpis:
            k.update(policy, realization=realization, x=policy["x1"] if k["stage"] == 1 else policy["x2"])
            rows.append(k)
    return rows


def run_experiment(cfg: ProjectConfig, n_realizations: int, verbose: bool = True) -> pd.DataFrame:
    """DRS policy sweep over every realization. Returns one row per (realization, policy, stage)."""
    run_sgs(cfg, n_realizations, verbose)
    path = realizations_path(cfg)
    n_pol = len(policy_grid(cfg))
    if verbose:
        print(f"DRS: {n_realizations} realization(s) x {n_pol} policies...", flush=True)
    t0 = time.time()
    rows: list[dict] = []
    with ProcessPoolExecutor(_workers(cfg, n_realizations), initializer=_init_drs_worker,
                             initargs=(cfg, str(path), n_realizations)) as ex:
        for r_rows in ex.map(_sweep_one, range(n_realizations)):
            rows.extend(r_rows)
    if verbose:
        print(f"  DRS sweep done in {time.time() - t0:.0f} s", flush=True)
    df = pd.DataFrame(rows)
    out = Path(cfg.output_dir) / "kpi_runs.csv"
    df.to_csv(out, index=False)
    return df
