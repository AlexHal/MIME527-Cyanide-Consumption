"""Deterministic bench-and-fill mine plan and conversion of SGS blocks into DRS parcels.

Mining sequence (Ref04 Fig. 14 and 18b), the same for every realization:
  * The vein is split into mining blocks of ``levels_per_block`` levels (16 m each, 4 rows of
    4 m nodes). Blocks are taken from the top down over the life of the mine, so production
    moves from the oxide zone into the deeper sulphides (Ref04 p. 4 and 13). Inside a block
    the levels are mined from the bottom up, as in bench-and-fill where the fill of one lift
    is the floor of the next (Ref04 Fig. 14, stopes 2-4-6, and Fig. 18b, periods 19 to 50
    counting upward).
  * On each level, the 4 x 4 m haulage drift (the bottom row of the level) is developed first,
    from the ramp access at mid-strike outward to both ends.
  * The stopes (the 3 rows above the drift) are then blasted in 16 m slices that retreat
    from the two ends of the level back toward the access. Within a slice the benches are
    taken from the bottom up.
  * Several levels are worked at once, staggered (Ref04 Fig. 18b: in period 35 one drift
    row and four stope rows are active). Level n of the order starts when level n - 1 is
    1/``open_levels`` done, by tonnage, and keeps its own drift-then-stopes order. The plan
    ignores the NaCN, as in Ref04: "the mining sequence is predetermined regardless of the
    incoming operational data" and "the feed variations are controlled (mainly) through
    blending and stockpiling" (p. 12).
  * Option, not used by default: ``blend_schedule`` plans the order from the E-type map (the
    expected Ore 1 share of each block over the SGS realizations). At each step it takes the
    next drift round or stope slice, among the open levels, that keeps the expected feed
    closest to a target blend. Ref04 does not do this; it is kept to test the effect.

Only blocks inside the vein outline are mined; drifts follow the vein and end at its tips.

Tonnage and dilution (narrow vein):
  * A stope block is mined at max(true vein width, minimum mining width 1.2 m). Where the
    vein pinches below 1.2 m, barren wall rock is added and the grade drops in proportion.
  * A drift block is always 4 m wide, so the drift carries the vein plus wall rock and its
    grade is diluted to (vein width / 4 m).

Grades are deterministic (Ref04), so the waste/ore decision is fixed ahead of time:
  * Stope blocks whose diluted AuEq is below the cutoff are left in place (not mined).
  * Drift blocks below the cutoff must still be excavated for access; they go to the waste
    dump and count toward tonnage excavated, not toward mill feed.

Each SGS realization classifies the ore blocks as Ore 1 (sulphide, NaCN >= threshold) or
Ore 2 (oxide). Consecutive ore blocks are grouped into parcels of about 2 kt, the units
the DRS draws one at a time (Ref04 Fig. 12). The wall-rock dilution is assumed to take the
NaCN class of the vein it surrounds.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import MineConfig
from .grid import Grid
from .synthetic_geology import TrueOrebody

DRIFT_WIDTH = 4.0   # m, drift cross-section is 4 m x 4 m (Ref04)


@dataclass
class BlockModel:
    """Diluted block attributes on the grid (flat arrays, one value per node)."""

    stope_tonnes: np.ndarray
    drift_tonnes: np.ndarray
    au_stope: np.ndarray
    ag_stope: np.ndarray
    au_drift: np.ndarray
    ag_drift: np.ndarray
    aueq_stope: np.ndarray
    aueq_drift: np.ndarray


def build_block_model(grid: Grid, truth: TrueOrebody, cfg: MineConfig) -> BlockModel:
    area = grid.cfg.node_spacing ** 2
    w = truth.width
    stope_w = np.maximum(w, cfg.min_mining_width)
    drift_w = np.maximum(w, DRIFT_WIDTH)
    f_stope, f_drift = w / stope_w, w / drift_w          # diluted share of vein material
    au_s, ag_s = truth.au * f_stope, truth.ag * f_stope
    au_d, ag_d = truth.au * f_drift, truth.ag * f_drift
    eq = cfg.ag_to_aueq_divisor
    return BlockModel(area * stope_w * cfg.density, area * drift_w * cfg.density,
                      au_s, ag_s, au_d, ag_d, au_s + ag_s / eq, au_d + ag_d / eq)


@dataclass
class MiningSequence:
    nodes: np.ndarray        # flat node indices in excavation order
    is_ore: np.ndarray       # bool, block goes to the mill
    is_drift: np.ndarray     # bool, development block
    tonnes: np.ndarray       # mined tonnes of each block
    au: np.ndarray           # diluted Au g/t of each block
    ag: np.ndarray           # diluted Ag g/t of each block
    parcel_id: np.ndarray    # parcel index of each ore block (-1 for waste)
    n_parcels: int


def level_order(n_levels: int, levels_per_block: int) -> list[int]:
    """Level indices (0 = top) in mining order: blocks top-down, levels bottom-up inside a block."""
    order: list[int] = []
    for top in range(0, n_levels, levels_per_block):
        order.extend(range(min(top + levels_per_block, n_levels) - 1, top - 1, -1))
    return order


@dataclass
class BlendTargets:
    """What the E-type mine plan aims for, per stage."""

    sulphide: tuple[float, float]    # target Ore 1 share of the feed
    stage1_ore_t: float              # ore planned for Stage 1
    window_t: tuple[float, float]    # ore of one campaign at the productive rate


def blend_schedule(unit: np.ndarray, pos: np.ndarray, ore_t: np.ndarray, ore1_t: np.ndarray,
                   targets: BlendTargets, open_levels: int) -> np.ndarray:
    """Order of the blocks that keeps the expected feed closest to the target blend.

    ``unit`` groups the blocks into mining units (one drift round or one stope slice), listed
    in the fixed order; ``pos`` is each block's level position in the level order; ``ore_t``
    and ``ore1_t`` are each block's ore tonnes and expected Ore 1 tonnes (E-type).

    ``open_levels`` levels are worked at once, in the level order. At each step the next unit
    of every open level is a candidate; the plan takes the one that brings the expected
    Ore 1 surplus closest to zero. The surplus is what the Ore 1 pile would gain if the
    plant drew exactly the target blend, counted over about one campaign (older ore
    fades out with weight exp(-tonnes / campaign tonnes)). A finished level is replaced by
    the next one in the level order.
    """
    starts = np.flatnonzero(np.r_[True, unit[1:] != unit[:-1]])
    ends = np.r_[starts[1:], len(unit)]
    u_pos = pos[starts]
    u_ore = np.add.reduceat(ore_t, starts)
    u_ore1 = np.add.reduceat(ore1_t, starts)
    levels = list(dict.fromkeys(u_pos.tolist()))                 # level positions in order
    queue = {p: list(np.flatnonzero(u_pos == p)) for p in levels}
    open_now = levels[:open_levels]
    waiting = levels[open_levels:]
    surplus, mined = 0.0, 0.0
    picked: list[int] = []
    while open_now:
        st = 0 if mined < targets.stage1_ore_t else 1
        s, w = targets.sulphide[st], targets.window_t[st]
        best, best_val, best_score = None, 0.0, np.inf
        for p in open_now:
            u = queue[p][0]
            val = surplus * np.exp(-u_ore[u] / w) + u_ore1[u] - s * u_ore[u]
            if abs(val) < best_score - 1e-9:
                best, best_val, best_score = p, val, abs(val)
        u = queue[best].pop(0)
        picked.append(u)
        surplus, mined = best_val, mined + u_ore[u]
        if not queue[best]:
            open_now.remove(best)
            if waiting:
                open_now.append(waiting.pop(0))
    return np.concatenate([np.arange(starts[u], ends[u]) for u in picked])


def build_mining_sequence(grid: Grid, truth: TrueOrebody, cfg: MineConfig, p_ore1: np.ndarray | None = None,
                          targets: BlendTargets | None = None) -> MiningSequence:
    """Order every block by the bench-and-fill plan and split the ore into parcels.

    Without ``p_ore1`` (expected Ore 1 share of each node, the E-type map) the fixed, staggered
    order is used, as in Ref04; with it, ``blend_schedule`` plans the order to hold the target
    blend (an option that Ref04 does not use).
    """
    c = grid.cfg
    bm = build_block_model(grid, truth, cfg)
    npl = grid.nodes_per_level
    order: list[int] = []
    drift_flag: list[bool] = []
    level_pos: list[int] = []        # position of each block's level in the level order
    unit_id: list[int] = []          # mining unit: one drift round or one stope slice
    n_units = 0
    i_all = np.arange(c.nx)
    x = (i_all + 0.5) * c.node_spacing
    drift_i = i_all[np.argsort(np.abs(x - cfg.access_x), kind="stable")]
    n_slices = int(np.ceil(c.nx / cfg.stope_length_nodes))
    slice_centres = (np.arange(n_slices) * cfg.stope_length_nodes + cfg.stope_length_nodes / 2) * c.node_spacing
    slice_order = np.argsort(-np.abs(slice_centres - cfg.access_x), kind="stable")
    for pos, level in enumerate(level_order(grid.n_levels, cfg.levels_per_block)):
        start = len(order)
        k_drift = level * npl + npl - 1
        # Drift: two headings from the access outward, one stope length of advance per round
        for j in range(0, len(drift_i), cfg.stope_length_nodes):
            heads = drift_i[j:j + cfg.stope_length_nodes]
            order.extend((k_drift * c.nx + heads).tolist())
            drift_flag.extend([True] * len(heads))
            unit_id.extend([n_units] * len(heads))
            n_units += 1
        # Stopes: slices retreating from both ends toward the access, benches bottom-up
        for s in slice_order:
            i_lo = s * cfg.stope_length_nodes
            i_hi = min(i_lo + cfg.stope_length_nodes, c.nx)
            for k in range(k_drift - 1, level * npl - 1, -1):
                order.extend(range(k * c.nx + i_lo, k * c.nx + i_hi))
                drift_flag.extend([False] * (i_hi - i_lo))
                unit_id.extend([n_units] * (i_hi - i_lo))
            n_units += 1
        level_pos.extend([pos] * (len(order) - start))

    nodes = np.asarray(order)
    is_drift = np.asarray(drift_flag)
    pos = np.asarray(level_pos)
    unit = np.asarray(unit_id)
    aueq = np.where(is_drift, bm.aueq_drift[nodes], bm.aueq_stope[nodes])
    ore = aueq >= cfg.cutoff_aueq
    keep = (ore | is_drift) & truth.vein[nodes]   # sub-cutoff stope blocks stay in place;
                                                  # drifts follow the vein and stop at its ends
    nodes, is_drift, ore, pos, unit = nodes[keep], is_drift[keep], ore[keep], pos[keep], unit[keep]
    tonnes = np.where(is_drift, bm.drift_tonnes[nodes], bm.stope_tonnes[nodes])

    if p_ore1 is not None and targets is not None:
        ore_t = np.where(ore, tonnes, 0.0)
        o = blend_schedule(unit, pos, ore_t, ore_t * p_ore1[nodes], targets, cfg.open_levels)
        nodes, is_drift, ore, tonnes = nodes[o], is_drift[o], ore[o], tonnes[o]
    elif cfg.open_levels > 1:
        # Fixed stagger (Ref04 Fig. 18b): level n starts when level n - 1 is 1/open_levels done,
        # by tonnage, so about one drift and open_levels - 1 stope levels are worked at a time.
        done = np.zeros(len(nodes))
        for p in np.unique(pos):
            m = pos == p
            t = tonnes[m]
            done[m] = (np.cumsum(t) - t) / t.sum()
        o = np.argsort(pos / cfg.open_levels + done, kind="stable")
        nodes, is_drift, ore, tonnes = nodes[o], is_drift[o], ore[o], tonnes[o]
    au = np.where(is_drift, bm.au_drift[nodes], bm.au_stope[nodes])
    ag = np.where(is_drift, bm.ag_drift[nodes], bm.ag_stope[nodes])

    # Parcels: consecutive ore blocks, cut every ``parcel_target_tonnes`` of ore
    parcel_id = np.full(len(nodes), -1)
    ore_idx = np.flatnonzero(ore)
    cum_before = np.cumsum(tonnes[ore_idx]) - tonnes[ore_idx]
    parcel_id[ore_idx] = (cum_before // cfg.parcel_target_tonnes).astype(int)
    n_parcels = int(parcel_id.max()) + 1
    return MiningSequence(nodes, ore, is_drift, tonnes, au, ag, parcel_id, n_parcels)


@dataclass
class ParcelTable:
    """Per-parcel attributes for one realization (arrays of length n_parcels).

    Index 0 of the 2-column arrays is Ore 1 (sulphide), index 1 is Ore 2 (oxide).
    """

    tonnes: np.ndarray           # ore tonnes in the parcel
    waste_tonnes: np.ndarray     # development waste excavated alongside the parcel
    frac_ore1: np.ndarray        # mass fraction of Ore 1 (sulphide)
    nacn: np.ndarray             # (n, 2) tonnage-weighted simulated NaCN by ore type, kg/t
    au: np.ndarray               # (n, 2) tonnage-weighted diluted Au by ore type, g/t
    ag: np.ndarray               # (n, 2) tonnage-weighted diluted Ag by ore type, g/t
    level: np.ndarray            # mining level of the parcel
    period: np.ndarray | None = None   # planned period (1 = P1) of each parcel, if the plan has periods

    @property
    def n(self) -> int:
        return len(self.tonnes)


def route_ore1(nacn: np.ndarray, truth: TrueOrebody, routing: str, ore_type_threshold: float) -> np.ndarray:
    """Which nodes go to the Ore 1 (high-demand) pile.

    "threshold": the SGS NaCN of the node is at or above ``ore_type_threshold`` (2.4 kg/t), so
    the routing changes with the realization. "facies": the synthetic high-demand facies
    (``truth.is_sulphide``), i.e. perfect knowledge of that label, the same in every realization.
    "zone": by location. Ore below the paleo water table (supergene band and primary sulphide
    zone, ``truth.zone >= 1``) is sulphide (Ore 1), ore above it is oxide (Ore 2), whatever its
    NaCN; the mapped contact is known, so the label is the same in every realization.
    The NaCN attribute of the ore stays the continuous SGS value in every case.
    """
    if routing == "threshold":
        return np.asarray(nacn) >= ore_type_threshold
    if routing == "facies":
        return truth.is_sulphide.copy()
    if routing == "zone":
        return truth.zone >= 1
    raise ValueError(f"unknown routing {routing!r}")


def build_parcels(seq: MiningSequence, grid: Grid, nacn: np.ndarray, ore_type_threshold: float,
                  ore1: np.ndarray | None = None) -> ParcelTable:
    """Aggregate one realization's ore blocks into parcels (tonnage-weighted).

    ``ore1`` (bool per node) overrides the threshold routing, e.g. with the facies routing.
    """
    n = seq.n_parcels
    ore = seq.is_ore
    pid = seq.parcel_id[ore]
    nodes = seq.nodes[ore]
    t = seq.tonnes[ore]
    is1 = ore1[nodes] if ore1 is not None else nacn[nodes] >= ore_type_threshold

    tonnes = np.bincount(pid, weights=t, minlength=n)
    nacn_m = np.zeros((n, 2))
    au_m = np.zeros((n, 2))
    ag_m = np.zeros((n, 2))
    t_type = np.zeros((n, 2))
    for col, mask in ((0, is1), (1, ~is1)):
        tw = t[mask]
        t_type[:, col] = np.bincount(pid[mask], weights=tw, minlength=n)
        safe = np.maximum(t_type[:, col], 1e-12)
        nacn_m[:, col] = np.bincount(pid[mask], weights=tw * nacn[nodes[mask]], minlength=n) / safe
        au_m[:, col] = np.bincount(pid[mask], weights=tw * seq.au[ore][mask], minlength=n) / safe
        ag_m[:, col] = np.bincount(pid[mask], weights=tw * seq.ag[ore][mask], minlength=n) / safe
    frac1 = t_type[:, 0] / np.maximum(tonnes, 1e-12)

    # Waste drift blocks are assigned to the next parcel mined after them
    waste_pos = np.flatnonzero(~seq.is_ore)
    ore_pos = np.flatnonzero(seq.is_ore)
    nxt = np.minimum(np.searchsorted(ore_pos, waste_pos), len(ore_pos) - 1)
    waste = np.bincount(seq.parcel_id[ore_pos[nxt]], weights=seq.tonnes[waste_pos], minlength=n)

    first_node = np.zeros(n, int)
    first_node[pid[::-1]] = nodes[::-1]
    level = grid.level[first_node]
    return ParcelTable(tonnes, waste, frac1, nacn_m, au_m, ag_m, level)
