"""Report figures (matplotlib, PNG).

Colours: categorical hues in a fixed order (blue, orange, aqua, yellow, magenta, green),
cividis (dark blue to yellow) for simulated values, Oranges for probabilities, and grey for
neutral items. Maps blank out everything outside the vein outline. Axes and grids stay light
so the data marks carry the figure.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.cm  # noqa: E402
import matplotlib.colors  # noqa: E402
import matplotlib.lines  # noqa: E402
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .variogram import experimental_variogram  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
NEUTRAL = "#9c9c9c"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
OUTSIDE = "#f3f3f3"   # background for nodes outside the vein
OXIDE, SULPHIDE = SERIES[0], SERIES[1]

MODE_ORDER = [
    ("time_productive_regular", "Productive, regular", SERIES[0]),
    ("time_productive_surge", "Productive, mine surge", SERIES[2]),
    ("time_recuperative_regular", "Recuperative, regular", SERIES[6]),
    ("time_recuperative_surge", "Recuperative, mine surge", SERIES[4]),
    ("time_ore2_stockout", "Ore 2 stockout (all-sulphide feed)", SERIES[1]),
    ("time_ore1_stockout", "Ore 1 stockout (all-oxide feed)", SERIES[3]),
    ("time_shutdown", "Shutdown", NEUTRAL),
]


def _style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
        "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
        "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 1.6, "legend.frameon": False, "legend.fontsize": 8,
        "axes.prop_cycle": matplotlib.cycler(color=SERIES),
    })


_style()


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


VALUE_CMAP = plt.get_cmap("cividis").copy()       # dark blue -> yellow, perceptually uniform, CVD-safe
VALUE_CMAP.set_bad(OUTSIDE)
PROB_CMAP = plt.get_cmap("Oranges").copy()
PROB_CMAP.set_bad(OUTSIDE)


def _nanmean0(a: np.ndarray) -> np.ndarray:
    """Mean over realizations; NaN (outside the vein) without a warning."""
    with np.errstate(all="ignore"), __import__("warnings").catch_warnings():
        __import__("warnings").simplefilter("ignore", category=RuntimeWarning)
        return np.nanmean(a, axis=0)


def _vein_outline(ax, setup, color=INK, lw=1.3) -> None:
    """Draw the vein outline (dotted) on a long-section map."""
    grid = setup.grid
    c = grid.cfg
    xs = (np.arange(c.nx) + 0.5) * c.node_spacing
    zs = (np.arange(c.nz) + 0.5) * c.node_spacing
    img = grid.to_image(setup.truth.vein.astype(float))
    ax.contour(xs, zs, img, levels=[0.5], colors="white", linewidths=max(lw, 1.3) + 1.0)   # halo for contrast
    ax.contour(xs, zs, img, levels=[0.5], colors=color, linewidths=max(lw, 1.3), linestyles="dotted")


def _hard_data_dots(ax, setup, size=10) -> None:
    """Hard data as white dots with a dark rim (readable on any colour)."""
    hd = setup.hard
    ax.scatter(hd.x, hd.z, s=size, facecolor="white", edgecolor=INK, linewidth=0.6, zorder=3)


def _long_section(ax, grid, values, title, cmap=None, vmin=None, vmax=None, label="NaCN (kg/t)", norm=None):
    c = grid.cfg
    cmap = VALUE_CMAP if cmap is None else cmap
    im = ax.imshow(grid.to_image(values), extent=(0, c.length, c.depth, 0), cmap=cmap,
                   vmin=None if norm else vmin, vmax=None if norm else vmax, norm=norm,
                   aspect="equal", interpolation="nearest")
    ax.set_title(title, loc="left")
    ax.set_xlabel("Along strike (m)")
    ax.set_ylabel("Depth (m)")
    ax.grid(False)
    return im


def _colorbar(fig, ax, im, label):
    """Colorbar beside one axis without shrinking it (keeps stacked maps aligned)."""
    return fig.colorbar(im, cax=ax.inset_axes([1.02, 0.05, 0.02, 0.9]), label=label)


# --------------------------------------------------------------------- geostatistics
def plot_hard_data(setup, path: Path) -> Path:
    grid, hd = setup.grid, setup.hard
    c = grid.cfg
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.imshow(grid.to_image(np.where(setup.truth.vein, 1.0, np.nan)), extent=(0, c.length, c.depth, 0),
              cmap=matplotlib.colors.ListedColormap(["#f3f3f3"]), aspect="equal", interpolation="nearest", zorder=0)
    _vein_outline(ax, setup)
    for lvl in range(grid.n_levels + 1):
        ax.axhline(lvl * c.level_spacing, color=GRID, lw=0.4, zorder=0.5)
    for px in range(grid.n_panels_x + 1):
        ax.axvline(px * c.panel_nx * c.node_spacing, color=AXIS, lw=0.8, ls="--", zorder=0.5)
    for pz in range(grid.n_panels_z + 1):
        ax.axhline(pz * c.panel_nz * c.node_spacing, color=AXIS, lw=0.8, ls="--", zorder=0.5)
    for sul, col, name in ((False, OXIDE, "Ore 2 (oxide)"), (True, SULPHIDE, "Ore 1 (sulphide)")):
        d = hd[hd.is_sulphide == sul]
        ax.scatter(d.x, d.z, s=22, marker="o", color=col, edgecolor="white", linewidth=0.6,
                   label=f"workface samples, {name} ({len(d)})", zorder=3)
    ax.set_xlim(0, c.length)
    ax.set_ylim(c.depth, 0)
    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xlabel("Along strike (m)")
    ax.set_ylabel("Depth (m)")
    ax.set_title(f"Hard data: {len(hd)} workface NaCN roll tests on the vein (grey = vein outline; "
                 f"dashed = SGS panels; light lines = 16 m levels)", loc="left")
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    return _save(fig, path)


def plot_declustering(setup, path: Path) -> Path:
    d = setup.decl
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    ax.plot(d.cell_sizes, d.weighted_means, color=SERIES[0], marker="o", ms=4)
    ax.axhline(d.naive_mean, color=NEUTRAL, ls="--", lw=1)
    ax.annotate(f"naive mean {d.naive_mean:.2f}", (d.cell_sizes[-1], d.naive_mean), ha="right", va="bottom", color=INK2)
    ax.scatter([d.best_cell_size], [d.declustered_mean], s=60, color=SERIES[1], zorder=3)
    ax.annotate(f"chosen {d.best_cell_size:.0f} m: {d.declustered_mean:.2f} kg/t",
                (d.best_cell_size, d.declustered_mean), xytext=(8, -14), textcoords="offset points", color=INK)
    ax.set_xlabel("Cell size (m)")
    ax.set_ylabel("Declustered mean NaCN (kg/t)")
    ax.set_title("Cell declustering: minimum weighted mean", loc="left")
    return _save(fig, path)


def plot_histograms(setup, path: Path) -> Path:
    hd, w = setup.hard, setup.decl.weights
    ns = setup.transform.forward(hd.nacn.to_numpy())
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    bins = np.linspace(0, 6, 25)
    axes[0].hist(hd.nacn, bins=bins, color=NEUTRAL, alpha=0.6, label="raw (equal weights)", rwidth=0.9)
    axes[0].hist(hd.nacn, bins=bins, weights=w * len(w), histtype="step", color=SERIES[0], lw=1.8, label="declustered")
    axes[0].axvline(setup.cfg.mine.ore_type_threshold, color=SERIES[1], ls="--", lw=1.2, label="Ore 1/Ore 2 threshold")
    axes[0].set_xlabel("NaCN consumption (kg/t)")
    axes[0].set_ylabel("Samples")
    axes[0].set_title("(a) Hard data", loc="left")
    axes[0].legend()
    axes[1].hist(ns, bins=np.linspace(-3.5, 3.5, 25), weights=w * len(w), color=SERIES[0], rwidth=0.9)
    xs = np.linspace(-3.5, 3.5, 200)
    axes[1].plot(xs, len(w) * 7 / 24 * np.exp(-xs ** 2 / 2) / np.sqrt(2 * np.pi), color=INK, lw=1.2, label="N(0,1)")
    axes[1].set_xlabel("Normal score")
    axes[1].set_title("(b) Declustered normal scores", loc="left")
    axes[1].legend()
    return _save(fig, path)


# Ref04 Fig. 16c/d, read off the figure (lag m, gamma, pairs); approximate, for comparison only
REF04_VARIOGRAM_MAJOR = ((25, .60, 246), (50, .72, 372), (75, .77, 528), (100, .93, 541), (125, .97, 506),
                         (150, 1.35, 415), (175, 1.19, 382), (200, 1.20, 357), (225, .90, 361), (250, .82, 338),
                         (275, .50, 319), (300, .48, 311), (325, .58, 255), (350, .84, 238), (375, .82, 209),
                         (400, 1.01, 156), (425, 1.19, 157), (450, 1.30, 144), (475, 1.28, 121))
REF04_VARIOGRAM_MINOR = ((5, .43, 207), (25, .57, 350), (50, .85, 403), (75, 1.15, 398), (100, 1.23, 228),
                         (125, 1.19, 205), (150, 1.28, 216), (175, .97, 168), (200, 1.11, 156), (225, .78, 200),
                         (250, 1.11, 144), (275, 1.43, 145), (300, 1.15, 103), (325, 1.53, 71), (350, 1.35, 40),
                         (400, 1.28, 13), (425, .50, 3))


def plot_variograms(setup, path: Path) -> Path:
    """Normal-score variograms of the samples, drawn like Ref04 Fig. 16c/d (25 m lags to
    500 m, pair counts on the points), with the Ref04 points and the Table 3 model."""
    hd = setup.hard
    xy = hd[["x", "z"]].to_numpy()
    ns = setup.transform.forward(hd.nacn.to_numpy())
    ang = setup.cfg.variogram.major_angle_deg
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, (name, a, ref) in zip(axes, (("Major", ang, REF04_VARIOGRAM_MAJOR),
                                         ("Minor", ang + 90, REF04_VARIOGRAM_MINOR))):
        lags, gam, cnt = experimental_variogram(xy, ns, a, lag=25, n_lags=20, bandwidth=1e9)
        ok = cnt >= 10
        ref = np.array(ref, float)
        ax.scatter(ref[:, 0], ref[:, 1], s=22, facecolors="none", edgecolors=NEUTRAL,
                   label="Ref04 Fig. 16 (El Peñón, read off the figure)")
        ax.scatter(lags[ok], gam[ok], s=22, color=SERIES[0], zorder=3, label="this study: 338 samples")
        for x, y, n in zip(lags[ok], gam[ok], cnt[ok]):
            ax.annotate(f"{n}", (x, y), xytext=(0, 5), textcoords="offset points", ha="center",
                        fontsize=6, color=SERIES[0])
        h = np.linspace(0, 500, 500)
        r = np.deg2rad(a)
        model = setup.vario.gamma_from_offsets(h * np.cos(r), h * np.sin(r))
        ax.plot(h, model, color=SERIES[1], label="Ref04 Table 3 model")
        ax.axhline(1.0, color=NEUTRAL, ls=":", lw=1)
        ax.set_xlabel("Lag distance h (m)")
        ax.set_title(f"({'a' if name == 'Major' else 'b'}) {name} direction ({a:.0f}° below strike)", loc="left")
        ax.set_xlim(0, 500)
        ax.set_ylim(0, 1.8)
    axes[0].set_ylabel("γ(h), normal scores")
    axes[0].legend(loc="lower right", fontsize=7)
    fig.suptitle("Normal-score NaCN variograms, 25 m lags (numbers = pairs of samples)", x=0.01, ha="left", fontsize=10)
    return _save(fig, path)


def plot_sgs_maps(setup, reals: np.ndarray, path: Path) -> Path:
    """Two realizations, the E-type mean and P(Ore 1), with the hard data on top."""
    grid = setup.grid
    thr = setup.cfg.mine.ore_type_threshold
    maps = [
        (reals[0], "Realization 0", VALUE_CMAP, (0, 5.6), "NaCN (kg/t)"),
        (reals[1], "Realization 1", VALUE_CMAP, (0, 5.6), "NaCN (kg/t)"),
        (_nanmean0(reals), f"E-type (mean of {len(reals)})", VALUE_CMAP, (0, 5.6), "NaCN (kg/t)"),
        ((reals >= thr).mean(axis=0),
         f"P(NaCN ≥ {thr} kg/t)" + (", i.e. Ore 1" if setup.cfg.mine.ore_routing == "threshold" else ""),
         PROB_CMAP, (0, 1),
         "Probability"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 7.2), gridspec_kw={"hspace": 0.28, "wspace": 0.28})
    for ax, (vals, title, cmap, (lo, hi), lab) in zip(axes.ravel(), maps):
        im = _long_section(ax, grid, vals, title, cmap=cmap, vmin=lo, vmax=hi)
        _vein_outline(ax, setup, lw=0.6)
        _hard_data_dots(ax, setup)
        _colorbar(fig, ax, im, lab)
    fig.suptitle("SGS of NaCN consumption (dotted line = vein outline, white dots = hard data)", x=0.01, ha="left",
                 fontsize=11)
    return _save(fig, path)


def plot_realizations(setup, reals: np.ndarray, path: Path) -> Path:
    """Synthetic truth against SGS realizations (only possible because the data are fictitious)."""
    grid = setup.grid
    panels = [(setup.truth.nacn, "Synthetic truth (unknown in practice)")]
    for i in range(min(3, len(reals))):
        panels.append((reals[i], f"SGS realization {i}"))
    panels.append((_nanmean0(reals), f"E-type mean of {len(reals)} realizations"))
    fig, axes = plt.subplots(len(panels), 1, figsize=(9, 2.9 * len(panels)), sharex=True,
                             gridspec_kw={"hspace": 0.3})
    for ax, (vals, title) in zip(axes, panels):
        im = _long_section(ax, grid, vals, title, vmin=0, vmax=5.6)
        _vein_outline(ax, setup, lw=0.6)
        _colorbar(fig, ax, im, "NaCN (kg/t)")
        ax.set_xlabel("")
    axes[-1].set_xlabel("Along strike (m)")
    return _save(fig, path)


def plot_histogram_reproduction(setup, reals: np.ndarray, path: Path) -> Path:
    hd, w = setup.hard, setup.decl.weights
    o = np.argsort(hd.nacn.to_numpy())
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for i, r in enumerate(reals[:20]):
        v = np.sort(r[~np.isnan(r)])
        ax.plot(v, np.linspace(0, 1, len(v)), color=SERIES[0], alpha=0.25, lw=1,
                label="SGS realizations (first 20)" if i == 0 else None)
    ax.step(hd.nacn.to_numpy()[o], np.cumsum(w[o]), where="post", color=SERIES[1], lw=2, label="declustered hard data")
    v = np.sort(setup.truth.nacn[setup.truth.vein])
    ax.plot(v, np.linspace(0, 1, len(v)), color=INK, ls="--", lw=1.2, label="synthetic truth")
    ax.set_xlabel("NaCN consumption (kg/t)")
    ax.set_ylabel("Cumulative probability")
    ax.set_title("Histogram reproduction (CDF)", loc="left")
    ax.legend(loc="lower right")
    return _save(fig, path)


def plot_feed_profile(setup, reals: np.ndarray, parcels_fn, path: Path, bin_t: float = 50_000) -> Path:
    """Sulphide share and mean NaCN of the ore, along the fixed mining sequence."""
    fracs, nacns = [], []
    for r in reals:
        p = parcels_fn(setup, r.astype(float))
        cum = np.cumsum(p.tonnes)
        b = (cum // bin_t).astype(int)
        t = np.bincount(b, weights=p.tonnes)
        fracs.append(np.bincount(b, weights=p.tonnes * p.frac_ore1) / t)
        nb = p.nacn[:, 0] * p.frac_ore1 + p.nacn[:, 1] * (1 - p.frac_ore1)
        nacns.append(np.bincount(b, weights=p.tonnes * nb) / t)
    n = min(len(f) for f in fracs)
    F = np.array([f[:n] for f in fracs])
    N = np.array([f[:n] for f in nacns])
    x = (np.arange(n) + 0.5) * bin_t / 1e6
    fig, axes = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
    for ax, M, lab in ((axes[0], F * 100, "Ore 1 (sulphide) share (%)"), (axes[1], N, "Mean NaCN of ore (kg/t)")):
        p10, p50, p90 = np.percentile(M, [10, 50, 90], axis=0)
        ax.fill_between(x, p10, p90, color=SERIES[0], alpha=0.2, lw=0, label="P10-P90")
        ax.plot(x, p50, color=SERIES[0], label="P50")
        ax.set_ylabel(lab)
    for pct, name, col in ((20, "Config A", SERIES[2]), (45, "Config B", SERIES[6]),
                           (40, "Config C", SERIES[3]), (55, "Config D", SERIES[4])):
        axes[0].axhline(pct, color=col, ls="--", lw=1)
        axes[0].annotate(name, (x[-1], pct), xytext=(4, 0), textcoords="offset points", va="center", color=INK2, fontsize=8)
    axes[0].legend(loc="upper left")
    axes[0].set_title(f"Ore feed profile along the mining sequence ({len(reals)} realizations, {bin_t / 1000:.0f} kt bins)", loc="left")
    axes[1].set_xlabel("Cumulative ore mined (Mt)")
    return _save(fig, path)


# --------------------------------------------------------------------- DRS results
def _band(ax, df, x, y, col, label):
    g = df.groupby(x)[y]
    p10, p50, p90 = g.quantile(0.1), g.quantile(0.5), g.quantile(0.9)
    ax.fill_between(p50.index * 100, p10, p90, color=col, alpha=0.15, lw=0)
    ax.plot(p50.index * 100, p50, color=col, marker="o", ms=4, label=label)


def plot_kpi_vs_policy(df: pd.DataFrame, stage: int, path: Path, nacn_dose: str = "mode") -> Path:
    d = df[df.stage == stage]
    nacn_lab = "NaCN, mode averages (kg/t)" if nacn_dose == "mode" else "NaCN, SGS block values (kg/t)"
    metrics = (("throughput_tpd", "Throughput (t/d)"), ("nacn_kgpt", nacn_lab),
               ("time_ore2_stockout", "Time in Ore 2 stockout (share)"),
               ("p_campaign_ore2_stockout", "Campaigns with an Ore 2 stockout (share)"))
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.2), sharex=True)
    for ax, (col, lab) in zip(axes.ravel(), metrics):
        for i, (x, dx) in enumerate(d.groupby("x")):
            _band(ax, dx, "y_over_x", col, SERIES[i], f"X = {x / 1000:.0f} kt")
        ax.set_ylabel(lab)
    for ax in axes[1]:
        ax.set_xlabel("Trigger Y/X (%)")
    axes[0, 0].legend(title="Target stockpile", loc="lower left")
    fig.suptitle(f"Stage {stage}: KPIs vs. recuperative trigger (line = P50, band = P10-P90 over realizations)",
                 x=0.01, ha="left", fontsize=10)
    return _save(fig, path)


def plot_tradeoff(df: pd.DataFrame, x_level: int, path: Path) -> Path:
    """Throughput against critical-stockout exposure, one point per Y/X."""
    d = df[df.x_level == x_level]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, (stage, ds) in zip(axes, d.groupby("stage")):
        g = ds.groupby("y_over_x")[["throughput_tpd", "ore2_stockout_days", "surge_days"]].mean()
        ax.plot(g.ore2_stockout_days, g.throughput_tpd, color=SERIES[0], marker="o", ms=6)
        for yx, row in g.iterrows():
            ax.annotate(f"{yx * 100:.0f}%", (row.ore2_stockout_days, row.throughput_tpd),
                        xytext=(6, 4), textcoords="offset points", fontsize=8, color=INK2)
        x = ds.x.iloc[0]
        ax.set_title(f"({'ab'[stage - 1]}) Stage {stage}, X = {x / 1000:.0f} kt (labels: Y/X)", loc="left")
        ax.set_xlabel("Days in Ore 2 stockout (mean)")
        ax.set_ylabel("Throughput (t/d, mean)")
    return _save(fig, path)


def plot_costs(df: pd.DataFrame, x_level: int, path: Path) -> Path:
    """The two costs the trigger changes, per tonne milled and per stage: NaCN bought, and
    metal lost because all-sulphide contingency feed recovers less (Ref04 Table 1).

    Per tonne, not per year: a policy that mills less also buys less NaCN per year, which
    would look like a saving. Lower throughput itself is not shown in dollars: the ore is
    milled later, not lost (throughput is in figures 08 and 09)."""
    d = df[df.x_level == x_level].copy()
    tonnes_per_yr = d.throughput_tpd * 365.0
    d["nacn_usd_per_t"] = d.nacn_cost_musd_per_yr * 1e6 / tonnes_per_yr
    d["recovery_loss_usd_per_t"] = d.recovery_loss_musd_per_yr * 1e6 / tonnes_per_yr
    items = (("nacn_usd_per_t", "NaCN cost"),
             ("recovery_loss_usd_per_t", "Metal lost to lower recovery\n(all-sulphide contingency feed)"))
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True)
    for col, (stage, ds) in enumerate(d.groupby("stage")):
        g = ds.groupby("y_over_x")
        for row, (c, lab) in enumerate(items):
            ax = axes[row, col]
            x = g[c].mean().index * 100
            ax.fill_between(x, g[c].quantile(0.1), g[c].quantile(0.9), color=SERIES[row], alpha=0.18, lw=0,
                            label="P10–P90 over realizations")
            ax.plot(x, g[c].mean(), color=SERIES[row], marker="o", ms=4, label="mean")
            ax.set_ylim(bottom=0)
            ax.set_title(f"({'abcd'[2 * row + col]}) Stage {stage}, X = {ds.x.iloc[0] / 1000:.0f} kt: "
                         f"{lab.splitlines()[0]}", loc="left", fontsize=10)
            if col == 0:
                ax.set_ylabel(f"{lab}\nUSD per tonne milled")
            if row == 1:
                ax.set_xlabel("Trigger Y/X (%)")
            ax.legend(loc="lower left", fontsize=7)
    fig.suptitle("Costs per tonne milled. Per year they would also fall just because less ore is milled; lower "
                 "throughput defers revenue but loses no ore (see figures 08 and 09).", x=0.01, ha="left", fontsize=9)
    return _save(fig, path)


def plot_mode_shares(df: pd.DataFrame, x_level: int, path: Path) -> Path:
    d = df[df.x_level == x_level]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, (stage, ds) in zip(axes, d.groupby("stage")):
        g = ds.groupby("y_over_x")[[m for m, _, _ in MODE_ORDER]].mean() * 100
        labels = [f"{v * 100:.0f}%" for v in g.index]
        left = np.zeros(len(g))
        for m, lab, col in MODE_ORDER:
            ax.barh(labels, g[m], left=left, color=col, edgecolor="white", linewidth=1, label=lab)
            left += g[m].to_numpy()
        ax.set_xlim(0, 100)
        ax.set_xlabel("Share of time (%)")
        ax.set_title(f"({'ab'[stage - 1]}) Stage {stage}, X = {ds.x.iloc[0] / 1000:.0f} kt", loc="left")
        ax.grid(axis="y", visible=False)
    axes[0].set_ylabel("Trigger Y/X")
    axes[0].legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -0.18))
    return _save(fig, path)


def plot_trace(trace: list, stage2_start: float, path: Path) -> Path:
    t = np.array([r[0] for r in trace])
    o1 = np.array([r[3] for r in trace])
    o2 = np.array([r[4] for r in trace])
    states = [r[2] for r in trace]
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax.plot(t, o1 / 1000, color=SULPHIDE, lw=1, label="Ore 1 (sulphide)")
    ax.plot(t, o2 / 1000, color=OXIDE, lw=1, label="Ore 2 (oxide, critical)")
    ax.plot(t, (o1 + o2) / 1000, color=NEUTRAL, lw=1, label="Total")
    ax.axvline(stage2_start, color=INK2, ls="--", lw=1)
    ax.annotate("Stage 2", (stage2_start, ax.get_ylim()[1]), xytext=(4, -12), textcoords="offset points", color=INK2)
    ax.set_ylabel("Stockpile (kt)")
    ax.legend(loc="upper left", ncol=3)
    ax.set_title("Stockpile levels and operating mode, one realization", loc="left")
    colors = {"regular": SERIES[0], "surge": SERIES[2], "ore2_stockout": SERIES[1], "ore1_stockout": SERIES[3]}
    for i in range(len(t) - 1):
        s = states[i]
        if s == "shutdown":
            col, y = NEUTRAL, 0.5
        else:
            name, mode = s.split("_", 1)
            col = colors[mode]
            y = 1.5 if name in ("B", "D") else 0.5
        ax2.fill_between([t[i], t[i + 1]], y - 0.4, y + 0.4, color=col, lw=0)
    ax2.set_yticks([0.5, 1.5], ["Productive\n(A / C)", "Recuperative\n(B / D)"])
    ax2.set_ylim(0, 2)
    ax2.grid(False)
    ax2.set_xlabel("Day")
    names = {"regular": "regular", "surge": "mine surge", "ore2_stockout": "Ore 2 stockout (all-sulphide feed)",
             "ore1_stockout": "Ore 1 stockout (all-oxide feed)"}
    handles = [matplotlib.patches.Patch(color=c, label=names[m]) for m, c in colors.items()]
    ax2.legend(handles=handles, ncol=4, loc="upper left", bbox_to_anchor=(0, -0.45))
    return _save(fig, path)


def plot_convergence(df: pd.DataFrame, x_level: int, y_over_x: float, path: Path) -> Path:
    """Running mean and 95% confidence interval of key KPIs vs. number of realizations."""
    d = df[(df.x_level == x_level) & np.isclose(df.y_over_x, y_over_x)]
    metrics = (("throughput_tpd", "Throughput (t/d)"), ("nacn_kgpt", "NaCN (kg/t)"),
               ("ore2_stockout_days", "Ore 2 stockout days"))
    fig, axes = plt.subplots(2, 3, figsize=(11, 5), sharex=True)
    for row, (stage, ds) in enumerate(d.groupby("stage")):
        ds = ds.sort_values("realization")
        for ax, (col, lab) in zip(axes[row], metrics):
            v = ds[col].to_numpy()
            n = np.arange(1, len(v) + 1)
            mean = np.cumsum(v) / n
            sd = np.array([v[:i].std(ddof=1) if i > 1 else np.nan for i in n])
            half = 1.96 * sd / np.sqrt(n)
            ax.fill_between(n, mean - half, mean + half, color=SERIES[0], alpha=0.2, lw=0, label="95% CI")
            ax.plot(n, mean, color=SERIES[0], label="running mean")
            ax.set_title(f"Stage {stage}: {lab}", loc="left")
    for ax in axes[1]:
        ax.set_xlabel("Number of realizations")
    axes[0, 0].legend()
    fig.suptitle(f"Convergence of the Monte Carlo estimates (base X, Y/X = {y_over_x:.0%})", x=0.01, ha="left", fontsize=10)
    return _save(fig, path)


# --------------------------------------------------------------------- grade model
def plot_grade_model(setup, path: Path) -> Path:
    """Deterministic grade model: Au, vein width, mined/left-in-place, and NaCN zones."""
    from matplotlib.colors import ListedColormap, LogNorm

    from .mine_plan import build_block_model
    from .synthetic_geology import water_table_depth

    grid, t, cfg = setup.grid, setup.truth, setup.cfg
    c = grid.cfg
    bm = build_block_model(grid, t, cfg.mine)
    fig, axes = plt.subplots(4, 1, figsize=(11, 13), sharex=True, gridspec_kw={"hspace": 0.3})

    im = axes[0].imshow(grid.to_image(t.au), extent=(0, c.length, c.depth, 0), cmap=VALUE_CMAP,
                        norm=LogNorm(vmin=0.3, vmax=40), aspect="equal", interpolation="nearest")
    au_v = t.au[t.vein]
    axes[0].set_title(f"(a) Au grade, undiluted (mean {au_v.mean():.1f} g/t, CV {au_v.std() / au_v.mean():.2f}): "
                      f"ore shoots plunge {cfg.geology.shoot_plunge_deg:.0f}°", loc="left")
    fig.colorbar(im, cax=axes[0].inset_axes([1.02, 0.05, 0.02, 0.9]), label="Au (g/t, log scale)")

    im = axes[1].imshow(grid.to_image(t.width), extent=(0, c.length, c.depth, 0), cmap=VALUE_CMAP,
                        vmin=0, vmax=4, aspect="equal", interpolation="nearest")
    axes[1].set_title(f"(b) True vein width (mean {t.width[t.vein].mean():.2f} m, thinning to the tips; "
                      f"mined at ≥ {cfg.mine.min_mining_width} m)", loc="left")
    fig.colorbar(im, cax=axes[1].inset_axes([1.02, 0.05, 0.02, 0.9]), label="Width (m)")

    # (c) what the plan does with each block
    is_drift_row = (grid.k % grid.nodes_per_level) == grid.nodes_per_level - 1
    ore = np.where(is_drift_row, bm.aueq_drift, bm.aueq_stope) >= cfg.mine.cutoff_aueq
    cls = np.where(is_drift_row, np.where(ore, 2, 3), np.where(ore, 0, 1)).astype(float)
    cls[~t.vein] = np.nan
    labels = ["Stope ore (mined)", "Stope below cutoff (left in place)", "Drift ore", "Drift waste (to dump)"]
    cols = [SERIES[0], "#e7e7e7", SERIES[2], SERIES[1]]
    cmap_c = ListedColormap(cols)
    cmap_c.set_bad(OUTSIDE)
    axes[2].imshow(grid.to_image(cls), extent=(0, c.length, c.depth, 0), cmap=cmap_c,
                   vmin=-0.5, vmax=3.5, aspect="equal", interpolation="nearest")
    share = (cls[~is_drift_row & t.vein] == 1).mean()
    axes[2].set_title(f"(c) Mine plan at {cfg.mine.cutoff_aueq} g/t AuEq (diluted): {share:.0%} of stope blocks below cutoff",
                      loc="left")
    axes[2].legend(handles=[matplotlib.patches.Patch(color=col, label=lab) for col, lab in zip(cols, labels)],
                   loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)

    zone_cols = [SERIES[0], SERIES[1], SERIES[6]]
    zimg = np.where(t.vein, t.zone, np.nan)
    cmap_z = ListedColormap(zone_cols)
    cmap_z.set_bad(OUTSIDE)
    axes[3].imshow(grid.to_image(zimg), extent=(0, c.length, c.depth, 0), cmap=cmap_z,
                   vmin=-0.5, vmax=2.5, origin="upper", aspect="equal", interpolation="nearest")
    xs = np.linspace(0, c.length, 800)
    contact = water_table_depth(xs, cfg.geology)
    axes[3].plot(xs, contact, color=INK, lw=1.2)
    axes[3].plot(xs, contact + cfg.geology.supergene_thickness, color=INK, lw=1.2, ls=":")
    axes[3].set_title("(d) Geology, top to bottom: oxide → supergene band → primary sulphide", loc="left")
    zl = ["Oxide zone (above)", "Supergene sulphide band", "Primary sulphide (below)"]
    axes[3].legend(handles=[matplotlib.patches.Patch(color=col, label=lab) for col, lab in zip(zone_cols, zl)]
                   + [matplotlib.lines.Line2D([], [], color=INK, lw=1.2, label="Oxide / supergene contact"),
                      matplotlib.lines.Line2D([], [], color=INK, lw=1.2, ls=":", label="Base of supergene band")],
                   loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)
    for ax in axes:
        _vein_outline(ax, setup, lw=0.6)
        ax.set_ylabel("Depth (m)")
        ax.grid(False)
    axes[-1].set_xlabel("Along strike (m)")
    return _save(fig, path)


def plot_grade_tonnage(setup, path: Path) -> Path:
    """Grade-tonnage curve of the stope blocks (diluted AuEq)."""
    from .mine_plan import build_block_model

    grid, cfg = setup.grid, setup.cfg
    bm = build_block_model(grid, setup.truth, cfg.mine)
    stope = ((grid.k % grid.nodes_per_level) != grid.nodes_per_level - 1) & setup.truth.vein
    g, tn = bm.aueq_stope[stope], bm.stope_tonnes[stope]
    cut = np.linspace(0, 10, 101)
    tonnes = np.array([tn[g >= c].sum() for c in cut]) / 1e6
    grade = np.array([np.average(g[g >= c], weights=tn[g >= c]) if (g >= c).any() else np.nan for c in cut])
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].plot(cut, tonnes, color=SERIES[0])
    axes[0].set_ylabel("Stope tonnes above cutoff (Mt)")
    axes[1].plot(cut, grade, color=SERIES[1])
    axes[1].set_ylabel("Mean AuEq above cutoff (g/t)")
    c0 = cfg.mine.cutoff_aueq
    i0 = int(np.argmin(np.abs(cut - c0)))
    for ax, v, fmt in ((axes[0], tonnes[i0], "{:.2f} Mt"), (axes[1], grade[i0], "{:.1f} g/t")):
        ax.axvline(c0, color=NEUTRAL, ls="--", lw=1)
        ax.scatter([c0], [v], color=INK, s=20, zorder=3)
        ax.annotate(f"cutoff {c0} g/t: " + fmt.format(v), (c0, v), xytext=(8, 6), textcoords="offset points")
        ax.set_xlabel("AuEq cutoff (g/t, diluted)")
    fig.suptitle("Grade-tonnage curve, stope blocks (deterministic grades, same for every realization)",
                 x=0.01, ha="left", fontsize=10)
    return _save(fig, path)


def plot_sgs_summary(setup, reals: np.ndarray, path: Path) -> Path:
    """Pointwise P10/P50/P90 of simulated NaCN and the P90-P10 spread, with hard data."""
    grid = setup.grid
    p10, p50, p90 = np.nanpercentile(reals, [10, 50, 90], axis=0)
    fig, axes = plt.subplots(4, 1, figsize=(10, 13), sharex=True, gridspec_kw={"hspace": 0.3})
    for ax, (v, lab) in zip(axes[:3], ((p10, "P10"), (p50, "P50"), (p90, "P90"))):
        im = _long_section(ax, grid, v, f"{lab} of simulated NaCN over {len(reals)} realizations", vmin=0, vmax=5.6)
        _colorbar(fig, ax, im, "NaCN (kg/t)")
        ax.set_xlabel("")
    im2 = _long_section(axes[3], grid, p90 - p10, "Uncertainty: P90 - P10 (white dots = hard data)",
                        cmap=PROB_CMAP, vmin=0, vmax=4)
    _colorbar(fig, axes[3], im2, "P90 - P10 (kg/t)")
    for ax in axes:
        _vein_outline(ax, setup, lw=0.6)
    _hard_data_dots(axes[3], setup, size=8)
    axes[3].set_xlabel("Along strike (m)")
    return _save(fig, path)


# --------------------------------------------------------------------- 3D views
def _vein_rows_at(setup, x0: float) -> tuple[np.ndarray, np.ndarray]:
    """Node rows (depths) where the vein exists at strike position x0, and their node ids."""
    grid = setup.grid
    i0 = int(np.clip(x0 / grid.cfg.node_spacing, 0, grid.cfg.nx - 1))
    nodes = np.arange(grid.cfg.nz) * grid.cfg.nx + i0
    keep = setup.truth.vein[nodes]
    return grid.z[nodes][keep], nodes[keep]


def plot_samples_3d(setup, values: np.ndarray, path: Path, title_values: str = "SGS realization 0") -> Path:
    """3D view: the vein as a dipping sheet coloured by NaCN, with the workface samples.

    Panel (a) is an oblique view; panel (b) looks along strike, where the vein is a line.
    """
    from .geometry3d import place_hard_data, vein_y

    grid, cfg = setup.grid, setup.cfg
    g3 = cfg.geometry3d
    c = grid.cfg
    dd = place_hard_data(setup.hard, g3)
    step = 5                                              # 20 m facets on the vein sheet
    img = grid.to_image(np.where(setup.truth.vein, values, np.nan))[::step, ::step]   # the vein sheet only
    xs = (np.arange(c.nx) + 0.5)[::step] * c.node_spacing
    zs = (np.arange(c.nz) + 0.5)[::step] * c.node_spacing
    X, Z = np.meshgrid(xs, zs)
    Y = vein_y(X, Z, g3)
    norm = matplotlib.colors.Normalize(0, 5.6)
    face = VALUE_CMAP(norm(np.nan_to_num(img, nan=0.0)))
    face[np.isnan(img), 3] = 0.0                          # transparent outside the vein

    fig = plt.figure(figsize=(15, 6.8))
    fig.subplots_adjust(left=0.02, right=0.88, wspace=0.12, top=0.95, bottom=0.1)
    views = (("(a) Oblique view from the hanging wall", 24, -58),
             ("(b) Nearly along strike: the vein is a thin sheet dipping 70°", 8, -12))
    for k, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        ax.plot_surface(X, Y, -Z, facecolors=face, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False)
        ax.scatter(dd.x, dd.y + 4, dd.elev, c=dd.nacn, cmap=VALUE_CMAP, norm=norm, s=14,   # just off the sheet
                   edgecolor=INK, linewidth=0.4, depthshade=False)
        ax.set_xlabel("Along strike x (m)", labelpad=10)
        ax.set_ylabel("Across strike y (m)", labelpad=10)
        ax.set_zlabel("Elevation (m)", labelpad=10)
        if k == 0:   # at this camera angle matplotlib hides the z label, so place it explicitly
            ax.text2D(1.09, 0.55, "Elevation (m)", transform=ax.transAxes, rotation=90, color=INK2, va="center")
        ymax = float(np.nanmax(Y)) + 40
        ax.set_ylim(-60, ymax)
        ax.set_box_aspect((c.length, ymax + 60, c.depth))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, loc="left")
        if k == 1:
            ax.set_xticks([0, c.length / 2, c.length])
    sm = matplotlib.cm.ScalarMappable(norm=norm, cmap=VALUE_CMAP)
    fig.colorbar(sm, ax=fig.axes, shrink=0.5, label=f"NaCN (kg/t); vein coloured by {title_values}")
    handles = [matplotlib.lines.Line2D([], [], color="none", marker="o", markerfacecolor=NEUTRAL, markeredgecolor=INK,
                                       label=f"workface samples ({len(dd)}), coloured by measured NaCN")]
    fig.legend(handles=handles, loc="lower left", ncol=3, frameon=False)
    fig.suptitle("Vein and workface samples in 3D (the SGS runs in the plane of this sheet)", x=0.01, ha="left", fontsize=11)
    return _save(fig, path)


def plot_cross_section(setup, values: np.ndarray, path: Path, x0: float | None = None, half_width: float = 40.0) -> Path:
    """Vertical section across strike: the vein as a line, coloured by NaCN, with nearby samples."""
    from matplotlib.collections import LineCollection

    from .geometry3d import place_hard_data, vein_y
    from .synthetic_geology import water_table_depth

    grid, cfg = setup.grid, setup.cfg
    g3 = cfg.geometry3d
    dd = place_hard_data(setup.hard, g3)
    if x0 is None:
        x0 = cfg.geology.vein_center_x
    zrows, nodes = _vein_rows_at(setup, x0)
    yv = vein_y(x0, zrows, g3)
    pts = np.column_stack([yv, -zrows])
    segs = np.stack([pts[:-1], pts[1:]], axis=1)
    norm = matplotlib.colors.Normalize(0, 5.6)
    fig, ax = plt.subplots(figsize=(7.5, 8.5))
    lc = LineCollection(segs, cmap=VALUE_CMAP, norm=norm, linewidths=5)
    lc.set_array(values[nodes][:-1])
    ax.add_collection(lc)
    near = dd[(dd.x - x0).abs() <= half_width]
    ax.scatter(near.y, near.elev, c=near.nacn, cmap=VALUE_CMAP, norm=norm, s=36, edgecolor=INK, linewidth=0.6, zorder=4,
               label=f"samples within ±{half_width:.0f} m of the section")
    lv = np.arange(0, grid.cfg.depth, grid.cfg.level_spacing) + grid.cfg.level_spacing - 2
    lv = lv[(lv >= zrows.min()) & (lv <= zrows.max())]
    ax.scatter(vein_y(x0, lv, g3) - 3, -lv, marker="s", s=14, color=AXIS, zorder=3, label="level drifts (4 × 4 m, every 16 m)")
    wt = float(water_table_depth(np.array([x0]), cfg.geology)[0])
    ax.axhline(-wt, color=SERIES[0], ls="--", lw=1)
    ax.annotate("paleo water table", (ax.get_xlim()[0], -wt), xytext=(4, 4), textcoords="offset points", color=SERIES[0])
    ax.axhline(0, color=INK, lw=1)
    ax.annotate("surface", (0, 0), xytext=(4, 4), textcoords="offset points", color=INK2)
    ymax = float(yv.max()) + 60
    ax.set_xlim(-60, ymax)
    ax.set_ylim(-grid.cfg.depth - 10, 30)
    ax.set_aspect("equal")
    ax.set_xlabel("Across strike y (m)")
    ax.set_ylabel("Elevation (m)")
    ax.set_title(f"Cross-section at x = {x0:.0f} m: the vein (thick line, coloured by simulated NaCN) dips "
                 f"{g3.vein_dip_deg:.0f}°", loc="left", fontsize=9)
    fig.colorbar(lc, ax=ax, shrink=0.6, label="NaCN (kg/t)")
    ax.legend(loc="lower left")
    return _save(fig, path)


def plot_sgs_views(setup, values: np.ndarray, path: Path, label: str = "SGS realization 0") -> Path:
    """One SGS realization seen from three directions, to show it lives on a vein.

    Top: long section (looking at the vein face, where the SGS is computed), with the
    Ref04 Table 3 variogram directions. Middle: two vertical cross-sections across strike,
    where the vein is a line dipping 70 deg. Bottom: horizontal level plans, where the vein
    is a line along strike.
    """
    from matplotlib.collections import LineCollection

    from .geometry3d import place_hard_data, vein_y

    grid, cfg = setup.grid, setup.cfg
    c, g3, vc = grid.cfg, cfg.geometry3d, cfg.variogram
    norm = matplotlib.colors.Normalize(0, 5.6)
    dd = place_hard_data(setup.hard, g3)
    vein = setup.truth.vein
    xs_all = (np.arange(c.nx) + 0.5) * c.node_spacing
    vx = xs_all[grid.to_image(vein).any(axis=0)]
    sec_x = [float(np.percentile(vx, 30)), float(np.percentile(vx, 75))]
    plan_z = [round(f * c.depth / 10) * 10.0 for f in (0.2, 0.5, 0.8)]

    fig = plt.figure(figsize=(13, 14))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.25, 1.0], hspace=0.25, wspace=0.1, top=0.92)

    # (a) long section with the variogram ellipse directions and the section / plan lines
    ax = fig.add_subplot(gs[0, :])
    im = _long_section(ax, grid, values, f"(a) Long section, looking at the vein face: {label} (this is where SGS runs)",
                       vmin=0, vmax=5.6)
    _vein_outline(ax, setup, lw=0.6)
    _colorbar(fig, ax, im, "NaCN (kg/t)")
    for i, x0 in enumerate(sec_x):
        ax.axvline(x0, color="white", lw=1.6)
        ax.axvline(x0, color=INK, lw=0.8, ls="--")
        ax.annotate("AB"[i], (x0, c.depth), xytext=(4, 4), textcoords="offset points", color=INK, fontweight="bold")
    for j, z0 in enumerate(plan_z):
        ax.axhline(z0, color="white", lw=1.6)
        ax.axhline(z0, color=SERIES[1], lw=0.8, ls="--")
        ax.annotate(f"L{j + 1}", (0, z0), xytext=(4, -12), textcoords="offset points", color=SERIES[1],
                    fontweight="bold")
    # Ref04 Table 3 ranges drawn as two ellipses in the empty corner (long structure solid)
    cx0, cz0 = c.length - 160.0, 105.0
    a = np.deg2rad(vc.major_angle_deg)
    t = np.linspace(0, 2 * np.pi, 200)
    for st, ls in zip(vc.structures, (":", "-")):
        ex = st.range_major * np.cos(t) * np.cos(a) - st.range_minor * np.sin(t) * np.sin(a)
        ez = st.range_major * np.cos(t) * np.sin(a) + st.range_minor * np.sin(t) * np.cos(a)
        ax.plot(cx0 + ex, cz0 + ez, color=INK, lw=1.2, ls=ls)
    ax.set_title(f"(a) Long section, looking at the vein face: {label} (this is where SGS runs).\n"
                 f"Top-right ellipses = Ref04 Table 3 ranges: {vc.structures[1].range_major:.0f} x "
                 f"{vc.structures[1].range_minor:.0f} m (dotted {vc.structures[0].range_major:.0f} x "
                 f"{vc.structures[0].range_minor:.0f} m), major axis dipping {vc.major_angle_deg:.0f}°",
                 loc="left", fontsize=9)

    # (b, c) cross-sections across strike: the vein is a dipping line
    for i, x0 in enumerate(sec_x):
        ax = fig.add_subplot(gs[1, i])
        zrows, nodes = _vein_rows_at(setup, x0)
        yv = vein_y(x0, zrows, g3)
        pts = np.column_stack([yv, -zrows])
        lc = LineCollection(np.stack([pts[:-1], pts[1:]], axis=1), cmap=VALUE_CMAP, norm=norm, linewidths=6)
        lc.set_array(values[nodes][:-1])
        ax.add_collection(lc)
        near = dd[(dd.x - x0).abs() <= 40]
        ax.scatter(near.y, near.elev, s=22, facecolor="white", edgecolor=INK, lw=0.6, zorder=4)
        for j, z0 in enumerate(plan_z):
            ax.axhline(-z0, color=SERIES[1], lw=0.8, ls="--")
            ax.annotate(f"L{j + 1}", (330, -z0), xytext=(0, 3), textcoords="offset points",
                        color=SERIES[1], fontsize=8)
        ax.axhline(0, color=INK, lw=1)
        ax.set_xlim(-60, 360)
        ax.set_ylim(-c.depth - 10, 20)
        ax.set_aspect("equal")
        ax.set_title(f"({'bc'[i]}) Cross-section {'AB'[i]} at x = {x0:.0f} m: vein dips {g3.vein_dip_deg:.0f}°",
                     loc="left")
        ax.set_xlabel("Across strike y (m)")
        ax.set_ylabel("Elevation (m)")

    # (d) level plans: the vein is a line along strike (y exaggerated to show the undulations)
    sub = gs[2, :].subgridspec(len(plan_z), 1, hspace=0.55)
    for j, z0 in enumerate(plan_z):
        ax = fig.add_subplot(sub[j])
        k = int(z0 / c.node_spacing)
        nodes = k * c.nx + np.arange(c.nx)
        keep = vein[nodes]
        xv, nv = xs_all[keep], nodes[keep]
        yv = vein_y(xv, z0, g3)
        pts = np.column_stack([xv, yv])
        lc = LineCollection(np.stack([pts[:-1], pts[1:]], axis=1), cmap=VALUE_CMAP, norm=norm, linewidths=6)
        lc.set_array(values[nv][:-1])
        ax.add_collection(lc)
        lvl = dd[(dd.elev + z0).abs() <= 8]
        ax.scatter(lvl.x, lvl.y, s=18, facecolor="white", edgecolor=INK, lw=0.6, zorder=4)
        yc = float(np.mean(yv)) if len(yv) else 0.0
        ax.set_xlim(0, c.length)
        ax.set_ylim(yc - 25, yc + 25)
        ax.set_ylabel("Across strike\ny (m)")
        ax.set_title(f"({'def'[j]}) Level plan L{j + 1} at {z0:.0f} m depth: the vein is a line along strike "
                     f"(across-strike scale exaggerated)", loc="left", fontsize=9)
        if j < len(plan_z) - 1:
            ax.set_xticklabels([])
    ax.set_xlabel("Along strike x (m)")
    fig.suptitle("One SGS realization of NaCN consumption seen from three directions (white dots = hard data)",
                 x=0.01, ha="left", fontsize=11)
    return _save(fig, path)


# --------------------------------------------------------------------- how the DRS mines the vein
def _block_days(setup, parcel_start: np.ndarray) -> np.ndarray:
    """Day each grid node was excavated in one DRS run (NaN = not mined in the horizon or never)."""
    seq = setup.sequence
    ore_pos = np.flatnonzero(seq.is_ore)
    day_seq = np.full(len(seq.nodes), np.nan)
    day_seq[ore_pos] = parcel_start[seq.parcel_id[ore_pos]]
    waste_pos = np.flatnonzero(~seq.is_ore)                     # waste drift: dug with the next ore parcel
    nxt = np.minimum(np.searchsorted(ore_pos, waste_pos), len(ore_pos) - 1)
    day_seq[waste_pos] = day_seq[ore_pos[nxt]]
    days = np.full(setup.grid.n_nodes, np.nan)
    days[seq.nodes] = day_seq
    return days


def plot_mining_progress(setup, nacn: np.ndarray, parcel_start: np.ndarray, path: Path,
                         snapshot_days=(180, 540, 900, 1260), stage2_day: float = 780.0) -> Path:
    """How the DRS mines the vein: day mined, progress snapshots, and the order within a level."""
    from matplotlib.colors import ListedColormap

    grid, cfg = setup.grid, setup.cfg
    c = grid.cfg
    seq, vein = setup.sequence, setup.truth.vein
    days = _block_days(setup, parcel_start)
    in_plan = np.zeros(grid.n_nodes, bool)
    in_plan[seq.nodes] = True
    left_in_place = vein & ~in_plan
    is_ore_node = np.zeros(grid.n_nodes, bool)
    is_ore_node[seq.nodes[seq.is_ore]] = True
    node_tonnes = np.zeros(grid.n_nodes)
    node_tonnes[seq.nodes] = seq.tonnes
    from .mine_plan import route_ore1
    ore1 = route_ore1(nacn, setup.truth, cfg.mine.ore_routing, cfg.mine.ore_type_threshold)
    ore1_rule = {"threshold": f"NaCN ≥ {cfg.mine.ore_type_threshold:g} kg/t", "zone": "below the contact",
                 "facies": "high-NaCN facies"}.get(cfg.mine.ore_routing, cfg.mine.ore_routing)
    extent = (0, c.length, c.depth, 0)
    grey = ListedColormap(["#d4d4d4"])
    white = ListedColormap(["#ffffff"])
    time_cmap = plt.get_cmap("viridis").copy()
    time_cmap.set_bad((0, 0, 0, 0))

    fig = plt.figure(figsize=(13, 17))
    gs = fig.add_gridspec(4, 2, height_ratios=[1.15, 0.85, 0.85, 0.7], hspace=0.3, wspace=0.12, top=0.95)

    # (a) day each block was mined
    ax = fig.add_subplot(gs[0, :])
    ax.imshow(grid.to_image(np.where(vein, 1.0, np.nan)), extent=extent, cmap=white, interpolation="nearest")
    ax.imshow(grid.to_image(np.where(left_in_place, 1.0, np.nan)), extent=extent, cmap=grey, interpolation="nearest")
    im = ax.imshow(grid.to_image(days), extent=extent, cmap=time_cmap, vmin=0, vmax=cfg.drs.horizon_days,
                   interpolation="nearest")
    _vein_outline(ax, setup)
    # Depth reached by the end of Stage 1: the deepest block already mined on day 780
    z_stage = float(np.nanmax(np.where(np.nan_to_num(days, nan=1e9) <= stage2_day, grid.z, np.nan)))
    ax.axhline(z_stage, color="white", lw=2.6)
    ax.axhline(z_stage, color=SERIES[1], lw=1.4)
    ax.annotate("end of Stage 1 (day 780)", (c.length, z_stage), xytext=(-4, -4), textcoords="offset points",
                ha="right", va="top", color=SERIES[1], fontsize=8, fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.axvline(cfg.mine.access_x, color=INK, lw=1, ls="--")
    ax.annotate("ramp access", (cfg.mine.access_x, 0), xytext=(4, -12), textcoords="offset points", color=INK,
                fontsize=8)
    ax.set_title("(a) Day each block was mined in one DRS run. Light grey = below cutoff, left in place; "
                 "white = not reached in 1,500 days.\n"
                 + ("48 m blocks are taken from the top down, each mined from the bottom up" if cfg.mine.plan == "legacy"
                    else "An oxide front above the contact and a sulphide front below it, mixed per period")
                 + "; the orange line marks how deep mining had reached when Stage 2 began.", loc="left", fontsize=9)
    ax.set_xlabel("Along strike (m)")
    ax.set_ylabel("Depth (m)")
    ax.grid(False)
    _colorbar(fig, ax, im, "Day mined")

    # (b-e) snapshots: what has come out of the mine so far
    cmap_s = ListedColormap(["#eeeeee", SERIES[0], SERIES[1], "#7a7a7a"])
    cmap_s.set_bad(OUTSIDE)
    for n, d in enumerate(snapshot_days):
        ax = fig.add_subplot(gs[1 + n // 2, n % 2])
        mined = np.nan_to_num(days, nan=1e9) <= d
        cat = np.where(mined, np.where(is_ore_node, np.where(ore1, 2, 1), 3), 0).astype(float)
        cat[~vein] = np.nan
        ax.imshow(grid.to_image(cat), extent=extent, cmap=cmap_s, vmin=-0.5, vmax=3.5, interpolation="nearest")
        _vein_outline(ax, setup, lw=1.0)
        t_ore = node_tonnes[mined & is_ore_node].sum() / 1e6
        stage = 1 if d < stage2_day else 2
        ax.set_title(f"({'bcde'[n]}) Day {d} (Stage {stage}): {t_ore:.2f} Mt of ore mined so far", loc="left",
                     fontsize=9)
        ax.set_xlabel("Along strike (m)")
        ax.set_ylabel("Depth (m)")
        ax.grid(False)
    handles = [matplotlib.patches.Patch(color=col, label=lab) for col, lab in
               ((SERIES[0], "Ore 2 mined (critical)"), (SERIES[1], f"Ore 1 mined ({ore1_rule})"),
                ("#7a7a7a", "drift waste mined"), ("#eeeeee", "not mined yet, or left in place"))]
    fig.legend(handles=handles, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.695), frameon=False, fontsize=8)

    # (f) order of excavation inside one level, near the ramp
    ax = fig.add_subplot(gs[3, :])
    npl = grid.nodes_per_level
    lv = int(np.argmax([vein[grid.level == k].sum() for k in range(grid.n_levels)]))
    rank = np.full(grid.n_nodes, np.nan)
    pos = np.flatnonzero(grid.level[seq.nodes] == lv)
    rank[seq.nodes[pos]] = np.arange(len(pos))
    k0 = lv * npl
    ext = (0, c.length, (k0 + npl) * c.node_spacing, k0 * c.node_spacing)
    ax.imshow(grid.to_image(np.where(left_in_place, 1.0, np.nan))[k0:k0 + npl], extent=ext, cmap=grey,
              aspect="auto", interpolation="nearest")
    im = ax.imshow(grid.to_image(rank)[k0:k0 + npl], extent=ext, cmap=time_cmap, aspect="auto",
                   interpolation="nearest")
    half = min(500.0, c.length / 2)
    ax.set_xlim(cfg.mine.access_x - half, cfg.mine.access_x + half)
    ax.axvline(cfg.mine.access_x, color=INK, lw=1, ls="--")
    z_drift = (k0 + npl - 0.5) * c.node_spacing
    z_top = k0 * c.node_spacing + 2.5
    for sgn in (-1, 1):
        ax.annotate("", xy=(cfg.mine.access_x + sgn * 0.84 * half, z_drift), xytext=(cfg.mine.access_x + sgn * 20, z_drift),
                    arrowprops=dict(arrowstyle="->", color="white", lw=1.8))
        ax.annotate("", xy=(cfg.mine.access_x + sgn * 60, z_top), xytext=(cfg.mine.access_x + sgn * 0.92 * half, z_top),
                    arrowprops=dict(arrowstyle="->", color=INK, lw=1.8))
    ax.set_title(f"(f) Order of excavation inside level {lv} ({lv * c.level_spacing:.0f}-"
                 f"{(lv + 1) * c.level_spacing:.0f} m deep), zoomed on the ramp. Step 1 (white arrows): the drift, "
                 "the bottom row, is driven from the ramp\nout to both ends. Step 2 (black arrows): the stopes above "
                 f"are blasted in {cfg.mine.stope_length_nodes * c.node_spacing:.0f} m slices retreating back to the ramp. "
                 "Dark = first, yellow = last; "
                 "grey = left in place.", loc="left", fontsize=9)
    ax.set_xlabel("Along strike (m)")
    ax.set_ylabel("Depth (m)")
    ax.grid(False)
    _colorbar(fig, ax, im, "Order within level")
    fig.suptitle("How the DRS mines the vein (one realization, Y/X = 75%, base stockpile targets)", x=0.01, ha="left",
                 fontsize=11)
    return _save(fig, path)


# --------------------------------------------------------------------- Mining-Project output plots
def trace_to_series(trace: list) -> tuple[list, list, list, list, list]:
    """Convert a DRS trace into the series recorded by Mining-Project/DRS_Simulator.py.

    Rate configuration numbers follow the original model: 1 = mode A (productive), 2 = A
    contingency, 3 = A mine surging, 4 = B (recuperative), 5 = B contingency, 6 = B mine
    surging, 7 = shutdown. Stage 2 configurations C and D map onto A and B.
    """
    times, configs, total, ore1, ore2 = [], [], [], [], []
    for t, _stage, state, o1, o2 in trace:
        if state == "shutdown":
            rc = 7
        else:
            name, mode = state.split("_", 1)
            base = 1 if name in ("A", "C") else 4
            rc = base + (1 if mode.endswith("stockout") else 2 if mode == "surge" else 0)
        times.append(t)
        configs.append(rc)
        total.append(o1 + o2)
        ore1.append(o1)
        ore2.append(o2)
    return times, configs, total, ore1, ore2


def plot_modes(time_series: list, rate_config_series: list):
    """
    Plot 1: Modes Plot
    Stair-step series showing which mode is active over time.
      Productive   (configs 1,2,3) -> plotted at y=3
      Recuperative (configs 4,5,6) -> plotted at y=2
      Shutdown     (config  7    ) -> plotted at y=1
    """
    import matplotlib.ticker as ticker

    rc = rate_config_series

    mode_a = [3 * ((r == 1) + (r == 2) + (r == 3)) for r in rc]
    mode_b = [2 * ((r == 4) + (r == 5) + (r == 6)) for r in rc]
    shutdown = [1 * (r == 7) for r in rc]

    fig, ax = plt.subplots(figsize=(12, 4))

    ax.step(time_series, mode_a, where="post", label="Productive (A / C)", linewidth=1.5, color=SERIES[0])
    ax.step(time_series, mode_b, where="post", label="Recuperative (B / D)", linewidth=1.5, color=SERIES[6])
    ax.step(time_series, shutdown, where="post", label="Shutdown", linewidth=1.5, color=NEUTRAL)

    ax.set_title("Modes Plot", loc="left")
    ax.set_xlabel("Time (days)")
    ax.set_ylabel("Mode")

    ax.set_xlim(0, max(time_series) if time_series else 1000)
    ax.set_ylim(0, 4)
    ax.xaxis.set_major_locator(ticker.MultipleLocator(100))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(1))
    ax.set_yticks([1, 2, 3])
    ax.set_yticklabels(["Shutdown", "Recuperative", "Productive"])

    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def plot_ore_levels(time_series: list, ore_stock_series: list, ore1_stock_series: list, ore2_stock_series: list):
    """
    Plot 2: Ore Level Plot
    Three series of stockpile levels (in thousands).
    """
    import matplotlib.ticker as ticker

    total_k = [v / 1000 for v in ore_stock_series]
    ore1_k = [v / 1000 for v in ore1_stock_series]
    ore2_k = [v / 1000 for v in ore2_stock_series]

    fig, ax = plt.subplots(figsize=(12, 4))

    ax.plot(time_series, total_k, label="Total Ore Stockpile", linewidth=1.5, color=NEUTRAL)
    ax.plot(time_series, ore1_k, label="Ore 1 Stockpile (sulphide)", linewidth=1.5, color=SULPHIDE)
    ax.plot(time_series, ore2_k, label="Ore 2 Stockpile (oxide, critical)", linewidth=1.5, color=OXIDE)

    ax.set_title("Ore Level Plot", loc="left")
    ax.set_xlabel("Time (days)")
    ax.set_ylabel("Level (thousands of tonnes)")

    ax.set_xlim(0, max(time_series) if time_series else 1000)
    ax.set_ylim(0, max(total_k) * 1.1 if total_k else 80)
    ax.xaxis.set_major_locator(ticker.MultipleLocator(100))

    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def save_mining_project_plots(trace: list, folder: Path) -> None:
    """The original DRS output plots (modes and ore levels) for one traced run."""
    times, configs, total, ore1, ore2 = trace_to_series(trace)
    _save(plot_modes(times, configs), folder / "12b_modes_plot.png")
    _save(plot_ore_levels(times, total, ore1, ore2), folder / "12c_ore_level_plot.png")


def plot_optimization(results: list, path: Path) -> Path:
    """Bayesian optimisation of Y/X per stage: samples, GP surrogate and the stockout-risk constraint."""
    from .optimize import surrogate_curve

    fig, axes = plt.subplots(2, len(results), figsize=(5.5 * len(results), 7), sharex=True,
                             gridspec_kw={"hspace": 0.25})
    axes = np.atleast_2d(axes).reshape(2, len(results))
    for j, r in enumerate(results):
        s = r["settings"]
        smp = pd.DataFrame(r["samples"])
        grid, mean, std = surrogate_curve(r)
        ax = axes[0, j]
        ax.fill_between(grid * 100, mean - 2 * std, mean + 2 * std, color=SERIES[0], alpha=0.15, lw=0,
                        label="GP surrogate ± 2 sd")
        ax.plot(grid * 100, mean, color=SERIES[0], label="GP surrogate mean")
        ax.scatter(smp.y_over_x * 100, smp.objective, color=INK, s=18, zorder=3, label="DRS evaluations")
        b = r["best"]
        ax.scatter([b["y_over_x"] * 100], [b["objective"]], color=SERIES[1], s=70, zorder=4,
                   label=f"best: Y/X = {b['y_over_x']:.0%}")
        ax.set_title(f"({'ab'[j]}) Stage {r['stage']}: objective (lower is better)", loc="left")
        ax.set_ylabel("-throughput + risk penalty (t/d)")
        ax.legend(loc="upper right", fontsize=7)
        ax = axes[1, j]
        ax.scatter(smp.y_over_x * 100, smp.p_campaign_ore2_stockout, color=INK, s=18, zorder=3)
        ax.axhline(s.tolerated_stockout_risk, color=SERIES[1], ls="--", lw=1)
        ax.annotate(f"tolerated risk {s.tolerated_stockout_risk:.0%}", (100, s.tolerated_stockout_risk),
                    xytext=(-4, 4), textcoords="offset points", ha="right", color=SERIES[1], fontsize=8)
        ax.set_title(f"({'cd'[j]}) Stage {r['stage']}: campaigns with an Ore 2 stockout", loc="left")
        ax.set_ylabel("Share of campaigns")
        ax.set_xlabel("Trigger Y/X (%)")
    fig.suptitle("Bayesian optimisation of the recuperative trigger ("
                 f"{results[0]['settings'].n_realizations} SGS realizations per evaluation)", x=0.01, ha="left",
                 fontsize=10)
    return _save(fig, path)


# --------------------------------------------------------------------- DRS execution graph
def plot_execution_graph(path: Path) -> Path:
    """How the DRS engine executes: (a) the call flow by file, (b) the operating-mode transitions."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(18, 11.5), gridspec_kw={"width_ratios": [1.1, 1.0], "wspace": 0.04})
    ax.set_xlim(0, 12)
    bx.set_xlim(0, 11)
    for a in (ax, bx):
        a.set_ylim(0, 14.4)
        a.axis("off")

    def box(a, x, y, w, h, title, lines, color, fs=8.5):
        a.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.08,rounding_size=0.18",
                                   fc=color, ec=INK, lw=1.0, zorder=2))
        a.text(x, y + h / 2 - 0.25, title, ha="center", va="top", fontsize=fs + 0.8, fontweight="bold", zorder=3)
        a.text(x, y + h / 2 - 0.68, lines, ha="center", va="top", fontsize=fs, color=INK, zorder=3, linespacing=1.35)

    def arrow(a, p0, p1, text=None, rad=0.0, color=INK, at=(0.0, 0.0), fs=7.8, ha="center"):
        a.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=13, lw=1.2, color=color,
                                    connectionstyle=f"arc3,rad={rad}", zorder=1, shrinkA=2, shrinkB=2))
        if text:
            a.text(at[0], at[1], text, ha=ha, va="center", fontsize=fs, color=color, zorder=4,
                   bbox=dict(fc="white", ec="none", pad=0.8))

    # ---------------- (a) execution flow
    blue, green, grey = "#d9e8fb", "#d5f3ea", "#eeeeee"
    ax.set_title("(a) Execution flow of one DRS run (file · function)", loc="left", fontsize=11)
    box(ax, 4.6, 13.55, 8.2, 1.2, "SGS realization → parcels",
        "pipeline.py · parcels_for  →  mine_plan.py · build_parcels\none parcel ≈ 2 kt: tonnes, Ore 1 share, NaCN, Au, Ag", grey)
    box(ax, 4.6, 11.95, 8.2, 1.2, "MiningSystemDRS(parcels, X, Y)",
        "drs_simulator.py · __init__: piles, timers, mode, stage,\nstage accumulators (state.py · StageTotals)", blue)
    box(ax, 4.6, 10.15, 8.2, 1.6, "initialize",
        "initialization.py · initialize / fill_to: fill both piles to X\nfrom the first parcels (parcels.py · load_parcel);\n"
        "choose A or B (rate_configuration.py · policy_says_recuperative)", blue)
    ax.add_patch(FancyBboxPatch((0.25, 1.95), 9.3, 7.15, boxstyle="round,pad=0.05,rounding_size=0.3",
                                fc="none", ec=SERIES[0], lw=1.4, ls="--", zorder=0))
    ax.text(0.45, 8.85, "drs_simulator.py · run: main loop, one pass per event", fontsize=8.5, color=SERIES[0],
            fontweight="bold")
    box(ax, 4.2, 7.75, 7.2, 1.25, "1. compute_rates",
        "get_rate.py: mill, mine and feed blend of the current mode;\nstate.py · Rates.pile_rate gives each stockpile's rate", green)
    box(ax, 4.2, 6.0, 7.2, 1.6, "2. next_event",
        "threshold_characterization.py: list the levels and timers with\ntheir rates and thresholds; characterize_next_threshold\n"
        "returns the earliest crossing Δt and its event", green)
    box(ax, 4.2, 4.2, 7.2, 1.25, "3. advance (Δt)",
        "simulation_advancement.py: piles, parcel, timers and every\naccumulator move by rate × Δt; pile composition updated", green)
    box(ax, 4.2, 2.65, 7.2, 1.25, "4. handle_event",
        "assignment_execution.py: load the next parcel (parcels.py), start a\ncampaign, or change mode (rate_configuration.py · enter_mode)", green)
    arrow(ax, (4.6, 12.95), (4.6, 12.55))
    arrow(ax, (4.6, 11.35), (4.6, 10.95))
    arrow(ax, (4.6, 9.35), (4.2, 8.37))
    arrow(ax, (4.2, 7.13), (4.2, 6.8))
    arrow(ax, (4.2, 5.2), (4.2, 4.82))
    arrow(ax, (4.2, 3.58), (4.2, 3.27))
    arrow(ax, (7.85, 2.65), (7.85, 7.75), "next\nevent", rad=0.45, color=SERIES[0], at=(9.0, 5.2))
    ax.text(10.0, 6.0, "Events\n\nhorizon\nparcel_depleted\ncampaign_timer\ncontingency_timer\nore1_empty\nore2_empty\n"
            "stock_back_to_target\nstock_at_capacity", fontsize=7.6, va="center", ha="left", color=INK2,
            bbox=dict(fc="white", ec=AXIS, pad=4))
    box(ax, 4.6, 0.75, 8.2, 1.2, "Exit: horizon (1,500 d) or mine plan exhausted",
        "state.py · DRSResult (stage totals, trace)  →  kpi.py · run_kpis\n→ report.py · risk profiles over 100 realizations", grey)
    arrow(ax, (4.2, 2.02), (4.6, 1.35), "finished", at=(5.3, 1.68))

    # ---------------- (b) operating modes
    bx.set_title("(b) Operating modes and the events that switch them", loc="left", fontsize=11)
    pos = {"shutdown": (5.5, 12.9), "regular": (5.5, 9.0), "ore2": (1.95, 5.1), "surge": (9.0, 5.1), "ore1": (5.5, 1.6)}
    size = {"shutdown": (4.8, 1.5), "regular": (5.0, 1.5), "ore2": (3.6, 1.75), "surge": (3.7, 1.75), "ore1": (3.6, 1.5)}
    cols = {"shutdown": grey, "regular": "#d9e8fb", "surge": "#d5f3ea", "ore2": "#fcdccb", "ore1": "#fdebc0"}
    texts = {
        "shutdown": ("Shutdown (1 d)", "mill and mine stopped; next configuration:\nOre 2 ≤ Y → B/D, otherwise A/C"),
        "regular": ("Regular", "mine = mill, so the total pile stays at X;\nfeed blend of A/B (stage 1) or C/D (stage 2)"),
        "surge": ("Mine surge", "unlikely pile empty: the mine\nspeeds up (≤ 2× mill) to keep\nthe blend; total rises above X"),
        "ore2": ("Ore 2 stockout", "all-sulphide feed, 3.2 kg/t,\n1,300 / 1,790 t/d\n(the critical event)"),
        "ore1": ("Ore 1 stockout", "all-oxide feed, 1.6 kg/t,\n850 / 1,170 t/d"),
    }
    for k, (x, y) in pos.items():
        box(bx, x, y, *size[k], texts[k][0], texts[k][1], cols[k], fs=7.8)
    arrow(bx, (4.6, 9.75), (4.6, 12.15), "campaign timer\n(29 d, from any mode)", at=(3.0, 10.95))
    arrow(bx, (6.4, 12.15), (6.4, 9.75), "end of shutdown:\napply the (X, Y) rule", at=(8.0, 10.95))
    arrow(bx, (3.6, 8.25), (2.4, 6.0), "A/C:\nOre 2 empty", rad=0.1, color=SERIES[1], at=(3.75, 7.0))
    arrow(bx, (1.2, 6.0), (3.0, 8.4), "1-day re-check,\nor Ore 1 empty", rad=-0.4, at=(0.9, 7.6))
    arrow(bx, (5.2, 8.25), (5.2, 2.35), "B/D:\nOre 1 empty", color=SERIES[3], at=(5.2, 4.6))
    arrow(bx, (6.0, 2.35), (6.0, 8.25), "1-day re-check,\nor Ore 2 empty", rad=-0.12, at=(6.75, 3.55))
    arrow(bx, (7.4, 8.25), (8.4, 6.0), "A/C: Ore 1 empty\nB/D: Ore 2 empty", rad=-0.1, color=SERIES[2], at=(7.15, 7.05))
    arrow(bx, (9.8, 6.0), (7.7, 9.0), "total back to X,\nor other pile empty", rad=0.4, at=(10.0, 7.85))
    arrow(bx, (8.6, 4.2), (7.3, 1.8), "pad full (2X):\nfeed the ore\nthat is left", rad=-0.25, at=(9.3, 2.65))
    bx.text(0.2, 0.15, "Every arrow is one event from threshold_characterization.next_event, handled in\n"
            "assignment_execution.handle_event; the mode switch goes through rate_configuration.enter_mode.",
            fontsize=7.8, color=INK2)

    fig.suptitle("SGS-DRS engine (sgs_drs/drs/)", x=0.01, ha="left", fontsize=12)
    return _save(fig, path)


# --------------------------------------------------------------------- Cholesky benchmark
def plot_cholesky_benchmark(df: pd.DataFrame, path: Path) -> Path:
    """Run time of one SGS pass: expanding Cholesky factor vs. refactorising at every step."""
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.loglog(df.points, df.expanding_s, "o-", color=SERIES[0], lw=2, ms=8, label="Expanding Cholesky (one row per node)")
    timed = df.dropna(subset=["refactor_s"])
    ax.loglog(timed.points, timed.refactor_s, "s-", color=SERIES[1], lw=2, ms=8,
              label="Refactorise at every node (LAPACK)")
    ax.loglog(df.points, df.refactor_fit_s, "--", color=SERIES[1], lw=1.2,
              label=f"Refactorise, fitted t ∝ P^{df.attrs.get('refactor_exponent', float('nan')):.1f}")
    last = df.iloc[-1]
    ax.text(0.98, 0.04, f"{last.points:,.0f} points (one SGS panel):\nexpanding {last.expanding_s:.1f} s, "
            f"refactorising ≈{last.refactor_fit_s:,.0f} s (×{last.speedup:,.0f})", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8.5, color=INK)
    ax.set_xlabel("Points in the panel, P (hard data + simulated nodes)")
    ax.set_ylabel("Run time of one sequential pass (s)")
    ax.set_title("Expanding Cholesky vs. refactorising at every SGS step\n"
                 "same points, same random numbers, identical simulated values", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.grid(True, which="major", color=GRID, lw=0.6)
    return _save(fig, path)
