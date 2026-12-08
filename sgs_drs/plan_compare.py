"""Paired comparison of mine plans (two fronts, legacy, Ref04 Fig. 18b reconstruction), zone vs threshold routing.

For every (plan, routing, realization) the same orebody, Au/Ag and SGS realization are used.
Stage 1 runs once (X = 5,000 t, Y/X = 0); the DRS is paused at the end of the last Stage 1
shutdown and copied, and each copy runs Stage 2 with X = 8,000 t and its own Y/X (0% or 75%),
so both Stage 2 policies start from identical piles, partial parcel and remaining plan.

Averaging convention (stated in every table): yearly NaCN cost per run = total mode-based NaCN
used in the stage (kg) / stage days x 365 x price; the reported cost is the mean over
realizations of that per-run cost. kg/t is given both pooled (total NaCN / total tonnes over
all runs) and as the mean of the per-run kg/t. Throughput = tonnes milled / calendar days of
the stage (shutdown days included), as in Ref04 Tables 6-7.
"""

from __future__ import annotations

import copy
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .drs import MiningSystemDRS
from .grid import Grid
from .kpi import nacn_kg, stage_kpis
from .mine_plan import ParcelTable, build_mining_sequence, build_parcels, route_ore1
from .fronts_plan import FrontsPlan
from .pipeline import Setup, build_setup, fronts_plan_for, run_sgs
from .ref04_plan import (FIG19A_SULPHIDE_KT, FIG19A_TOTAL_KT, FIG19B_KGPT, N_PERIODS, Ref04Plan, build_plan_parcels,
                         build_ref04_plan, contact_offsets, fig18b, nominal_periods, period_capacity, planned_feed,
                         synthetic_contact_depth)
from .report import fixed_mode_bounds
from .synthetic_geology import build_true_orebody

ROUTINGS = ("zone", "threshold")      # by location (model contact) / SGS NaCN >= 2.4 kg/t (model threshold)
TRACE_PLANS = ("fronts", "legacy", "ref04")


@dataclass
class PairSettings:
    x1: float = 5000.0
    yx1: float = 0.0
    x2: float = 8000.0
    yx2: tuple[float, ...] = (0.0, 0.75)


@dataclass
class PlanVariant:
    """One mine plan of the comparison (legacy, or a reconstruction with its settings)."""

    name: str
    plan: Ref04Plan | FrontsPlan | None   # None: legacy plan (legacy_sequence)
    label: str = ""


# ---------------------------------------------------------------------- plans and parcels
def make_variants(setup: Setup, sensitivity: bool = True) -> list[PlanVariant]:
    cfg = setup.cfg
    args = (setup.grid, setup.truth, cfg.geology, cfg.mine, cfg.ref04_plan, cfg.drs)
    fronts = setup.fronts if setup.fronts is not None else fronts_plan_for(cfg, legacy_sequence(setup), setup.truth)
    main = " (main)"
    out = [PlanVariant("fronts", fronts, f"two fronts: model contact, Fig. 19a shares"
                                         f"{main if cfg.mine.plan == 'fronts' else ''}"),
           PlanVariant("legacy", None, f"legacy plan, one top-down front{main if cfg.mine.plan == 'legacy' else ''}"),
           PlanVariant("ref04", build_ref04_plan(*args), "Fig. 18b reconstruction")]
    if sensitivity:
        main = cfg.ref04_plan.placement
        for p in ("above", "crossing", "below"):
            if p != main:
                out.append(PlanVariant(f"ref04 {p}", build_ref04_plan(*args, placement=p), f"panel {p} the contact"))
        for d in ("round_robin", "heading", "blend"):
            if d != cfg.ref04_plan.delivery_order:
                out.append(PlanVariant(f"ref04 {d}", build_ref04_plan(*args, delivery_order=d), f"delivery order {d}"))
        other_access = "independent" if cfg.ref04_plan.remainder_access == "panel" else "panel"
        out.append(PlanVariant(f"ref04 {other_access}-access", build_ref04_plan(*args, remainder_access=other_access),
                               f"rest of the panel levels: {other_access} access"))
        other = "unit" if cfg.ref04_plan.cutoff_unit == "cell" else "cell"
        out.append(PlanVariant(f"ref04 {other}-cutoff", build_ref04_plan(*args, cutoff_unit=other),
                               f"cutoff applied per {other}"))
        out.append(PlanVariant("ref04 fig19-capacity", build_ref04_plan(*args, capacity="fig19"),
                               "period tonnage from Fig. 19a (calibration)"))
    return out


def legacy_sequence(setup: Setup):
    """The legacy plan (one staggered top-down front), whatever cfg.mine.plan is."""
    if getattr(setup, "_legacy", None) is None:
        setup._legacy = build_mining_sequence(setup.grid, setup.truth, setup.cfg.mine)
    return setup._legacy


def variant_parcels(setup: Setup, v: PlanVariant, nacn: np.ndarray, routing: str) -> ParcelTable:
    cfg = setup.cfg
    ore1 = route_ore1(nacn, setup.truth, routing, cfg.mine.ore_type_threshold)
    if v.plan is None:
        return build_parcels(legacy_sequence(setup), setup.grid, nacn, cfg.mine.ore_type_threshold, ore1=ore1)
    return build_plan_parcels(v.plan, setup.grid, nacn, ore1, cfg.mine.parcel_target_tonnes)


def variant_blocks(setup: Setup, v: PlanVariant) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(nodes, tonnes, is_ore, period) of a plan in delivery order; legacy: nominal periods."""
    if v.plan is not None:
        p = v.plan
        return p.nodes, p.tonnes, p.is_ore, p.period
    s = legacy_sequence(setup)
    cap = period_capacity(setup.cfg.drs, setup.cfg.ref04_plan.capacity, setup.cfg.ref04_plan.max_periods)
    return s.nodes, s.tonnes, s.is_ore, nominal_periods(s.tonnes, s.is_ore, cap)


# ---------------------------------------------------------------------- paired DRS runs
def run_pair(setup: Setup, parcels: ParcelTable, s: PairSettings, record_trace: bool = False) -> dict:
    """Stage 1 once, then Stage 2 for each Y/X from the same paused state. Returns
    {y_over_x: (model, result)}."""
    d = copy.deepcopy(setup.cfg.drs)
    d.stage1.target_stock, d.stage1.critical_ore2 = s.x1, s.yx1 * s.x1
    d.stage2.target_stock, d.stage2.critical_ore2 = s.x2, 0.0
    sim = MiningSystemDRS(parcels, d, setup.cfg.economics, record_trace, record_ledger=True)
    if sim.run(until_stage2=True) is not None:
        raise RuntimeError("the run ended before Stage 2")
    out = {}
    for yx in s.yx2:
        c = copy.deepcopy(sim)
        c.cfg.stage2.critical_ore2 = yx * s.x2
        out[yx] = (c, c.run())
    return out


def _timing(ledger, stage_periods: range) -> dict:
    """Tonnage-weighted lag of actual mining behind the planned period, over some periods."""
    t = lag = late = early = 0.0
    for (pe, pp), w in ledger.by_planned.items():
        if pe in stage_periods:
            d = (pe + 1) - pp
            t += w
            lag += w * d
            late += w * (d > 0)
            early += w * (d < 0)
    return {"mean_lag_periods": lag / t if t else np.nan, "share_late": late / t if t else np.nan,
            "share_early": early / t if t else np.nan}


def pair_rows(setup: Setup, v: PlanVariant, routing: str, r: int, runs: dict, s: PairSettings) -> tuple[list, list]:
    """KPI rows (one per stage and Stage 2 policy) and monthly ledger rows."""
    cfg = setup.cfg
    st1, st2 = cfg.drs.stage1, cfg.drs.stage2
    n1 = int(round(cfg.drs.stage2_start_day / cfg.drs.period_days))
    rows, monthly = [], []
    for yx, (model, res) in runs.items():
        led = res.ledger
        for stage, sc, x, y in ((1, st1, s.x1, s.yx1), (2, st2, s.x2, yx)):
            tot = res.stages[stage]
            k = stage_kpis(tot, sc.productive.name, sc.recuperative.name, cfg.economics, cfg.drs.nacn_dose)
            periods = range(0, n1) if stage == 1 else range(n1, led.n)
            k.update(_timing(led, periods))
            k.update(plan=v.name, routing=routing, realization=r, stage=stage, x=x, y_over_x=y, stage2_y_over_x=yx,
                     nacn_kg=nacn_kg(tot, cfg.drs.nacn_dose), nacn_mode_kg=tot.nacn_mode_kg, nacn_block_kg=tot.nacn_block_kg,
                     nacn_block_cost_musd_per_yr=tot.nacn_block_kg / 1000 * cfg.economics.nacn_price * 365 / tot.days / 1e6,
                     campaigns_productive=tot.events.get("campaign_productive", 0),
                     campaigns_recuperative=tot.events.get("campaign_recuperative", 0),
                     remaining_plan_t_day1500=model.remaining_plan_tonnes if stage == 2 else np.nan,
                     piles_t_day1500=float(model.piles.sum()) if stage == 2 else np.nan)
            rows.append(k)
        for p in range(led.n):
            m = {"plan": v.name, "routing": routing, "realization": r, "stage2_y_over_x": yx, "period": p + 1,
                 "config": led.config[p]}
            for j, name in ((0, "ore1"), (1, "ore2")):
                m.update({f"opening_{name}_t": led.opening[p, j], f"fill_{name}_t": led.fill[p, j],
                          f"arrivals_{name}_t": led.arrivals[p, j], f"withdrawals_{name}_t": led.withdrawals[p, j],
                          f"closing_{name}_t": led.closing[p, j]})
            for mode, d in led.days.items():
                m[f"{mode}_days"] = d[p]
            milled = led.withdrawals[p].sum()
            m.update(milled_t=milled, throughput_tpd=milled / cfg.drs.period_days, waste_t=led.waste[p],
                     nacn_kg=nacn_kg(led, cfg.drs.nacn_dose)[p],
                     nacn_mode_kg=led.nacn_mode_kg[p], nacn_block_kg=led.nacn_block_kg[p],
                     nacn_mode_kgpt=led.nacn_mode_kg[p] / milled if milled > 0 else np.nan,
                     nacn_block_kgpt=led.nacn_block_kg[p] / milled if milled > 0 else np.nan,
                     nacn_cost_musd_per_yr=nacn_kg(led, cfg.drs.nacn_dose)[p] / 1000 * cfg.economics.nacn_price * 365
                     / cfg.drs.period_days / 1e6)
            monthly.append(m)
    return rows, monthly


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Stage 2 summary per (plan, routing, Y/X), with the 0% -> 75% change in each pair."""
    d = df[df.stage == 2]
    g = d.groupby(["plan", "routing", "stage2_y_over_x"])
    out = pd.DataFrame({
        "n_realizations": g.realization.nunique(),
        "throughput_tpd": g.throughput_tpd.mean(),
        "nacn_kgpt_pooled": g.nacn_kg.sum() / g.processed_t.sum(),
        "nacn_kgpt_mean_of_runs": g.nacn_kgpt.mean(),
        "nacn_mode_kgpt_pooled": g.nacn_mode_kg.sum() / g.processed_t.sum(),
        "nacn_block_kgpt_pooled": g.nacn_block_kg.sum() / g.processed_t.sum(),
        "nacn_cost_musd_per_yr": g.nacn_cost_musd_per_yr.mean(),
        "nacn_block_cost_musd_per_yr": g.nacn_block_cost_musd_per_yr.mean(),
        "feed_sulphide_fraction": g.processed_ore1_t.sum() / g.processed_t.sum(),
        "campaigns_C": g.campaigns_productive.mean(),
        "campaigns_D": g.campaigns_recuperative.mean(),
        "regular_days": g.apply(lambda x: ((x.time_productive_regular + x.time_recuperative_regular) * x.days).mean()),
        "contingency_days": g.apply(lambda x: ((x.time_ore2_stockout + x.time_ore1_stockout) * x.days).mean()),
        "surge_days": g.surge_days.mean(),
        "ore2_stockout_days": g.ore2_stockout_days.mean(),
        "ore1_stockout_days": g.ore1_stockout_days.mean(),
        "p_campaign_ore2_stockout": g.p_campaign_ore2_stockout.mean(),
        "mean_lag_periods": g.mean_lag_periods.mean(),
        "remaining_plan_t_day1500": g.remaining_plan_t_day1500.mean(),
    }).reset_index()
    base = out[np.isclose(out.stage2_y_over_x, 0.0)].set_index(["plan", "routing"])
    for col in ("throughput_tpd", "nacn_kgpt_pooled", "nacn_cost_musd_per_yr"):
        b = out.set_index(["plan", "routing"]).index.map(base[col])
        out[f"{col}_change_vs_yx0_pct"] = 100 * (out[col].to_numpy() / np.asarray(b, float) - 1)
    return out


# ---------------------------------------------------------------------- checks without the DRS
def fig19_mass_balance(cfg: ProjectConfig) -> dict:
    """If Fig. 19a were a hard calendar: its tonnes vs Ref04 Tables 6-7 throughput x days."""
    n1 = int(round(cfg.drs.stage2_start_day / cfg.drs.period_days))
    s1, s2 = FIG19A_TOTAL_KT[:n1].sum() * 1e3, FIG19A_TOTAL_KT[n1:].sum() * 1e3
    d1, d2 = cfg.drs.stage2_start_day, cfg.drs.horizon_days - cfg.drs.stage2_start_day
    t6, t7 = 1770.0, 2488.0      # Ref04 Table 6 (X 5,000 t, Y/X 0%) and Table 7 (X 8,000 t, Y/X 75%)
    return {
        "fig19a_P1_P26_t": s1, "fig19a_P27_P50_t": s2,
        "table6_x5000_yx0_t": t6 * d1, "table7_x8000_yx75_t": t7 * d2,
        "stage1_gap_t": t6 * d1 - s1, "stage2_gap_t": t7 * d2 - s2,
        "stage2_gap_pct_of_table7": 100 * (t7 * d2 - s2) / (t7 * d2),
        "opening_inventory_t": {"stage1_X": 5000.0, "stage2_fill_to_X": 8000.0 - 5000.0},
        "note": ("Throughput denominator: calendar days including shutdowns (Ref04 Tables 6-7). Opening "
                 "inventories (X) are 5-8 kt, far below the gaps. Ref04 states no feed from outside the "
                 "modelled panel and no allowed advance; the gap is unresolved, so Fig. 19a is used as a "
                 "benchmark of the planned feed, not as a hard delivery calendar."),
    }


def width_sensitivity(cfg: ProjectConfig, widths=(3.0, 2.0, 1.2)) -> pd.DataFrame:
    """Full-section ore (legacy cell rule) and the reconstructed 50-period schedule per vein
    width setting (width_mean is a generator input; the realized mean is reported)."""
    rows = []
    grid = Grid(cfg.grid)
    for w in widths:
        g = copy.deepcopy(cfg.geology)
        g.width_mean = w
        truth = build_true_orebody(grid, g, cfg.variogram)
        seq = build_mining_sequence(grid, truth, cfg.mine)
        plan = build_ref04_plan(grid, truth, g, cfg.mine, cfg.ref04_plan, cfg.drs)
        pf = planned_feed(plan.nodes, plan.tonnes, plan.is_ore, plan.period, truth.is_sulphide, None, plan.period.max())
        panel = plan.units[plan.units.source == "panel"]
        n1 = int(round(cfg.drs.stage2_start_day / cfg.drs.period_days))
        full = pf.ore_t >= 0.999 * plan.capacity[:len(pf)]
        rows.append({
            "width_mean_setting_m": w, "realized_mean_width_m": float(truth.width[truth.vein].mean()),
            "full_section_ore_Mt": seq.tonnes[seq.is_ore].sum() / 1e6,
            "panel_ore_kt": panel.ore_t.sum() / 1e3,
            "planned_ore_P1_P26_Mt": pf.ore_t[:n1].sum() / 1e6,
            "planned_ore_P27_P50_Mt": pf.ore_t[n1:N_PERIODS].sum() / 1e6,
            "planned_ore1_share_P27_P50": pf.ore1_t[n1:N_PERIODS].sum() / max(pf.ore_t[n1:N_PERIODS].sum(), 1),
            "last_period_at_capacity": int(np.flatnonzero(full)[-1] + 1) if full.any() else 0,
            "last_period_with_ore": int(pf.period[pf.ore_t > 0].max()),
        })
    return pd.DataFrame(rows)


def cutoff_diagnostics(setup: Setup, plans: dict[str, Ref04Plan]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Unit dimensions and counts, ore tonnes per cutoff rule, and diluted-grade quantiles."""
    cfg = setup.cfg
    dx = setup.grid.cfg.node_spacing
    pc = cfg.ref04_plan
    rows = []
    for name, p in plans.items():
        u = p.units
        for src in ("panel", "remainder"):
            for kind in ("stope", "drift"):
                m = (u.source == src) & (u.kind == kind) & (u.n_nodes > 0)
                h = (pc.stope_rows if kind == "stope" else pc.drift_rows) if src == "panel" else \
                    ((setup.grid.nodes_per_level - 1) if kind == "stope" else 1)
                wn = pc.column_nodes if src == "panel" else cfg.mine.stope_length_nodes
                rows.append({"plan": name, "cutoff_unit": p.cutoff_unit, "source": src, "kind": kind,
                             "unit_length_m": wn * dx, "unit_height_m": h * dx, "units": int(m.sum()),
                             "units_mined": int((m & u.mined).sum()),
                             "units_all_ore": int((m & (u.n_ore_nodes == u.n_nodes)).sum()),
                             "units_partly_ore": int((m & (u.n_ore_nodes > 0) & (u.n_ore_nodes < u.n_nodes)).sum()),
                             "units_waste": int((m & (u.n_ore_nodes == 0)).sum()),
                             "ore_t": float(u.ore_t[m].sum()), "waste_or_left_t": float(u.waste_t[m].sum())})
    dims = pd.DataFrame(rows)
    q = [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    qrows = []
    for name, p in plans.items():
        u = p.units[p.units.n_nodes > 0]
        for label, sel in (("units, before classification", u.grade.notna()), ("units classified ore (unit grade)",
                                                                                 u.grade >= cfg.mine.cutoff_aueq)):
            qrows.append({"plan": name, "set": label, "n": int(sel.sum()),
                          **{f"q{int(100 * x):02d}": float(np.quantile(u.grade[sel], x)) for x in q}})
        qrows.append({"plan": name, "set": "delivered ore cells", "n": int(p.is_ore.sum()),
                      **{f"q{int(100 * x):02d}": float(np.quantile(p.aueq[p.is_ore], x)) for x in q}})
    return dims, pd.DataFrame(qrows)


def placement_table(setup: Setup, variants: list[PlanVariant]) -> pd.DataFrame:
    rows = []
    for v in variants:
        if v.plan is None or v.name.split()[-1] not in ("ref04", "above", "crossing", "below"):
            continue
        p, pl = v.plan, v.plan.placement
        u = p.units
        pu = u[u.source == "panel"]
        x = (np.arange(pl.i0, pl.i0 + pl.width_nodes) + 0.5) * setup.grid.cfg.node_spacing
        wt = synthetic_contact_depth(x, setup.cfg.geology)
        node_panel = p.unit[np.isin(p.unit, pu.uid)]
        nodes = p.nodes[np.isin(p.unit, pu.uid)]
        sulph = setup.truth.is_sulphide[nodes]
        t = p.tonnes[np.isin(p.unit, pu.uid)]
        ore = p.is_ore[np.isin(p.unit, pu.uid)]
        w_cells = pu[pu.ref_w]
        rows.append({
            "plan": v.name, "placement": pl.name, "x_from_m": pl.x_range[0], "x_to_m": pl.x_range[1],
            "depth_from_m": pl.depth_range[0], "depth_to_m": pl.depth_range[1],
            "level_top": pl.level_range[0], "level_bottom": pl.level_range[1],
            "contact_depth_min_m": float(wt.min()), "contact_depth_max_m": float(wt.max()),
            "panel_out_of_vein_nodes": int(pu.n_out_of_vein.sum()),
            "overlapping_node_assignments": int(len(p.nodes) - len(np.unique(p.nodes))),
            "panel_ore_t": float(t[ore].sum()), "panel_ore1_share": float(t[ore & sulph].sum() / t[ore].sum()),
            "panel_dev_waste_t": float(t[~ore].sum()), "panel_left_in_place_t": float(pu[pu.kind == "stope"].waste_t.sum()),
            "numbered_stopes_whole_unit_waste": int(((~pu.ref_w) & (pu.kind == "stope") & ~pu.mined).sum()),
            "paper_W_cells_synthetic_ore": int((w_cells.ore_t > 0).sum()),
            "paper_W_inferred_periods": ",".join(str(int(x)) for x in w_cells.period),
            "panel_share_of_planned_ore_P1_P50": float(t[ore].sum() / p.tonnes[p.is_ore & (p.period <= N_PERIODS)].sum()),
            "n_panel_nodes_delivered": int(len(node_panel)),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------- main entry
def fig19_comparison(feed: pd.DataFrame) -> pd.DataFrame:
    """Planned feed per period vs Fig. 19a (tonnes, sulphide share) and Fig. 19b (median NaCN kg/t).

    Each period's value is the median over realizations (zone routing: the same tonnes in every realization).
    Stage means are tonnage-weighted over the periods (Fig. 19a tonnes for the reference)."""
    per = np.arange(1, N_PERIODS + 1)
    ref_share = np.divide(FIG19A_SULPHIDE_KT, FIG19A_TOTAL_KT, out=np.full(N_PERIODS, np.nan), where=FIG19A_TOTAL_KT > 0)
    ref_nacn = FIG19B_KGPT[0.5]
    rows = [{"plan": "Ref04 Fig. 19", "routing": "-",
             "ore_kt_P1_26": FIG19A_TOTAL_KT[:26].sum(), "ore_kt_P27_50": FIG19A_TOTAL_KT[26:].sum(),
             "ore1_share_P1_26": FIG19A_SULPHIDE_KT[:26].sum() / FIG19A_TOTAL_KT[:26].sum(),
             "ore1_share_P27_50": FIG19A_SULPHIDE_KT[26:].sum() / FIG19A_TOTAL_KT[26:].sum(),
             "nacn_kgpt_P1_26": np.average(ref_nacn[:26], weights=FIG19A_TOTAL_KT[:26]),
             "nacn_kgpt_P27_50": np.average(ref_nacn[26:], weights=FIG19A_TOTAL_KT[26:])}]
    for (plan, routing), f in feed[feed.period <= N_PERIODS].groupby(["plan", "routing"], sort=False):
        g = f.groupby("period")[["ore_t", "ore1_t", "nacn_kgpt"]].median().reindex(per)
        share = (g.ore1_t / g.ore_t).to_numpy()
        ok = ~np.isnan(ref_share) & ~np.isnan(share)
        s1, s2 = slice(0, 26), slice(26, N_PERIODS)
        rows.append({"plan": plan, "routing": routing,
                     "ore_kt_P1_26": g.ore_t.iloc[s1].sum() / 1e3, "ore_kt_P27_50": g.ore_t.iloc[s2].sum() / 1e3,
                     "ore1_share_P1_26": g.ore1_t.iloc[s1].sum() / g.ore_t.iloc[s1].sum(),
                     "ore1_share_P27_50": g.ore1_t.iloc[s2].sum() / g.ore_t.iloc[s2].sum(),
                     "nacn_kgpt_P1_26": np.average(g.nacn_kgpt.iloc[s1], weights=g.ore_t.iloc[s1]),
                     "nacn_kgpt_P27_50": np.average(g.nacn_kgpt.iloc[s2], weights=g.ore_t.iloc[s2]),
                     "corr_ore1_share_vs_fig19a": np.corrcoef(share[ok], ref_share[ok])[0, 1],
                     "mean_abs_ore1_share_diff": np.abs(share[ok] - ref_share[ok]).mean(),
                     "corr_nacn_vs_fig19b": np.corrcoef(g.nacn_kgpt.to_numpy(), ref_nacn)[0, 1],
                     "mean_abs_nacn_diff_kgpt": np.abs(g.nacn_kgpt.to_numpy() - ref_nacn).mean()})
    return pd.DataFrame(rows)


def run_plan_compare(cfg: ProjectConfig, n_real: int, out: Path, sensitivity: bool = True) -> dict:
    """Run the paired comparison on ``n_real`` realizations and write tables and figures."""
    from . import plan_plots

    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    s = PairSettings()
    setup = build_setup(cfg)
    reals = run_sgs(cfg, n_real)
    variants = make_variants(setup, sensitivity)
    print(f"Plans: {', '.join(v.name for v in variants)}; {n_real} realization(s) x {len(ROUTINGS)} routings")

    # Plans, placements and checks that need no DRS
    main = next(v for v in variants if v.name == "ref04").plan
    main.units.to_csv(out / "ref04_plan_units.csv", index=False)
    ref = fig18b()
    placement_table(setup, variants).to_csv(out / "placements.csv", index=False)
    contact_offsets(setup.grid, cfg.geology, cfg.ref04_plan.level_datum).to_csv(out / "contact_offsets.csv", index=False)
    plans = {v.name: v.plan for v in variants if v.plan is not None and v.name in ("ref04", "ref04 unit-cutoff",
                                                                                     "ref04 cell-cutoff")}
    dims, quant = cutoff_diagnostics(setup, plans)
    dims.to_csv(out / "cutoff_units.csv", index=False)
    quant.to_csv(out / "grade_quantiles.csv", index=False)
    width_sensitivity(cfg).to_csv(out / "width_sensitivity.csv", index=False)
    bounds = fixed_mode_bounds(cfg.drs.stage2, 2488.0, cfg.drs.campaign_days / cfg.drs.period_days)
    mb = fig19_mass_balance(cfg)
    (out / "checks.json").write_text(json.dumps({"fixed_mode_bounds": bounds, "fig19_mass_balance": mb,
                                                 "fig18b_cells": int(ref.size), "fig18b_W": int((ref == 0).sum()),
                                                 "pair_settings": s.__dict__}, indent=2, default=float),
                                     encoding="utf-8")

    # Planned feed by period
    feed_rows = []
    for v in variants:
        nodes, t, ore, per = variant_blocks(setup, v)
        for routing in ROUTINGS:
            for r in range(n_real):
                nacn = reals[r].astype(float)
                ore1 = route_ore1(nacn, setup.truth, routing, cfg.mine.ore_type_threshold)
                pf = planned_feed(nodes, t, ore, per, ore1, nacn)
                pf["plan"], pf["routing"], pf["realization"] = v.name, routing, r
                feed_rows.append(pf)
    feed = pd.concat(feed_rows, ignore_index=True)
    feed.to_csv(out / "planned_feed.csv", index=False)
    fig19_comparison(feed).to_csv(out / "fig19_comparison.csv", index=False)

    # Paired DRS runs
    rows, monthly = [], []
    traces = {}
    for r in range(n_real):
        nacn = reals[r].astype(float)
        for v in variants:
            for routing in ROUTINGS:
                parcels = variant_parcels(setup, v, nacn, routing)
                runs = run_pair(setup, parcels, s, record_trace=(r == 0 and v.name in TRACE_PLANS))
                kr, mr = pair_rows(setup, v, routing, r, runs, s)
                rows += kr
                monthly += mr
                if r == 0 and v.name in TRACE_PLANS:
                    traces[(v.name, routing)] = {yx: res.trace for yx, (_, res) in runs.items()}
        print(f"  realization {r}: done ({time.time() - t0:.0f} s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "pairs.csv", index=False)
    mon = pd.DataFrame(monthly)
    mon.to_csv(out / "monthly.csv", index=False)
    summ = summarize(df)
    summ.to_csv(out / "summary.csv", index=False)

    fig = out / "figures"
    plan_plots.plot_placements(setup, variants, fig / "p1_panel_placements.png")
    routing = cfg.mine.ore_routing                  # the model's routing in the per-plan figures
    plan_plots.plot_fig19_feed(feed, fig / "p2_planned_feed_vs_fig19a.png")
    plan_plots.plot_fig19b(feed, mon, fig / "p3_nacn_profile_vs_fig19b.png", cfg.drs.nacn_dose, routing)
    plan_plots.plot_monthly_chain(mon, fig / "p4_monthly_chain.png", routing)
    plan_plots.plot_traces(traces, cfg.drs.stage2_start_day, fig / "p5_traces_realization0.png", routing)
    print(f"Done in {time.time() - t0:.0f} s. Outputs in {out.resolve()}")
    return {"summary": summ, "pairs": df, "monthly": mon, "feed": feed, "bounds": bounds, "mass_balance": mb}
