"""Command-line entry point.

Two models (config.MODELS), picked with --model on every command except benchmark:
    contact    (B, default) ore type by location relative to the Ref04 Fig. 15 contact,
               two-front plan, SGS by domain, Table 2 sample split, no surge or pad cap
    threshold  (A) ore type from the simulated NaCN >= 2.4 kg/t, high/low-NaCN patches,
               one staggered plan, one SGS domain, surge capped at 2x and pad at 2X

    python -m sgs_drs demo                 # 3 realizations, full policy sweep (about 2 minutes)
    python -m sgs_drs full                 # 100 realizations (cfg.sgs.n_realizations), cached after the first run
    python -m sgs_drs full -n 20           # any other number of realizations
    python -m sgs_drs single --yx 0.75     # one realization, one policy, prints KPIs and a trace plot
    python -m sgs_drs optimize             # Bayesian optimisation of Y/X per stage (20 realizations)
    python -m sgs_drs plan-compare         # two-front, legacy and Ref04 Fig. 18b plans, paired runs (3 realizations)
    python -m sgs_drs plan-compare -n 100  # the same on 100 realizations
    python -m sgs_drs paper-compare -n 3  # isolate Table 2 sampling and uncapped surge changes
    python -m sgs_drs paper-compare --plots-only  # redraw its figures from the saved tables
    python -m sgs_drs demo --nacn mode     # any command: charge the Table 5 mode doses instead of the
                                           # SGS block NaCN of the feed
    python -m sgs_drs full --model threshold   # any command: run model A instead of model B

Outputs go to output/<command>-<model>-<dose>/ (e.g. output/full-contact-block/): figures
(PNG), tables (CSV and markdown) and validation.json; the benchmark, which does not depend on
the model or the dose, goes to output/benchmark/. SGS realizations are cached per model in
output/sgs_realizations/<model>/ and reused by later runs. Only the main run (contact, block)
updates the tracked results/ folder.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from . import plots, report
from .config import DEFAULT_MODEL, MODELS, ProjectConfig, model_config
from .pipeline import (build_setup, parcels_for, plan_mine, policy_grid, realizations_path, run_experiment,
                       run_policy, run_sgs)


def export_results(out: Path, dest: Path) -> None:
    """Copy the figures and summary tables of a run into ``dest`` (tracked in git for the report)."""
    import shutil

    (dest / "figures").mkdir(parents=True, exist_ok=True)
    for f in sorted((out / "figures").glob("*.png")):
        shutil.copy2(f, dest / "figures" / f.name)
    for name in ("policy_summary.csv", "policy_summary.md", "nacn_savings.csv", "nacn_savings.md",
                 "nacn_dose_line.csv", "nacn_dose_line.md", "validation.json", "hard_data.csv", "kpi_runs.csv"):
        if (out / name).exists():
            shutil.copy2(out / name, dest / name)
    print(f"Exported figures and tables to {dest.resolve()}")


def run_all(cfg: ProjectConfig, n: int, out: Path) -> None:
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    fig = out / "figures"
    print("Building synthetic orebody, hard data, declustering, normal scores, mine plan...")
    setup = build_setup(cfg)
    setup.hard.to_csv(out / "hard_data.csv", index=False)
    plots.plot_hard_data(setup, fig / "01_hard_data.png")
    plots.plot_declustering(setup, fig / "02_declustering.png")
    plots.plot_histograms(setup, fig / "03_histograms.png")
    plots.plot_variograms(setup, fig / "04_variograms.png")
    plots.plot_execution_graph(fig / "00_drs_execution_graph.png")
    plots.plot_grade_model(setup, fig / "14_grade_model.png")
    plots.plot_grade_tonnage(setup, fig / "15_grade_tonnage.png")

    reals = run_sgs(cfg, n)
    plan_mine(setup, reals)                     # E-type plan only if cfg.mine.blend_plan (off: Ref04's stagger)
    plots.plot_sgs_maps(setup, reals, fig / "05_sgs_maps.png")
    plots.plot_realizations(setup, reals, fig / "05b_truth_vs_realizations.png")
    plots.plot_sgs_summary(setup, reals, fig / "16_sgs_uncertainty.png")
    plots.plot_samples_3d(setup, reals[0], fig / "17_samples_3d.png")
    plots.plot_cross_section(setup, reals[0], fig / "18_cross_section.png")
    plots.plot_sgs_views(setup, reals[0], fig / "19_sgs_views.png")
    plots.plot_histogram_reproduction(setup, reals, fig / "06_histogram_reproduction.png")
    plots.plot_feed_profile(setup, reals, parcels_for, fig / "07_feed_profile.png")
    val = report.sgs_validation(setup, reals)
    (out / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(f"SGS validation: hard data error {val['hard_data_max_abs_error_kgpt']:.2e} kg/t, "
          f"KS mean {val['ks_mean']:.3f}, chi-square median {val['chi2_median']:.2f} "
          f"(p = {val['chi2_p_median']:.2f}), realization mean {val['realization_mean_avg']:.2f} kg/t")
    if val["hard_data_max_abs_error_kgpt"] > 1e-3:
        raise RuntimeError("The realizations do not honour the hard data: the SGS cache "
                           f"{realizations_path(cfg)} is stale. Delete it and rerun.")

    df = run_experiment(cfg, n)
    df.to_csv(out / "kpi_runs.csv", index=False)
    stage_days = {1: cfg.drs.stage2_start_day, 2: cfg.drs.horizon_days - cfg.drs.stage2_start_day}
    short = int((df.days < df.stage.map(stage_days) - 1e-6).sum())
    if short:
        print(f"WARNING: the mine plan ran out of ore before the end of the stage in {short} of "
              f"{len(df)} stage runs; those stages are shorter, so their KPIs are not comparable.")
    summ = report.policy_summary(df)
    summ.to_csv(out / "policy_summary.csv", index=False)
    report.write_markdown(summ, out / "policy_summary.md")
    sav = report.savings_table(df)
    sav.to_csv(out / "nacn_savings.csv", index=False)
    report.write_markdown(sav, out / "nacn_savings.md")
    line = report.nacn_dose_line(df, cfg.drs)
    line.to_csv(out / "nacn_dose_line.csv", index=False)
    report.write_markdown(line, out / "nacn_dose_line.md")
    for stage in (1, 2):
        plots.plot_kpi_vs_policy(df, stage, fig / f"08_stage{stage}_kpis.png", cfg.drs.nacn_dose)
    plots.plot_tradeoff(df, 1, fig / "09_tradeoff.png")
    plots.plot_costs(df, 1, fig / "10_costs.png")
    plots.plot_mode_shares(df, 1, fig / "11_mode_shares.png")
    if n >= 5:
        plots.plot_convergence(df, 1, 0.75, fig / "13_convergence.png")

    policy = next(p for p in policy_grid(cfg) if p["x_level"] == 1 and np.isclose(p["y_over_x"], 0.75))
    result, _ = run_policy(setup, parcels_for(setup, reals[0].astype(float)), policy, record_trace=True)
    plots.plot_trace(result.trace, cfg.drs.stage2_start_day, fig / "12_trace.png")
    plots.save_mining_project_plots(result.trace, fig)
    plots.plot_mining_progress(setup, reals[0], result.parcel_start, fig / "20_mining_progress.png",
                               stage2_day=cfg.drs.stage2_start_day)

    base = summ[np.isclose(summ.y_over_x, 0.75) & summ.x.isin([cfg.drs.stage1.target_stock, cfg.drs.stage2.target_stock])]
    print("\nBase targets, Y/X = 75%:")
    print(base[["stage", "x", "throughput_tpd_mean", "nacn_kgpt_mean", "ore2_stockout_days_p50",
                "p_campaign_ore2_stockout_mean", "nacn_cost_musd_per_yr_mean"]].round(3).to_string(index=False))
    for r in line.itertuples():
        print(f"Stage {r.stage}: NaCN per tonne lies {r.runs_from_line_min_kgpt:+.3f} to {r.runs_from_line_max_kgpt:+.3f} "
              f"kg/t from the line {r.line_kgpt_at_s0:g} + {r.line_kgpt_at_s1 - r.line_kgpt_at_s0:g} s; throughput "
              f"explains {r.r2_nacn_cost_vs_throughput:.1%} of the variance of the yearly NaCN cost")
    print(f"\nDone in {time.time() - t0:.0f} s. Outputs in {out.resolve()}")


def run_single(cfg: ProjectConfig, realization: int, yx: float, out: Path) -> None:
    setup = build_setup(cfg)
    reals = run_sgs(cfg, realization + 1)
    plan_mine(setup, reals)
    policy = {"x_level": 1, "x1": cfg.drs.stage1.target_stock, "x2": cfg.drs.stage2.target_stock, "y_over_x": yx}
    result, kpis = run_policy(setup, parcels_for(setup, reals[realization].astype(float)), policy, record_trace=True)
    for k in kpis:
        print(f"\nStage {k['stage']}:")
        for key, v in k.items():
            print(f"  {key:32s} {v:,.4g}" if isinstance(v, (int, float)) else f"  {key:32s} {v}")
    path = plots.plot_trace(result.trace, cfg.drs.stage2_start_day, out / "figures" / "trace.png")
    print(f"\nTrace plot: {path.resolve()}")


def run_optimize(cfg: ProjectConfig, n_real: int, out: Path, export: bool = False) -> None:
    """Bayesian optimisation of Y/X for each stage at the base stockpile targets."""
    from .optimize import OptimizerSettings, optimize_trigger, save_results

    out.mkdir(parents=True, exist_ok=True)
    setup = build_setup(cfg)
    reals = run_sgs(cfg, n_real)
    plan_mine(setup, reals)
    parcels = [parcels_for(setup, r.astype(float)) for r in reals]
    settings = OptimizerSettings(n_realizations=n_real)
    results = []
    for stage in (1, 2):
        print(f"Optimising Y/X for stage {stage} on {n_real} realizations...")
        results.append(optimize_trigger(cfg, parcels, stage, settings))
    save_results(results, out)
    plots.plot_optimization(results, out / "figures" / "21_optimization.png")
    for r in results:
        b = r["best"]
        print(f"Stage {r['stage']}: best Y/X = {b['y_over_x']:.1%}, throughput {b['throughput_tpd']:.0f} t/d, "
              f"P(campaign stockout) {b['p_campaign_ore2_stockout']:.1%}, stockout days {b['ore2_stockout_days']:.1f}")
    if export and n_real >= 20:
        import shutil
        Path("results/figures").mkdir(parents=True, exist_ok=True)
        shutil.copy2(out / "figures" / "21_optimization.png", Path("results/figures/21_optimization.png"))
        shutil.copy2(out / "optimization_samples.csv", Path("results/optimization_samples.csv"))


def run_benchmark_cmd(cfg: ProjectConfig, out: Path) -> None:
    """Time the expanding Cholesky factor against refactorising at every step."""
    from .benchmark import run_benchmark

    out.mkdir(parents=True, exist_ok=True)
    print("Cholesky benchmark (refactorising is timed up to 1,200 points, then extrapolated)...")
    df = run_benchmark(cfg)
    df.to_csv(out / "cholesky_benchmark.csv", index=False)
    plots.plot_cholesky_benchmark(df, out / "figures" / "22_cholesky_benchmark.png")
    Path("results/figures").mkdir(parents=True, exist_ok=True)
    df.to_csv(Path("results/cholesky_benchmark.csv"), index=False)
    plots.plot_cholesky_benchmark(df, Path("results/figures/22_cholesky_benchmark.png"))
    print(df.round(4).to_string(index=False))


def run_folder(cmd: str, cfg: ProjectConfig) -> str:
    """Output folder of a run: <command>-<model>-<dose>; the benchmark depends on neither."""
    return cmd if cmd == "benchmark" else f"{cmd}-{cfg.model}-{cfg.drs.nacn_dose}"


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m sgs_drs", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="small run: 3 realizations")
    f = sub.add_parser("full", help="full run")
    f.add_argument("-n", "--realizations", type=int, default=None)
    o = sub.add_parser("optimize", help="Bayesian optimisation of Y/X per stage")
    o.add_argument("-n", "--realizations", type=int, default=20)
    sub.add_parser("benchmark", help="time the expanding Cholesky factor against refactorising")
    pc = sub.add_parser("plan-compare", help="paired runs: legacy plan vs the Ref04 Fig. 18b reconstruction")
    pc.add_argument("-n", "--realizations", type=int, default=3)
    pc.add_argument("--no-sensitivity", action="store_true", help="only the legacy plan and the main reconstruction")
    paper = sub.add_parser("paper-compare", help="compare unstratified/Table 2 sampling and capped/uncapped surge")
    paper.add_argument("-n", "--realizations", type=int, default=3)
    paper.add_argument("--plots-only", action="store_true",
                       help="redraw the figures from the tables already in output/paper-compare-<model>-<dose>/")
    s = sub.add_parser("single", help="one realization and policy")
    s.add_argument("--realization", type=int, default=0)
    s.add_argument("--yx", type=float, default=0.75)
    for p in (f, sub.choices["demo"], s, o, pc, paper):
        p.add_argument("--model", choices=tuple(MODELS), default=DEFAULT_MODEL,
                       help=f"model preset (config.MODELS, default {DEFAULT_MODEL}): 'contact' = ore type by "
                            "location (B), 'threshold' = ore type from the SGS NaCN >= 2.4 kg/t (A)")
        p.add_argument("--workers", type=int, default=0, help="worker processes (0 = all cores minus one)")
    for p in (f, sub.choices["demo"], s, o, pc, paper):
        p.add_argument("--nacn", choices=("mode", "block"), default=None,
                       help="NaCN dose charged to the feed: the SGS block values of the ore fed (default) "
                            "or the Ref04 Table 5 mode doses")
    args = ap.parse_args()

    cfg = model_config(getattr(args, "model", None) or DEFAULT_MODEL)
    cfg.experiment.n_workers = getattr(args, "workers", 0)
    default_dose = cfg.drs.nacn_dose
    cfg.drs.nacn_dose = getattr(args, "nacn", None) or default_dose
    out = Path(cfg.output_dir) / run_folder(args.cmd, cfg)
    main_run = cfg.model == DEFAULT_MODEL and cfg.drs.nacn_dose == default_dose   # feeds results/
    if args.cmd == "demo":
        run_all(cfg, 3, out)
    elif args.cmd == "optimize":
        run_optimize(cfg, args.realizations, out, export=main_run)
    elif args.cmd == "benchmark":
        run_benchmark_cmd(cfg, out)
    elif args.cmd == "plan-compare":
        from .plan_compare import run_plan_compare
        run_plan_compare(cfg, args.realizations, out, sensitivity=not args.no_sensitivity)
    elif args.cmd == "paper-compare":
        if args.plots_only:
            from .paper_plots import plot_paper_compare
            for path in plot_paper_compare(out):
                print(f"Figure: {path}")
        else:
            from .paper_compare import run_paper_compare
            run_paper_compare(cfg, args.realizations, out)
    elif args.cmd == "full":
        n = args.realizations or cfg.sgs.n_realizations
        run_all(cfg, n, out)
        if n == cfg.sgs.n_realizations and main_run:
            export_results(out, Path("results"))
    else:
        out.mkdir(parents=True, exist_ok=True)
        run_single(cfg, args.realization, args.yx, out)


if __name__ == "__main__":
    main()
