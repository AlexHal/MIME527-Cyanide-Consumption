"""Tests for the DRS: mass balance, time accounting and the (X, Y) policy rule."""

import numpy as np
import pytest

from sgs_drs.config import DRSConfig, EconomicsConfig
from sgs_drs.drs import MiningSystemDRS
from sgs_drs.kpi import run_kpis
from sgs_drs.mine_plan import ParcelTable, level_order


def make_parcels(n=1800, seed=0):
    rng = np.random.default_rng(seed)
    # Slowly drifting sulphide share with noise, like a mining sequence going deeper
    trend = np.linspace(0.25, 0.55, n)
    frac = np.clip(trend + rng.normal(0, 0.2, n), 0, 1)
    nacn = np.column_stack([rng.uniform(2.6, 4.0, n), rng.uniform(0.8, 2.2, n)])
    au = np.full((n, 2), 4.0)
    ag = np.full((n, 2), 90.0)
    return ParcelTable(np.full(n, 2000.0), np.full(n, 50.0), frac, nacn, au, ag, np.zeros(n, int))


def run(yx=0.75, horizon=1500.0, parcels=None, **drs):
    cfg = DRSConfig()
    # Keep the original engineering-cap regressions; paper defaults are tested separately.
    cfg.max_surge_factor = cfg.stockpile_capacity_factor = 2.0
    cfg.horizon_days = horizon
    for k, v in drs.items():
        assert hasattr(cfg, k), k
        setattr(cfg, k, v)
    for s in (cfg.stage1, cfg.stage2):
        s.critical_ore2 = yx * s.target_stock
    p = parcels or make_parcels()
    model = MiningSystemDRS(p, cfg, EconomicsConfig(), record_trace=True)
    return model, model.run(), cfg


@pytest.mark.parametrize("yx", [0.0, 0.5, 0.75, 1.0])
def test_mass_balance(yx):
    """Everything mined is either processed or still on the stockpiles."""
    model, res, _ = run(yx)
    mined = sum(t.ore_mined for t in res.stages.values())
    processed = sum(t.processed.sum() for t in res.stages.values())
    assert mined == pytest.approx(processed + model.piles.sum(), rel=1e-9)
    assert (model.piles >= 0).all()


@pytest.mark.parametrize("yx", [0.0, 0.75, 1.0])
def test_uncapped_run_conserves_mass_composition_and_time(yx):
    p = make_parcels()
    model, res, cfg = run(yx, parcels=p, max_surge_factor=None, stockpile_capacity_factor=None)
    mined = sum(t.ore_mined for t in res.stages.values())
    processed = sum(t.processed.sum() for t in res.stages.values())
    assert mined == pytest.approx(processed + model.piles.sum(), rel=1e-9)
    assert sum(t.days for t in res.stages.values()) == pytest.approx(cfg.horizon_days)
    assert np.isfinite(model.piles).all() and (model.piles >= 0).all()
    # Independently account for NaCN potential in all fully and partially mined parcels.
    amounts = p.tonnes.copy()
    amounts[model.parcel] -= model.parcel_left
    amounts[model.parcel + 1:] = 0
    nacn_in = amounts @ (p.frac_ore1 * p.nacn[:, 0] + (1 - p.frac_ore1) * p.nacn[:, 1])
    nacn_out = sum(t.nacn_block_kg for t in res.stages.values()) + model.content[:, 0].sum()
    assert nacn_out == pytest.approx(nacn_in, rel=1e-9)


@pytest.mark.parametrize("recuperative, fraction, missing", [(False, 0.02, 0), (True, 0.98, 1)])
def test_paper_surge_keeps_regular_throughput_above_old_cap(recuperative, fraction, missing):
    from sgs_drs.drs.get_rate import compute_rates
    from sgs_drs.drs.rate_configuration import enter_mode
    from sgs_drs.drs.state import SURGE

    p = make_parcels(n=10)
    p.frac_ore1[:] = fraction
    cfg = DRSConfig()
    model = MiningSystemDRS(p, cfg, EconomicsConfig())
    model.recuperative = recuperative
    enter_mode(model, SURGE)
    r = compute_rates(model)
    assert r.mill == pytest.approx(model.op.throughput)
    assert r.mine > 2 * model.op.throughput
    assert r.pile_rate(fraction)[missing] == pytest.approx(0, abs=1e-8)
    cfg.max_surge_factor = 2.0
    limited = compute_rates(model)
    assert limited.mine == pytest.approx(2 * model.op.throughput)
    assert limited.mill < model.op.throughput


@pytest.mark.parametrize("fraction", [0.0, 1.0])
def test_uncapped_pure_parcels_finish_without_infinite_rates(fraction):
    p = make_parcels(n=100)
    p.frac_ore1[:] = fraction
    model, res, _ = run(0.75, horizon=60, parcels=p,
                        max_surge_factor=None, stockpile_capacity_factor=None)
    assert res.end_time == pytest.approx(60)
    assert np.isfinite(model.content).all()
    assert sum(t.ore_mined for t in res.stages.values()) == pytest.approx(
        sum(t.processed.sum() for t in res.stages.values()) + model.piles.sum())


@pytest.mark.parametrize("name", ["max_surge_factor", "stockpile_capacity_factor"])
@pytest.mark.parametrize("value", [0.5, float("nan"), float("inf")])
def test_invalid_surge_limits_fail_early(name, value):
    with pytest.raises(ValueError, match=name):
        run(**{name: value})


def test_pure_parcel_retry_above_target_advances_time():
    from sgs_drs.drs.assignment_execution import handle_event
    from sgs_drs.drs.get_rate import compute_rates
    from sgs_drs.drs.rate_configuration import enter_mode
    from sgs_drs.drs.state import CONTINGENCY, SURGE
    from sgs_drs.drs.threshold_characterization import next_event

    p = make_parcels(n=2)
    p.frac_ore1[:] = 0.0
    model = MiningSystemDRS(p, DRSConfig(), EconomicsConfig())
    model.piles[:] = [0, 20_000]
    model.parcel_left = 2000
    enter_mode(model, SURGE)
    assert model.mode == CONTINGENCY
    model.contingency_timer = 1.0
    handle_event(model, "contingency_timer")
    assert next_event(model, compute_rates(model))[0] > 0
    # A surge already in progress must also handle a newly loaded pure parcel.
    model.mode = SURGE
    model._started = True
    handle_event(model, "parcel_depleted")
    assert model.parcel == 1 and model.mode == CONTINGENCY


def test_subtonne_pile_retains_its_nacn_content():
    from sgs_drs.drs.simulation_advancement import advance
    from sgs_drs.drs.state import Rates

    p = make_parcels(n=2)
    p.frac_ore1[:] = 0.5
    p.nacn[:, 0] = 4.0
    model = MiningSystemDRS(p, DRSConfig(), EconomicsConfig())
    model.parcel_left = 2000
    model.piles[:] = [0.25, 100]
    model.content[:, 0] = model.piles * [2.0, 1.0]
    initial = model.content[:, 0].sum()
    # Add 0.25 t at 4 kg/t to the 0.25 t sulphide pile at 2 kg/t, then draw 0.25 t.
    advance(model, 1.0, Rates(mill=0.25, feed_fraction=(1, 0), mine=0.5))
    assert model.content[0, 0] / model.piles[0] == pytest.approx(3.0)
    expected = initial + 0.25 * (4.0 + p.nacn[0, 1])
    assert model.content[:, 0].sum() + model.totals[1].nacn_block_kg == pytest.approx(expected)


def test_shutdown_roundoff_at_horizon_does_not_start_an_extra_campaign():
    from sgs_drs.drs.assignment_execution import handle_event
    from sgs_drs.drs.get_rate import compute_rates
    from sgs_drs.drs.state import SHUTDOWN
    from sgs_drs.drs.threshold_characterization import next_event

    cfg = DRSConfig(horizon_days=60)
    model = MiningSystemDRS(make_parcels(n=10), cfg, EconomicsConfig(), record_ledger=True)
    model.t = 60 - 1e-12
    model.campaign_timer = cfg.shutdown_days
    model.mode = SHUTDOWN
    model.ledger.config[-1] = "A"
    dt, event = next_event(model, compute_rates(model))
    assert event == "horizon"
    assert model.t + dt == 60
    handle_event(model, event)
    assert model.finished and model.ledger.config[-1] == "A"
    assert model.totals[1].events == {}


def test_time_accounting():
    _, res, cfg = run(0.5)
    total = sum(t.days for t in res.stages.values())
    assert total == pytest.approx(cfg.horizon_days)
    for t in res.stages.values():
        assert sum(t.mode_days.values()) == pytest.approx(t.days)


def test_stage_switch_time():
    model, res, cfg = run(0.5)
    assert res.stages[1].days == pytest.approx(cfg.stage2_start_day)


def test_y_zero_never_recuperative():
    _, res, _ = run(0.0)
    for t in res.stages.values():
        assert t.events.get("campaign_recuperative", 0) == 0
        assert not any(k.startswith(("B_", "D_")) for k in t.mode_days)


def test_y_equal_x_always_recuperative():
    _, res, _ = run(1.0)
    for t in res.stages.values():
        assert t.events.get("campaign_productive", 0) == 0


@pytest.mark.parametrize("yx", [0.0, 0.5, 1.0])
def test_stockpile_never_exceeds_pad_capacity(yx):
    """Surges may lift the total above X, but never above the pad capacity."""
    model, res, cfg = run(yx)
    for (t0, stage, state, o1, o2) in res.trace:
        x = (cfg.stage1 if stage == 1 else cfg.stage2).target_stock
        assert o1 + o2 <= cfg.stockpile_capacity_factor * x + 1e-6


def test_regular_mode_holds_total_constant():
    """In regular mode the mine runs at the mill rate, so the total does not change."""
    model, res, cfg = run(0.5)
    tr = res.trace
    for a, b in zip(tr, tr[1:]):
        if a[2].endswith("_regular") and a[1] == b[1]:
            assert a[3] + a[4] == pytest.approx(b[3] + b[4], abs=1e-6)


def test_kpis_are_consistent():
    _, res, cfg = run(0.75)
    rows = run_kpis(res, cfg, EconomicsConfig())
    assert len(rows) == 2
    for r in rows:
        shares = sum(v for k, v in r.items() if k.startswith("time_"))
        assert shares == pytest.approx(1.0)
        assert 1.6 <= r["nacn_kgpt"] <= 3.2
        assert r["excavated_t"] >= r["ore_mined_t"]
        assert 0 <= r["p_campaign_ore2_stockout"] <= 1
        assert r["surge_days"] > 0
        assert 0 < r["surge_mine_rate_ratio"] <= cfg.max_surge_factor + 1e-9
        assert 0 <= r["surge_share_above_1p5x"] <= 1


def test_runs_out_of_parcels_gracefully():
    p = make_parcels(n=100)
    model, res, _ = run(0.5, parcels=p)
    assert res.end_time < 1500
    assert res.parcels_used == 100


def test_recuperative_reduces_critical_stockouts():
    rows0 = run_kpis(run(0.0)[1], run(0.0)[2], EconomicsConfig())
    rows75 = run_kpis(run(0.75)[1], run(0.75)[2], EconomicsConfig())
    for a, b in zip(rows0, rows75):
        assert b["time_ore2_stockout"] < a["time_ore2_stockout"]
        assert b["throughput_tpd"] < a["throughput_tpd"]


@pytest.mark.parametrize("yx", [0.0, 0.5, 1.0])
def test_surge_on_likely_stockout_keeps_mass_balance_and_pad(yx):
    model, res, cfg = run(yx, surge_on_likely_stockout=True, stockpile_capacity_factor=3.0)
    mined = sum(t.ore_mined for t in res.stages.values())
    processed = sum(t.processed.sum() for t in res.stages.values())
    assert mined == pytest.approx(processed + model.piles.sum(), rel=1e-9)
    assert (model.piles >= 0).all()
    for (t0, stage, state, o1, o2) in res.trace:
        x = (cfg.stage1 if stage == 1 else cfg.stage2).target_stock
        assert o1 + o2 <= 3.0 * x + 1e-6


def test_surge_on_likely_stockout_uses_contingency_only_on_a_full_pad():
    """Ref04's rule drops to the single-ore feed at any stockout; with the option the mine
    surges instead, and the single-ore feed starts only when the pad is full."""
    for option in (False, True):
        _, res, cfg = run(0.5, surge_on_likely_stockout=option)
        at_capacity = []
        for a, b in zip(res.trace, res.trace[1:]):
            if b[2].endswith("_stockout") and a[2] != b[2]:
                cap = cfg.stockpile_capacity_factor * (cfg.stage1 if b[1] == 1 else cfg.stage2).target_stock
                at_capacity.append(b[3] + b[4] == pytest.approx(cap, rel=1e-9, abs=1e-6))
        assert at_capacity
        assert all(at_capacity) if option else not all(at_capacity)


@pytest.mark.parametrize("yx", [0.0, 0.5, 1.0])
def test_block_nacn_stays_within_parcel_range(yx):
    """Mixed-pile tracking must never create NaCN outside the range of the ore mined."""
    p = make_parcels()
    _, res, cfg = run(yx, parcels=p)
    for r in run_kpis(res, cfg, EconomicsConfig()):
        assert p.nacn.min() <= r["nacn_block_kgpt"] <= p.nacn.max()


@pytest.mark.parametrize("yx", [0.0, 0.75])
def test_nacn_dose_switch_only_changes_the_headline(yx):
    """nacn_dose = "block" charges the SGS block NaCN of the feed; the run itself is unchanged."""
    import copy

    p = make_parcels()
    _, res, cfg = run(yx, parcels=p)
    cfg.nacn_dose = "mode"
    mode_rows = run_kpis(res, cfg, EconomicsConfig())
    cfg_b = copy.deepcopy(cfg)
    cfg_b.nacn_dose = "block"
    block_rows = run_kpis(res, cfg_b, EconomicsConfig())
    for m, b in zip(mode_rows, block_rows):
        assert m["nacn_kgpt"] == pytest.approx(m["nacn_mode_kgpt"])
        assert b["nacn_kgpt"] == pytest.approx(b["nacn_block_kgpt"])
        assert b["nacn_cost_musd_per_yr"] == pytest.approx(
            m["nacn_cost_musd_per_yr"] * b["nacn_block_kgpt"] / m["nacn_mode_kgpt"])
        for k in m:
            if k not in ("nacn_kgpt", "nacn_t", "nacn_cost_musd_per_yr"):
                assert m[k] == b[k] or (m[k] != m[k] and b[k] != b[k]), k     # NaN == NaN
    cfg_b.nacn_dose = "blocks"
    with pytest.raises(ValueError):
        run_kpis(res, cfg_b, EconomicsConfig())


def test_level_order_blocks_top_down_levels_bottom_up():
    order = level_order(7, 3)
    assert order == [2, 1, 0, 5, 4, 3, 6]          # blocks top-down, levels bottom-up inside
    assert sorted(level_order(30, 3)) == list(range(30))


def test_mine_plan_holds_the_full_horizon():
    """The ore in the mine plan lasts the 1,500 days even at 97% of the productive regular
    rates (A, then C), so no policy runs out of ore before the end of Stage 2."""
    from sgs_drs.config import ProjectConfig
    from sgs_drs.grid import Grid
    from sgs_drs.mine_plan import build_mining_sequence
    from sgs_drs.synthetic_geology import build_true_orebody
    c = ProjectConfig()
    grid = Grid(c.grid)
    seq = build_mining_sequence(grid, build_true_orebody(grid, c.geology, c.variogram), c.mine)
    ore = seq.tonnes[seq.is_ore].sum()
    d = c.drs
    need = 0.97 * (d.stage1.productive.throughput * d.stage2_start_day
                   + d.stage2.productive.throughput * (d.horizon_days - d.stage2_start_day))
    assert ore > need, (ore, need)


def test_etype_plan_reorders_but_keeps_every_block():
    """The optional E-type mine plan only changes the order: the same blocks are mined, each
    level still starts with its drift, and the expected feed swings less between campaigns
    than when one level is mined at a time."""
    import copy

    from sgs_drs.config import ProjectConfig
    from sgs_drs.grid import Grid
    from sgs_drs.mine_plan import BlendTargets, build_mining_sequence
    from sgs_drs.synthetic_geology import build_true_orebody
    c = ProjectConfig()
    # The E-type plan (off) was built for the patches geology and threshold routing
    c.geology.ore_type_model, c.geology.contact, c.geology.contact_shift = "patches", "synthetic", 0.0
    grid = Grid(c.grid)
    truth = build_true_orebody(grid, c.geology, c.variogram)
    p_ore1 = (truth.nacn >= c.mine.ore_type_threshold).astype(float)   # a sharp "E-type" for the test
    one_level = copy.deepcopy(c.mine)
    one_level.open_levels = 1
    fixed = build_mining_sequence(grid, truth, one_level)
    t = np.where(fixed.is_ore, fixed.tonnes, 0.0)
    share = (t * p_ore1[fixed.nodes]).sum() / t.sum()
    targets = BlendTargets((share, share), 1.3e6, (58_000.0, 80_000.0))
    plan = build_mining_sequence(grid, truth, c.mine, p_ore1, targets)
    assert sorted(fixed.nodes) == sorted(plan.nodes)
    assert np.isclose(fixed.tonnes.sum(), plan.tonnes.sum())
    level = grid.level[plan.nodes]
    for lv in np.unique(level[plan.is_drift]):          # the bottom level has no drift in the vein
        assert plan.is_drift[np.flatnonzero(level == lv)[0]]   # the drift is driven before the stopes

    def campaign_sd(seq):
        ore = seq.is_ore
        tt, s1 = seq.tonnes[ore], p_ore1[seq.nodes[ore]]
        chunk = (np.cumsum(tt) // 58_000).astype(int)
        sh = np.bincount(chunk, tt * s1) / np.bincount(chunk, tt)
        return sh[:-1].std()

    assert campaign_sd(plan) < 0.75 * campaign_sd(fixed)


def test_staggered_plan_keeps_every_block_and_drifts_first():
    """Working several levels at once (Ref04 Fig. 18b) only changes the order: the same blocks
    are mined and each level still starts with its drift. The plan does not use the NaCN."""
    import copy

    from sgs_drs.config import ProjectConfig
    from sgs_drs.grid import Grid
    from sgs_drs.mine_plan import build_mining_sequence
    from sgs_drs.synthetic_geology import build_true_orebody
    c = ProjectConfig()
    grid = Grid(c.grid)
    truth = build_true_orebody(grid, c.geology, c.variogram)
    one_cfg = copy.deepcopy(c.mine)
    one_cfg.open_levels = 1
    one = build_mining_sequence(grid, truth, one_cfg)
    many = build_mining_sequence(grid, truth, c.mine)
    assert c.mine.open_levels == 5 and not c.mine.blend_plan
    assert sorted(one.nodes) == sorted(many.nodes)
    assert np.isclose(one.tonnes.sum(), many.tonnes.sum())
    assert not np.array_equal(one.nodes, many.nodes)
    level = grid.level[many.nodes]
    for lv in np.unique(level[many.is_drift]):          # the bottom level has no drift in the vein
        assert many.is_drift[np.flatnonzero(level == lv)[0]]
    other = copy.deepcopy(truth)                         # another NaCN field gives the same plan
    other.nacn = other.nacn[::-1].copy()
    assert np.array_equal(build_mining_sequence(grid, other, c.mine).nodes, many.nodes)
