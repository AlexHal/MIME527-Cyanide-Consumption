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

    def pile_rate(self, frac_ore1: float) -> np.ndarray:
        inflow = self.mine * np.array([frac_ore1, 1.0 - frac_ore1])
        outflow = self.mill * np.asarray(self.feed_fraction)
        return inflow - outflow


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
    surge_mined: float = 0.0                            # ore mined during mine surges, t
    surge_regular_t: float = 0.0                        # regular mill rate x surge days, t
    surge_days_above_1p5x: float = 0.0                  # surge days with the mine above 1.5x the mill rate
    events: dict = field(default_factory=dict)          # e.g. {"ore2_stockout": 3, ...}

    def add_event(self, name: str) -> None:
        self.events[name] = self.events.get(name, 0) + 1


MODE_CATEGORIES = (REGULAR, SURGE, CONTINGENCY, SHUTDOWN)


class PeriodLedger:
    """Accounts of one DRS run by elapsed period (index 0 = P1, days 0-30), by ore type.

    arrivals     ore mined into each pile (t)
    fill         instant fills of the piles to the target X (start-up, Stage 2), counted as mined (t)
    withdrawals  plant feed drawn from each pile (t)
    opening / closing   pile contents at the start / end of the period (t)
    days         days in each mode (regular, surge, contingency, shutdown)
    config       configuration (A-D) of the campaign that starts the period
    by_planned   {(elapsed period, planned period): t mined}, for the timing shifts
    A step that crosses a period boundary is split pro rata (all rates are constant in a step).
    """

    def __init__(self, n_periods: int, period_days: float):
        self.n, self.period_days = n_periods, period_days
        z2 = lambda: np.zeros((n_periods, 2))  # noqa: E731
        self.arrivals, self.fill, self.withdrawals = z2(), z2(), z2()
        self.opening, self.closing = z2(), np.full((n_periods, 2), np.nan)
        self.days = {m: np.zeros(n_periods) for m in MODE_CATEGORIES}
        self.nacn_mode_kg = np.zeros(n_periods)
        self.nacn_block_kg = np.zeros(n_periods)
        self.waste = np.zeros(n_periods)
        self.config = [""] * n_periods
        self.by_planned: dict[tuple[int, int], float] = {}

    def index(self, t: float) -> int:
        return min(int(np.floor(t / self.period_days + 1e-9)), self.n - 1)

    def add_fill(self, t: float, tonnes_by_type: np.ndarray, planned: int | None) -> None:
        p = self.index(t)
        self.fill[p] += tonnes_by_type
        if planned is not None:
            key = (p, int(planned))
            self.by_planned[key] = self.by_planned.get(key, 0.0) + float(np.sum(tonnes_by_type))

    def record(self, t0: float, dt: float, piles0: np.ndarray, pile_rate: np.ndarray, inflow: np.ndarray,
               feed: np.ndarray, nacn_mode: float, nacn_block: float, waste: float, mode: str,
               planned: int | None) -> None:
        """Add one DRS step of length dt starting at t0; all arguments are rates per day."""
        t1 = t0 + dt
        a = t0
        while a < t1 - 1e-12:
            p = self.index(a)
            b = min(t1, (p + 1) * self.period_days) if p < self.n - 1 else t1
            h = b - a
            self.arrivals[p] += inflow * h
            self.withdrawals[p] += feed * h
            self.nacn_mode_kg[p] += nacn_mode * h
            self.nacn_block_kg[p] += nacn_block * h
            self.waste[p] += waste * h
            self.days[mode][p] += h
            if planned is not None and inflow.sum() > 0:
                key = (p, int(planned))
                self.by_planned[key] = self.by_planned.get(key, 0.0) + float(inflow.sum() * h)
            if b >= (p + 1) * self.period_days - 1e-9 and p < self.n - 1:
                self.closing[p] = np.maximum(piles0 + pile_rate * (b - t0), 0.0)
                self.opening[p + 1] = self.closing[p]
            a = b

    def close(self, t: float, piles: np.ndarray) -> None:
        """Record the closing contents of the period that ends at ``t`` (end of the run)."""
        p = self.index(t - 1e-9)
        self.closing[p] = piles


@dataclass
class DRSResult:
    stages: dict[int, StageTotals]
    end_time: float
    parcels_used: int
    trace: list[tuple] | None
    parcel_start: np.ndarray | None = None   # day each parcel started to be mined (NaN = never)
    ledger: PeriodLedger | None = None       # per-period accounts (record_ledger=True)
