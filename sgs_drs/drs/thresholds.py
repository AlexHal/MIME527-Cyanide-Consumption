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
"""

from __future__ import annotations

from dataclasses import dataclass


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
