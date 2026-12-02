"""DRS constants and data structures (parallel of Mining-Project/init_data.py).

Mining-Project kept the DRS state in DRSState / DRSVars and read every rate and threshold from
Excel expression strings. Here the state lives on the ``MiningSystemDRS`` object
(drs_simulator.py), and this module holds the shared constants and plain data classes.

Stockpiles: index 0 = Ore 1 (sulphide, high NaCN), index 1 = Ore 2 (oxide, the critical ore).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

ORE1, ORE2 = 0, 1
EPS = 1e-9
MIN_MIX_TONNES = 1.0      # below this a pile is treated as empty for composition tracking
REGULAR, CONTINGENCY, SURGE, SHUTDOWN = "regular", "contingency", "surge", "shutdown"
NACN, AU, AG = 0, 1, 2      # columns of the stockpile content arrays


@dataclass
class Rates:
    """Rates (t/d) of the current rate configuration."""

    mill: float = 0.0                         # tonnes processed per day
    feed_fraction: tuple[float, float] = (0.0, 0.0)  # share of mill feed from each pile
    mine: float = 0.0                         # tonnes of ore excavated per day
    nacn_mode: float = 0.0                    # kg/t, from Tables 4-5

    # [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx, confExString_LevelRate,
    #  Ore1Stock / Ore2Stock rows: pile rate = mining rate x parcel share of that ore - milling
    #  rate of that ore, e.g. "(ModeAOre1+ModeAOre2)*(1-PercentageOfOre2InCurrentParcel/100)
    #  - parameter_ModeAOre1MillingRate". Adapted: one vector formula for both piles]
    def pile_rate(self, frac_ore1: float) -> np.ndarray:
        inflow = self.mine * np.array([frac_ore1, 1.0 - frac_ore1])
        outflow = self.mill * np.asarray(self.feed_fraction)
        return inflow - outflow
    # [Mining-Project reuse end]


@dataclass
class StageTotals:
    """Accumulators for one stage (all are DRS levels with piecewise-constant rates)."""

    days: float = 0.0
    mode_days: dict = field(default_factory=dict)       # e.g. {"A_regular": 400.0, ...}
    ore_mined: float = 0.0
    waste_mined: float = 0.0
    processed: np.ndarray = field(default_factory=lambda: np.zeros(2))   # by ore type
    nacn_mode_kg: float = 0.0                           # NaCN from the mode averages (headline)
    nacn_block_kg: float = 0.0                          # NaCN from the simulated block values
    au_recovered_g: float = 0.0
    ag_recovered_g: float = 0.0
    au_recovery_loss_g: float = 0.0                     # metal lost to lower contingency recovery
    ag_recovery_loss_g: float = 0.0
    lost_throughput_t: float = 0.0                      # below the productive regular rate
    events: dict = field(default_factory=dict)          # e.g. {"ore2_stockout": 3, ...}

    def add_event(self, name: str) -> None:
        self.events[name] = self.events.get(name, 0) + 1


@dataclass
class DRSResult:
    stages: dict[int, StageTotals]
    end_time: float
    parcels_used: int
    trace: list[tuple] | None
    parcel_start: np.ndarray | None = None   # day each parcel started to be mined (NaN = never)
