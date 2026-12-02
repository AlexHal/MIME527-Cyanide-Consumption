"""Parcel loading: the link from the SGS to the DRS.

Parallel of the Mining-Project assignment sequences 4-6 ("LoadGeologicalAttributes..."), which
drew a random parcel mass and Ore 2 share from ``parameterVector_GeostatisticalModelParameters``.
Here the next parcel comes from the SGS realization, in mining order (mine_plan.build_parcels).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from .state import EPS

if TYPE_CHECKING:
    from .drs_simulator import MiningSystemDRS


def load_parcel(sim: MiningSystemDRS) -> bool:
    """Move to the next parcel. Returns False when the mine plan is exhausted."""
    if sim.parcel_left > EPS:
        return True
    if sim.parcel_left <= EPS and sim._started:
        sim.parcel += 1
    sim._started = True
    if sim.parcel >= sim.p.n:
        sim.finished = True
        return False
    sim.parcel_left = float(sim.p.tonnes[sim.parcel])
    sim.parcel_start[sim.parcel] = sim.t
    return True


def parcel_attributes(sim: MiningSystemDRS) -> np.ndarray:
    """(NaCN, Au, Ag) of each ore type in the current parcel, shape (2, 3)."""
    i = sim.parcel
    return np.column_stack([sim.p.nacn[i], sim.p.au[i], sim.p.ag[i]])


def waste_ratio(sim: MiningSystemDRS) -> float:
    """Development waste mined per tonne of ore in the current parcel."""
    i = sim.parcel
    return float(sim.p.waste_tonnes[i] / sim.p.tonnes[i]) if i < sim.p.n else 0.0
