"""Figures of the plan comparison (python -m sgs_drs plan-compare). Same style as plots.py."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .plots import INK, INK2, NEUTRAL, OUTSIDE, OXIDE, SERIES, SULPHIDE, _save
from .ref04_plan import (FIG19A_SULPHIDE_KT, FIG19A_TOTAL_KT, FIG19B_KGPT, N_COLS, N_PERIODS, N_ROWS, depth_of_level,
                         fig15_contact_level, synthetic_contact_depth)

PLAN_COLOR = {"fronts": SERIES[1], "ref04": SERIES[0], "legacy": SERIES[2]}
PLAN_LABEL = {"fronts": "two fronts (model contact, Fig. 19a shares)", "ref04": "reconstruction (Fig. 18b)",
              "legacy": "legacy plan (nominal periods)"}
MAIN = "zone"                      # default routing of the per-plan panels; run_plan_compare passes the model's


def _plans(df: pd.DataFrame) -> list[str]:
    return [p for p in PLAN_COLOR if p in set(df.plan)]


REF_COLOR = "#bdbdbd"


def _level_axis(ax, datum: float) -> None:
    """Right-hand axis with Level (m) = datum - depth (the same coordinate, relabelled)."""
    sec = ax.secondary_yaxis("right", functions=(lambda z: datum - z, lambda lv: datum - lv))
    sec.set_ylabel("Level (m, assumed datum)")


def _contacts(ax, setup, x0: float, x1: float, datum: float, label: bool = True) -> None:
    x = np.linspace(x0, x1, 600)
    g = setup.cfg.geology
    wt = synthetic_contact_depth(x, g)
    ax.plot(x, wt, color=SULPHIDE, lw=1.6, label=f"model contact ({g.contact}, shift {g.contact_shift:+.0f} m)"
            if label else None)
    ax.plot(x, wt + g.supergene_thickness, color=SULPHIDE, lw=1.0, ls=":",
            label="base of the supergene band" if label else None)
    ax.plot(x, depth_of_level(fig15_contact_level(x), datum), color=INK, lw=1.4, ls="--",
            label="Ref04 Fig. 15 contact (digitized)" if label else None)


def plot_placements(setup, variants, path: Path) -> Path:
    """Whole section with the three panel placements, then each placement cell by cell."""
    grid, truth = setup.grid, setup.truth
    c = grid.cfg
    dx = c.node_spacing
    datum = setup.cfg.ref04_plan.level_datum
    pls = [v for v in variants if v.plan is not None and v.name in ("ref04", "ref04 above", "ref04 below",
                                                                    "ref04 crossing")]
    pls.sort(key=lambda v: v.plan.placement.k0)
    fig = plt.figure(figsize=(13, 4.2 + 4.0 * len(pls)))
    gs = fig.add_gridspec(1 + len(pls), 1, height_ratios=[1.0] + [1.15] * len(pls), hspace=0.35)
    ax = fig.add_subplot(gs[0])
    facies = np.where(truth.vein, truth.is_sulphide.astype(float), np.nan)
    cmap = matplotlib_cmap()
    ax.imshow(grid.to_image(facies), extent=(0, c.length, c.depth, 0), cmap=cmap, vmin=0, vmax=1,
              interpolation="nearest", aspect="auto")
    _contacts(ax, setup, 0, c.length, datum)
    for v in pls:
        p = v.plan.placement
        (x0, x1), (z0, z1) = p.x_range, p.depth_range
        main = v.name == "ref04"
        ax.add_patch(mpatches.Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, ec=INK, lw=2.2 if main else 1.0,
                                        ls="-" if main else (0, (4, 2))))
        ax.text(x1 + 6, (z0 + z1) / 2, f"{p.name}{' (main)' if main else ''}", va="center", fontsize=8)
    ax.set_xlim(0, c.length)
    ax.set_ylim(c.depth, 0)
    ax.set_xlabel("North = along strike (m)")
    ax.set_ylabel("Depth below grid top (m)")
    _level_axis(ax, datum)
    ax.grid(False)
    ax.set_title("Ore type (light blue: Ore 2 oxide, light orange: Ore 1 sulphide, grey: outside the "
                 "vein), contacts and the Fig. 18b panel placements", loc="left")
    ax.legend(loc="lower left", ncol=3, fontsize=7.5)

    for j, v in enumerate(pls):
        p = v.plan.placement
        u = v.plan.units
        pu = u[u.source == "panel"].set_index(["row", "col"])
        ax = fig.add_subplot(gs[1 + j])
        (x0, x1), (z0, z1) = p.x_range, p.depth_range
        ax.imshow(grid.to_image(facies), extent=(0, c.length, c.depth, 0), cmap=cmap, vmin=0, vmax=1,
                  interpolation="nearest", aspect="auto")
        _contacts(ax, setup, x0 - 40, x1 + 40, datum, label=False)
        for r in range(N_ROWS):
            k_lo, k_hi = p.row_nodes(r)
            for col in range(N_COLS):
                i_lo, i_hi = p.col_nodes(col)
                cell = pu.loc[(r + 1, col + 1)]
                rect = (i_lo * dx, k_lo * dx, (i_hi - i_lo) * dx, (k_hi - k_lo) * dx)
                drift = cell.kind == "drift"
                if not cell.mined:
                    face, hatch = "white", "xxx"                  # stope below cutoff, left in place
                elif cell.n_ore_nodes == 0:
                    face, hatch = NEUTRAL, None                   # drift excavated as waste
                elif cell.n_ore_nodes < cell.n_nodes:
                    face, hatch = "none", "///"                   # part ore (cell rule)
                else:
                    face, hatch = "none", None
                ax.add_patch(mpatches.Rectangle(rect[:2], rect[2], rect[3], fc=face, ec=INK, lw=0.5, hatch=hatch,
                                                alpha=0.85 if face not in ("none",) else 1.0))
                if cell.is_access:
                    ax.add_patch(mpatches.Rectangle(rect[:2], rect[2], rect[3], fc="#ffe94d", ec=INK, lw=1.0, alpha=0.9))
                if cell.ref_w:
                    txt = f"W>{int(cell.period)}" if cell.period > 0 else ("W" if cell.period == 0 else "W, -")
                    style = "italic"
                else:
                    txt, style = f"{int(cell.ref_period)}", "normal"
                ax.text(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2, txt, ha="center", va="center",
                        fontsize=6.5 if drift else 8, style=style, color=INK)
        ax.set_xlim(x0 - 40, x1 + 40)
        ax.set_ylim(z1 + 24, z0 - 24)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xlabel("North (m)")
        ax.set_ylabel("Depth (m)")
        _level_axis(ax, datum)
        key = ("\nNumbers: published period. W>n: printed W, synthetic ore, inferred period n. Yellow: access. "
               "Grey: drift below cutoff (waste).\nx-hatch: stope left in place. /-hatch: part ore." if j == 0 else "")
        ax.set_title(f"{p.name} contact{' (main)' if v.name == 'ref04' else ''}: Levels {p.level_range[0]:.0f}-"
                     f"{p.level_range[1]:.0f}, North {x0:.0f}-{x1:.0f} m{key}", loc="left", fontsize=8)
    return _save(fig, path)


def matplotlib_cmap():
    from matplotlib.colors import ListedColormap
    cm = ListedColormap(["#cfe3f7", "#fbd5c0"])
    cm.set_bad(OUTSIDE)
    return cm


def plot_fig19_feed(feed: pd.DataFrame, path: Path) -> Path:
    """Planned ore per period vs Ref04 Fig. 19a (total and sulphide), zone and threshold routing."""
    per = np.arange(1, N_PERIODS + 1)
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.5), sharex=True)
    for ax, (col, ref, title) in zip(axes, (("ore_t", FIG19A_TOTAL_KT, "Total ore per period"),
                                            ("ore1_t", FIG19A_SULPHIDE_KT, "Ore 1 (sulphide / high-demand) per period"))):
        ax.bar(per, ref, color=REF_COLOR, width=0.8, label="Ref04 Fig. 19a (read off, +-1 kt)")
        for plan in _plans(feed):
            f = feed[(feed.plan == plan) & (feed.routing == "zone") & (feed.period <= N_PERIODS)]
            f = f.groupby("period")[col].median()
            lab = PLAN_LABEL[plan]
            ax.plot(f.index, f.values / 1e3, color=PLAN_COLOR[plan], marker="o", ms=3, lw=1.6,
                    label=f"{lab}, zone routing")
            if col == "ore1_t":
                t = feed[(feed.plan == plan) & (feed.routing == "threshold") & (feed.period <= N_PERIODS)]
                q = t.groupby("period")[col].quantile([0.1, 0.5, 0.9]).unstack() / 1e3
                ax.fill_between(q.index, q[0.1], q[0.9], color=PLAN_COLOR[plan], alpha=0.15, lw=0)
                ax.plot(q.index, q[0.5], color=PLAN_COLOR[plan], ls="--", lw=1.2,
                        label=f"{lab}, threshold routing (median, P10-P90 over realizations)")
        ax.axvline(26.5, color=INK2, lw=0.8, ls=":")
        ax.text(26.7, ax.get_ylim()[1] * 0.95, "Stage 2 (C/D)", fontsize=8, color=INK2, va="top")
        ax.set_ylabel("kt")
        ax.set_title(title, loc="left")
        ax.legend(loc="upper left", fontsize=7.5)
    axes[1].set_xlabel("Planned period (30 days)")
    axes[1].set_xticks(np.arange(1, 51, 2))
    fig.suptitle("Planned feed vs Ref04 Fig. 19a (period tonnage: nameplate plan; the two-front plan takes "
                 "Fig. 19a's sulphide share of it)", x=0.01, ha="left", fontsize=10)
    return _save(fig, path)


def plot_fig19b(feed: pd.DataFrame, monthly: pd.DataFrame, path: Path, nacn_dose: str = "mode",
                routing: str = MAIN) -> Path:
    """(a) tonnage-weighted SGS NaCN of the planned ore per period, P10/P50/P90 over
    realizations (Fig. 19b); (b) the plant's mode-based dose per elapsed period."""
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    ax = axes[0]
    for plan in _plans(feed):
        f = feed[(feed.plan == plan) & (feed.routing == routing) & (feed.period <= N_PERIODS)]
        q = f.groupby("period").nacn_kgpt.quantile([0.1, 0.5, 0.9]).unstack()
        ax.plot(q.index, q[0.5], color=PLAN_COLOR[plan], lw=1.6, label=f"{plan}: median")
        ax.plot(q.index, q[0.1], color=PLAN_COLOR[plan], lw=0.9, ls="--", label=f"{plan}: P10 / P90")
        ax.plot(q.index, q[0.9], color=PLAN_COLOR[plan], lw=0.9, ls="--")
    per = np.arange(1, N_PERIODS + 1)
    ax.fill_between(per, FIG19B_KGPT[0.1], FIG19B_KGPT[0.9], color=REF_COLOR, alpha=0.45, lw=0,
                    label="Ref04 Fig. 19b: P10-P90 (digitized)")
    ax.plot(per, FIG19B_KGPT[0.5], color=INK, lw=1.6, label="Ref04 Fig. 19b: median")
    ax.set_ylabel("kg/t")
    ax.set_title("(a) NaCN demand of the planned ore (SGS, tonnage-weighted), by planned period", loc="left")
    ax.legend(fontsize=7.5, ncol=2)
    ax = axes[1]
    for plan in _plans(monthly):
        for yx, ls in ((0.0, "-"), (0.75, "--")):
            m = monthly[(monthly.plan == plan) & (monthly.routing == routing) &
                        np.isclose(monthly.stage2_y_over_x, yx)]
            g = m.groupby("period").apply(lambda d: d.nacn_kg.sum() / d.milled_t.sum())
            ax.plot(g.index, g.values, color=PLAN_COLOR[plan], ls=ls, lw=1.3,
                    label=f"{plan}, Stage 2 Y/X {yx:.0%}")
    ax.axvline(26.5, color=INK2, lw=0.8, ls=":")
    ax.set_ylabel("kg/t")
    ax.set_xlabel("Period (planned in a, elapsed in b)")
    src = "the operating modes (Tables 4-5)" if nacn_dose == "mode" else "the SGS block values of the feed"
    ax.set_title(f"(b) Plant dose from {src}, pooled over realizations, by elapsed period", loc="left")
    ax.legend(fontsize=7.5, ncol=2)
    return _save(fig, path)


def plot_monthly_chain(monthly: pd.DataFrame, path: Path, routing: str = MAIN) -> Path:
    """Chain from feed to cost by elapsed period (mean over realizations, one routing)."""
    rows = [("arrivals_ore1_t", "Ore 1 (sulphide) mined, t"), ("closing_ore2_t", "Ore 2 (oxide) pile at period end, t"),
            ("contingency_days", "Contingency days"), ("surge_days", "Mine surge days"),
            ("nacn_cost_musd_per_yr", "NaCN cost, M$/yr (annualized)")]
    fig, axes = plt.subplots(len(rows), 1, figsize=(12, 2.3 * len(rows)), sharex=True)
    for ax, (col, title) in zip(axes, rows):
        for plan in _plans(monthly):
            for yx, ls in ((0.0, "-"), (0.75, "--")):
                m = monthly[(monthly.plan == plan) & (monthly.routing == routing) &
                            np.isclose(monthly.stage2_y_over_x, yx)]
                g = m.groupby("period")[col].mean()
                ax.plot(g.index, g.values, color=PLAN_COLOR[plan], ls=ls, lw=1.3, label=f"{plan}, Stage 2 Y/X {yx:.0%}")
        ax.axvline(26.5, color=INK2, lw=0.8, ls=":")
        ax.set_title(title, loc="left")
    axes[0].legend(fontsize=7.5, ncol=4)
    axes[-1].set_xlabel("Elapsed period (30 days); Stage 1 at X = 5,000 t, Y/X = 0% in every run")
    return _save(fig, path)


def plot_traces(traces: dict, stage2_start: float, path: Path, routing: str = MAIN) -> Path:
    """Pile levels of realization 0 (one routing) per plan, Y/X 0% vs 75%."""
    keys = [(p, routing) for p in PLAN_COLOR if (p, routing) in traces]
    fig, axes = plt.subplots(len(keys), 2, figsize=(13, 3.2 * len(keys)), sharex=True, sharey=True, squeeze=False)
    for i, key in enumerate(keys):
        for j, yx in enumerate(sorted(traces[key])):
            tr = traces[key][yx]
            t = np.array([x[0] for x in tr])
            o1 = np.array([x[3] for x in tr])
            o2 = np.array([x[4] for x in tr])
            ax = axes[i, j]
            ax.plot(t, o1, color=SULPHIDE, lw=0.9, label="Ore 1 (sulphide) pile")
            ax.plot(t, o2, color=OXIDE, lw=0.9, label="Ore 2 (oxide) pile")
            ax.axvline(stage2_start, color=INK2, lw=0.8, ls=":")
            ax.set_title(f"{key[0]}, Stage 2 Y/X {yx:.0%} (realization 0, {routing} routing)", loc="left")
            ax.set_ylabel("t")
    axes[0, 0].legend(fontsize=7.5)
    for ax in axes[-1]:
        ax.set_xlabel("Day")
    return _save(fig, path)
