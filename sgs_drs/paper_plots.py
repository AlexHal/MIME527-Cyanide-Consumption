"""Figures of the sampling and surge-cap comparison (python -m sgs_drs paper-compare). Same style as plots.py."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .plots import INK, INK2, SERIES, _save

# Two series per figure (validated pair: CVD dE 27, normal-vision dE 34). Values are printed on the bars.
COL_A, COL_B = SERIES[6], SERIES[2]
YX_COLOR = {0.0: COL_A, 0.75: COL_B}
SAMPLING_COLOR = {"previous": COL_A, "table2": COL_B}

SCENARIOS = ("previous_capped", "previous_uncapped", "table2_capped", "table2_uncapped")
REF04_TABLE7_X8 = {0.0: (2590.0, 2.35), 0.75: (2488.0, 2.09)}        # Ref04 Table 7, X = 8,000 t: t/d, kg/t
REF04_TABLE2 = {"oxide": (143, 1.61, 0.84), "sulphide": (195, 3.22, 1.08)}  # Ref04 Table 2: N, mean, SD (kg/t)


def _scenario_label(name: str, sampling: pd.DataFrame | None) -> str:
    samp, cap = name.split("_")
    n_ox = None
    if sampling is not None:
        row = sampling[(sampling.sampling == samp) & (sampling.ore_type == "oxide")]
        n_ox = int(row["count"].iloc[0]) if len(row) else None
    first = f"{n_ox} oxide samples" if n_ox is not None else ("previous sampling" if samp == "previous" else
                                                             "Table 2 sampling")
    second = "2x surge, 2X pad" if cap == "capped" else "no surge/pad cap"
    return f"{first}\n{second}"


def _bar_labels(ax, bars, fmt: str) -> None:
    for b in bars:
        h = b.get_height()
        if np.isfinite(h):
            ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom", fontsize=6.5, color=INK, zorder=5,
                        bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.8))


def plot_paper_compare_stage2(runs: pd.DataFrame, sampling: pd.DataFrame | None, path: Path,
                              nacn_dose: str = "block") -> Path:
    """Stage 2 KPIs (X = 8 kt) for the four sampling x surge-cap scenarios, Y/X = 0% and 75%."""
    s2 = runs[runs.stage == 2].copy()
    s2["yx"] = s2.stage2_y_over_x.round(2)
    scen = [s for s in SCENARIOS if s in set(s2.plan)]
    n_real = s2.realization.nunique()
    panels = [
        ("throughput_tpd", "(a) Throughput (t/d)", 1.0, "{:,.0f}", 0),
        ("nacn_kgpt", f"(b) NaCN charged (kg/t, {'SGS block values' if nacn_dose == 'block' else 'Table 5 mode doses'})",
         1.0, "{:.2f}", 1),
        ("time_ore2_stockout", "(c) Ore 2 (oxide) stockout (% of stage)", 100.0, "{:.1f}", None),
        ("time_ore1_stockout", "(d) Ore 1 (sulphide) stockout (% of stage)", 100.0, "{:.1f}", None),
        ("surge_days", "(e) Mine surge days", 1.0, "{:.0f}", None),
        ("piles_t_day1500", "(f) Ore on the stockpiles at day 1,500 (kt)", 1e-3, "{:.0f}", None),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2))
    x = np.arange(len(scen))
    w = 0.38
    rng = np.random.default_rng(0)
    for ax, (col, title, scale, fmt, ref_idx) in zip(axes.flat, panels):
        for k, (yx, color) in enumerate(YX_COLOR.items()):
            g = s2[np.isclose(s2.yx, yx)]
            mean = [g[g.plan == s][col].mean() * scale for s in scen]
            xpos = x + (k - 0.5) * (w + 0.02)
            bars = ax.bar(xpos, mean, width=w, color=color, zorder=2)
            _bar_labels(ax, bars, fmt)
            if n_real > 1:
                for i, s in enumerate(scen):
                    v = g[g.plan == s][col].to_numpy() * scale
                    jit = rng.uniform(-w / 4, w / 4, len(v))
                    ax.scatter(xpos[i] + jit, v, s=6, color=INK, alpha=0.35, lw=0, zorder=3)
            if ref_idx is not None:
                ref = REF04_TABLE7_X8[yx][ref_idx]
                ax.axhline(ref, color=color, lw=1.2, ls="--", zorder=1)
        if ref_idx is not None:
            refs = ", ".join(f"{fmt.format(v[ref_idx])} at {yx:.0%}" for yx, v in REF04_TABLE7_X8.items())
            title = f"{title}\nRef04 Table 7 (dashed): {refs}"
        ax.set_title(title, loc="left")
        ax.set_xticks(x, [_scenario_label(s, sampling) for s in scen], fontsize=7.5)
        ax.grid(axis="x", visible=False)
        top = ax.get_ylim()[1]
        ax.set_ylim(0, top * 1.08 if top > 0 else 1)
    handles = [mpatches.Patch(color=c, label=f"Stage 2 Y/X = {yx:.0%} (bar = mean)") for yx, c in YX_COLOR.items()]
    if n_real > 1:
        handles.append(mlines.Line2D([], [], ls="", marker="o", ms=3, color=INK, alpha=0.5, label="one realization"))
    handles.append(mlines.Line2D([], [], color=INK2, lw=1.2, ls="--", label="Ref04 Table 7 (X = 8 kt), by Y/X"))
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), bbox_to_anchor=(0.5, 1.0), fontsize=8.5)
    fig.suptitle(f"Sampling and surge-cap comparison, Stage 2 (X = 8 kt), {n_real} realization(s); "
                 "Stage 1 runs at Y/X = 0 and both Stage 2 policies start from the same piles",
                 y=1.035, fontsize=10.5)
    fig.tight_layout()
    return _save(fig, path)


def plot_paper_compare_sampling(sampling: pd.DataFrame, path: Path) -> Path:
    """Sample counts and NaCN mean +- SD per ore type for both sample sets, against Ref04 Table 2."""
    ores = ["oxide", "sulphide"]
    sets = [s for s in SAMPLING_COLOR if s in set(sampling.sampling)]
    counts = sampling.pivot(index="sampling", columns="ore_type", values="count")
    label = {s: f"{'previous' if s == 'previous' else 'Table 2'} sampling ({counts.loc[s, 'oxide']} oxide / "
                f"{counts.loc[s, 'sulphide']} sulphide)" for s in sets}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(len(ores))
    w = 0.36
    for k, s in enumerate(sets):
        d = sampling[sampling.sampling == s].set_index("ore_type").reindex(ores)
        xpos = x + (k - 0.5) * (w + 0.02)
        b = axes[0].bar(xpos, d["count"], width=w, color=SAMPLING_COLOR[s], label=label[s], zorder=2)
        _bar_labels(axes[0], b, "{:.0f}")
        b = axes[1].bar(xpos, d.mean_kgpt, width=w, color=SAMPLING_COLOR[s], label=label[s], zorder=2)
        axes[1].errorbar(xpos, d.mean_kgpt, yerr=d.sd_kgpt, fmt="none", ecolor=INK2, elinewidth=1.0, capsize=3,
                         zorder=3)
        for xi, m, sd in zip(xpos, d.mean_kgpt, d.sd_kgpt):
            axes[1].annotate(f"{m:.2f}", (xi, m + sd), xytext=(0, 2), textcoords="offset points", ha="center",
                             va="bottom", fontsize=6.5, color=INK)
    for i, ore in enumerate(ores):
        n, m, sd = REF04_TABLE2[ore]
        for ax, v in ((axes[0], n), (axes[1], m)):
            ax.plot([i - w - 0.04, i + w + 0.04], [v, v], color=INK, lw=1.2, zorder=4)
            ax.annotate(f"Ref04 {v:g}", (i + w + 0.06, v), va="center", fontsize=7, color=INK)
    for ax, title, ylab in ((axes[0], "(a) Workface samples per ore type", "Samples"),
                            (axes[1], "(b) NaCN of the samples: mean (bar) and SD (whisker)", "NaCN (kg/t)")):
        ax.set_xticks(x, ["Ore 2 (oxide)", "Ore 1 (sulphide)"])
        ax.set_xlim(-0.75, len(ores) - 0.15)
        ax.set_title(title, loc="left")
        ax.set_ylabel(ylab)
        ax.grid(axis="x", visible=False)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.1)
    handles = [mpatches.Patch(color=SAMPLING_COLOR[s], label=label[s]) for s in sets]
    handles.append(mlines.Line2D([], [], color=INK, lw=1.2, label="Ref04 Table 2"))
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), bbox_to_anchor=(0.5, 1.04), fontsize=8.5)
    fig.tight_layout()
    return _save(fig, path)


def plot_paper_compare(out: Path, nacn_dose: str | None = None) -> list[Path]:
    """Draw both figures from the tables that run_paper_compare writes in ``out``."""
    runs = pd.read_csv(out / "runs.csv")
    sampling = pd.read_csv(out / "sampling.csv") if (out / "sampling.csv").exists() else None
    if nacn_dose is None:
        nacn_dose = "block"
        if (out / "settings.json").exists():
            manifest = json.loads((out / "settings.json").read_text(encoding="utf-8"))
            nacn_dose = next(iter(manifest.values()))["config"]["drs"]["nacn_dose"]
    paths = [plot_paper_compare_stage2(runs, sampling, out / "figures" / "paper_compare_stage2.png", nacn_dose)]
    if sampling is not None:
        paths.append(plot_paper_compare_sampling(sampling, out / "figures" / "paper_compare_sampling.png"))
    return paths
