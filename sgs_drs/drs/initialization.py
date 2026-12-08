"""Initial state of a DRS run (parallel of Mining-Project/initialization.py).

Mining-Project set the initial levels from fixed Excel values (e.g. OreStock_Level = 60000).
Here the stockpiles are filled to the stage-1 target X from the first SGS parcels, and the first
campaign's configuration is chosen with the (X, Y) rule.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from .parcels import load_parcel, parcel_attributes, waste_ratio
from .rate_configuration import policy_says_recuperative
from .state import EPS, REGULAR

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


def fill_to(sim: MiningSystemDRS, target: float) -> None:
    """Instantly stockpile ore from the next parcels until the piles hold ``target``.

    Used at start-up and when stage 2 raises the target. The ore is assumed to have been
    mined ahead during development, so it counts as mined but takes no simulated time.
    """
    tot = sim.totals[sim.stage]
    while sim.piles.sum() < target - EPS and load_parcel(sim):
        take = min(target - sim.piles.sum(), sim.parcel_left)
        f = np.array([sim.frac1, 1 - sim.frac1])
        sim.piles += take * f
        sim.content += take * f[:, None] * parcel_attributes(sim)
        if sim.ledger is not None:
            sim.ledger.add_fill(sim.t, take * f, sim.planned_period)
        sim.parcel_left -= take
        tot.ore_mined += take
        tot.waste_mined += take * waste_ratio(sim)


def initialize(sim: MiningSystemDRS) -> None:
    """Fill the stockpiles to X, choose the first configuration, start in regular mode."""
    sim._started = False
    fill_to(sim, sim.cfg.stage1.target_stock)
    sim.recuperative = policy_says_recuperative(sim)
    sim.totals[1].add_event("campaign_recuperative" if sim.recuperative else "campaign_productive")
    if sim.ledger is not None:
        sim.ledger.config[0] = sim.op.name
    sim.mode = REGULAR
