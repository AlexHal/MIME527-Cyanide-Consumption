"""Event actions (parallel of Mining-Project/assignment_execution.py).

Mining-Project executed the Excel assignment sequences (1 EndOfWarmup, 2 BeginNewCampaignOrShutdown,
3 BeginContingencySegment, 4-6 LoadGeologicalAttributes...) chosen by the assignment address of
the threshold that was crossed. Here ``handle_event`` runs the matching action for each event
returned by threshold_characterization.next_event, and picks the new mode through
rate_configuration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .initialization import fill_to
from .parcels import load_parcel
from .rate_configuration import enter_mode, policy_says_recuperative, resume
from .state import CONTINGENCY, EPS, ORE1, ORE2, REGULAR, SHUTDOWN, SURGE

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


# [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx, assignment sequence 2
#  (BeginNewCampaignOrShutdown) and confExString_UpperTimerResultantRateConfiguration,
#  Shutdown column: reset the campaign timer and choose the next configuration.
#  Adapted: stage switch at day 780 and per-stage (X, Y)]
def start_campaign(sim: MiningSystemDRS) -> None:
    """End of a shutdown (assignment sequence 2): maybe switch stage, then apply the (X, Y) rule."""
    if sim.stage == 1 and sim.t >= sim.cfg.stage2_start_day - EPS:
        sim.stage = 2
        fill_to(sim, sim.stage_cfg.target_stock)
    sim.recuperative = policy_says_recuperative(sim)
    sim.totals[sim.stage].add_event("campaign_recuperative" if sim.recuperative else "campaign_productive")
    sim.campaign_timer = 0.0
    sim._campaign_stockout = False
    resume(sim)
# [Mining-Project reuse end]


# [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx,
#  confExString_Lower/UpperLevelResultantRateConfiguration and the timer equivalents:
#  Ore2 empty in ModeA -> ModeAContingency, Ore1 empty in ModeA -> ModeAMineSurging,
#  Ore1 empty in ModeB -> ModeBContingency, Ore2 empty in ModeB -> ModeBMineSurging,
#  OreStock back to target in surging -> regular, campaign timer -> Shutdown, contingency
#  segment timer -> back to the mode. Adapted: written as Python event handlers, plus the
#  pad-capacity event]
def handle_event(sim: MiningSystemDRS, event: str) -> None:
    if event == "horizon":
        sim.finished = True
    elif event == "parcel_depleted":
        sim.parcel_left = 0.0
        load_parcel(sim)
    elif event == "campaign_timer":
        if sim.mode == SHUTDOWN:
            start_campaign(sim)
        else:
            tot = sim.totals[sim.stage]
            tot.add_event("campaigns_completed")
            if sim._campaign_stockout:
                tot.add_event("campaigns_with_ore2_stockout")
            sim.mode = SHUTDOWN
            sim.campaign_timer = 0.0
    elif event == "contingency_timer":
        resume(sim)                             # re-check; empties re-trigger at once
    elif event == "ore1_empty":
        sim.piles[ORE1] = 0.0
        if sim.mode != REGULAR:
            enter_mode(sim, REGULAR)            # the other ore is available: try the blend
        elif sim.recuperative:
            enter_mode(sim, CONTINGENCY, ORE2)  # likely stockout: all-oxide feed
        else:
            enter_mode(sim, SURGE)              # unlikely stockout: mine surges for sulphide
    elif event == "ore2_empty":
        sim.piles[ORE2] = 0.0
        if sim.mode != REGULAR:
            enter_mode(sim, REGULAR)            # the other ore is available: try the blend
        elif sim.recuperative:
            enter_mode(sim, SURGE)              # unlikely stockout: mine surges for oxide
        else:
            enter_mode(sim, CONTINGENCY, ORE1)  # likely, critical stockout: all-sulphide feed
    elif event == "stock_back_to_target":
        enter_mode(sim, REGULAR)
    elif event == "stock_at_capacity":
        # The pad is full, so the blend cannot be held: feed only the ore that is not short.
        short = ORE2 if sim.recuperative else ORE1
        enter_mode(sim, CONTINGENCY, ORE1 if short == ORE2 else ORE2)
# [Mining-Project reuse end]
