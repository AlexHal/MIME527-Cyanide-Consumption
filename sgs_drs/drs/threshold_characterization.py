"""Next threshold crossing of a DRS (the core time-advance rule).

Reused from the group's earlier stockpile DRS: Mining-Project/threshold_characterization.py,
function ``characterize_next_threshold``. The original walks every level and timer, takes
the lower threshold when the rate is negative and the upper threshold when it is positive,
computes ``duration = max(0, (threshold - level) / rate)``, and keeps the smallest duration,
the crossing variable and the direction of crossing.

Adapted here:
  * thresholds and rates are passed in as numbers rather than evaluated from the Excel
    expression strings (no ``evaluate_expr`` / ``build_env``)
  * levels and timers share one list of named state variables
  * rates within ``eps`` of zero are treated as zero (avoids zero-time loops)

``next_event`` lists the levels and timers of the mining system for the current rate
configuration and asks ``characterize_next_threshold`` for the first crossing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .state import CONTINGENCY, EPS, ORE1, ORE2, SHUTDOWN, SURGE, Rates

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


@dataclass
class StateVariable:
    """One DRS level or timer: its value, rate, and lower/upper thresholds."""

    name: str
    level: float
    rate: float
    lower: float = float("-inf")
    upper: float = float("inf")


# [Mining-Project reuse begin: threshold_characterization.py, characterize_next_threshold]
def characterize_next_threshold(variables: list[StateVariable], eps: float = 0.0) -> tuple[float, str | None, int]:
    """Time until the first threshold crossing, which variable crosses, and in which direction.

    Returns (duration, variable name, direction), with direction -1 (falling) or +1 (rising).
    Ties go to the variable listed first, as in the original loop.
    """
    min_duration = float("inf")
    crossing = None
    direction = 0
    for var in variables:
        if var.rate < -eps:
            threshold = var.lower
        elif var.rate > eps:
            threshold = var.upper
        else:
            continue
        duration = max(0.0, (threshold - var.level) / var.rate)
        if duration < min_duration:
            min_duration = duration
            crossing = var.name
            direction = -1 if var.rate < 0 else 1
    return min_duration, crossing, direction
# [Mining-Project reuse end]


def next_event(sim: MiningSystemDRS, r: Rates) -> tuple[float, str]:
    """Time until the earliest threshold crossing of the mining system, and which one it is."""
    limit = sim.cfg.shutdown_days if sim.mode == SHUTDOWN else sim.cfg.campaign_days
    variables = [
        StateVariable("horizon", sim.t, 1.0, upper=sim.cfg.horizon_days),
        StateVariable("parcel_depleted", sim.parcel_left, -r.mine, lower=0.0),
        StateVariable("campaign_timer", sim.campaign_timer, 1.0, upper=limit),
    ]
    if sim.mode == CONTINGENCY:
        variables.append(StateVariable("contingency_timer", sim.contingency_timer, 1.0,
                                       upper=sim.cfg.contingency_segment_days))
    direction_names = {-1: "stock_back_to_target", 1: "stock_at_capacity"}
    if sim.mode != SHUTDOWN:
        rate = r.pile_rate(sim.frac1)
        variables.append(StateVariable("ore1_empty", sim.piles[ORE1], rate[ORE1], lower=0.0))
        variables.append(StateVariable("ore2_empty", sim.piles[ORE2], rate[ORE2], lower=0.0))
        if sim.mode == SURGE:
            # Total stock: falls back to the target X, or rises to the pad capacity
            variables.append(StateVariable("total_stock", sim.piles.sum(), rate.sum(),
                                           lower=sim.stage_cfg.target_stock, upper=sim.capacity))
    dt, name, direction = characterize_next_threshold(variables, eps=EPS)
    if name == "total_stock":
        name = direction_names[direction]
    return max(dt, 0.0), name
