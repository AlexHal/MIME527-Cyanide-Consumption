"""Fictitious hard data: NaCN roll-test results at sampled locations on the vein.

Like Ref04 (338 samples, Fig. 15), every sample is a workface sample: a short drill core
or channel taken at a mining face (drift or bench) and classified in situ. The samples are
scattered over the levels of the vein, on both sides of the oxide/sulphide boundary, and
are at least 3 m apart (Ref04). Sulphide (problem) ground is sampled
``preferential_sulphide_weight`` times more often, as geologists sample problem ore more
often. The preference works at the scale of the geological zones, so cell declustering
can correct the bias.

The values are read from the synthetic true orebody plus roll-test noise.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import HardDataConfig, SyntheticGeologyConfig
from .grid import Grid
from .random_utils import make_rng
from .synthetic_geology import TrueOrebody, high_nacn_probability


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


def generate_hard_data(grid: Grid, truth: TrueOrebody, cfg: HardDataConfig, seed: int,
                       geology: SyntheticGeologyConfig) -> pd.DataFrame:
    """Create the sample table: columns x, z, nacn, is_sulphide, campaign."""
    rng = make_rng(seed, 2)
    length, depth = grid.cfg.length, grid.cfg.depth
    guard = _SpacingGuard(cfg.min_spacing)
    rows: list[tuple[float, float, str]] = []

    # Workface samples. Pick a face: a random level and a random position along strike, at
    # the height of the level's drift (samples line up in rows, as in Ref04 Fig. 15). Faces
    # in problem ground are preferred at the scale of the geological zones: the face is kept
    # with probability (1 + (w - 1) p) / w, where p is the share of high-NaCN ground in its
    # zone (oxide, supergene, primary) and w = preferential_sulphide_weight. Each face gives
    # 1 to ``max_samples_per_face`` samples within ``face_spread`` m along strike, so samples
    # come in small clusters, as consecutive faces of an advancing heading do.
    n_levels = int(depth // grid.cfg.level_spacing)
    w = cfg.preferential_sulphide_weight
    attempts = 0
    while len(rows) < cfg.n_samples and attempts < 500_000:
        attempts += 1
        z = (rng.integers(n_levels) + 1) * grid.cfg.level_spacing - 2.0 + rng.uniform(-2.0, 2.0)
        x = rng.uniform(1, length - 1)
        if not truth.vein[grid.node_at(x, z)]:
            continue
        p_zone = float(high_nacn_probability(np.array([x]), np.array([z]), geology)[0])
        if rng.random() > (1.0 + (w - 1.0) * p_zone) / w:
            continue
        for _ in range(rng.integers(1, cfg.max_samples_per_face + 1)):
            px = x + rng.uniform(-cfg.face_spread, cfg.face_spread)
            pz = z + rng.uniform(-1.0, 1.0)
            if (0 < px < length and 0 < pz < depth and truth.vein[grid.node_at(px, pz)]
                    and len(rows) < cfg.n_samples and guard.try_add(px, pz)):
                rows.append((px, pz, "workface"))

    df = pd.DataFrame(rows, columns=["x", "z", "campaign"])
    nodes = grid.node_at(df["x"].to_numpy(), df["z"].to_numpy())
    noise = rng.normal(0.0, cfg.measurement_noise_sd, len(df))
    sul = truth.is_sulphide[nodes]
    # Measured value = truth + roll-test noise, kept inside the range of its ore type in
    # Ref04 Table 2 (oxide 0.064-3.49, sulphide 0.63-5.61 kg/t)
    lo = np.where(sul, geology.sulphide_nacn_min, geology.oxide_nacn_min)
    hi = np.where(sul, geology.sulphide_nacn_max, geology.oxide_nacn_max)
    df["nacn"] = np.clip(truth.nacn[nodes] + noise, lo, hi)
    df["is_sulphide"] = sul
    return df[["x", "z", "nacn", "is_sulphide", "campaign"]]
