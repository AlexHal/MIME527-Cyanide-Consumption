"""Tests for the Ref04 Fig. 18b reconstruction, its parcels, the paired DRS runs and the
fixed-mode NaCN bounds."""

import copy

import numpy as np
import pytest

from sgs_drs import ref04_plan as rp
from sgs_drs.config import ProjectConfig
from sgs_drs.drs import MiningSystemDRS
from sgs_drs.grid import Grid
from sgs_drs.mine_plan import build_parcels, route_ore1
from sgs_drs.report import fixed_mode_bounds
from sgs_drs.synthetic_geology import build_true_orebody

CUT = 2.8


@pytest.fixture(scope="module")
def body():
    cfg = ProjectConfig()
    grid = Grid(cfg.grid)
    truth = build_true_orebody(grid, cfg.geology, cfg.variogram)
    return cfg, grid, truth


def build(body, truth=None, **kw):
    cfg, grid, t = body
    return rp.build_ref04_plan(grid, truth or t, cfg.geology, cfg.mine, cfg.ref04_plan, cfg.drs, **kw)


@pytest.fixture(scope="module")
def plan(body):
    return build(body)


def fake_nacn(grid, seed):
    return np.random.default_rng(seed).uniform(0.5, 4.5, grid.n_nodes)


def force_grade(truth, nodes, aueq_stope):
    """Copy of truth with the nodes at 3 m width (no stope dilution) and AuEq = Au."""
    t = copy.deepcopy(truth)
    t.width[nodes] = 3.0
    t.au[nodes] = aueq_stope
    t.ag[nodes] = 0.0
    return t


def cell_nodes(plan, row, col):
    pl = plan.placement
    (k0, k1), (i0, i1) = pl.row_nodes(row - 1), pl.col_nodes(col - 1)
    kk, ii = np.meshgrid(np.arange(k0, k1), np.arange(i0, i1), indexing="ij")
    return (kk * 300 + ii).ravel()


# ---------------------------------------------------------------------- transcription
def test_fig18b_transcription():
    ref = rp.fig18b()
    assert ref.shape == (12, 15)
    w = {(r + 1, c + 1) for r, c in zip(*np.nonzero(ref == 0))}
    assert w == {(5, 13), (7, 11), (7, 12), (9, 9), (9, 10), (9, 12)}
    assert not any(r - 1 in rp.DRIFT_ROWS for r, _ in w)                   # W only in stope rows
    assert [ref[r, rp.ACCESS_COL] for r in rp.DRIFT_ROWS] == [33, 30, 27, 24, 21, 19]   # Fig. 18b caption
    shown = set(ref[ref > 0].ravel())
    assert min(shown) == 19 and max(shown) == 50
    assert set(range(1, 51)) - shown == set(range(1, 19)) | {44}
    assert rp.FIG19A_TOTAL_KT.size == rp.FIG19A_SULPHIDE_KT.size == 50
    assert rp.FIG19A_TOTAL_KT[26:].sum() == 1558                            # P27-P50, about 1.56 Mt
    assert (rp.FIG19A_SULPHIDE_KT <= rp.FIG19A_TOTAL_KT).all()
    q = rp.FIG19B_KGPT
    assert all(v.size == 50 for v in q.values())
    assert (q[0.1] <= q[0.5]).all() and (q[0.5] <= q[0.9]).all()


# ---------------------------------------------------------------------- cutoff
def test_cutoff_just_below_at_and_above():
    g = np.array([CUT - 1e-9, CUT, CUT + 1e-9])
    assert rp.classify(g, np.ones(3), CUT, "cell").tolist() == [False, True, True]
    for x, want in zip(g, (False, True, True)):
        assert rp.classify(np.array([x, x]), np.ones(2), CUT, "unit").tolist() == [want, want]


def test_unit_rule_averages_every_cell_by_tonnes():
    t = np.array([1.0, 1.0])
    assert rp.classify(np.array([2.0, 3.6]), t, CUT, "unit").all()           # (2.0 + 3.6) / 2 = 2.8
    assert not rp.classify(np.array([2.0, 3.5]), t, CUT, "unit").any()       # 2.75, failing cell not dropped
    assert rp.classify(np.array([2.0, 3.5]), np.array([1.0, 3.0]), CUT, "unit").all()   # tonnage-weighted 3.125


# ---------------------------------------------------------------------- geometry
def test_panel_inside_grid_and_vein_and_bounds_checked(body, plan):
    cfg, grid, truth = body
    pl = plan.placement
    assert rp.geometry_problems(grid, pl.i0, pl.k0, pl.width_nodes, pl.height_nodes) == []
    assert pl.x_range == (480.0, 720.0) and pl.width_nodes * 4 == 240 and pl.height_nodes * 4 == 96
    assert truth.vein[plan.nodes].all()
    with pytest.raises(ValueError):
        rp.checked_nodes(grid, np.array([300]), np.array([0]))               # node_at would clip this
    pc = copy.deepcopy(cfg.ref04_plan)
    pc.placement, pc.panel_top_level = "manual", 150.0                       # bottom below the grid
    with pytest.raises(ValueError):
        rp.place_panel(grid, cfg.geology, pc)


def test_placements_relative_to_contact(body):
    cfg, grid, truth = body
    x = (np.arange(120, 180) + 0.5) * 4.0
    wt = rp.synthetic_contact_depth(x, cfg.geology)
    above = rp.place_panel(grid, cfg.geology, cfg.ref04_plan, "above")
    below = rp.place_panel(grid, cfg.geology, cfg.ref04_plan, "below")
    cross = rp.place_panel(grid, cfg.geology, cfg.ref04_plan, "crossing")
    assert above.depth_range[1] <= wt.min() and below.depth_range[0] >= wt.max()
    assert cross.depth_range[0] < wt.mean() < cross.depth_range[1]
    assert rp.level_of_depth(0.0, 600.0) == 600.0 and rp.level_of_depth(480.0, 600.0) == 120.0


def test_unique_blocks_and_no_panel_node_in_remainder(plan):
    assert len(np.unique(plan.nodes)) == len(plan.nodes)
    u = plan.units
    panel_uids = set(u.uid[u.source == "panel"])
    from_panel = np.isin(plan.unit, list(panel_uids))
    assert set(plan.unit[from_panel]) <= panel_uids
    assert not np.intersect1d(plan.nodes[from_panel], plan.nodes[~from_panel]).size


# ---------------------------------------------------------------------- schedule
def test_shown_cells_keep_their_published_period(plan):
    u = plan.units
    shown = u[(u.source == "panel") & ~u.ref_w & u.mined]
    assert (shown.period == shown.ref_period).all()
    for uid, per in zip(shown.uid, shown.period):
        assert (plan.period[plan.unit == uid] == per).all()


def test_period_order_and_capacity(plan):
    assert (np.diff(plan.period) >= 0).all()                                  # delivered period by period
    for k in range(1, 51):
        ore = plan.tonnes[(plan.period == k) & plan.is_ore].sum()
        biggest = 3 * 4 * 4 * 4.0 * 4 * 2.45                                  # one 16 m x 12 m stope at the 4 m max width
        assert ore <= plan.capacity[k - 1] + biggest


def test_paper_w_location_that_is_synthetic_ore_gets_an_inferred_period(body, plan):
    cfg, grid, truth = body
    nodes = cell_nodes(plan, 9, 9)
    p = build(body, force_grade(truth, nodes, 5.0))
    c = p.units[(p.units.row == 9) & (p.units.col == 9)].iloc[0]
    assert c.ref_w and c.mined and c.tag == "inferred"
    below_drift = p.units[(p.units.row == 10) & (p.units.col == 9)].iloc[0].period
    above_drift = p.units[(p.units.row == 8) & (p.units.col == 9)].iloc[0].period
    stope_below = p.units[(p.units.row == 11) & (p.units.col == 9)].iloc[0]
    need = max(below_drift, above_drift, stope_below.period if stope_below.mined else 0)
    assert c.period == need + 1 <= 50
    assert set(p.period[p.unit == c.uid]) == {c.period}


def test_paper_w_location_below_cutoff_stays_in_place(body, plan):
    cfg, grid, truth = body
    p = build(body, force_grade(truth, cell_nodes(plan, 9, 9), 1.0))
    c = p.units[(p.units.row == 9) & (p.units.col == 9)].iloc[0]
    assert not c.mined and c.period == 0 and not (p.unit == c.uid).any()


def test_numbered_stope_that_is_synthetic_waste_stays_in_place(body, plan):
    cfg, grid, truth = body
    p = build(body, force_grade(truth, cell_nodes(plan, 11, 1), 2.0))
    c = p.units[(p.units.row == 11) & (p.units.col == 1)].iloc[0]
    assert not c.mined and c.ref_period == 31 and not (p.unit == c.uid).any()
    assert c.waste_t > 0                                                       # its tonnes stay in the ground


def test_below_cutoff_access_drift_is_excavated_once_as_waste(body, plan):
    cfg, grid, truth = body
    nodes = cell_nodes(plan, 12, 8)                                            # access cell, period 19
    p = build(body, force_grade(truth, nodes, 1.0))                            # drift AuEq 0.75
    c = p.units[(p.units.row == 12) & (p.units.col == 8)].iloc[0]
    assert c.is_access and c.mined and c.ore_t == 0 and c.period == 19
    sel = p.unit == c.uid
    assert sel.sum() == len(nodes) and not p.is_ore[sel].any()
    assert np.isin(nodes, p.nodes).sum() == len(nodes)                         # once each
    parcels = rp.build_plan_parcels(p, grid, fake_nacn(grid, 0), truth.is_sulphide, 2000.0)
    assert parcels.waste_tonnes.sum() == pytest.approx(p.tonnes[~p.is_ore].sum())


def test_classification_ignores_reference_w_seed_and_policy(body, plan, monkeypatch):
    cfg, grid, truth = body
    no_w = rp.FIG18B.replace(" W", "50")
    monkeypatch.setattr(rp, "FIG18B", no_w)
    p2 = build(body)
    assert np.array_equal(p2.units.n_ore_nodes, plan.units.n_ore_nodes)
    assert np.array_equal(np.sort(p2.nodes[p2.is_ore]), np.sort(plan.nodes[plan.is_ore]))
    monkeypatch.undo()
    other = copy.deepcopy(cfg)
    other.drs.stage2.critical_ore2 = 0.0
    other.sgs.master_seed = 1
    p3 = rp.build_ref04_plan(grid, truth, other.geology, other.mine, other.ref04_plan, other.drs)
    assert np.array_equal(p3.nodes, plan.nodes) and np.array_equal(p3.is_ore, plan.is_ore)
    a = rp.build_plan_parcels(plan, grid, fake_nacn(grid, 1), truth.is_sulphide, 2000.0)
    b = rp.build_plan_parcels(plan, grid, fake_nacn(grid, 2), truth.is_sulphide, 2000.0)
    assert np.allclose(a.tonnes, b.tonnes) and np.array_equal(a.period, b.period)


# ---------------------------------------------------------------------- parcels
@pytest.mark.parametrize("order", ["round_robin", "heading", "blend"])
@pytest.mark.parametrize("routing", ["threshold", "facies"])
def test_parcels_conserve_tonnes_metal_and_periods(body, order, routing):
    cfg, grid, truth = body
    p = build(body, delivery_order=order)
    nacn = fake_nacn(grid, 3)
    ore1 = route_ore1(nacn, truth, routing, cfg.mine.ore_type_threshold)
    par = rp.build_plan_parcels(p, grid, nacn, ore1, 2000.0)
    o1 = ore1[p.nodes]
    for col, sel in ((0, p.is_ore & o1), (1, p.is_ore & ~o1)):
        t_type = par.tonnes * (par.frac_ore1 if col == 0 else 1 - par.frac_ore1)
        assert t_type.sum() == pytest.approx(p.tonnes[sel].sum(), rel=1e-9)
        assert (t_type * par.au[:, col]).sum() == pytest.approx((p.tonnes * p.au)[sel].sum(), rel=1e-9)
        assert (t_type * par.ag[:, col]).sum() == pytest.approx((p.tonnes * p.ag)[sel].sum(), rel=1e-9)
        assert (t_type * par.nacn[:, col]).sum() == pytest.approx((p.tonnes * nacn[p.nodes])[sel].sum(), rel=1e-9)
    assert (np.diff(par.period) >= 0).all()
    for k in np.unique(p.period[p.is_ore]):
        assert par.tonnes[par.period == k].sum() == pytest.approx(p.tonnes[(p.period == k) & p.is_ore].sum())
    assert (par.tonnes > 0).all() and par.tonnes.max() <= 2000.0 + 4 * 4 * 4.0 * 2.45 + 1e-6 or order == "blend"


def test_delivery_orders_differ_only_inside_periods(body):
    p_rr, p_h = build(body, delivery_order="round_robin"), build(body, delivery_order="heading")
    assert not np.array_equal(p_rr.nodes, p_h.nodes)
    for k in np.unique(p_rr.period):
        assert set(p_rr.nodes[p_rr.period == k]) == set(p_h.nodes[p_h.period == k])


def test_facies_routing_uses_the_fixed_facies(body):
    cfg, grid, truth = body
    nacn = fake_nacn(grid, 4)
    assert np.array_equal(route_ore1(nacn, truth, "facies", 2.4), truth.is_sulphide)
    assert np.array_equal(route_ore1(nacn, truth, "threshold", 2.4), nacn >= 2.4)


def test_zone_routing_is_by_location_not_nacn(body):
    """Below the water table (supergene band and primary zone) is sulphide whatever its NaCN."""
    cfg, grid, truth = body
    a = route_ore1(fake_nacn(grid, 6), truth, "zone", 2.4)
    b = route_ore1(fake_nacn(grid, 7), truth, "zone", 2.4)
    assert np.array_equal(a, b) and np.array_equal(a, truth.zone >= 1)
    assert a[truth.zone == 0].sum() == 0 and a[truth.zone >= 1].all()
    with pytest.raises(ValueError):
        route_ore1(fake_nacn(grid, 6), truth, "zones", 2.4)


# ---------------------------------------------------------------------- DRS: paired runs and ledger
@pytest.fixture(scope="module", params=[2.0, None], ids=["capped", "uncapped"])
def paired(body, plan, request):
    from sgs_drs.plan_compare import PairSettings, run_pair
    from sgs_drs.pipeline import Setup
    cfg, grid, truth = body
    cfg = copy.deepcopy(cfg)
    cfg.drs.max_surge_factor = cfg.drs.stockpile_capacity_factor = request.param
    setup = Setup(cfg, grid, truth, None, None, None, None, None, None)
    parcels = rp.build_plan_parcels(plan, grid, fake_nacn(grid, 5), truth.is_sulphide, 2000.0)
    return setup, parcels, run_pair(setup, parcels, PairSettings())


def test_stage1_identical_and_continuation_equals_uninterrupted_run(body, paired):
    cfg, grid, truth = body
    setup, parcels, runs = paired
    (m0, r0), (m75, r75) = runs[0.0], runs[0.75]
    s0, s75 = r0.stages[1], r75.stages[1]
    assert s0.days == s75.days and np.array_equal(s0.processed, s75.processed) and s0.nacn_mode_kg == s75.nacn_mode_kg
    d = copy.deepcopy(setup.cfg.drs)
    d.stage1.target_stock, d.stage1.critical_ore2 = 5000.0, 0.0
    d.stage2.target_stock, d.stage2.critical_ore2 = 8000.0, 0.0
    direct = MiningSystemDRS(parcels, d, cfg.economics, record_ledger=True).run()
    for st in (1, 2):
        assert direct.stages[st].processed == pytest.approx(r0.stages[st].processed, rel=1e-12)
        assert direct.stages[st].nacn_mode_kg == pytest.approx(r0.stages[st].nacn_mode_kg, rel=1e-12)
    assert r0.stages[2].events.get("campaign_recuperative", 0) == 0
    for result in (r0, r75):
        events = result.stages[2].events
        assert events.get("campaign_productive", 0) + events.get("campaign_recuperative", 0) == 24
    # With excess oxide, even Y/X=.75 may remain productive. Check the
    # actual policy at every campaign opening, rather than requiring a particular outcome.
    led = r75.ledger
    for period in range(26, 50):
        ore2 = led.opening[period, 1] + led.fill[period, 1]
        expected = "D" if ore2 <= 6000 + 1e-9 else "C"
        assert led.config[period] == expected


def test_ledger_balances_and_piles_stay_nonnegative(paired):
    setup, parcels, runs = paired
    for model, res in runs.values():
        led = res.ledger
        bal = led.opening + led.fill + led.arrivals - led.withdrawals
        assert np.allclose(bal, led.closing, atol=1e-3)
        assert (led.closing >= -1e-9).all() and (led.opening >= -1e-9).all()
        assert np.allclose(led.opening[1:], led.closing[:-1])
        processed = sum(t.processed.sum() for t in res.stages.values())
        mined = sum(t.ore_mined for t in res.stages.values())
        assert led.withdrawals.sum() == pytest.approx(processed, rel=1e-9)
        assert (led.arrivals + led.fill).sum() == pytest.approx(mined, rel=1e-9)
        days = sum(d.sum() for d in led.days.values())
        assert days == pytest.approx(1500.0)
        assert sum(led.by_planned.values()) == pytest.approx(mined, rel=1e-9)
        assert all(c in "ABCD" and c for c in led.config)
        assert set(led.config[:26]) <= {"A", "B"} and set(led.config[26:]) <= {"C", "D"}


def test_legacy_plan_unchanged_by_ore1_argument(body):
    from sgs_drs.mine_plan import build_mining_sequence
    cfg, grid, truth = body
    seq = build_mining_sequence(grid, truth, cfg.mine)
    nacn = fake_nacn(grid, 6)
    a = build_parcels(seq, grid, nacn, 2.4)
    b = build_parcels(seq, grid, nacn, 2.4, ore1=nacn >= 2.4)
    assert np.array_equal(a.frac_ore1, b.frac_ore1) and a.period is None


# ---------------------------------------------------------------------- bounds
def test_fixed_mode_bounds():
    b = fixed_mode_bounds(ProjectConfig().drs.stage2, 2488.0, 29 / 30)
    assert b["pooled_min_kgpt"] == pytest.approx(2.2645, abs=5e-5)
    assert b["across_run_mean_min_kgpt"] == pytest.approx(2.2219, abs=5e-4)
    assert b["across_run_mean_min_kgpt"] < b["pooled_min_kgpt"]
