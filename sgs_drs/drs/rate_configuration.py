"""Rate configuration changes (parallel of Mining-Project/rate_configuration.py).

Mining-Project's ``update_rate_config`` looked up the resultant rate configuration number (1-7)
in the Excel matrices after each threshold crossing. Here the rate configuration is the pair
(plant configuration, mode): ``enter_mode`` switches the mode, ``policy_says_recuperative``
applies the (X, Y) rule that picks the productive or recuperative configuration, and
``resume`` returns to normal running. The event that triggers each change is decided in
assignment_execution.py.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .state import CONTINGENCY, EPS, ORE1, ORE2, REGULAR, SURGE

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


def enter_mode(sim: MiningSystemDRS, mode: str, feed: int | None = None, short: int | None = None) -> None:
    """Switch mode. ``feed`` is the single ore type fed during a contingency; ``short`` is the
    pile a surge refills (None: the default of the configuration)."""
    if mode == SURGE and sim.cfg.max_surge_factor is None:
        missing = short if short is not None else (ORE2 if sim.recuperative else ORE1)
        fraction = sim.frac1 if missing == ORE1 else 1 - sim.frac1
        if fraction <= EPS:
            # No finite mining rate can supply an absent component. This pure-parcel
            # fallback is not specified by Ref04; avoid infinite rates or invented ore.
            mode, feed, short = CONTINGENCY, 1 - missing, None
    tot = sim.totals[sim.stage]
    if mode == CONTINGENCY and (sim.mode != CONTINGENCY or feed != sim.cont_feed):
        # All-sulphide feed: the oxide (Ore 2) ran out, the critical stockout.
        # All-oxide feed: the sulphide (Ore 1) ran out.
        sim.cont_feed = feed
        tot.add_event("ore2_stockout" if feed == ORE1 else "ore1_stockout")
        if feed == ORE1:
            sim._campaign_stockout = True
        sim.contingency_timer = 0.0
    if mode == SURGE and sim.mode != SURGE:
        tot.add_event("mine_surge")
    sim.short = short if mode == SURGE else None
    sim.mode = mode


def policy_says_recuperative(sim: MiningSystemDRS) -> bool:
    """(X, Y) rule: use the recuperative configuration when Ore 2 is at or below Y.

    Y = 0 means "never recuperative" (Ref04), so an exactly empty Ore 2 pile does not
    trigger it in that case.
    """
    y = sim.stage_cfg.critical_ore2
    return y > 0 and sim.piles[ORE2] <= y + EPS


def resume(sim: MiningSystemDRS) -> None:
    """Back to normal running: surge while the stockpile is above target, else regular."""
    enter_mode(sim, SURGE if sim.piles.sum() > sim.stage_cfg.target_stock + 1e-6 else REGULAR)
