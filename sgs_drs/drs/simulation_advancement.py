"""Advance the DRS to the next event (parallel of Mining-Project/simulation_advancement.py).

Mining-Project's ``advance_simulation`` moved TNOW forward and updated every level and timer by
rate x dt. ``advance`` does the same for the stockpiles, parcel, timers and every stage
accumulator, and also tracks the NaCN/Au/Ag composition of each stockpile.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from .parcels import parcel_attributes, waste_ratio
from .state import AG, AU, CONTINGENCY, MIN_MIX_TONNES, NACN, ORE1, ORE2, SHUTDOWN, SURGE, Rates

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


def advance(sim: MiningSystemDRS, dt: float, r: Rates) -> None:
    """Move every level linearly over dt (one DRS step)."""
    if dt <= 0:
        return
    tot = sim.totals[sim.stage]
    e = sim.econ
    f1 = sim.frac1
    rate = r.pile_rate(f1)

    # Pile composition ("mix, then draw"): the ore arriving during the step is blended
    # with the pile, and the feed leaves at that blend. The pile's NaCN/Au/Ag per tonne
    # therefore always lies between its inputs, even when more ore passes through a
    # step than the pile holds. A parcel with none of a type uses the last known value.
    in_attr = parcel_attributes(sim) if sim.parcel < sim.p.n else sim.last_attr.copy()
    has_type = np.array([f1 > 0, f1 < 1])
    in_attr[~has_type] = sim.last_attr[~has_type]
    feed = r.mill * np.asarray(r.feed_fraction) * dt           # tonnes from each pile
    mined = r.mine * dt
    inflow = mined * np.array([f1, 1 - f1])
    out_attr = np.zeros((2, 3))
    for i in (ORE1, ORE2):
        mass = sim.piles[i] + inflow[i]
        out_attr[i] = ((sim.content[i] + inflow[i] * in_attr[i]) / mass
                       if mass > MIN_MIX_TONNES else in_attr[i])
    sim.last_attr = out_attr.copy()
    if sim.ledger is not None:
        f = np.asarray(r.feed_fraction)
        sim.ledger.record(sim.t, dt, sim.piles.copy(), rate, r.mine * np.array([f1, 1 - f1]), r.mill * f,
                          r.mill * f.sum() * r.nacn_mode, (r.mill * f) @ out_attr[:, NACN],
                          r.mine * waste_ratio(sim), sim.mode, sim.planned_period)
    sim.piles = np.maximum(sim.piles + rate * dt, 0.0)
    sim.content = out_attr * sim.piles[:, None]
    sim.parcel_left -= mined

    # Accumulators
    tot.days += dt
    tot.mode_days[sim.state_name] = tot.mode_days.get(sim.state_name, 0.0) + dt
    tot.ore_mined += mined
    tot.waste_mined += mined * waste_ratio(sim)
    tot.processed += feed
    tot.nacn_mode_kg += feed.sum() * r.nacn_mode
    tot.nacn_block_kg += feed @ out_attr[:, NACN]
    if sim.mode == CONTINGENCY:
        ore = sim.cont_feed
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
    if sim.mode != SHUTDOWN:
        tot.lost_throughput_t += max(sim.stage_cfg.productive.throughput - r.mill, 0.0) * dt
    if sim.mode == SURGE:
        tot.surge_mined += mined
        tot.surge_regular_t += sim.op.throughput * dt
        if r.mine > 1.5 * sim.op.throughput:
            tot.surge_days_above_1p5x += dt

    sim.t += dt
    sim.campaign_timer += dt
    if sim.mode == CONTINGENCY:
        sim.contingency_timer += dt
