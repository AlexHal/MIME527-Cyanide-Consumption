"""Mine response to the likely stockout: can the stockpiles keep the throughput and cut NaCN?

Ref04 answers the likely stockout (Ore 2 out in A/C, Ore 1 out in B/D) with a single-ore
contingency feed at a lower mill rate. This study reruns the policy sweep with two changes
that aim to keep the mill at its regular rate, on the same fixed mine plan:

* ``surge``: the mine surges to refill the empty pile instead (DRSConfig.surge_on_likely_stockout);
  the contingency feed is used only once the pad is full;
* ``pad 3X``: a stockpile pad of 3X instead of 2X (DRSConfig.stockpile_capacity_factor);
* ``mine <= 1.5x / 3x``: the surge capped at 1.5x or 3x the mill rate instead of 2x
  (DRSConfig.max_surge_factor).

It also checks the NaCN identity behind the result: with the doses of Ref04 Tables 4-5, NaCN per tonne is
close to the straight line between the all-oxide (s = 0) and all-sulphide (s = 1) contingency
doses, where s is the Ore 1 share of the feed. At a given throughput the fixed plan sets s, so
the policy can hardly change the NaCN per tonne.
"""

from __future__ import annotations

import copy
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ProjectConfig
from .pipeline import (_workers, build_setup, parcels_for, plan_mine, policy_grid, realizations_path,
                       run_policy, run_sgs)
from .report import write_markdown

VARIANTS = {
    "contingency, pad 2X": dict(surge_on_likely_stockout=False, stockpile_capacity_factor=2.0),  # Ref04
    "contingency, pad 3X": dict(surge_on_likely_stockout=False, stockpile_capacity_factor=3.0),
    "surge, pad 2X": dict(surge_on_likely_stockout=True, stockpile_capacity_factor=2.0),
    "surge, pad 3X": dict(surge_on_likely_stockout=True, stockpile_capacity_factor=3.0),
    "surge, pad 2X, mine <= 1.5x": dict(surge_on_likely_stockout=True, stockpile_capacity_factor=2.0,
                                        max_surge_factor=1.5),
    "surge, pad 2X, mine <= 3x": dict(surge_on_likely_stockout=True, stockpile_capacity_factor=2.0,
                                      max_surge_factor=3.0),
}

_SETUP = None
_REALS: np.ndarray | None = None


def _init(cfg: ProjectConfig, real_path: str, n: int) -> None:
    global _SETUP, _REALS
    _SETUP = build_setup(cfg)
    _REALS = np.load(real_path)["nacn"][:n]
    plan_mine(_SETUP, _REALS)


def _run_realization(realization: int) -> list[dict]:
    assert _SETUP is not None and _REALS is not None
    parcels = parcels_for(_SETUP, _REALS[realization].astype(float))
    base = _SETUP.cfg.drs
    rows = []
    for name, over in VARIANTS.items():
        _SETUP.cfg.drs = copy.deepcopy(base)
        for k, v in over.items():
            setattr(_SETUP.cfg.drs, k, v)
        for policy in policy_grid(_SETUP.cfg):
            _, kpis = run_policy(_SETUP, parcels, policy)
            for k in kpis:
                k.update(policy, variant=name, realization=realization,
                         x=policy["x1"] if k["stage"] == 1 else policy["x2"])
                rows.append(k)
    _SETUP.cfg.drs = base
    return rows


def dose_line(cfg: ProjectConfig, stage: int) -> tuple[float, float]:
    """NaCN (kg/t) of the all-oxide and all-sulphide contingency feeds of a stage."""
    st = cfg.drs.stage1 if stage == 1 else cfg.drs.stage2
    return st.recuperative.contingency_nacn, st.productive.contingency_nacn


def run_mine_response(cfg: ProjectConfig, n: int, out: Path) -> pd.DataFrame:
    out.mkdir(parents=True, exist_ok=True)
    run_sgs(cfg, n)
    print(f"DRS: {n} realization(s) x {len(policy_grid(cfg))} policies x {len(VARIANTS)} mine responses...")
    rows: list[dict] = []
    with ProcessPoolExecutor(_workers(cfg, n), initializer=_init,
                             initargs=(cfg, str(realizations_path(cfg)), n)) as ex:
        for r_rows in ex.map(_run_realization, range(n)):
            rows.extend(r_rows)
    df = pd.DataFrame(rows)
    df["surge_share"] = df.time_productive_surge + df.time_recuperative_surge
    df.to_csv(out / "kpi_runs.csv", index=False)

    g = df.groupby(["stage", "x", "y_over_x", "variant"], sort=False)
    summ = pd.DataFrame({
        "throughput_tpd": g.throughput_tpd.mean(),
        "nacn_kgpt": g.nacn_kgpt.mean(),
        "nacn_cost_musd_per_yr": g.nacn_cost_musd_per_yr.mean(),
        "p_campaign_ore2_stockout": g.p_campaign_ore2_stockout.mean(),
        "ore2_stockout_days_p50": g.ore2_stockout_days.median(),
        "time_ore2_stockout": g.time_ore2_stockout.mean(),
        "time_ore1_stockout": g.time_ore1_stockout.mean(),
        "surge_share": g.surge_share.mean(),
        "surge_mine_rate_ratio": g.surge_mine_rate_ratio.mean(),
        "surge_share_above_1p5x": g.surge_share_above_1p5x.mean(),
        "recovery_loss_musd_per_yr": g.recovery_loss_musd_per_yr.mean(),
        "feed_sulphide_fraction": g.feed_sulphide_fraction.mean(),
    }).reset_index().sort_values(["stage", "x", "y_over_x"], kind="stable")
    summ.to_csv(out / "mine_response_summary.csv", index=False)
    write_markdown(summ, out / "mine_response_summary.md")

    print("\nNaCN per tonne against the contingency dose line (all runs):")
    for stage in (1, 2):
        d = df[df.stage == stage]
        lo, hi = dose_line(cfg, stage)
        res = d.nacn_kgpt - (lo + (hi - lo) * d.feed_sulphide_fraction)
        r2 = np.corrcoef(d.nacn_cost_musd_per_yr, d.throughput_tpd)[0, 1] ** 2
        print(f"  Stage {stage}: NaCN - ({lo:g} + {hi - lo:g} s) from {res.min():+.3f} to {res.max():+.3f} kg/t; "
              f"throughput explains {r2:.1%} of the variance of the NaCN cost per year")
    show = summ[summ.x.isin([cfg.drs.stage1.target_stock, cfg.drs.stage2.target_stock])
                & summ.y_over_x.isin([0.0, 0.25, 0.75])]
    print("\nBase X, Y/X = 0, 25% and 75%:")
    print(show[["stage", "x", "y_over_x", "variant", "throughput_tpd", "nacn_kgpt", "nacn_cost_musd_per_yr",
                "p_campaign_ore2_stockout", "ore2_stockout_days_p50", "recovery_loss_musd_per_yr"]]
          .round(3).to_string(index=False))
    print(f"\nOutputs in {out.resolve()}")
    return df
