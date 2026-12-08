"""Controlled comparison of the two documented Ref04 alignment changes.

The plan, contact, ore routing and dose accounting are held fixed. Each sampling scenario
has its own SGS realizations, reused for both surge assumptions. Stage 1 uses Y/X=0;
within each scenario the two Stage 2 policies fork from the same end-of-Stage-1 state.
"""

from __future__ import annotations

import copy
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .config import ProjectConfig
from .pipeline import build_setup, parcels_for, realizations_path, run_sgs
from .plan_compare import PairSettings, PlanVariant, pair_rows, run_pair
from .report import sgs_validation, write_markdown


def run_paper_compare(cfg: ProjectConfig, n: int, out: Path) -> pd.DataFrame:
    """Export per-run KPIs, summary, sample statistics, validation, exact settings and figures."""
    if n < 1:
        raise ValueError("realizations must be positive")
    out.mkdir(parents=True, exist_ok=True)
    settings = PairSettings()
    rows, samples, validations, manifest = [], [], {}, {}
    for stratified in (False, True):
        c = copy.deepcopy(cfg)
        c.hard_data.oxide_sample_fraction = 143 / 338 if stratified else None
        setup = build_setup(c)
        reals = run_sgs(c, n)
        sample_name = "table2" if stratified else "previous"
        setup.hard.to_csv(out / f"hard_data_{sample_name}.csv", index=False)
        validation = sgs_validation(setup, reals)
        if validation["hard_data_max_abs_error_kgpt"] > 1e-4:
            raise RuntimeError("SGS realizations do not honour the hard data")
        validations[sample_name] = validation
        for sulphide, group in setup.hard.groupby("is_sulphide"):
            samples.append({"sampling": sample_name, "ore_type": "sulphide" if sulphide else "oxide",
                            "count": len(group), "mean_kgpt": group.nacn.mean(), "sd_kgpt": group.nacn.std()})
        for capped in (True, False):
            c.drs.max_surge_factor = c.drs.stockpile_capacity_factor = 2.0 if capped else None
            label = f"{sample_name}_{'capped' if capped else 'uncapped'}"
            manifest[label] = {"config": asdict(c), "sgs_cache": str(realizations_path(c)),
                               "pair_settings": asdict(settings), "n_realizations": n}
            variant = PlanVariant(label, setup.fronts)
            for r, nacn in enumerate(reals):
                parcels = parcels_for(setup, nacn.astype(float))
                runs = run_pair(setup, parcels, settings)
                for model, result in runs.values():
                    mined = sum(t.ore_mined for t in result.stages.values())
                    processed = sum(t.processed.sum() for t in result.stages.values())
                    if abs(mined - processed - model.piles.sum()) > 1e-5:
                        raise RuntimeError(f"mass balance failed for {label}, realization {r}")
                    if abs(result.end_time - c.drs.horizon_days) > 1e-6:
                        raise RuntimeError(f"mine plan exhausted before horizon for {label}, realization {r}")
                kr, _ = pair_rows(setup, variant, c.mine.ore_routing, r, runs, settings)
                rows.extend(kr)
            print(f"  {label}: {n} paired runs complete", flush=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(out / "runs.csv", index=False)
    metrics = ["throughput_tpd", "nacn_kgpt", "nacn_mode_kgpt", "nacn_block_kgpt",
               "time_ore1_stockout", "time_ore2_stockout", "surge_days",
               "surge_mine_rate_ratio", "piles_t_day1500", "remaining_plan_t_day1500"]
    summary = frame.groupby(["plan", "stage", "stage2_y_over_x"], as_index=False)[metrics].mean()
    summary.to_csv(out / "summary.csv", index=False)
    write_markdown(summary, out / "summary.md")
    pd.DataFrame(samples).to_csv(out / "sampling.csv", index=False)
    (out / "validation.json").write_text(json.dumps(validations, indent=2), encoding="utf-8")
    (out / "settings.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    from .paper_plots import plot_paper_compare
    for path in plot_paper_compare(out, cfg.drs.nacn_dose):
        print(f"Figure: {path}")
    print(summary[summary.stage == 2][["plan", "stage2_y_over_x", "throughput_tpd", "nacn_kgpt"]]
          .round(3).to_string(index=False))
    return summary
