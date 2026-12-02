"""Rates of the current rate configuration (parallel of Mining-Project/get_rate.py).

Mining-Project looked up each level's rate expression in the Excel column of the current
configuration and evaluated it. Here the mill rate, mining rate, feed blend and NaCN dose of
each (configuration, mode) are computed directly (Ref04 Tables 4-5).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .state import CONTINGENCY, EPS, ORE1, ORE2, REGULAR, SHUTDOWN, Rates

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


def compute_rates(sim: MiningSystemDRS) -> Rates:
    op = sim.op
    if sim.mode == SHUTDOWN:
        return Rates()
    if sim.mode == REGULAR:
        f = (op.sulphide_fraction, 1 - op.sulphide_fraction)
        return Rates(op.throughput, f, op.throughput, op.nacn)
    if sim.mode == CONTINGENCY:
        # All-sulphide feed uses the productive config's contingency column, all-oxide
        # feed the recuperative one (Ref04 Tables 4-5). The mine matches the mill.
        s = sim.stage_cfg
        src = s.productive if sim.cont_feed == ORE1 else s.recuperative
        f = (1.0, 0.0) if sim.cont_feed == ORE1 else (0.0, 1.0)
        return Rates(src.contingency_throughput, f, src.contingency_throughput, src.contingency_nacn)
    # SURGE: the short pile is fed straight from the mine, which speeds up to cover the
    # blend, up to max_surge_factor x the mill rate. If even that is not enough, the mill
    # slows down to keep the blend.
    # [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx, confExString_LevelRate,
    #  ModeAMineSurging / ModeBMineSurging columns: mine rate = mill rate x blend share / parcel
    #  share, e.g. "parameter_ModeAOre1MillingRate*100/(100-PercentageOfOre2InCurrentParcel)".
    #  Adapted: written in Python, with a surge cap added]
    f = (op.sulphide_fraction, 1 - op.sulphide_fraction)
    short = ORE2 if sim.recuperative else ORE1
    p_short = sim.frac1 if short == ORE1 else 1 - sim.frac1
    mine_max = sim.cfg.max_surge_factor * op.throughput
    mine = mine_max if p_short <= EPS else min(op.throughput * f[short] / p_short, mine_max)
    mill = min(op.throughput, mine * p_short / f[short]) if f[short] > 0 else op.throughput
    return Rates(mill, f, mine, op.nacn)
    # [Mining-Project reuse end]
