"""Discrete Rate Simulation of the mine - stockpile - cyanidation plant system.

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

Stockpiles: index 0 = Ore 1 (sulphide, high NaCN), index 1 = Ore 2 (oxide, the critical ore).

Policy (X, Y) per stage, an (R, Q)-style inventory rule (Ref04):
  * the mine runs at the mill rate, so the total stockpile stays at X
  * at each shutdown, if Ore 2 <= Y the next campaign uses the recuperative configuration
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..config import DRSConfig, EconomicsConfig, OperatingConfiguration, StageConfig
from ..mine_plan import ParcelTable
from .thresholds import StateVariable, characterize_next_threshold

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


class MiningSystemDRS:
    """DRS model of the mine, the two ore stockpiles and the cyanidation plant."""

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
        self._campaign_stockout = False      # did the current campaign run out of Ore 2?
        self.parcel_start = np.full(parcels.n, np.nan)
        self.cont_feed = ORE1                # ore fed during a contingency

    # ------------------------------------------------------------------ helpers
    @property
    def stage_cfg(self) -> StageConfig:
        return self.cfg.stage1 if self.stage == 1 else self.cfg.stage2

    @property
    def op(self) -> OperatingConfiguration:
        s = self.stage_cfg
        return s.recuperative if self.recuperative else s.productive

    @property
    def state_name(self) -> str:
        if self.mode == SHUTDOWN:
            return "shutdown"
        if self.mode == CONTINGENCY:
            # Named by the ore that ran out: an all-sulphide feed means Ore 2 is out
            return f"{self.op.name}_{'ore2' if self.cont_feed == ORE1 else 'ore1'}_stockout"
        return f"{self.op.name}_{self.mode}"

    @property
    def capacity(self) -> float:
        return self.cfg.stockpile_capacity_factor * self.stage_cfg.target_stock

    @property
    def frac1(self) -> float:
        return float(self.p.frac_ore1[self.parcel]) if self.parcel < self.p.n else 0.0

    def _load_parcel(self) -> bool:
        """Move to the next parcel. Returns False when the mine plan is exhausted."""
        if self.parcel_left > EPS:
            return True
        if self.parcel_left <= EPS and self._started:
            self.parcel += 1
        self._started = True
        if self.parcel >= self.p.n:
            self.finished = True
            return False
        self.parcel_left = float(self.p.tonnes[self.parcel])
        self.parcel_start[self.parcel] = self.t
        return True

    def _fill_to(self, target: float) -> None:
        """Instantly stockpile ore from the next parcels until the piles hold ``target``.

        Used at start-up and when stage 2 raises the target. The ore is assumed to have been
        mined ahead during development, so it counts as mined but takes no simulated time.
        """
        tot = self.totals[self.stage]
        while self.piles.sum() < target - EPS and self._load_parcel():
            take = min(target - self.piles.sum(), self.parcel_left)
            f = np.array([self.frac1, 1 - self.frac1])
            self.piles += take * f
            self.content += take * f[:, None] * self._parcel_attributes()
            self.parcel_left -= take
            tot.ore_mined += take
            tot.waste_mined += take * self._waste_ratio()

    def _parcel_attributes(self) -> np.ndarray:
        i = self.parcel
        return np.column_stack([self.p.nacn[i], self.p.au[i], self.p.ag[i]])

    def _waste_ratio(self) -> float:
        i = self.parcel
        return float(self.p.waste_tonnes[i] / self.p.tonnes[i]) if i < self.p.n else 0.0

    # ------------------------------------------------------------------ rates
    def _rates(self) -> Rates:
        op = self.op
        if self.mode == SHUTDOWN:
            return Rates()
        if self.mode == REGULAR:
            f = (op.sulphide_fraction, 1 - op.sulphide_fraction)
            return Rates(op.throughput, f, op.throughput, op.nacn)
        if self.mode == CONTINGENCY:
            # All-sulphide feed uses the productive config's contingency column, all-oxide
            # feed the recuperative one (Ref04 Tables 4-5). The mine matches the mill.
            s = self.stage_cfg
            src = s.productive if self.cont_feed == ORE1 else s.recuperative
            f = (1.0, 0.0) if self.cont_feed == ORE1 else (0.0, 1.0)
            return Rates(src.contingency_throughput, f, src.contingency_throughput, src.contingency_nacn)
        # SURGE: the short pile is fed straight from the mine, which speeds up to cover the
        # blend, up to max_surge_factor x the mill rate. If even that is not enough, the mill
        # slows down to keep the blend.
        # [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx, confExString_LevelRate,
        #  ModeAMineSurging / ModeBMineSurging columns: mine rate = mill rate x blend share / parcel
        #  share, e.g. "parameter_ModeAOre1MillingRate*100/(100-PercentageOfOre2InCurrentParcel)".
        #  Adapted: written in Python, with a surge cap added]
        f = (op.sulphide_fraction, 1 - op.sulphide_fraction)
        short = ORE2 if self.recuperative else ORE1
        p_short = self.frac1 if short == ORE1 else 1 - self.frac1
        mine_max = self.cfg.max_surge_factor * op.throughput
        mine = mine_max if p_short <= EPS else min(op.throughput * f[short] / p_short, mine_max)
        mill = min(op.throughput, mine * p_short / f[short]) if f[short] > 0 else op.throughput
        return Rates(mill, f, mine, op.nacn)
        # [Mining-Project reuse end]

    # ------------------------------------------------------------------ thresholds
    def _next_event(self, r: Rates) -> tuple[float, str]:
        """Time until the earliest threshold crossing, and which one it is.

        Every level and timer of the current rate configuration is listed with its rate and
        thresholds, then the reused Mining-Project rule picks the first crossing
        (``characterize_next_threshold``, see drs/thresholds.py).
        """
        limit = self.cfg.shutdown_days if self.mode == SHUTDOWN else self.cfg.campaign_days
        variables = [
            StateVariable("horizon", self.t, 1.0, upper=self.cfg.horizon_days),
            StateVariable("parcel_depleted", self.parcel_left, -r.mine, lower=0.0),
            StateVariable("campaign_timer", self.campaign_timer, 1.0, upper=limit),
        ]
        if self.mode == CONTINGENCY:
            variables.append(StateVariable("contingency_timer", self.contingency_timer, 1.0,
                                           upper=self.cfg.contingency_segment_days))
        if self.mode != SHUTDOWN:
            rate = r.pile_rate(self.frac1)
            variables.append(StateVariable("ore1_empty", self.piles[ORE1], rate[ORE1], lower=0.0))
            variables.append(StateVariable("ore2_empty", self.piles[ORE2], rate[ORE2], lower=0.0))
            if self.mode == SURGE:
                # Total stock: falls back to the target X, or rises to the pad capacity
                total = self.piles.sum()
                direction_names = {-1: "stock_back_to_target", 1: "stock_at_capacity"}
                variables.append(StateVariable("total_stock", total, rate.sum(),
                                               lower=self.stage_cfg.target_stock, upper=self.capacity))
        dt, name, direction = characterize_next_threshold(variables, eps=EPS)
        if name == "total_stock":
            name = direction_names[direction]
        return max(dt, 0.0), name

    # ------------------------------------------------------------------ advance levels
    def _advance(self, dt: float, r: Rates) -> None:
        """Move every level linearly over dt (one DRS step)."""
        if dt <= 0:
            return
        tot = self.totals[self.stage]
        e = self.econ
        f1 = self.frac1
        rate = r.pile_rate(f1)

        # Pile composition ("mix, then draw"): the ore arriving during the step is blended
        # with the pile, and the feed leaves at that blend. The pile's NaCN/Au/Ag per tonne
        # therefore always lies between its inputs, even when more ore passes through a
        # step than the pile holds. A parcel with none of a type uses the last known value.
        in_attr = self._parcel_attributes() if self.parcel < self.p.n else self.last_attr.copy()
        has_type = np.array([f1 > 0, f1 < 1])
        in_attr[~has_type] = self.last_attr[~has_type]
        feed = r.mill * np.asarray(r.feed_fraction) * dt           # tonnes from each pile
        mined = r.mine * dt
        inflow = mined * np.array([f1, 1 - f1])
        out_attr = np.zeros((2, 3))
        for i in (ORE1, ORE2):
            mass = self.piles[i] + inflow[i]
            out_attr[i] = ((self.content[i] + inflow[i] * in_attr[i]) / mass
                           if mass > MIN_MIX_TONNES else in_attr[i])
        self.last_attr = out_attr.copy()
        self.piles = np.maximum(self.piles + rate * dt, 0.0)
        self.content = out_attr * self.piles[:, None]
        self.parcel_left -= mined

        # Accumulators
        tot.days += dt
        tot.mode_days[self.state_name] = tot.mode_days.get(self.state_name, 0.0) + dt
        tot.ore_mined += mined
        tot.waste_mined += mined * self._waste_ratio()
        tot.processed += feed
        tot.nacn_mode_kg += feed.sum() * r.nacn_mode
        tot.nacn_block_kg += feed @ out_attr[:, NACN]
        if self.mode == CONTINGENCY:
            ore = self.cont_feed
            rec_au = e.au_recovery_sulphide_contingency if ore == ORE1 else e.au_recovery_oxide_contingency
            rec_ag = e.ag_recovery_sulphide_contingency if ore == ORE1 else e.ag_recovery_oxide_contingency
        else:
            rec_au, rec_ag = e.au_recovery_regular, e.ag_recovery_regular
        au_fed = feed @ out_attr[:, AU]
        ag_fed = feed @ out_attr[:, AG]
        tot.au_recovered_g += au_fed * rec_au
        tot.ag_recovered_g += ag_fed * rec_ag
        tot.au_recovery_loss_g += au_fed * max(e.au_recovery_regular - rec_au, 0.0)
        tot.ag_recovery_loss_g += ag_fed * max(e.ag_recovery_regular - rec_ag, 0.0)
        if self.mode != SHUTDOWN:
            tot.lost_throughput_t += max(self.stage_cfg.productive.throughput - r.mill, 0.0) * dt

        self.t += dt
        self.campaign_timer += dt
        if self.mode == CONTINGENCY:
            self.contingency_timer += dt

    # ------------------------------------------------------------------ event logic
    def _enter(self, mode: str, feed: int | None = None) -> None:
        """Switch mode. ``feed`` is the single ore type fed during a contingency."""
        tot = self.totals[self.stage]
        if mode == CONTINGENCY and (self.mode != CONTINGENCY or feed != self.cont_feed):
            # All-sulphide feed: the oxide (Ore 2) ran out, the critical stockout.
            # All-oxide feed: the sulphide (Ore 1) ran out.
            self.cont_feed = feed
            tot.add_event("ore2_stockout" if feed == ORE1 else "ore1_stockout")
            if feed == ORE1:
                self._campaign_stockout = True
            self.contingency_timer = 0.0
        if mode == SURGE and self.mode != SURGE:
            tot.add_event("mine_surge")
        self.mode = mode

    # [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx,
    #  confExString_UpperTimerResultantRateConfiguration, Shutdown column: at the end of a
    #  shutdown choose ModeA/ModeB from (Ore2Stock_Level > controlVariable_CriticalOre2Level)
    #  and the mine-surging variant when OreStock_Level > controlVariable_TargetOreStockLevel.
    #  Adapted: per-stage X and Y, and Y = 0 means never recuperative]
    def _policy_says_recuperative(self) -> bool:
        """(X, Y) rule: use the recuperative configuration when Ore 2 is at or below Y.

        Y = 0 means "never recuperative" (Ref04), so an exactly empty Ore 2 pile does not
        trigger it in that case.
        """
        y = self.stage_cfg.critical_ore2
        return y > 0 and self.piles[ORE2] <= y + EPS

    def _start_campaign(self) -> None:
        """End of a shutdown: maybe switch stage, then apply the (X, Y) rule."""
        if self.stage == 1 and self.t >= self.cfg.stage2_start_day - EPS:
            self.stage = 2
            self._fill_to(self.stage_cfg.target_stock)
        self.recuperative = self._policy_says_recuperative()
        self.totals[self.stage].add_event("campaign_recuperative" if self.recuperative else "campaign_productive")
        self.campaign_timer = 0.0
        self._campaign_stockout = False
        self._resume()

    def _resume(self) -> None:
        """Back to normal running: surge while the stockpile is above target, else regular."""
        self._enter(SURGE if self.piles.sum() > self.stage_cfg.target_stock + 1e-6 else REGULAR)
    # [Mining-Project reuse end]

    # [Mining-Project reuse begin: MiningSystemDRS_ConfExStrings_v4.xlsx,
    #  confExString_Lower/UpperLevelResultantRateConfiguration and the timer equivalents:
    #  Ore2 empty in ModeA -> ModeAContingency, Ore1 empty in ModeA -> ModeAMineSurging,
    #  Ore1 empty in ModeB -> ModeBContingency, Ore2 empty in ModeB -> ModeBMineSurging,
    #  OreStock back to target in surging -> regular, campaign timer -> Shutdown, contingency
    #  segment timer -> back to the mode. Adapted: written as Python event handlers, plus the
    #  pad-capacity event]
    def _handle(self, event: str) -> None:
        if event == "horizon":
            self.finished = True
        elif event == "parcel_depleted":
            self.parcel_left = 0.0
            self._load_parcel()
        elif event == "campaign_timer":
            if self.mode == SHUTDOWN:
                self._start_campaign()
            else:
                tot = self.totals[self.stage]
                tot.add_event("campaigns_completed")
                if self._campaign_stockout:
                    tot.add_event("campaigns_with_ore2_stockout")
                self.mode = SHUTDOWN
                self.campaign_timer = 0.0
        elif event == "contingency_timer":
            self._resume()                       # re-check; empties re-trigger at once
        elif event == "ore1_empty":
            self.piles[ORE1] = 0.0
            if self.mode != REGULAR:
                self._enter(REGULAR)             # the other ore is available: try the blend
            elif self.recuperative:
                self._enter(CONTINGENCY, ORE2)   # likely stockout: all-oxide feed
            else:
                self._enter(SURGE)               # unlikely stockout: mine surges for sulphide
        elif event == "ore2_empty":
            self.piles[ORE2] = 0.0
            if self.mode != REGULAR:
                self._enter(REGULAR)             # the other ore is available: try the blend
            elif self.recuperative:
                self._enter(SURGE)               # unlikely stockout: mine surges for oxide
            else:
                self._enter(CONTINGENCY, ORE1)   # likely, critical stockout: all-sulphide feed
        elif event == "stock_back_to_target":
            self._enter(REGULAR)
        elif event == "stock_at_capacity":
            # The pad is full, so the blend cannot be held: feed only the ore that is not short.
            short = ORE2 if self.recuperative else ORE1
            self._enter(CONTINGENCY, ORE1 if short == ORE2 else ORE2)
    # [Mining-Project reuse end]

    # ------------------------------------------------------------------ main loop
    # [Mining-Project reuse begin: DRS_Simulator.py, run_simulation: record the initial state,
    #  then loop {find next threshold, advance levels, execute the event, update the rate
    #  configuration} until the terminating condition, recording the series as it goes.
    #  Adapted: the record() series become self.trace; initial levels come from X instead of
    #  fixed Excel values]
    def run(self, max_events: int = 1_000_000) -> DRSResult:
        self._started = False
        self._fill_to(self.cfg.stage1.target_stock)
        self.recuperative = self._policy_says_recuperative()
        self.totals[1].add_event("campaign_recuperative" if self.recuperative else "campaign_productive")
        self.mode = REGULAR
        n = 0
        while not self.finished and n < max_events:
            if self.record:
                self.trace.append((self.t, self.stage, self.state_name, *self.piles))
            r = self._rates()
            dt, event = self._next_event(r)
            self._advance(dt, r)
            self._handle(event)
            n += 1
        if self.record:
            self.trace.append((self.t, self.stage, self.state_name, *self.piles))
        if n >= max_events:
            raise RuntimeError("DRS did not finish: possible zero-time event loop.")
        return DRSResult(self.totals, self.t, self.parcel, self.trace if self.record else None, self.parcel_start)
    # [Mining-Project reuse end]
