"""Reconstruction of the Ref04 50-period mine plan (Fig. 18b) on the synthetic vein.

The legacy plan (mine_plan.build_mining_sequence) stays the control. This module builds a
second, selectable plan:

1. Panel. Fig. 18b is transcribed below (``FIG18B``): 12 rows x 15 columns, rows top to
   bottom; rows 2, 4, ..., 12 are 4 m drifts, the others stopes; column 8 of each drift row
   is the access (caption: cells 19, 21, 24, 27, 30, 33). Each column is ``column_nodes``
   nodes wide (16 m), each stope ``stope_rows`` nodes high (12 m: with the 4 m drift below
   it, one 16 m level of the legacy grid). The panel is centred on the ramp access and placed
   above, across or below the synthetic oxide/sulphide contact (``place_panel``).
2. Mining units. A panel cell, or in the rest of the section a 16 m column of one level's
   drift row or of its three stope rows (the legacy geometry), is one mining unit. Grades:
   the diluted AuEq of mine_plan.build_block_model (stopes at max(width, 1.2 m), drifts at
   4 m). Ore/waste: per 4 m cell (legacy rule) or once per unit on its tonnage-weighted
   diluted AuEq. A stope below cutoff stays in place; a drift below cutoff is still excavated
   for access and counted once as waste. Neither supplies a pile.
3. Schedule. Panel cells keep their published period (tag "shown"). The printed W marks are
   used only as a reference label: the synthetic grades decide ore or waste. A W cell that
   is synthetic ore gets the earliest period after its access drifts and the stope below it
   (tag "inferred"); if that is past P50 it stays unscheduled. Periods with no panel cell
   (P1-P18, P44) and the rest of every period are filled with the rest of the section in the
   legacy bench-and-fill order (tag "inferred"), up to a planned ore tonnage per period.
4. Parcels. Each period's units are delivered in a fixed order (round robin over the active
   headings by default) and cut into parcels of about 2 kt that never span two periods. Every
   parcel carries its planned period.

The SGS never sees the reference W marks, and the classification uses only the synthetic Au,
Ag and width, so it is the same for every SGS realization and every operating policy.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import DRSConfig, MineConfig, Ref04PlanConfig, SyntheticGeologyConfig
from .grid import Grid
from .mine_plan import BlockModel, ParcelTable, build_block_model, level_order
from .synthetic_geology import TrueOrebody, water_table_depth

# ---------------------------------------------------------------------- Ref04 sources
# Fig. 18b, rows top to bottom, W = waste in the authors' orebody (reference only)
FIG18B = """
45 45 45 47 47 47 50 50 49 49 48 48 48 46 46
35 35 35 34 34 34 33 33 33 34 34 34 35 35 35
38 38 38 40 40 40 43 43 42 42 41 41 41 39 39
32 32 32 31 31 31 30 30 30 31 31 31 32 32 32
35 35 35 37 37 37 40 40 39 39 38 38  W 36 36
29 29 29 28 28 28 27 27 27 28 28 28 29 29 29
32 32 32 34 34 34 37 37 36 36  W  W 35 33 33
26 26 26 25 25 25 24 24 24 25 25 25 26 26 26
34 34 35 35 35 37 37 37  W  W 33  W 33 31 31
23 23 23 22 22 22 21 21 21 22 22 22 23 23 23
31 33 33 33 34 34 34 35 35 35 32 32 32 30 30
21 21 21 20 20 20 19 19 19 20 20 20 21 21 21
"""
N_ROWS, N_COLS = 12, 15
DRIFT_ROWS = (1, 3, 5, 7, 9, 11)          # 0-based; rows 2, 4, ..., 12 of the figure
ACCESS_COL = 7                             # 0-based; column 8 (yellow in the figure)
N_PERIODS = 50

# Ref04 Fig. 19a, read off the bars (kt per period, each rounded to the nearest kt; the
# lighter lower bar is sulphide; oxide = total - sulphide; near-zero bars about +-1 kt)
FIG19A_TOTAL_KT = np.array([
    2, 3, 7, 9, 9, 11, 12, 20, 29, 39, 43, 52, 49, 35, 40, 32, 35, 39, 49, 45,
    47, 51, 47, 43, 56, 45, 65, 88, 76, 69, 56, 47, 60, 78, 61, 73, 77, 66, 70, 83,
    64, 68, 61, 51, 52, 47, 62, 64, 42, 78], float)
FIG19A_SULPHIDE_KT = np.array([
    0, 0, 3, 3, 3, 3, 4, 5, 6, 11, 14, 17, 16, 15, 11, 9, 8, 12, 11, 12,
    11, 8, 11, 9, 17, 7, 16, 28, 28, 27, 20, 15, 35, 44, 30, 27, 39, 28, 31, 44,
    30, 32, 25, 21, 16, 20, 11, 10, 9, 16], float)

# Fig. 19b: NaCN consumption per month (kg/t) of the planned ore over the SGS replicas, P10 / P50 / P90.
# Digitized from the figure image: y axis fitted on the 0.5 kg/t gridlines (residual < 0.003 kg/t),
# periods evenly spaced between the first and last curve pixels. Read-off uncertainty about +-0.02 kg/t.
FIG19B_KGPT = {
    0.1: np.array([
        0.55, 1.26, 1.53, 1.60, 1.80, 1.99, 1.91, 1.93, 1.90, 1.78, 1.97, 2.00, 1.99, 1.96, 1.89, 1.48, 1.80,
        1.64, 1.59, 1.80, 1.59, 1.67, 1.62, 1.43, 1.72, 1.59, 1.70, 1.97, 2.06, 2.11, 1.82, 1.87, 2.07, 2.27,
        2.17, 2.07, 2.26, 2.26, 1.94, 2.36, 2.39, 2.22, 2.33, 2.31, 2.13, 2.17, 1.63, 1.82, 1.75, 1.81]),
    0.5: np.array([
        1.19, 1.78, 1.79, 2.04, 2.05, 2.24, 2.15, 2.08, 2.12, 2.02, 2.12, 2.21, 2.18, 2.13, 2.22, 1.76, 2.15,
        1.81, 1.83, 2.02, 1.83, 1.92, 1.87, 1.72, 1.95, 1.83, 1.93, 2.27, 2.31, 2.33, 2.13, 2.19, 2.37, 2.52,
        2.44, 2.25, 2.47, 2.48, 2.12, 2.52, 2.54, 2.47, 2.50, 2.55, 2.30, 2.45, 2.00, 2.11, 2.04, 2.03]),
    0.9: np.array([
        1.87, 2.51, 2.17, 2.37, 2.41, 2.60, 2.43, 2.30, 2.32, 2.26, 2.34, 2.47, 2.40, 2.32, 2.56, 2.07, 2.54,
        1.98, 2.08, 2.26, 2.11, 2.14, 2.16, 2.07, 2.21, 2.13, 2.18, 2.60, 2.62, 2.65, 2.42, 2.51, 2.66, 2.77,
        2.71, 2.50, 2.69, 2.73, 2.26, 2.68, 2.70, 2.66, 2.69, 2.74, 2.58, 2.82, 2.25, 2.38, 2.33, 2.30]),
}

# Ref04 Fig. 15 dashed oxide/sulphide contact (the boundary of the in-situ mineralogical
# classification; not the present-day water table). Centres of the visible dashes, digitized
# from the embedded figure image (axis fit residuals <= 3.2 m North, <= 1.1 m Level; dash
# thickness about 5 m of Level). Gaps where sample dots hide the line (North 233-330,
# 434-533, 638-697, 697-772) are interpolated; inside 697-772 the drawn line steps up steeply
# near North 750-770, so linear interpolation there is uncertain by up to about 40 m.
FIG15_CONTACT = np.array([
    (-8.9, 243.1), (26.5, 243.6), (61.6, 244.9), (95.4, 253.1), (129.8, 262.5), (164.5, 265.7),
    (199.3, 260.1), (233.3, 251.0), (330.5, 214.3), (365.7, 211.1), (400.5, 211.9), (433.8, 223.0),
    (533.2, 237.7), (567.5, 230.3), (602.8, 227.0), (637.8, 232.0), (697.3, 256.1), (772.3, 305.7),
    (807.5, 305.8), (845.3, 302.8), (878.5, 300.5), (913.6, 298.1), (948.5, 295.5), (983.5, 291.5),
    (1018.8, 287.6), (1053.5, 283.8), (1087.5, 279.0), (1123.2, 272.5), (1158.1, 268.0), (1189.4, 260.3)])


def fig18b() -> np.ndarray:
    """Fig. 18b as an int array (12, 15); 0 marks a printed W."""
    rows = [line.split() for line in FIG18B.strip().splitlines()]
    return np.array([[0 if v == "W" else int(v) for v in r] for r in rows], int)


def fig15_contact_level(north: np.ndarray) -> np.ndarray:
    """Level (m) of the Fig. 15 contact at each North (m), linear between digitized points."""
    return np.interp(north, FIG15_CONTACT[:, 0], FIG15_CONTACT[:, 1])


def level_of_depth(z, datum: float):
    """Level (m, up) of a model depth z (m, down from the grid top)."""
    return datum - np.asarray(z, float)


def depth_of_level(level, datum: float):
    return datum - np.asarray(level, float)


def synthetic_contact_depth(x: np.ndarray, geology: SyntheticGeologyConfig) -> np.ndarray:
    """Depth of the synthetic oxide/supergene contact (the paleo water table of the synthetic
    geology, top of the supergene band). The present-day water table is not modelled."""
    return water_table_depth(np.asarray(x, float), geology)


def contact_offsets(grid: Grid, geology: SyntheticGeologyConfig, datum: float, step: float = 100.0) -> pd.DataFrame:
    """Synthetic vs Fig. 15 contact at matched northings (Level, m; positive = synthetic higher)."""
    north = np.arange(0.0, grid.cfg.length + 1e-9, step)
    syn = level_of_depth(synthetic_contact_depth(north, geology), datum)
    ref = fig15_contact_level(north)
    return pd.DataFrame({"north_m": north, "synthetic_contact_level": syn, "fig15_contact_level": ref,
                         "offset_m": syn - ref})


# ---------------------------------------------------------------------- panel placement
@dataclass
class PanelPlacement:
    """Where the Fig. 18b panel sits on the grid (node indices: i along strike, k down)."""

    name: str
    i0: int                     # first (west) node column
    k0: int                     # first (top) node row
    column_nodes: int
    stope_rows: int
    drift_rows: int
    node_spacing: float
    datum: float

    @property
    def lift_nodes(self) -> int:
        return self.stope_rows + self.drift_rows

    @property
    def width_nodes(self) -> int:
        return N_COLS * self.column_nodes

    @property
    def height_nodes(self) -> int:
        return (N_ROWS // 2) * self.lift_nodes

    @property
    def x_range(self) -> tuple[float, float]:
        return self.i0 * self.node_spacing, (self.i0 + self.width_nodes) * self.node_spacing

    @property
    def depth_range(self) -> tuple[float, float]:
        return self.k0 * self.node_spacing, (self.k0 + self.height_nodes) * self.node_spacing

    @property
    def level_range(self) -> tuple[float, float]:
        """(Level of the panel top, Level of its bottom)."""
        z0, z1 = self.depth_range
        return float(level_of_depth(z0, self.datum)), float(level_of_depth(z1, self.datum))

    def row_nodes(self, row: int) -> tuple[int, int]:
        """Node rows [k_start, k_end) of Fig. 18b row ``row`` (0 = top)."""
        lift, is_drift = divmod(row, 2)
        k = self.k0 + lift * self.lift_nodes
        return (k + self.stope_rows, k + self.lift_nodes) if is_drift else (k, k + self.stope_rows)

    def col_nodes(self, col: int) -> tuple[int, int]:
        i = self.i0 + col * self.column_nodes
        return i, i + self.column_nodes


def geometry_problems(grid: Grid, i0: int, k0: int, width: int, height: int) -> list[str]:
    """Why a rectangle of nodes [i0, i0 + width) x [k0, k0 + height) does not fit the grid.

    Checked before any lookup: Grid.node_at clips points outside the grid onto edge cells,
    which would silently stack a panel on the boundary.
    """
    c = grid.cfg
    out = []
    if i0 < 0 or i0 + width > c.nx:
        out.append(f"strike nodes [{i0}, {i0 + width}) outside [0, {c.nx})")
    if k0 < 0 or k0 + height > c.nz:
        out.append(f"depth nodes [{k0}, {k0 + height}) outside [0, {c.nz})")
    return out


def checked_nodes(grid: Grid, i: np.ndarray, k: np.ndarray) -> np.ndarray:
    """Flat node indices of (i, k), raising on any index outside the grid (no clipping)."""
    i, k = np.asarray(i), np.asarray(k)
    bad = (i < 0) | (i >= grid.cfg.nx) | (k < 0) | (k >= grid.cfg.nz)
    if bad.any():
        raise ValueError(f"{int(bad.sum())} node(s) outside the {grid.cfg.nx} x {grid.cfg.nz} grid")
    return k * grid.cfg.nx + i


def place_panel(grid: Grid, geology: SyntheticGeologyConfig, pc: Ref04PlanConfig,
                placement: str | None = None) -> PanelPlacement:
    """Panel position: centred on ``panel_center_x``; vertically on level boundaries.

    "crossing": mid-height closest to the mean synthetic contact depth over the panel's
    northings; "above": lowest position whose bottom is at or above the contact everywhere
    across the panel; "below": highest position whose top is at or below the contact
    everywhere; "manual": top at Level ``panel_top_level``.
    """
    placement = placement or pc.placement
    dx = grid.cfg.node_spacing
    width = N_COLS * pc.column_nodes
    i0 = int(round((pc.panel_center_x / dx - width / 2) / pc.column_nodes)) * pc.column_nodes
    height = (N_ROWS // 2) * (pc.stope_rows + pc.drift_rows)
    probs = geometry_problems(grid, i0, 0, width, height)
    if probs:
        raise ValueError("panel does not fit the grid: " + "; ".join(probs))
    x = (np.arange(i0, i0 + width) + 0.5) * dx
    wt = synthetic_contact_depth(x, geology)
    tops = np.arange(0, grid.cfg.nz - height + 1, grid.nodes_per_level)
    if placement == "crossing":
        k0 = int(tops[np.argmin(np.abs((tops + height / 2) * dx - wt.mean()))])
    elif placement == "above":
        ok = tops[(tops + height) * dx <= wt.min()]
        if not len(ok):
            raise ValueError("no level-aligned position puts the whole panel above the contact")
        k0 = int(ok.max())
    elif placement == "below":
        ok = tops[tops * dx >= wt.max()]
        if not len(ok):
            raise ValueError("no level-aligned position puts the whole panel below the contact")
        k0 = int(ok.min())
    elif placement == "manual":
        z = float(depth_of_level(pc.panel_top_level, pc.level_datum))
        k0 = int(round(z / dx))
        if abs(k0 * dx - z) > 1e-6:
            raise ValueError(f"panel top Level {pc.panel_top_level} is not on the {dx:g} m grid")
    else:
        raise ValueError(f"unknown placement {placement!r}")
    probs = geometry_problems(grid, i0, k0, width, height)
    if probs:
        raise ValueError("panel does not fit the grid: " + "; ".join(probs))
    return PanelPlacement(placement, i0, k0, pc.column_nodes, pc.stope_rows, pc.drift_rows, dx, pc.level_datum)


# ---------------------------------------------------------------------- mining units
def node_grades(grid: Grid, bm: BlockModel, is_drift: np.ndarray, nodes: np.ndarray) -> tuple[np.ndarray, ...]:
    """(tonnes, Au, Ag, AuEq) of nodes mined as drift (is_drift) or stope."""
    t = np.where(is_drift, bm.drift_tonnes[nodes], bm.stope_tonnes[nodes])
    au = np.where(is_drift, bm.au_drift[nodes], bm.au_stope[nodes])
    ag = np.where(is_drift, bm.ag_drift[nodes], bm.ag_stope[nodes])
    eq = np.where(is_drift, bm.aueq_drift[nodes], bm.aueq_stope[nodes])
    return t, au, ag, eq


def classify(aueq: np.ndarray, tonnes: np.ndarray, cutoff: float, rule: str) -> np.ndarray:
    """Ore flag of the cells of one mining unit: AuEq >= cutoff, per cell or once per unit
    on sum(tonnes * AuEq) / sum(tonnes) over all its cells."""
    if rule == "cell":
        return aueq >= cutoff
    if rule == "unit":
        g = float(np.sum(tonnes * aueq) / np.sum(tonnes)) if np.sum(tonnes) > 0 else 0.0
        return np.full(len(aueq), g >= cutoff)
    raise ValueError(f"unknown cutoff unit {rule!r}")


def _side(x: float, access_x: float) -> str:
    return "W" if x < access_x - 1e-9 else ("E" if x > access_x + 1e-9 else "C")


def panel_units(grid: Grid, truth: TrueOrebody, pl: PanelPlacement) -> list[dict]:
    """One unit per Fig. 18b cell, with its in-vein nodes (bottom-up rows, west to east)."""
    ref = fig18b()
    units = []
    for r in range(N_ROWS):
        k_lo, k_hi = pl.row_nodes(r)
        for c in range(N_COLS):
            i_lo, i_hi = pl.col_nodes(c)
            kk, ii = np.meshgrid(np.arange(k_hi - 1, k_lo - 1, -1), np.arange(i_lo, i_hi), indexing="ij")
            nodes = checked_nodes(grid, ii.ravel(), kk.ravel())
            drift = r in DRIFT_ROWS
            units.append(dict(
                source="panel", kind="drift" if drift else "stope", row=r + 1, col=c + 1,
                level=-1, column=-1, all_nodes=nodes, nodes=nodes[truth.vein[nodes]],
                n_out_of_vein=int((~truth.vein[nodes]).sum()), ref_period=int(ref[r, c]),
                ref_w=bool(ref[r, c] == 0), is_access=bool(drift and c == ACCESS_COL),
                heading=f"panel r{r + 1:02d} {'W' if c < ACCESS_COL else 'E' if c > ACCESS_COL else 'C'}",
                x=float((i_lo + i_hi) / 2 * grid.cfg.node_spacing)))
    return units


def remainder_units(grid: Grid, truth: TrueOrebody, mine: MineConfig, exclude: np.ndarray) -> list[dict]:
    """Units of the rest of the section in the legacy bench-and-fill order (before stagger).

    Each 16 m level (legacy grid): drift row first, as ``stope_length_nodes``-wide rounds
    from the ramp access outward (west first on ties), then the stope slices (three rows above
    the drift) retreating from both ends toward the access. Levels in mining blocks of
    ``levels_per_block``, top-down, bottom-up inside a block. Nodes in ``exclude`` (the
    panel) and outside the vein are dropped.
    """
    c = grid.cfg
    npl = grid.nodes_per_level
    w = mine.stope_length_nodes
    n_col = int(np.ceil(c.nx / w))
    centres = (np.arange(n_col) + 0.5) * w * c.node_spacing
    dist = np.abs(centres - mine.access_x)
    drift_order = sorted(range(n_col), key=lambda j: (dist[j], centres[j]))
    stope_order = sorted(range(n_col), key=lambda j: (-dist[j], centres[j]))
    units = []
    for pos, level in enumerate(level_order(grid.n_levels, mine.levels_per_block)):
        k_drift = level * npl + npl - 1
        for kind, cols in (("drift", drift_order), ("stope", stope_order)):
            rows = [k_drift] if kind == "drift" else list(range(k_drift - 1, level * npl - 1, -1))
            for j in cols:
                i = np.arange(j * w, min((j + 1) * w, c.nx))
                kk, ii = np.meshgrid(rows, i, indexing="ij")
                nodes = checked_nodes(grid, ii.ravel(), kk.ravel())
                nodes = nodes[~exclude[nodes]]
                if not len(nodes):
                    continue
                x = float(centres[j])
                units.append(dict(
                    source="remainder", kind=kind, row=-1, col=-1, level=level, column=j, all_nodes=nodes,
                    nodes=nodes[truth.vein[nodes]], n_out_of_vein=int((~truth.vein[nodes]).sum()),
                    ref_period=-1, ref_w=False, is_access=False, heading=f"L{level:02d} {_side(x, mine.access_x)}",
                    x=x, level_pos=pos))
    return units


# ---------------------------------------------------------------------- the plan
@dataclass
class Ref04Plan:
    """The reconstructed plan, node by node in delivery order, plus the unit table."""

    placement: PanelPlacement
    units: pd.DataFrame          # one row per mining unit (panel cell or remainder unit)
    nodes: np.ndarray            # flat node indices, delivery order (mined nodes only)
    is_ore: np.ndarray           # node goes to a pile
    is_drift: np.ndarray
    tonnes: np.ndarray
    au: np.ndarray               # diluted g/t
    ag: np.ndarray
    aueq: np.ndarray
    period: np.ndarray           # planned period (1 = P1)
    unit: np.ndarray             # row of ``units``
    capacity: np.ndarray         # planned ore per period (index 0 = P1), t
    cutoff_unit: str
    delivery_order: str
    remainder_access: str = "panel"

    @property
    def is_shown(self) -> np.ndarray:
        """Node mined in a panel cell with a published period."""
        u = self.units
        shown = (u.source == "panel") & ~u.ref_w
        return shown.to_numpy()[self.unit]


def period_capacity(drs: DRSConfig, rule: str, n: int) -> np.ndarray:
    """Planned ore per period (t), index 0 = P1."""
    a = drs.stage1.productive.throughput * drs.campaign_days
    c = drs.stage2.productive.throughput * drs.campaign_days
    n1 = int(round(drs.stage2_start_day / drs.period_days))
    cap = np.where(np.arange(n) < n1, a, c).astype(float)
    if rule == "fig19":
        m = min(n, N_PERIODS)
        cap[:m] = FIG19A_TOTAL_KT[:m] * 1000.0
    elif rule != "nameplate":
        raise ValueError(f"unknown capacity rule {rule!r}")
    return cap


def _infer_w_periods(units: list[dict]) -> None:
    """Period of each panel W stope that is synthetic ore (tie-break: bottom row first, then
    west to east; earliest period after both access drifts and the mined stope below)."""
    cell = {(u["row"], u["col"]): u for u in units if u["source"] == "panel"}
    for u in sorted((u for u in units if u["source"] == "panel" and u["ref_w"]), key=lambda u: (-u["row"], u["col"])):
        if u["ore_t"] <= 0:
            u["period"] = 0                     # not mined: stays in place
            continue
        r, c = u["row"], u["col"]
        need = [cell[(r + 1, c)]["period"]]                       # drift below (mucking access)
        if (r - 1, c) in cell:
            need.append(cell[(r - 1, c)]["period"])               # drift above (drilling access)
        below = cell.get((r + 2, c))
        if below is not None and below["kind"] == "stope" and below["ore_t"] > 0:
            need.append(below["period"])                          # stope below mined and filled first
        p = max(need) + 1
        # -1: unscheduled inventory (no slot by P50, or the stope below is itself unscheduled)
        u["period"] = p if (p <= N_PERIODS and min(need) > 0) else -1


def build_ref04_plan(grid: Grid, truth: TrueOrebody, geology: SyntheticGeologyConfig, mine: MineConfig,
                     pc: Ref04PlanConfig, drs: DRSConfig, placement: str | None = None,
                     cutoff_unit: str | None = None, delivery_order: str | None = None,
                     capacity: str | None = None, remainder_access: str | None = None) -> Ref04Plan:
    """Build the reconstructed plan. Arguments left as None take their value from ``pc``."""
    cutoff_unit = cutoff_unit or pc.cutoff_unit
    delivery_order = delivery_order or pc.delivery_order
    remainder_access = remainder_access or pc.remainder_access
    if remainder_access not in ("panel", "independent"):
        raise ValueError(f"unknown remainder access {remainder_access!r}")
    pl = place_panel(grid, geology, pc, placement)
    bm = build_block_model(grid, truth, mine)
    panel = panel_units(grid, truth, pl)
    in_panel = np.zeros(grid.n_nodes, bool)
    for u in panel:
        in_panel[u["all_nodes"]] = True
    rest = remainder_units(grid, truth, mine, in_panel)

    # Ore / waste of every unit, from the synthetic grades only
    for u in panel + rest:
        nodes = u["nodes"]
        drift = np.full(len(nodes), u["kind"] == "drift")
        t, au, ag, eq = node_grades(grid, bm, drift, nodes)
        ore = classify(eq, t, mine.cutoff_aueq, cutoff_unit) if len(nodes) else np.zeros(0, bool)
        u.update(t=t, au=au, ag=ag, eq=eq, ore=ore, ore_t=float(t[ore].sum()), waste_t=float(t[~ore].sum()),
                 grade=float(np.sum(t * eq) / np.sum(t)) if len(t) else np.nan,
                 mined=bool(len(nodes)) and (u["kind"] == "drift" or bool(ore.any())))
        # What leaves the face: ore cells go to a pile; drift cells below cutoff go to the
        # dump (excavated once for access); stope cells below cutoff stay in place.
        u["take"] = np.ones(len(nodes), bool) if u["kind"] == "drift" else ore.copy()

    # Panel periods: published ("shown"), or inferred for W cells that are synthetic ore
    for u in panel:
        u["period"] = u["ref_period"] if not u["ref_w"] else 0
        u["tag"] = "shown" if not u["ref_w"] else "inferred"
    _infer_w_periods(panel)

    # Remainder: legacy stagger across levels (level n starts when level n - 1 is
    # 1/open_levels done, by mined tonnage), then fill each period in that order
    mined_rest = [u for u in rest if u["mined"]]
    lvl_t: dict[int, float] = {}
    for u in mined_rest:
        lvl_t[u["level_pos"]] = lvl_t.get(u["level_pos"], 0.0) + float(u["t"][u["take"]].sum())
    done: dict[int, float] = {}
    for u in mined_rest:
        p = u["level_pos"]
        u["stagger"] = p / mine.open_levels + done.get(p, 0.0) / lvl_t[p]
        done[p] = done.get(p, 0.0) + float(u["t"][u["take"]].sum())
    mined_rest.sort(key=lambda u: u["stagger"])        # stable: ties keep the level order

    # Access through the panel: a remainder unit on a level crossed by a panel lift cannot
    # start before that lift's panel drift has reached the panel edge on its side (drift
    # units: the same period; stope units: the period after)
    x0, x1 = pl.x_range
    edge = {}
    for u in panel:
        if u["kind"] == "drift" and u["col"] in (1, N_COLS):
            edge[(u["row"], "W" if u["col"] == 1 else "E")] = u["period"]
    dx = grid.cfg.node_spacing
    for u in mined_rest:
        u["earliest"] = 1
        z_lo, z_hi = u["level"] * grid.nodes_per_level * dx, (u["level"] + 1) * grid.nodes_per_level * dx
        side = "W" if u["x"] < x0 else ("E" if u["x"] >= x1 else None)
        if side is None or remainder_access == "independent":
            continue
        for r in DRIFT_ROWS:                              # 0-based drift row; the lift is rows r-1, r
            k_lo, k_hi = pl.row_nodes(r - 1)[0], pl.row_nodes(r)[1]
            if k_lo * dx < z_hi and k_hi * dx > z_lo:
                u["earliest"] = max(u["earliest"], edge[(r + 1, side)] + int(u["kind"] == "stope"))

    n_cap = pc.max_periods
    cap = period_capacity(drs, capacity or pc.capacity, n_cap)
    panel_ore = np.zeros(n_cap + 1)
    for u in panel:
        if u["period"] > 0:
            panel_ore[u["period"]] += u["ore_t"]
    queue = list(mined_rest)
    for u in queue:
        u["period"], u["tag"] = -1, "inferred"
    for k in range(1, n_cap + 1):
        if not queue:
            break
        budget = cap[k - 1] - panel_ore[k]
        used, left, blocked = 0.0, [], False
        for u in queue:
            eligible = u["earliest"] <= k
            if blocked or not eligible or (u["ore_t"] > 0 and used >= budget):
                if eligible and u["ore_t"] > 0:
                    blocked = True               # nothing later jumps an ore unit left waiting
                left.append(u)
                continue
            u["period"] = k
            used += u["ore_t"]
        queue = left
    if queue:
        raise RuntimeError(f"{len(queue)} mining unit(s) not scheduled within {n_cap} periods")

    # Delivery order inside each period
    units = panel + rest
    for idx, u in enumerate(units):
        u["uid"] = idx
    sched = [u for u in units if u["mined"] and u["period"] > 0]
    order: list[dict] = []
    for k in sorted({u["period"] for u in sched}):
        in_k = [u for u in sched if u["period"] == k]
        # Headings: panel rows bottom-up, then the remainder in its sequence order. Inside a
        # heading, drifts advance from the access outward and stopes go west to east.
        p_units = sorted((u for u in in_k if u["source"] == "panel"),
                         key=lambda u: (-u["row"], abs(u["col"] - 1 - ACCESS_COL) if u["kind"] == "drift" else u["col"],
                                        u["col"]))
        r_units = sorted((u for u in in_k if u["source"] == "remainder"), key=lambda u: u["stagger"])
        heads: dict[str, list[dict]] = {}
        for u in p_units + r_units:
            heads.setdefault(u["heading"], []).append(u)
        if delivery_order in ("heading", "blend"):
            for h in heads.values():
                order.extend(h)
        elif delivery_order == "round_robin":
            qs = [list(h) for h in heads.values()]
            while any(qs):
                for q in qs:
                    if q:
                        order.append(q.pop(0))
        else:
            raise ValueError(f"unknown delivery order {delivery_order!r}")

    def cat(key: str) -> np.ndarray:
        return np.concatenate([np.asarray(u[key])[u["take"]] for u in order])

    def rep(key: str) -> np.ndarray:
        return np.concatenate([np.full(int(u["take"].sum()), u[key]) for u in order])

    # period: planned period (> 0); 0 = not mined (stays in place); -1 = unscheduled inventory
    table = pd.DataFrame([{k: u[k] for k in (
        "uid", "source", "kind", "row", "col", "level", "column", "heading", "x", "ref_period", "ref_w", "is_access",
        "n_out_of_vein", "ore_t", "waste_t", "grade", "mined")} | {
        "period": u.get("period", 0) if u["mined"] else (u.get("period", 0) if u["source"] == "panel" else 0),
        "tag": u.get("tag", "") if u["mined"] else "not mined",
        "n_nodes": len(u["nodes"]), "n_ore_nodes": int(u["ore"].sum()), "earliest": u.get("earliest", np.nan)}
        for u in units])
    is_drift = np.concatenate([np.full(int(u["take"].sum()), u["kind"] == "drift") for u in order])
    return Ref04Plan(pl, table, cat("nodes").astype(int), cat("ore").astype(bool), is_drift, cat("t"), cat("au"),
                     cat("ag"), cat("eq"), rep("period").astype(int), rep("uid").astype(int), cap, cutoff_unit,
                     delivery_order, remainder_access)


def nominal_periods(tonnes: np.ndarray, is_ore: np.ndarray, cap: np.ndarray) -> np.ndarray:
    """Nominal period of each block of a plan without periods (the legacy plan): its
    cumulative ore filled into the same planned capacity per period."""
    ends = np.cumsum(cap)
    before = np.cumsum(np.where(is_ore, tonnes, 0.0)) - np.where(is_ore, tonnes, 0.0)
    return np.minimum(np.searchsorted(ends, before, side="right"), len(cap) - 1) + 1


# ---------------------------------------------------------------------- parcels
def build_plan_parcels(plan: Ref04Plan, grid: Grid, nacn: np.ndarray, ore1: np.ndarray,
                       target: float) -> ParcelTable:
    """Parcels of about ``target`` t of ore that never span two periods, each with its planned
    period. Tonnes, Au, Ag and NaCN are kept by ore type (``ore1``: node goes to Ore 1).

    Development waste goes with the next parcel of its period (the period's last parcel if
    none follows; a period without ore passes its waste to the next parcel). With
    delivery_order "blend", a period's ore is one uniform mix split into equal parcels.
    """
    nodes, t, per, ore = plan.nodes, plan.tonnes, plan.period, plan.is_ore
    is1 = ore1[nodes]
    pid = np.full(len(nodes), -1)
    n = 0
    blend_rows = []
    for k in np.unique(per):
        o = (per == k) & ore
        if not o.any():
            continue
        if plan.delivery_order == "blend":
            n_k = max(1, int(round(t[o].sum() / target)))
            blend_rows.append((int(k), n, n_k))
            pid[o] = n                                   # whole period first, split evenly below
            n += n_k
        else:
            idx = np.flatnonzero(o)
            before = np.cumsum(t[idx]) - t[idx]
            pid[idx] = n + (before // target).astype(int)
            n = int(pid[idx].max()) + 1
    ore_pos = np.flatnonzero(ore)
    waste_pid = np.full(len(nodes), -1)
    for j in np.flatnonzero(~ore):
        same = ore_pos[per[ore_pos] == per[j]]
        after = same[same > j]
        if len(after):
            waste_pid[j] = pid[after[0]]
        elif len(same):
            waste_pid[j] = pid[same[-1]]
        else:
            nxt = ore_pos[ore_pos > j]
            waste_pid[j] = pid[nxt[0]] if len(nxt) else pid[ore_pos[-1]]

    w = ~ore
    waste = np.bincount(waste_pid[w], weights=t[w], minlength=n) if w.any() else np.zeros(n)
    t_type = np.zeros((n, 2))
    acc = {name: np.zeros((n, 2)) for name in ("nacn", "au", "ag")}
    vals = {"nacn": nacn[nodes], "au": plan.au, "ag": plan.ag}
    for col, sel in ((0, ore & is1), (1, ore & ~is1)):
        t_type[:, col] = np.bincount(pid[sel], weights=t[sel], minlength=n)
        for name, v in vals.items():
            acc[name][:, col] = np.bincount(pid[sel], weights=t[sel] * v[sel], minlength=n)
    period = np.zeros(n, int)
    period[pid[ore]] = per[ore]
    first = np.zeros(n, int)
    first[pid[ore][::-1]] = nodes[ore][::-1]
    for k, start, n_k in blend_rows:
        sl = slice(start, start + n_k)
        t_type[sl] = t_type[start] / n_k
        for name in acc:
            acc[name][sl] = acc[name][start] / n_k
        waste[sl] = waste[start] / n_k
        period[sl], first[sl] = k, first[start]
    tonnes = t_type.sum(1)
    safe = np.maximum(t_type, 1e-12)
    return ParcelTable(tonnes, waste, t_type[:, 0] / np.maximum(tonnes, 1e-12), acc["nacn"] / safe,
                       acc["au"] / safe, acc["ag"] / safe, grid.level[first], period)


def planned_feed(plan_nodes: np.ndarray, tonnes: np.ndarray, is_ore: np.ndarray, period: np.ndarray,
                 ore1: np.ndarray, nacn: np.ndarray | None, n_periods: int = N_PERIODS) -> pd.DataFrame:
    """Planned ore by period and ore type, the waste, and the ore's tonnage-weighted NaCN."""
    rows = []
    o1 = ore1[plan_nodes]
    for k in range(1, n_periods + 1):
        m = (period == k) & is_ore
        t1, t2 = tonnes[m & o1].sum(), tonnes[m & ~o1].sum()
        row = {"period": k, "ore1_t": t1, "ore2_t": t2, "ore_t": t1 + t2,
               "waste_t": tonnes[(period == k) & ~is_ore].sum()}
        if nacn is not None:
            row["nacn_kgpt"] = float(np.sum(tonnes[m] * nacn[plan_nodes[m]]) / (t1 + t2)) if m.any() else np.nan
        rows.append(row)
    return pd.DataFrame(rows)
