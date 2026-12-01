"""Tests for the DRS: mass balance, time accounting and the (X, Y) policy rule."""

import copy

import numpy as np
import pytest

from sgs_drs.config import DRSConfig, EconomicsConfig
from sgs_drs.drs.engine import MiningSystemDRS
from sgs_drs.kpi import run_kpis
from sgs_drs.mine_plan import ParcelTable


def make_parcels(n=1800, seed=0):
    rng = np.random.default_rng(seed)
    # Slowly drifting sulphide share with noise, like a mining sequence going deeper
    trend = np.linspace(0.25, 0.55, n)
    frac = np.clip(trend + rng.normal(0, 0.2, n), 0, 1)
    nacn = np.column_stack([rng.uniform(2.6, 4.0, n), rng.uniform(0.8, 2.2, n)])
    au = np.full((n, 2), 4.0)
    ag = np.full((n, 2), 90.0)
    return ParcelTable(np.full(n, 2000.0), np.full(n, 50.0), frac, nacn, au, ag, np.zeros(n, int))


def run(yx=0.75, horizon=1500.0, parcels=None):
    cfg = DRSConfig()
    cfg.horizon_days = horizon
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


def test_total_stock_held_at_target_except_surges():
    """Outside mine surges and shutdowns, the total stockpile stays at X."""
    model, res, cfg = run(0.5)
    for (t0, stage, state, o1, o2) in res.trace:
        x = (cfg.stage1 if stage == 1 else cfg.stage2).target_stock
        if "surge" not in state:
            assert o1 + o2 <= x + 1e-6 or state == "shutdown"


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


def test_runs_out_of_parcels_gracefully():
    p = make_parcels(n=100)
    model, res, _ = run(0.5, parcels=p)
    assert res.end_time < 1500
    assert res.parcels_used == 100


def test_recuperative_reduces_critical_stockouts():
    rows0 = run_kpis(run(0.0)[1], run(0.0)[2], EconomicsConfig())
    rows75 = run_kpis(run(0.75)[1], run(0.75)[2], EconomicsConfig())
    for a, b in zip(rows0, rows75):
        assert b["time_productive_contingency"] < a["time_productive_contingency"]
        assert b["throughput_tpd"] < a["throughput_tpd"]


@pytest.mark.parametrize("yx", [0.0, 0.5, 1.0])
def test_block_nacn_stays_within_parcel_range(yx):
    """Mixed-pile tracking must never create NaCN outside the range of the ore mined."""
    p = make_parcels()
    _, res, cfg = run(yx, parcels=p)
    for r in run_kpis(res, cfg, EconomicsConfig()):
        assert p.nacn.min() <= r["nacn_block_kgpt"] <= p.nacn.max()
