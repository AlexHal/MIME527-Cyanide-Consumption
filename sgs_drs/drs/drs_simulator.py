"""Discrete Rate Simulation of the mine - stockpile - cyanidation plant system
(parallel of Mining-Project/DRS_Simulator.py).

DRS in one paragraph (Ref04, Navarra et al. 2019): every continuous state variable (stockpile
tonnes, parcel tonnes left, timers, accumulators) changes linearly at a rate that depends
only on the current *rate configuration*. The simulation jumps from one threshold crossing
to the next: compute every rate, find the earliest time any level reaches a threshold,
advance all levels linearly to that time, then apply the event logic. The event logic can
reset values (load a new parcel) and pick a new rate configuration.

Rate configuration = (stage, plant configuration, mode):
  * stage 1 uses configurations A (productive) and B (recuperative); stage 2 uses C and D
  * modes: regular, contingency (a stockout happened, so the plant runs on a single ore
    type), surge (the unlikely stockout happened, so the mine speeds up to keep the blend),
    and shutdown (1 day between 29-day campaigns, when the configuration may switch)
  * contingency feed: all sulphide (Ore 2 stockout: 1300/1790 t/d at 3.2 kg/t) or all
    oxide (Ore 1 stockout: 850/1170 t/d at 1.6 kg/t), Ref04 Tables 4-5

Stockpile pad capacity: a surge piles up the ore type that is not short. Once the pad is full
(``stockpile_capacity_factor`` x X), the mine cannot keep the blend any longer and the plant
falls back to the single-ore contingency feed of the ore that is still available.

Policy (X, Y) per stage, an (R, Q)-style inventory rule (Ref04):
  * the mine runs at the mill rate, so the total stockpile stays at X
  * at each shutdown, if Ore 2 <= Y the next campaign uses the recuperative configuration

The engine is split like Mining-Project:
  state.py                       constants and data classes      (init_data.py)
  initialization.py              initial stockpiles and config   (initialization.py)
  parcels.py                     next SGS parcel                 (assignment sequences 4-6)
  get_rate.py                    rates of the current mode       (get_rate.py)
  threshold_characterization.py  next threshold crossing         (threshold_characterization.py)
  simulation_advancement.py      advance levels and timers       (simulation_advancement.py)
  assignment_execution.py        actions for each event          (assignment_execution.py)
  rate_configuration.py          mode switches and (X, Y) rule   (rate_configuration.py)
  drs_simulator.py               state and main loop             (DRS_Simulator.py)
"""

from __future__ import annotations

import numpy as np

from ..config import DRSConfig, EconomicsConfig, OperatingConfiguration, StageConfig
from ..mine_plan import ParcelTable
from .assignment_execution import handle_event
from .get_rate import compute_rates
from .initialization import initialize
from .simulation_advancement import advance
from .state import CONTINGENCY, ORE1, ORE2, REGULAR, SHUTDOWN, DRSResult, StageTotals
from .threshold_characterization import next_event


class MiningSystemDRS:
    """DRS model of the mine, the two ore stockpiles and the cyanidation plant.

    Holds the DRS state; the steps of the simulation are the functions of the modules above,
    each taking this object.
    """

    def __init__(self, parcels: ParcelTable, cfg: DRSConfig, econ: EconomicsConfig, record_trace: bool = False):
        self.p = parcels
        self.cfg = cfg
        self.econ = econ
        self.record = record_trace

        # --- state ---
        self.t = 0.0
        self.stage = 1
        self.recuperative = False
        self.mode = REGULAR
        self.piles = np.zeros(2)                 # tonnes
        self.content = np.zeros((2, 3))          # tonnes x (NaCN, Au, Ag) in each pile
        # Last composition drawn from each pile; starts at the plan-wide average of each type
        w = np.column_stack([parcels.tonnes * parcels.frac_ore1, parcels.tonnes * (1 - parcels.frac_ore1)])
        self.last_attr = np.stack([
            (w[:, j:j + 1] * np.column_stack([parcels.nacn[:, j], parcels.au[:, j], parcels.ag[:, j]])).sum(0)
            / max(w[:, j].sum(), 1e-12) for j in (ORE1, ORE2)])
        self.parcel = 0
        self.parcel_left = 0.0
        self.campaign_timer = 0.0
        self.contingency_timer = 0.0
        self.totals = {1: StageTotals(), 2: StageTotals()}
        self.trace: list[tuple] = []
        self.finished = False
        self._started = False
        self._campaign_stockout = False      # did the current campaign run out of Ore 2?
        self.parcel_start = np.full(parcels.n, np.nan)
        self.cont_feed = ORE1                # ore fed during a contingency
        self.short: int | None = None        # pile refilled by the current surge (None: the default)

    # ------------------------------------------------------------------ derived state
    @property
    def stage_cfg(self) -> StageConfig:
        return self.cfg.stage1 if self.stage == 1 else self.cfg.stage2

    @property
    def op(self) -> OperatingConfiguration:
        s = self.stage_cfg
        return s.recuperative if self.recuperative else s.productive

    @property
    def state_name(self) -> str:
        """Current rate configuration, e.g. "A_regular", "B_surge", "C_ore2_stockout"."""
        if self.mode == SHUTDOWN:
            return "shutdown"
        if self.mode == CONTINGENCY:
            # Named by the ore that ran out: an all-sulphide feed means Ore 2 is out
            return f"{self.op.name}_{'ore2' if self.cont_feed == ORE1 else 'ore1'}_stockout"
        return f"{self.op.name}_{self.mode}"

    @property
    def surge_short(self) -> int:
        """Pile that the current surge refills: the one that ran out, else the pile of the
        unlikely stockout of the configuration (Ore 2 in B/D, Ore 1 in A/C)."""
        if self.short is not None:
            return self.short
        return ORE2 if self.recuperative else ORE1

    @property
    def capacity(self) -> float:
        return self.cfg.stockpile_capacity_factor * self.stage_cfg.target_stock

    @property
    def frac1(self) -> float:
        return float(self.p.frac_ore1[self.parcel]) if self.parcel < self.p.n else 0.0

    # ------------------------------------------------------------------ main loop
    def run(self, max_events: int = 1_000_000) -> DRSResult:
        initialize(self)
        n = 0
        while not self.finished and n < max_events:
            if self.record:
                self.trace.append((self.t, self.stage, self.state_name, *self.piles))
            r = compute_rates(self)
            dt, event = next_event(self, r)
            advance(self, dt, r)
            handle_event(self, event)
            n += 1
        if self.record:
            self.trace.append((self.t, self.stage, self.state_name, *self.piles))
        if n >= max_events:
            raise RuntimeError("DRS did not finish: possible zero-time event loop.")
        return DRSResult(self.totals, self.t, self.parcel, self.trace if self.record else None, self.parcel_start)
