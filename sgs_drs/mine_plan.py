"""Deterministic bench-and-fill mine plan and conversion of SGS blocks into DRS parcels.

Mining sequence (Ref04 Fig. 14 and 18b), the same for every realization:
  * Levels are mined from the top down, every 16 m (4 rows of 4 m blocks).
  * On each level, the 4 x 4 m haulage drift (the bottom row of the level) is developed first,
    from the ramp access at mid-strike outward to both ends.
  * The stopes (the 3 rows above the drift) are then blasted in 20 m slices that retreat
    from the two ends of the level back toward the access. Within a slice the benches are
    taken from the bottom up.

Grades are deterministic (Ref04), so the waste/ore decision is fixed ahead of time:
  * Stope blocks below the AuEq cutoff are left in place (not mined).
  * Drift blocks below the cutoff must still be excavated for access; they go to the waste
    dump and count toward tonnage excavated, not toward mill feed.

Each SGS realization classifies the ore blocks as Ore 1 (sulphide, NaCN >= threshold) or
Ore 2 (oxide). Consecutive ore blocks are grouped into parcels of about 2 kt, the units
the DRS draws one at a time (Ref04 Fig. 12).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import MineConfig
from .grid import Grid


@dataclass
class MiningSequence:
    nodes: np.ndarray        # flat node indices in excavation order
    is_ore: np.ndarray       # bool, block goes to the mill
    is_drift: np.ndarray     # bool, development block
    block_tonnes: float
    parcel_id: np.ndarray    # parcel index of each ore block (-1 for waste)
    n_parcels: int


def build_mining_sequence(grid: Grid, au: np.ndarray, ag: np.ndarray, cfg: MineConfig) -> MiningSequence:
    """Order every block by the bench-and-fill plan and split the ore into parcels."""
    c = grid.cfg
    aueq = au + ag / cfg.ag_to_aueq_divisor
    above_cutoff = aueq >= cfg.cutoff_aueq
    npl = grid.nodes_per_level
    order: list[int] = []
    drift_flag: list[bool] = []
    for level in range(grid.n_levels):
        k_drift = level * npl + npl - 1
        # Drift: two headings from the access outward
        i_all = np.arange(c.nx)
        x = (i_all + 0.5) * c.node_spacing
        drift_i = i_all[np.argsort(np.abs(x - cfg.access_x), kind="stable")]
        order.extend((k_drift * c.nx + drift_i).tolist())
        drift_flag.extend([True] * len(drift_i))
        # Stopes: 20 m slices retreating from both ends toward the access
        n_slices = int(np.ceil(c.nx / cfg.stope_length_nodes))
        slice_centres = (np.arange(n_slices) * cfg.stope_length_nodes + cfg.stope_length_nodes / 2) * c.node_spacing
        slice_order = np.argsort(-np.abs(slice_centres - cfg.access_x), kind="stable")
        for s in slice_order:
            i_lo = s * cfg.stope_length_nodes
            i_hi = min(i_lo + cfg.stope_length_nodes, c.nx)
            for k in range(k_drift - 1, level * npl - 1, -1):     # benches bottom-up
                for i in range(i_lo, i_hi):
                    order.append(k * c.nx + i)
                    drift_flag.append(False)

    nodes = np.asarray(order)
    is_drift = np.asarray(drift_flag)
    ore = above_cutoff[nodes]
    # Stope blocks below cutoff are not mined at all; waste drift blocks are mined to the dump.
    keep = ore | is_drift
    nodes, is_drift, ore = nodes[keep], is_drift[keep], ore[keep]

    block_tonnes = c.node_spacing ** 2 * cfg.block_tonnes_per_m2
    blocks_per_parcel = max(1, int(round(cfg.parcel_target_tonnes / block_tonnes)))
    parcel_id = np.full(len(nodes), -1)
    ore_idx = np.flatnonzero(ore)
    parcel_id[ore_idx] = np.arange(len(ore_idx)) // blocks_per_parcel
    n_parcels = int(parcel_id.max()) + 1
    return MiningSequence(nodes, ore, is_drift, block_tonnes, parcel_id, n_parcels)


@dataclass
class ParcelTable:
    """Per-parcel attributes for one realization (arrays of length n_parcels).

    Index 0 of the 2-column arrays is Ore 1 (sulphide), index 1 is Ore 2 (oxide).
    """

    tonnes: np.ndarray           # ore tonnes in the parcel
    waste_tonnes: np.ndarray     # development waste excavated alongside the parcel
    frac_ore1: np.ndarray        # mass fraction of Ore 1 (sulphide)
    nacn: np.ndarray             # (n, 2) mean simulated NaCN by ore type, kg/t
    au: np.ndarray               # (n, 2) mean Au by ore type, g/t
    ag: np.ndarray               # (n, 2) mean Ag by ore type, g/t
    level: np.ndarray            # mining level of the parcel

    @property
    def n(self) -> int:
        return len(self.tonnes)


def build_parcels(seq: MiningSequence, grid: Grid, nacn: np.ndarray, au: np.ndarray, ag: np.ndarray,
                  ore_type_threshold: float) -> ParcelTable:
    """Aggregate one realization's blocks into parcels."""
    n = seq.n_parcels
    ore = seq.is_ore
    pid = seq.parcel_id[ore]
    nodes = seq.nodes[ore]
    t = seq.block_tonnes
    is1 = nacn[nodes] >= ore_type_threshold

    tonnes = np.bincount(pid, minlength=n) * t
    nacn_m = np.zeros((n, 2))
    au_m = np.zeros((n, 2))
    ag_m = np.zeros((n, 2))
    count = np.zeros((n, 2))
    for col, mask in ((0, is1), (1, ~is1)):
        count[:, col] = np.bincount(pid[mask], minlength=n)
        safe = np.maximum(count[:, col], 1)
        nacn_m[:, col] = np.bincount(pid[mask], weights=nacn[nodes[mask]], minlength=n) / safe
        au_m[:, col] = np.bincount(pid[mask], weights=au[nodes[mask]], minlength=n) / safe
        ag_m[:, col] = np.bincount(pid[mask], weights=ag[nodes[mask]], minlength=n) / safe
    frac1 = count[:, 0] / np.maximum(count.sum(axis=1), 1)

    # Waste drift blocks are assigned to the next parcel mined after them
    waste_pos = np.flatnonzero(~seq.is_ore)
    ore_pos = np.flatnonzero(seq.is_ore)
    nxt = np.searchsorted(ore_pos, waste_pos)
    nxt = np.minimum(nxt, len(ore_pos) - 1)
    waste = np.bincount(seq.parcel_id[ore_pos[nxt]], minlength=n) * t

    first_node = np.zeros(n, int)
    first_node[pid[::-1]] = nodes[::-1]
    level = grid.level[first_node]
    return ParcelTable(tonnes, waste.astype(float), frac1, nacn_m, au_m, ag_m, level)
