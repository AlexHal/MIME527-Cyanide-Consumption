# How to read `policy_summary` and `nacn_savings`

These two tables summarise the final run: 100 SGS realizations × 21 operating policies × 2 stages = 4,200 DRS runs (`python -m sgs_drs full`). Both are produced from `kpi_runs.csv`, which has one row per (realization, policy, stage). All three are in the run folder, e.g. `output/full-contact-block/`. The example numbers below are from the model B run described in `RESULTS.md`.

**Reproducible.** Every random draw comes from fixed seeds: the synthetic geology and hard data use seed 20261201, and the SGS uses master seed 527 for each realization and panel. On 4 Dec 2026, realizations 0 and 99 recomputed from scratch equalled the cached ones exactly (maximum difference 0.0). The mine plan is fixed and does not depend on the realizations, as in Ref04.

**One thing to know first.** In model B (`contact`) the ore type of a block is set by its position relative to the oxide/sulphide contact, and the contact is assumed known. Every parcel therefore has the same Ore 1 and Ore 2 tonnes in every realization, so throughput, stockouts, surge days and time in each mode are the same in all 100 realizations: their P10, P50 and P90 are equal. Only the NaCN per tonne, and the NaCN cost, vary across realizations. In model A (`threshold`) the ore type comes from the simulated NaCN (at least 2.4 kg/t is Ore 1), so the ore split, throughput and stockouts vary across realizations as well.

---

## 1. The setup in one paragraph

The mill is fed from two stockpiles:
- **Ore 1** is sulphide, which consumes a lot of cyanide.
- **Ore 2** is oxide, which consumes little cyanide. This is the **critical ore**.

Each stage has a target total stockpile **X**:
- Stage 1 runs from day 0 to day 780 with configurations A/B.
- Stage 2 runs from day 780 to day 1,500 with configurations C/D.

At every 1-day shutdown between 29-day campaigns, the operator looks at Ore 2:
- If Ore 2 ≤ **Y**, the next campaign runs the **recuperative** configuration (B or D). It is slower, but it eats less oxide.
- Otherwise the next campaign runs the **productive** configuration (A or C).

The policy is written as **Y/X**, the trigger as a share of the target:
- **Y/X = 0** means never recuperative.
- **Y/X = 1** means always recuperative.

The risk is an **Ore 2 stockout**. When the oxide pile runs out, the plant is fed only sulphide, at high NaCN and with lower gold recovery. In this model the plant also often runs out of sulphide (**Ore 1 stockout**) and is then fed only oxide, at a lower rate (RESULTS.md, Section 4).

---

## 2. `policy_summary.csv` (and `.md`)

**One row = one policy (stage, X, Y/X), summarised over the 100 realizations.** Each realization is an equally likely version of the orebody, so the spread across them is the geological risk. Here that spread shows only in the NaCN columns.

### Columns

| Column | What it is | Unit |
|---|---|---|
| `stage`, `x`, `y_over_x` | The policy: stage, target stockpile X, trigger Y/X | –, t, fraction |
| `throughput_tpd_mean` | Average tonnes milled per day over the stage, shutdowns included; mean over the 100 realizations | t/d |
| `throughput_tpd_p10`, `_p90` | Same, but the 10th and 90th percentile across realizations. 80% of the realizations fall between them. | t/d |
| `nacn_kgpt_mean` | Average cyanide per tonne milled: the simulated SGS NaCN of the ore actually fed. This is the **headline NaCN KPI**. | kg NaCN / t |
| `nacn_kgpt_max`, `_min` | Highest and lowest value of that average among the 100 realizations (Ref04 Tables 6–7 format) | kg/t |
| `nacn_block_kgpt_mean` | The same value as `nacn_kgpt_mean` in this model. The Ref04 Table 4–5 mode doses (a fixed rate per operating mode) are in `kpi_runs.csv` as `nacn_mode_kgpt` | kg/t |
| `nacn_cost_musd_per_yr_mean` | Cyanide bill: tonnes NaCN × $2,500/t, per year | M$/yr |
| `ore2_stockout_days_p50`, `_p90` | Days in the stage with the oxide pile empty: median, and the bad case that only 10% of realizations exceed | days |
| `p_campaign_ore2_stockout_mean` | Share of campaigns that had at least one Ore 2 stockout. **This is the stockout risk.** | fraction |
| `surge_days_mean` | Days the mine ran faster than the mill to refill the pile that was running short | days |
| `recovery_loss_musd_per_yr_mean` | Gold and silver lost because sulphide-only feed recovers less (Au 93.5% → 92.7%, Ag 85.7% → 84.0%, Ref04 Table 1) | M$/yr |
| `lost_throughput_musd_per_yr_mean` | Value of the tonnes **not** milled because the plant ran below the productive regular rate (A: 2,000 t/d, C: 2,750 t/d) | M$/yr |
| `excavated_t_mean` | Everything mined in the stage, ore plus development waste | t |
| `processed_t_mean` | Ore milled in the stage | t |

**Two reading rules:**
- **Mean or P50 is the typical case; P90 is the bad case.** The report should quote both. The decision is about risk, not only about the average.
- **Compare rows, not absolute values, for the $ columns.** `lost_throughput_musd_per_yr` is measured against the nameplate productive rate. It is therefore never zero: contingency and recuperative modes are always slower. The difference between two policies is what matters.

### Example: reading one row

Stage 2, X = 8 kt, Y/X = 0.75:

| throughput mean (P10–P90) | NaCN | stockout days P50 / P90 | P(campaign stockout) | NaCN cost |
|---|---|---|---|---|
| 1,891 t/d (1,891–1,891) | 2.04 kg/t (1.85–2.25 over the 100 realizations) | 21 / 21 days | 8.3% | 3.52 M$/yr |

In words:
- With an 8 kt stockpile and a recuperative trigger at 6 kt of oxide (75% of 8 kt), the mill averages 1,891 t/d in every orebody.
- The oxide pile is empty for 21 days over the 720-day stage, in every orebody.
- 2 of the 24 campaigns are hit by an Ore 2 stockout.
- The NaCN per tonne depends on the orebody: 2.04 kg/t on average, from 1.85 to 2.25 kg/t across the 100 realizations.

### Reading down one block (the trade-off)

Keep stage and X fixed and read down Y/X. Stage 2, X = 8 kt:

| Y/X | Throughput (t/d) | Stockout days P50 / P90 | P(campaign stockout) | NaCN (kg/t) |
|---|---|---|---|---|
| 0 | 2,200 | 70 / 70 | 54.2% | 2.12 |
| 0.25 | 1,992 | 29 / 29 | 20.8% | 2.06 |
| 0.50 | 1,921 | 2 / 2 | 4.2% | 2.04 |
| 0.75 | 1,891 | 21 / 21 | 8.3% | 2.04 |
| 0.90 | 1,834 | 0 / 0 | 0.0% | 2.04 |
| 1 | 1,540 | 0 / 0 | 0.0% | 1.89 |

How to read it:
- Raising the trigger buys **fewer stockouts at the cost of throughput**. That is the trade-off the brief asks us to quantify.
- The first step (0 → 0.25) cuts the stockout days from 70 to 29 for 9.5% of throughput.
- The curve is not smooth (0.75 has more stockout days than 0.50). Each row is one deterministic run of the plan, and a small change in the trigger can move a campaign switch across a monthly swing of the feed.
- At Y/X = 1 the plant is always recuperative and throughput falls by 30%.

### Reading across X (the design decision)

Fix Y/X and compare X = 6, 8 and 10 kt:
- **Stage 1:** a bigger pad gives both more throughput and fewer stockouts. At Y/X = 0.5, stockout days are 20 → 12 → 9 for X = 4, 5 and 6 kt, and throughput rises by 36 t/d.
- **Stage 2:** the bigger pad cuts the stockouts (9 → 2 → 1 days at Y/X = 0.5 for X = 6, 8 and 10 kt), but the throughput does not rise steadily with X. The cost of the trigger there is the plant running out of sulphide: D is set for 55% Ore 1 and C for 40%, and the plan gives about 39% (RESULTS.md, Section 4).

---

## 3. `nacn_savings.csv` (and `.md`)

This table compares the cyanide bill of **never recuperative (Y/X = 0)** with the **Ref04 policy (Y/X = 0.75)**. It follows the format of Ref04 Table 8.

**One row = one (stage, X, statistic).**

| Column | What it is |
|---|---|
| `statistic` | `mean`, `max` or `min` of the yearly NaCN cost across the 100 realizations |
| `cost_yx0_musd` | NaCN cost at Y/X = 0 (M$/yr) |
| `cost_yx0.75_musd` | NaCN cost at Y/X = 0.75 (M$/yr) |
| `change_pct` | (cost at 0.75 − cost at 0) / cost at 0. **Negative = saving.** |
| `throughput_change_pct` | Change in mean throughput between the same two policies. It is the same on all three rows of a block. |

### Base cases

| Stage, X | Cost at Y/X = 0 → 0.75 (mean) | Change | Throughput change |
|---|---|---|---|
| 1, 5 kt | 2.78 → 2.57 M$/yr | −7.4% | −8.1% |
| 2, 8 kt | 4.26 → 3.52 M$/yr | −17.3% | −14.0% |

### Three things to know before quoting these numbers

1. **Most of the "saving" comes from milling less.** The cost is per year, so when throughput drops, the bill drops with it. The per-tonne figure, `nacn_kgpt_mean` in the summary, is the fair comparison:
   - Stage 1: 1.839 → 1.853 kg/t (+0.8%).
   - Stage 2: 2.120 → 2.040 kg/t (−3.8%). Most of this drop is timing: the slower Stage 1 leaves Stage 2 milling earlier, less sulphidic parts of the plan (RESULTS.md, Section 4).

   Ref04 Table 8 shows a similar yearly saving in Stage 2 (12.5–14.6%), but there it comes mostly from NaCN per tonne (2.35 → 2.09 kg/t) at nearly the same throughput (RESULTS.md, Section 5.5). In our model the benefit of the trigger is the drop in Ore 2 stockouts.
2. **The `max` and `min` rows compare different realizations.** Each is the max or min of its own column, not the same orebody under two policies. Here the throughput is the same in every realization, so the three rows give similar changes (Stage 2, X = 8 kt: −16.8% to −18.0%). For a paired comparison, use `kpi_runs.csv`, matching on `realization`.
3. **The dollars do not justify the trigger on their own.** Stage 2, X = 8 kt, going from Y/X 0 to 0.75:
   - NaCN saves about 0.74 M$/yr and recovery loss falls by about 0.22 M$/yr.
   - Lost throughput rises by about 54 M$/yr (79 → 133).

   The case for the trigger is therefore the cost of a stockout that this model does not price: an unstable leach circuit, cyanide supply logistics, and environmental limits on the tailings. The report has to argue that, or choose the trigger from a tolerated stockout risk. The optimiser does this with a 25% limit and picks Y/X ≈ 25% in both stages.

---

## 4. Where to go next

- `kpi_runs.csv`: one row per run and stage, with all 43 columns. Use it for anything per realization, such as paired differences or histograms.
- `nacn_dose_line.csv` (and `.md`): how far each stage's NaCN per tonne lies from the line 1.6 + 1.6 × sulphide share that the Table 5 doses follow, and how much of the variance of the yearly NaCN cost the throughput alone explains (RESULTS.md, Section 4, "NaCN per tonne").
- Figures:
  - `08_stage*_kpis.png`: these tables as curves.
  - `09_tradeoff.png`: throughput against stockout days.
  - `10_costs.png`: NaCN cost and metal lost to recovery, per tonne milled.
  - `11_mode_shares.png`: time in each mode.
- `RESULTS.md`: the findings written up for the report.
