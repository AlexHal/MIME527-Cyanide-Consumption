# How to read `policy_summary` and `nacn_savings`

These two tables summarise a `full` run: 100 SGS realizations × 21 operating policies (3 X levels × 7 Y/X) = 2,100 DRS runs, each covering both stages. Both are produced from `kpi_runs.csv`, which has one row per (realization, policy, stage), 4,200 rows. All three are in the run folder, e.g. `output/full-threshold-block/`. The example numbers below are from model A (`threshold`) with the SGS block NaCN (`output/full-threshold-block/`), from the 8 December 2026 run described in `RESULTS.md`. Model B is noted where it reads differently.

**Reproducible.** Every random draw comes from fixed seeds: the synthetic geology and hard data use seed 20261201, and the SGS uses master seed 527 for each realization and panel. On 8 December 2026, realizations 0 and 99 of both models, recomputed from scratch with single-threaded BLAS, equalled the cached ones exactly (maximum difference 0.0). The mine plan is fixed and does not depend on the realizations, as in Ref04.

**One thing to know first.** In model B (`contact`) the ore type of a block is set by its position relative to the oxide/sulphide contact, and the contact is assumed known. Every parcel therefore has the same Ore 1 and Ore 2 tonnes in every realization, so throughput, stockouts, surge days and time in each mode are the same in all 100 realizations: their P10, P50 and P90 are equal. Only the NaCN per tonne, and the NaCN cost, vary across realizations. In model A (`threshold`) the ore type comes from the simulated NaCN (at least 2.4 kg/t is Ore 1), so the ore split, throughput and stockouts vary across realizations as well.

**Which NaCN.** A run made with `--nacn block` (the default, folders ending in `-block`) reports the simulated NaCN of the ore milled as its headline NaCN. A run made with `--nacn mode` (folders ending in `-mode`) reports the Ref04 Table 4–5 dose of each operating mode instead. All other columns are identical in the two runs.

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

The risk is an **Ore 2 stockout**. When the oxide pile runs out, the plant is fed only sulphide, at high NaCN and with lower gold recovery. In both models the plant also runs out of sulphide at times (**Ore 1 stockout**) and is then fed only oxide, at a lower rate (RESULTS.md, Section 4).

---

## 2. `policy_summary.csv` (and `.md`)

**One row = one policy (stage, X, Y/X), summarised over the 100 realizations.** Each realization is an equally likely version of the orebody, so the spread across them is the geological risk. In model A that spread shows in every column; in model B only in the NaCN columns.

### Columns

| Column | What it is | Unit |
|---|---|---|
| `stage`, `x`, `y_over_x` | The policy: stage, target stockpile X, trigger Y/X | –, t, fraction |
| `throughput_tpd_mean` | Average tonnes milled per day over the stage, shutdowns included; mean over the 100 realizations | t/d |
| `throughput_tpd_p10`, `_p90` | Same, but the 10th and 90th percentile across realizations. 80% of the realizations fall between them. | t/d |
| `nacn_kgpt_mean` | Average cyanide per tonne milled. This is the **headline NaCN KPI**: the simulated SGS NaCN of the ore actually fed in a `--nacn block` run, the Table 4–5 mode doses in a `--nacn mode` run. | kg NaCN / t |
| `nacn_kgpt_max`, `_min` | Highest and lowest value of that average among the 100 realizations (Ref04 Tables 6–7 format) | kg/t |
| `nacn_block_kgpt_mean` | Always the SGS NaCN of the ore fed, so equal to `nacn_kgpt_mean` in a `--nacn block` run. The mode doses are in `kpi_runs.csv` as `nacn_mode_kgpt` in both runs | kg/t |
| `nacn_cost_musd_per_yr_mean` | Cyanide bill: tonnes NaCN (headline measure) × $2,500/t, per year | M$/yr |
| `ore2_stockout_days_p50`, `_p90` | Days in the stage with the oxide pile empty: median, and the bad case that only 10% of realizations exceed | days |
| `p_campaign_ore2_stockout_mean` | Share of campaigns that had at least one Ore 2 stockout. **This is the stockout risk.** | fraction |
| `surge_days_mean` | Days the mine ran faster than the mill to refill the pile that was running short | days |
| `recovery_loss_musd_per_yr_mean` | Gold and silver lost because sulphide-only feed recovers less (Au 93.5% → 92.7%, Ag 85.7% → 84.0%, Ref04 Table 1) | M$/yr |
| `lost_throughput_musd_per_yr_mean` | Value of the tonnes **not** milled because the plant ran below the productive regular rate (A: 2,000 t/d, C: 2,750 t/d) | M$/yr |
| `excavated_t_mean` | Everything mined in the stage, ore plus development waste | t |
| `processed_t_mean` | Ore milled in the stage | t |

**Two reading rules:**
- **Mean or P50 is the typical case; P90 is the bad case.** The report should quote both. The decision is about risk, not only about the average.
- **Compare rows, not absolute values, for the $ columns.** `lost_throughput_musd_per_yr` is measured against the nameplate productive rate. Contingency and recuperative modes are always slower, so it is zero only when the plant never leaves the productive rate (model B, Stage 2, Y/X ≤ 0.5). The difference between two policies is what matters.

### Example: reading one row

Model A, Stage 2, X = 8 kt, Y/X = 0.75:

| throughput mean (P10–P90) | NaCN mean (min–max) | stockout days P50 / P90 | P(campaign stockout) | NaCN cost |
|---|---|---|---|---|
| 2,237 t/d (2,120–2,332) | 2.326 kg/t (2.16–2.49) | 8 / 19 days | 13.2% | 4.75 M$/yr |

In words:
- With an 8 kt stockpile and a recuperative trigger at 6 kt of oxide (75% of 8 kt), the mill averages 2,237 t/d. In 80% of the orebodies it averages between 2,120 and 2,332 t/d.
- The oxide pile is empty for 8 days of the 720-day stage in the median orebody, and for more than 19 days in the worst 10%.
- 13.2% of the campaigns, about 3 of the 24, are hit by an Ore 2 stockout.
- The NaCN per tonne averages 2.326 kg/t, from 2.16 to 2.49 kg/t across the 100 realizations.

### Reading down one block (the trade-off)

Keep stage and X fixed and read down Y/X. Model A, Stage 2, X = 8 kt:

| Y/X | Throughput (t/d) | Stockout days P50 / P90 | P(campaign stockout) | NaCN (kg/t) |
|---|---|---|---|---|
| 0 | 2,482 | 62 / 89 | 60.0% | 2.338 |
| 0.10 | 2,396 | 27 / 41 | 32.1% | 2.329 |
| 0.25 | 2,352 | 18 / 29 | 23.1% | 2.327 |
| 0.50 | 2,282 | 14 / 24 | 17.6% | 2.328 |
| 0.75 | 2,237 | 8 / 19 | 13.2% | 2.326 |
| 0.90 | 2,193 | 7 / 21 | 11.7% | 2.325 |
| 1 | 1,748 | 0 / 0 | 0.1% | 2.217 |

How to read it:
- Raising the trigger buys **fewer stockouts at the cost of throughput**. That is the trade-off the brief asks us to quantify.
- The first step (0 → 0.25) cuts the median stockout days from 62 to 18 for 5.2% of throughput.
- Beyond 0.25 the stockouts fall more slowly (18 → 14 → 8 → 7 days) while the throughput keeps falling.
- The NaCN per tonne hardly moves until Y/X = 1.
- At Y/X = 1 the plant is always recuperative and throughput falls by 30%.

Model B's Stage 2 block is almost flat: 2,658 t/d and no Ore 2 stockout at every Y/X up to 0.50, and 2,611 t/d at 0.75–0.90. The uncapped mine surge keeps the plant on C (RESULTS.md, Section 4.2). Model B's trade-off shows in Stage 1.

### Reading across X (the design decision)

Fix Y/X and compare the three X levels:
- **Model A, both stages:** a bigger pad gives both more throughput and fewer stockouts. At Y/X = 0.5, the median stockout days are 32 → 26 → 21 in Stage 1 (X = 4, 5 and 6 kt), with throughput up by 61 t/d, and 21 → 14 → 8 in Stage 2 (X = 6, 8 and 10 kt), with throughput up by 121 t/d.
- **Model B:** Stage 1 behaves the same way (24 → 12 → 9 days, throughput up by 47 t/d). Stage 2 does not change with X up to Y/X = 0.5.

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

From the `-block` runs (SGS block NaCN). The `-mode` runs give the costs with the Table 5 doses (RESULTS.md, Section 4.5).

| Model, stage, X | Cost at Y/X = 0 → 0.75 (mean) | Change | Throughput change |
|---|---|---|---|
| A, 1, 5 kt | 3.19 → 2.83 M$/yr | −11.1% | −10.2% |
| A, 2, 8 kt | 5.30 → 4.75 M$/yr | −10.3% | −9.8% |
| B, 1, 5 kt | 2.90 → 2.69 M$/yr | −7.2% | −8.0% |
| B, 2, 8 kt | 5.30 → 5.18 M$/yr | −2.1% | −1.8% |

### Three things to know before quoting these numbers

1. **Most of the "saving" comes from milling less.** The cost is per year, so when throughput drops, the bill drops with it. The per-tonne figure, `nacn_kgpt_mean` in the summary, is the fair comparison:
   - Model A: Stage 1 1.938 → 1.915 kg/t (−1.2%); Stage 2 2.338 → 2.326 kg/t (−0.5%).
   - Model B: Stage 1 1.923 → 1.938 kg/t (+0.8%); Stage 2 2.184 → 2.176 kg/t (−0.4%).

   Ref04 Table 8 shows a similar yearly saving in Stage 2 (12.5–14.6%), but there it comes mostly from NaCN per tonne (2.35 → 2.09 kg/t) at nearly the same throughput (RESULTS.md, Section 5.6). In our models the benefit of the trigger is the drop in Ore 2 stockouts.
2. **The `max` and `min` rows compare different realizations.** Each is the max or min of its own column, not the same orebody under two policies. In model A they can tell a very different story from the mean (Stage 1, X = 5 kt: −4.8% for `max`, −11.1% for `mean`, −16.6% for `min`). In model B the throughput is the same in every realization, so the three rows give similar changes (Stage 2, X = 8 kt: −2.1% to −2.4%). For a paired comparison, use `kpi_runs.csv`, matching on `realization`.
3. **The dollars do not justify the trigger on their own.** Model A, Stage 2, X = 8 kt, going from Y/X 0 to 0.75:
   - NaCN saves about 0.55 M$/yr and recovery loss falls by about 0.24 M$/yr.
   - Lost throughput rises by about 41 M$/yr (29.7 → 70.4).

   The case for the trigger is therefore the cost of a stockout that this model does not price: an unstable leach circuit, cyanide supply logistics, and environmental limits on the tailings. The report has to argue that, or choose the trigger from a tolerated stockout risk. The optimiser does this with a 25% limit on the share of campaigns with an Ore 2 stockout (RESULTS.md, Section 6). For model A it picks Y/X ≈ 83% in Stage 1 and ≈ 19% in Stage 2. For model B it picks 35% in Stage 1, but every value tried from 27% to 42% gives the same result; in Stage 2 every Y/X up to 75% gives the same result.

---

## 4. Where to go next

- `kpi_runs.csv`: one row per run and stage, with all 46 columns. Use it for anything per realization, such as paired differences or histograms.
- `nacn_dose_line.csv` (and `.md`): how far each stage's NaCN per tonne lies from the line 1.6 + 1.6 × sulphide share that the Table 5 doses follow, and how much of the variance of the yearly NaCN cost the throughput alone explains (RESULTS.md, Section 4.6).
- Figures:
  - `08_stage*_kpis.png`: these tables as curves.
  - `09_tradeoff.png`: throughput against stockout days.
  - `10_costs.png`: NaCN cost and metal lost to recovery, per tonne milled.
  - `11_mode_shares.png`: time in each mode.
- `RESULTS.md`: the findings written up for the report.
