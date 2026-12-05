"""Summary tables (in the style of Ref04 Tables 6-8) and SGS validation statistics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .variogram import experimental_variogram


def policy_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (stage, X, Y/X): mean and spread over the realizations.

    Like Ref04 Tables 6-7: the mean throughput and the max/mean/min of the average NaCN
    across realizations, plus P10/P50/P90 for the stockout and cost KPIs.
    """
    g = df.groupby(["stage", "x", "y_over_x"])
    out = pd.DataFrame({
        "throughput_tpd_mean": g.throughput_tpd.mean(),
        "throughput_tpd_p10": g.throughput_tpd.quantile(0.1),
        "throughput_tpd_p90": g.throughput_tpd.quantile(0.9),
        "nacn_kgpt_max": g.nacn_kgpt.max(),
        "nacn_kgpt_mean": g.nacn_kgpt.mean(),
        "nacn_kgpt_min": g.nacn_kgpt.min(),
        "nacn_block_kgpt_mean": g.nacn_block_kgpt.mean(),
        "nacn_cost_musd_per_yr_mean": g.nacn_cost_musd_per_yr.mean(),
        "ore2_stockout_days_p50": g.ore2_stockout_days.median(),
        "ore2_stockout_days_p90": g.ore2_stockout_days.quantile(0.9),
        "p_campaign_ore2_stockout_mean": g.p_campaign_ore2_stockout.mean(),
        "surge_days_mean": g.surge_days.mean(),
        "recovery_loss_musd_per_yr_mean": g.recovery_loss_musd_per_yr.mean(),
        "lost_throughput_musd_per_yr_mean": g.lost_throughput_musd_per_yr.mean(),
        "excavated_t_mean": g.excavated_t.mean(),
        "processed_t_mean": g.processed_t.mean(),
    })
    return out.reset_index()


def savings_table(df: pd.DataFrame, base_yx: float = 0.0, policy_yx: float = 0.75) -> pd.DataFrame:
    """NaCN cost at Y/X = 0 (never recuperative) against Y/X = 0.75 (Ref04 Table 8)."""
    rows = []
    for (stage, x), d in df.groupby(["stage", "x"]):
        a = d[np.isclose(d.y_over_x, base_yx)].nacn_cost_musd_per_yr
        b = d[np.isclose(d.y_over_x, policy_yx)].nacn_cost_musd_per_yr
        ta = d[np.isclose(d.y_over_x, base_yx)].throughput_tpd.mean()
        tb = d[np.isclose(d.y_over_x, policy_yx)].throughput_tpd.mean()
        for stat, fa, fb in (("max", a.max(), b.max()), ("mean", a.mean(), b.mean()), ("min", a.min(), b.min())):
            rows.append({"stage": stage, "x": x, "statistic": stat,
                         f"cost_yx{base_yx:g}_musd": fa, f"cost_yx{policy_yx:g}_musd": fb,
                         "change_pct": 100 * (fb - fa) / fa,
                         "throughput_change_pct": 100 * (tb - ta) / ta})
    return pd.DataFrame(rows)


def nacn_dose_line(df: pd.DataFrame, drs_cfg) -> pd.DataFrame:
    """Why the policy cannot cut NaCN per tonne at a given throughput.

    The doses of Ref04 Tables 4-5 lie close to the straight line between the all-oxide
    (s = 0) and all-sulphide (s = 1) contingency doses, where s is the Ore 1 share of the
    feed. Per stage: the line, how far the runs' NaCN per tonne lies from it, and the share of
    the variance of the yearly NaCN cost that the throughput alone explains (R squared).
    """
    rows = []
    for stage, st in ((1, drs_cfg.stage1), (2, drs_cfg.stage2)):
        d = df[df.stage == stage]
        if d.empty:
            continue
        lo, hi = st.recuperative.contingency_nacn, st.productive.contingency_nacn
        res = d.nacn_kgpt - (lo + (hi - lo) * d.feed_sulphide_fraction)
        r = np.corrcoef(d.nacn_cost_musd_per_yr, d.throughput_tpd)[0, 1] if len(d) > 1 else np.nan
        rows.append({"stage": stage, "line_kgpt_at_s0": lo, "line_kgpt_at_s1": hi,
                     "runs_from_line_min_kgpt": res.min(), "runs_from_line_max_kgpt": res.max(),
                     "r2_nacn_cost_vs_throughput": r ** 2})
    return pd.DataFrame(rows)


def ks_statistic(sample: np.ndarray, ref_values: np.ndarray, ref_weights: np.ndarray) -> float:
    """Kolmogorov-Smirnov distance between a sample's CDF and a weighted reference CDF."""
    o = np.argsort(ref_values)
    rv, rc = ref_values[o], np.cumsum(ref_weights[o]) / ref_weights.sum()
    s = np.sort(sample)
    grid = np.union1d(rv, np.quantile(s, np.linspace(0, 1, 501)))
    f_s = np.searchsorted(s, grid, side="right") / len(s)
    f_r = np.concatenate([[0.0], rc])[np.searchsorted(rv, grid, side="right")]
    return float(np.max(np.abs(f_s - f_r)))


def chi_square_histogram(sample: np.ndarray, ref_values: np.ndarray, ref_weights: np.ndarray,
                         bin_width: float = 0.5, min_expected: float = 5.0) -> tuple[float, int, float]:
    """Chi-square goodness of fit of the data histogram to a realization histogram (Ref04).

    Observed counts: the data in bins of ``bin_width`` kg/t, weighted by the declustering
    weights and scaled to the number of data. Expected counts: the number of data times the
    realization's share in each bin. Bins with an expected count below ``min_expected`` are
    merged into their neighbour. Returns (chi-square, degrees of freedom, p-value).
    """
    from scipy.stats import chi2

    n = len(ref_values)
    top = max(float(np.max(sample)), float(np.max(ref_values)))
    edges = np.arange(0.0, top + bin_width, bin_width)
    edges[-1] = np.inf
    w = np.asarray(ref_weights, float)
    obs = np.histogram(ref_values, edges, weights=w * n / w.sum())[0]
    exp = n * np.histogram(sample, edges)[0] / len(sample)
    o_m, e_m, o_acc, e_acc = [], [], 0.0, 0.0
    for o, e in zip(obs, exp):                 # merge small bins forward
        o_acc, e_acc = o_acc + o, e_acc + e
        if e_acc >= min_expected:
            o_m.append(o_acc)
            e_m.append(e_acc)
            o_acc = e_acc = 0.0
    if e_acc > 0:                              # leftover tail joins the last bin
        o_m[-1] += o_acc
        e_m[-1] += e_acc
    o_m, e_m = np.array(o_m), np.array(e_m)
    stat = float(np.sum((o_m - e_m) ** 2 / e_m))
    dof = len(e_m) - 1
    return stat, dof, float(chi2.sf(stat, dof))


def sgs_validation(setup, reals: np.ndarray, n_variogram: int = 5) -> dict:
    """Checks that the realizations honour the data, the histogram and the variogram."""
    hd = setup.hard
    nodes, data_scores = setup.sgs_inputs.hard_nodes, setup.sgs_inputs.hard_scores
    data_values = setup.transform.back(data_scores)
    honour = float(np.max(np.abs(reals[:, nodes] - data_values[None, :])))
    vein = setup.truth.vein                      # only nodes inside the vein are simulated
    reals = reals[:, vein]
    ks = [ks_statistic(r, hd.nacn.to_numpy(), setup.decl.weights) for r in reals]
    chi = [chi_square_histogram(r, hd.nacn.to_numpy(), setup.decl.weights) for r in reals]
    scores = setup.transform.forward(reals)
    rng = np.random.default_rng(0)
    sub_v = rng.choice(reals.shape[1], 1500, replace=False)
    sub = np.flatnonzero(vein)[sub_v]
    xy = setup.grid.xy[sub]
    ang = setup.cfg.variogram.major_angle_deg
    vg = []
    for r in scores[:n_variogram]:
        lags, gam, cnt = experimental_variogram(xy, r[sub_v], ang, lag=15, n_lags=10)
        vg.append(gam)
    h = lags
    model = setup.vario.gamma_from_offsets(h * np.cos(np.deg2rad(ang)), h * np.sin(np.deg2rad(ang)))
    return {
        "n_realizations": int(len(reals)),
        "hard_data_max_abs_error_kgpt": honour,
        "ks_mean": float(np.mean(ks)),
        "ks_max": float(np.max(ks)),
        # Chi-square of the declustered data histogram against each realization (Ref04:
        # 11.22, p = 0.19 for realization 39). p > 0.05: histograms not significantly different.
        "chi2_median": float(np.median([c[0] for c in chi])),
        "chi2_dof": int(np.median([c[1] for c in chi])),
        "chi2_p_median": float(np.median([c[2] for c in chi])),
        "chi2_share_p_above_0_05": float(np.mean([c[2] > 0.05 for c in chi])),
        "declustered_data_mean": float(setup.decl.declustered_mean),
        "naive_data_mean": float(setup.decl.naive_mean),
        "realization_mean_avg": float(reals.mean()),
        "truth_mean": float(setup.truth.nacn[vein].mean()),
        "normal_score_mean_avg": float(scores.mean()),
        "normal_score_var_avg": float(scores.var(axis=1).mean()),
        "sulphide_fraction_avg": float((reals >= setup.cfg.mine.ore_type_threshold).mean()),
        "sulphide_fraction_truth": float(setup.truth.is_sulphide[vein].mean()),
        "variogram_lags_m": [round(float(x), 1) for x in h],
        "variogram_model": [round(float(x), 3) for x in model],
        "variogram_realizations_mean": [round(float(x), 3) for x in np.nanmean(vg, axis=0)],
        "declustering_cell_m": float(setup.decl.best_cell_size),
    }


def write_markdown(df: pd.DataFrame, path: Path, floatfmt: str = ".3g") -> None:
    """Small dependency-free markdown table writer."""
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        cells = [format(v, floatfmt) if isinstance(v, (float, np.floating)) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
