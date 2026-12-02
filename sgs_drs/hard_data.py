"""Fictitious hard data: NaCN roll-test results at sampled locations on the vein.

Three campaigns, typical of a brownfield narrow-vein mine:

1. Exploration drill intercepts on a jittered regular grid over the whole vein.
2. Infill drilling on a 30 m grid over the highest-NaCN window (geometallurgical
   follow-up of a problem zone). This is preferential sampling of high values.
3. Workface channel samples along developed drifts in the upper levels. They are spaced
   at least 3 m apart (Ref04) and are 3x more likely in sulphide ground, as geologists
   sample problem ore more often.

The values are read from the synthetic true orebody plus roll-test noise.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import HardDataConfig
from .grid import Grid
from .random_utils import make_rng
from .synthetic_geology import TrueOrebody


class _SpacingGuard:
    """Rejects candidate points closer than ``min_spacing`` to any accepted point."""

    def __init__(self, min_spacing: float):
        self.min_spacing = min_spacing
        self.points: list[tuple[float, float]] = []

    def try_add(self, x: float, z: float) -> bool:
        if self.points:
            p = np.asarray(self.points)
            if np.min(np.hypot(p[:, 0] - x, p[:, 1] - z)) < self.min_spacing:
                return False
        self.points.append((x, z))
        return True


def _window_sums(img: np.ndarray, wi: int, wk: int) -> np.ndarray:
    """Sum of ``img`` over every wk x wi window (2D running sum by cumulative sums)."""
    cs = np.pad(img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return cs[wk:, wi:] - cs[:-wk, wi:] - cs[wk:, :-wi] + cs[:-wk, :-wi]


def _best_infill_window(grid: Grid, truth: TrueOrebody, width: float, height: float) -> tuple[float, float]:
    """Top-left corner of the window, fully inside the vein, with the highest mean true NaCN
    (the problem zone where geometallurgical infill drilling would be done)."""
    dx = grid.cfg.node_spacing
    wi, wk = int(width / dx), int(height / dx)
    vein = grid.to_image(truth.vein).astype(float)
    sums = _window_sums(grid.to_image(np.where(truth.vein, truth.nacn, 0.0)), wi, wk)
    inside = _window_sums(vein, wi, wk) >= wi * wk
    k0, i0 = np.unravel_index(np.argmax(np.where(inside, sums, -np.inf)), sums.shape)
    return i0 * dx, k0 * dx


def generate_hard_data(grid: Grid, truth: TrueOrebody, cfg: HardDataConfig, seed: int) -> pd.DataFrame:
    """Create the sample table: columns x, z, nacn, is_sulphide, campaign."""
    rng = make_rng(seed, 2)
    length, depth = grid.cfg.length, grid.cfg.depth
    guard = _SpacingGuard(cfg.min_spacing)
    rows: list[tuple[float, float, str]] = []

    def in_vein(x: float, z: float) -> bool:
        return bool(truth.vein[grid.node_at(x, z)])

    # 1. Exploration grid over the vein. The spacing is chosen so the campaign uses its share
    #    of the sample budget (the xlsx 60 m El Penon grid would need about 350 holes on this
    #    vein). Holes that miss the vein outline give no intercept.
    vein_area = truth.vein.sum() * grid.cfg.node_spacing ** 2
    spacing = np.sqrt(vein_area / cfg.n_exploration)
    xs = np.arange(spacing / 2, length, spacing)
    zs = np.arange(spacing / 2, depth, spacing)
    for z in zs:
        for x in xs:
            jx, jz = rng.uniform(-0.3, 0.3, 2) * spacing
            px, pz = np.clip(x + jx, 1, length - 1), np.clip(z + jz, 1, depth - 1)
            if in_vein(px, pz) and guard.try_add(px, pz):
                rows.append((px, pz, "exploration"))

    # 2. Infill grid over the worst (highest NaCN) window
    n_side_x = int(np.ceil(np.sqrt(cfg.n_infill * 2)))
    n_side_z = int(np.ceil(cfg.n_infill / n_side_x))
    w, h = n_side_x * cfg.infill_grid, n_side_z * cfg.infill_grid
    x0, z0 = _best_infill_window(grid, truth, w, h)
    for a in range(n_side_z):
        for b in range(n_side_x):
            px = x0 + (b + 0.5) * cfg.infill_grid + rng.uniform(-3, 3)
            pz = z0 + (a + 0.5) * cfg.infill_grid + rng.uniform(-3, 3)
            if guard.try_add(np.clip(px, 1, length - 1), np.clip(pz, 1, depth - 1)):
                rows.append((guard.points[-1][0], guard.points[-1][1], "infill"))

    # 3. Drift channel samples (preferentially in sulphide ground)
    n_drift = cfg.n_samples - len(rows)
    drift_z = [(lvl + 1) * grid.cfg.level_spacing - grid.cfg.node_spacing / 2 for lvl in cfg.drift_levels]
    attempts = 0
    while n_drift > 0 and attempts < 200_000:
        attempts += 1
        z = drift_z[rng.integers(len(drift_z))]
        x = rng.uniform(1, length - 1)
        node = grid.node_at(x, z)
        accept_p = 1.0 if truth.is_sulphide[node] else 1.0 / cfg.preferential_sulphide_weight
        if not truth.vein[node] or rng.random() > accept_p:
            continue
        if guard.try_add(x, z):
            rows.append((x, z, "drift"))
            n_drift -= 1

    df = pd.DataFrame(rows, columns=["x", "z", "campaign"])
    nodes = grid.node_at(df["x"].to_numpy(), df["z"].to_numpy())
    noise = rng.normal(0.0, cfg.measurement_noise_sd, len(df))
    df["nacn"] = np.maximum(truth.nacn[nodes] + noise, 0.05)
    df["is_sulphide"] = truth.is_sulphide[nodes]
    return df[["x", "z", "nacn", "is_sulphide", "campaign"]]
