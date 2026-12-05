# How to read `policy_summary` and `nacn_savings`

These two tables summarise the final run: 100 SGS realizations × 21 operating policies × 2 stages = 4,200 DRS runs (`python -m sgs_drs full`). Both are produced from `kpi_runs.csv`, which has one row per (realization, policy, stage).

**Reproducible.** Every random draw comes from fixed seeds: the synthetic geology and hard data use seed 20261201, and the SGS uses master seed 527 for each realization and panel. On 4 Dec 2026, realizations 0 and 99 recomputed from scratch equalled the cached ones exactly (maximum difference 0.0). The mine plan is fixed and does not depend on the realizations, as in Ref04.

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

The risk is an **Ore 2 stockout**. When the oxide pile runs out, the plant is fed only sulphide, at 3.2 kg/t NaCN, with lower gold recovery.

---

## 2. `policy_summary.csv` (and `.md`)

**One row = one policy (stage, X, Y/X), summarised over the 100 realizations.** Each realization is an equally likely version of the orebody, so the spread across them is the geological risk.

### Columns

| Column | What it is | Unit |
|---|---|---|
| `stage`, `x`, `y_over_x` | The policy: stage, target stockpile X, trigger Y/X | –, t, fraction |
| `throughput_tpd_mean` | Average tonnes milled per day over the stage, shutdowns included; mean over the 100 realizations | t/d |
| `throughput_tpd_p10`, `_p90` | Same, but the 10th and 90th percentile across realizations. 80% of the realizations fall between them. | t/d |
| `nacn_kgpt_mean` | Average cyanide per tonne milled. Each operating mode has a fixed rate (Ref04 Tables 4–5), weighted by the tonnes milled in that mode. This is the **headline NaCN KPI**. | kg NaCN / t |
| `nacn_kgpt_max`, `_min` | Highest and lowest value of that average among the 100 realizations (Ref04 Tables 6–7 format) | kg/t |
| `nacn_block_kgpt_mean` | Second NaCN KPI: the simulated SGS NaCN of the blocks actually fed, rather than the fixed rate of each mode | kg/t |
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
| 2,237 t/d (2,120–2,332) | 2.31 kg/t | 8 / 19 days | 13.2% | 4.73 M$/yr |

In words:
- With an 8 kt stockpile and a recuperative trigger at 6 kt of oxide (75% of 8 kt), the mill averages about 2,237 t/d.
- In 8 of 10 orebodies it averages between 2,120 and 2,332 t/d.
- The oxide pile is empty for about 8 days in a typical orebody, and up to 19 days in a bad one, over the 720-day stage.
- About 1 campaign in 8 is hit by a stockout.

### Reading down one block (the trade-off)

Keep stage and X fixed and read down Y/X. Stage 2, X = 8 kt:

| Y/X | Throughput (t/d) | Stockout days P50 / P90 | P(campaign stockout) | NaCN (kg/t) |
|---|---|---|---|---|
| 0 | 2,482 | 62 / 89 | 60.0% | 2.34 |
| 0.25 | 2,352 | 18 / 29 | 23.1% | 2.32 |
| 0.50 | 2,282 | 14 / 24 | 17.6% | 2.32 |
| 0.75 | 2,237 | 8 / 19 | 13.2% | 2.31 |
| 0.90 | 2,193 | 7 / 21 | 11.7% | 2.31 |
| 1 | 1,748 | 0 / 0 | 0.1% | 2.23 |

How to read it:
- Raising the trigger buys **fewer stockouts at the cost of throughput**. That is the trade-off the brief asks us to quantify.
- The first step (0 → 0.25) is the cheap one: 5.2% of throughput removes 71% of the stockout days.
- After 0.75 you pay a lot of throughput for almost no extra protection.
- At Y/X = 1 the plant is always recuperative and throughput collapses by 30%.

### Reading across X (the design decision)

Fix Y/X and compare X = 6, 8 and 10 kt:
- **Stage 2:** a bigger pad gives both more throughput and fewer stockouts. At Y/X = 0.5, median stockout days are 21 → 14 → 8 for X = 6, 8 and 10 kt, and throughput rises by 121 t/d. This is the large-scale design lever: the stockpile pad capacity.
- **Stage 1:** the pad helps less (32 → 26 → 21 days for X = 4, 5 and 6 kt at Y/X = 0.5). The cost of the trigger there is config B running out of sulphide, because B is set for 45% Ore 1 and the ground gives 30% (see RESULTS.md, finding 4).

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
| 1, 5 kt | 3.39 → 3.03 M$/yr | −10.5% | −10.2% |
| 2, 8 kt | 5.29 → 4.73 M$/yr | −10.7% | −9.8% |

### Three things to know before quoting these numbers

1. **Most of the "saving" comes from milling less.** The cost is per year, so when throughput drops about 10%, the bill drops with it. The per-tonne figure, `nacn_kgpt_mean` in the summary, is the fair comparison:
   - Stage 1: 2.061 → 2.051 kg/t (−0.5%).
   - Stage 2: 2.337 → 2.314 kg/t (−1.0%). The recuperative config D itself uses 2.5 kg/t.

   Ref04 Table 8 shows a similar yearly saving in Stage 2 (13–15%), but there it comes mostly from NaCN per tonne (2.35 → 2.09 kg/t). That drop cannot be reached with the Ref04 Table 5 doses (RESULTS.md, Section 5.5). In our model the benefit of the trigger is the large drop in stockouts.
2. **The `max` and `min` rows compare different realizations.** Each is the max or min of its own column, not the same orebody under two policies. That is why their changes differ so much from the mean (Stage 1, X = 5 kt: −4.1% for `max`, −15.5% for `min`): the cheapest orebody at Y/X = 0 is not the cheapest one at 0.75. For a paired comparison, use `kpi_runs.csv`, matching on `realization`.
3. **The dollars do not justify the trigger on their own.** Stage 2, X = 8 kt, going from Y/X 0 to 0.75:
   - NaCN saves about 0.56 M$/yr and recovery loss falls by about 0.24 M$/yr.
   - Lost throughput rises by about 41 M$/yr (30 → 70).

   The case for the trigger is therefore the cost of a stockout that this model does not price: an unstable leach circuit, cyanide supply logistics, and environmental limits on the tailings. The report has to argue that, or choose the trigger from a tolerated stockout risk. The optimiser does this with a 25% limit and picks Y/X ≈ 19% in Stage 2 and 83% in Stage 1.

---

## 4. Where to go next

- `kpi_runs.csv`: one row per run and stage, with all 43 columns. Use it for anything per realization, such as paired differences or histograms.
- `nacn_dose_line.csv` (and `.md`): how far each stage's NaCN per tonne lies from the line 1.6 + 1.6 × sulphide share, and how much of the variance of the yearly NaCN cost the throughput alone explains (RESULTS.md, "Keeping the throughput").
- Figures:
  - `08_stage*_kpis.png`: these tables as curves.
  - `09_tradeoff.png`: throughput against stockout days.
  - `10_costs.png`: NaCN cost and metal lost to recovery, per tonne milled.
  - `11_mode_shares.png`: time in each mode.
- `RESULTS.md`: the findings written up for the report.
