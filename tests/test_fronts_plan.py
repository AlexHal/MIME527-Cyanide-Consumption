"""Two-front plan (fronts_plan.py) and the zone (location) ore types."""

import numpy as np
import pytest

from sgs_drs.config import ProjectConfig
from sgs_drs.fronts_plan import SULPHIDE_FRONT, build_fronts_plan
from sgs_drs.grid import Grid
from sgs_drs.mine_plan import MiningSequence, build_mining_sequence
from sgs_drs.pipeline import build_setup, parcels_for
from sgs_drs.ref04_plan import FIG19A_SULPHIDE_KT, FIG19A_TOTAL_KT, N_PERIODS
from sgs_drs.synthetic_geology import build_true_orebody


@pytest.fixture(scope="module")
def setup():
    return build_setup(ProjectConfig())


@pytest.fixture(scope="module")
def legacy(setup):
    return build_mining_sequence(setup.grid, setup.truth, setup.cfg.mine)


def test_fronts_plan_mines_every_legacy_block_once(setup, legacy):
    f = setup.fronts
    assert sorted(f.nodes) == sorted(legacy.nodes)
    assert np.isclose(f.tonnes.sum(), legacy.tonnes.sum())
    assert np.isclose(f.tonnes[f.is_ore].sum(), legacy.tonnes[legacy.is_ore].sum())
    assert np.all(np.diff(f.period) >= 0)


def test_each_front_keeps_the_legacy_order(setup, legacy):
    f = setup.fronts
    rank = np.empty(legacy.nodes.max() + 1, int)
    rank[legacy.nodes] = np.arange(len(legacy.nodes))
    for front in (0, 1):
        assert np.all(np.diff(rank[f.nodes[f.front == front]]) > 0)


def test_fronts_split_at_the_contact(setup):
    f, t = setup.fronts, setup.truth
    assert np.array_equal(f.front == SULPHIDE_FRONT, t.zone[f.nodes] >= 1)


def test_period_sulphide_share_follows_fig19a(setup):
    """With the calibrated contact both fronts last to P50, so every period has its Fig. 19a share."""
    f = setup.fronts
    ref = FIG19A_SULPHIDE_KT / FIG19A_TOTAL_KT
    for k in range(1, N_PERIODS + 1):
        m = f.is_ore & (f.period == k)
        share = f.tonnes[m & (f.front == SULPHIDE_FRONT)].sum() / f.tonnes[m].sum()
        assert share == pytest.approx(ref[k - 1], abs=0.01), k
        assert f.tonnes[m].sum() == pytest.approx(f.capacity[k - 1], rel=0.01)


def test_other_front_supplies_the_plan_when_one_runs_out():
    n = 100
    seq = MiningSequence(np.arange(n), np.ones(n, bool), np.zeros(n, bool), np.full(n, 10.0), np.ones(n), np.ones(n),
                         np.zeros(n, int), 1)
    sul = np.zeros(n, bool)
    sul[:5] = True                                       # 50 t of sulphide only
    plan = build_fronts_plan(seq, sul, np.array([200.0]), np.array([0.5]), 0.5)
    p1 = plan.period == 1
    assert plan.tonnes[p1 & (plan.front == 1)].sum() == pytest.approx(50.0)
    assert plan.tonnes[p1].sum() == pytest.approx(200.0)
    assert sorted(plan.nodes) == list(range(n))


def test_waste_after_the_last_ore_is_still_mined():
    n = 10
    ore = np.ones(n, bool)
    ore[-3:] = False
    seq = MiningSequence(np.arange(n), ore, ~ore, np.full(n, 10.0), np.ones(n), np.ones(n), np.zeros(n, int), 1)
    plan = build_fronts_plan(seq, np.zeros(n, bool), np.array([20.0]), np.array([0.0]), 0.0)
    assert sorted(plan.nodes) == list(range(n))


def test_parcels_never_span_periods_and_route_by_location(setup):
    seq, f = setup.sequence, setup.fronts
    ore = seq.is_ore
    for p in range(seq.n_parcels)[:: max(1, seq.n_parcels // 200)]:
        assert len(np.unique(f.period[seq.parcel_id == p])) == 1
    nacn = np.random.default_rng(0).uniform(0.1, 5.5, setup.grid.n_nodes)
    parcels = parcels_for(setup, nacn)
    below = setup.truth.zone[seq.nodes] >= 1
    assert np.isclose((parcels.tonnes * parcels.frac_ore1).sum(), seq.tonnes[ore & below].sum())
    assert np.isclose(parcels.tonnes.sum(), seq.tonnes[ore].sum())


def test_zone_geology_with_fig15_contact_moves_only_with_the_shift():
    c = ProjectConfig()
    grid = Grid(c.grid)
    from sgs_drs.synthetic_geology import water_table_depth
    from sgs_drs.ref04_plan import fig15_contact_level
    x = np.linspace(0, c.grid.length, 7)
    assert np.allclose(water_table_depth(x, c.geology),
                       c.geology.contact_level_datum - fig15_contact_level(x) + c.geology.contact_shift)
    assert c.geology.contact_level_datum == c.ref04_plan.level_datum
    t = build_true_orebody(grid, c.geology, c.variogram)
    assert np.array_equal(t.zone >= 1, grid.z >= water_table_depth(grid.x, c.geology))
