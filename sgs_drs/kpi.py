"""Key performance indicators from one DRS run, one row per stage.

Tonnage:   ore and waste excavated, ore processed (by ore type), throughput (t/d over all
           days including shutdowns, as in Ref04 Tables 6-7)
Cyanide:   kg/t from the mode averages (headline, Ref04 method) and from the simulated
           block values (secondary), plus the annual NaCN cost
Modes:     share of time in each mode of the productive and recuperative configurations
Stockout:  number of Ore 2 (critical) and Ore 1 stockouts, days in contingency, share of
           campaigns with an Ore 2 stockout, and mine-surge events and days
Value:     recovered Au/Ag revenue, revenue lost to lower contingency recovery, and the
           value of throughput lost below the productive regular rate
"""

from __future__ import annotations

from .config import DRSConfig, EconomicsConfig
from .drs.engine import DRSResult, StageTotals

# [Mining-Project reuse begin: output_statistics.py, safe_div (verbatim)]
# Avoid div by 0
def safe_div(numerator: float, denominator: float) -> float:
    if denominator == 0.0:
        return 0.0
    return numerator / denominator
# [Mining-Project reuse end]


MODE_GROUPS = (
    "productive_regular", "productive_surge", "recuperative_regular", "recuperative_surge",
    "ore2_stockout", "ore1_stockout", "shutdown",
)


# [Mining-Project reuse begin: output_statistics.py, compute_output_statistics: portion of time
#  in each mode = mode timer / total time (PortionOfTimeInModeA, ...ModeAContingency,
#  ...ModeAMineSurging, ..., PortionOfTimeInShutdown). Adapted: modes grouped as productive /
#  recuperative across stages, contingency named by the ore that ran out]
def _mode_shares(tot: StageTotals, productive_name: str, recuperative_name: str) -> dict[str, float]:
    days = tot.days
    out = {f"time_{g}": 0.0 for g in MODE_GROUPS}
    for key, d in tot.mode_days.items():
        if key == "shutdown":
            out["time_shutdown"] += safe_div(d, days)
            continue
        cfg_name, mode = key.split("_", 1)
        assert cfg_name in (productive_name, recuperative_name), key
        if mode.endswith("_stockout"):
            out[f"time_{mode}"] += safe_div(d, days)            # grouped by the ore that ran out
            continue
        group = "productive" if cfg_name == productive_name else "recuperative"
        out[f"time_{group}_{mode}"] += safe_div(d, days)
    return out
# [Mining-Project reuse end]


def stage_kpis(tot: StageTotals, productive_name: str, recuperative_name: str,
               econ: EconomicsConfig) -> dict[str, float]:
    """All KPIs for one stage of one run."""
    days = max(tot.days, 1e-12)
    processed = float(tot.processed.sum())
    safe_t = max(processed, 1e-12)
    per_year = 365.0 / days
    nacn_t = tot.nacn_mode_kg / 1000.0
    oz = econ.grams_per_oz
    revenue = (tot.au_recovered_g / oz) * econ.au_price + (tot.ag_recovered_g / oz) * econ.ag_price
    recovery_loss = (tot.au_recovery_loss_g / oz) * econ.au_price + (tot.ag_recovery_loss_g / oz) * econ.ag_price
    value_per_tonne = revenue / safe_t
    ev = tot.events
    campaigns = ev.get("campaigns_completed", 0)
    row = {
        "days": tot.days,
        "ore_mined_t": tot.ore_mined,
        "waste_mined_t": tot.waste_mined,
        "excavated_t": tot.ore_mined + tot.waste_mined,
        "processed_t": processed,
        "processed_ore1_t": float(tot.processed[0]),
        "processed_ore2_t": float(tot.processed[1]),
        "feed_sulphide_fraction": float(tot.processed[0]) / safe_t,
        "throughput_tpd": processed / days,
        "nacn_kgpt": tot.nacn_mode_kg / safe_t,
        "nacn_block_kgpt": tot.nacn_block_kg / safe_t,
        "nacn_t": nacn_t,
        "nacn_cost_musd_per_yr": nacn_t * econ.nacn_price * per_year / 1e6,
        "au_recovered_oz": tot.au_recovered_g / oz,
        "ag_recovered_oz": tot.ag_recovered_g / oz,
        "revenue_musd_per_yr": revenue * per_year / 1e6,
        "recovery_loss_musd_per_yr": recovery_loss * per_year / 1e6,
        "lost_throughput_t": tot.lost_throughput_t,
        "lost_throughput_musd_per_yr": tot.lost_throughput_t * value_per_tonne * per_year / 1e6,
        "ore2_stockouts": ev.get("ore2_stockout", 0),
        "ore1_stockouts": ev.get("ore1_stockout", 0),
        "mine_surges": ev.get("mine_surge", 0),
        "campaigns": campaigns,
        "recuperative_campaigns": ev.get("campaign_recuperative", 0),
        "p_campaign_ore2_stockout": ev.get("campaigns_with_ore2_stockout", 0) / campaigns if campaigns else 0.0,
    }
    row.update(_mode_shares(tot, productive_name, recuperative_name))
    # [Mining-Project reuse begin: output_statistics.py, compute_output_statistics, Throughput =
    #  ore extracted / total time excluding shutdown. Adapted: per stage, no warm-up period]
    row["throughput_excl_shutdown_tpd"] = safe_div(tot.ore_mined, tot.days - tot.mode_days.get("shutdown", 0.0))
    # [Mining-Project reuse end]
    row["ore2_stockout_days"] = row["time_ore2_stockout"] * days
    row["ore1_stockout_days"] = row["time_ore1_stockout"] * days
    row["surge_days"] = (row["time_productive_surge"] + row["time_recuperative_surge"]) * days
    return row


def run_kpis(result: DRSResult, drs_cfg: DRSConfig, econ: EconomicsConfig) -> list[dict]:
    """KPI rows for both stages of a run (keys include 'stage')."""
    rows = []
    for stage, st_cfg in ((1, drs_cfg.stage1), (2, drs_cfg.stage2)):
        tot = result.stages[stage]
        if tot.days <= 0:
            continue
        row = {"stage": stage}
        row.update(stage_kpis(tot, st_cfg.productive.name, st_cfg.recuperative.name, econ))
        rows.append(row)
    return rows
