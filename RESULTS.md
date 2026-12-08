# Results: SGS-DRS cyanide consumption study

All numbers come from one run of `python run_all_options.py -n 100` on 8 December 2026 (25 commands, all completed). For each of the two models it ran 100 SGS realizations × 21 operating policies (2,100 DRS runs, each covering both stages) once per NaCN measure, plus the Bayesian optimisation (20 realizations), `plan-compare -n 100` and `paper-compare -n 100`. Each command writes its tables and a `figures/` folder to `output/<command>-<model>-<dose>/`, for example `output/full-contact-block/policy_summary.csv`. How to read the tables: [`HOW_TO_READ_RESULTS.md`](HOW_TO_READ_RESULTS.md). Why the results differ from Ref04: [`WHY_RESULTS_DIFFER.md`](WHY_RESULTS_DIFFER.md).

**The two models** (README, "Two models"):

| | Model A: `threshold` | Model B: `contact` (default) |
|---|---|---|
| Ore 1 (sulphide) | simulated NaCN ≥ 2.4 kg/t, so it changes with the realization | below the oxide/sulphide contact (the Ref04 Fig. 15 line, moved up 28 m), the same in every realization |
| Hard data | 338 workface samples, preferential, no ore-type quota | 338 workface samples with the Ref04 Table 2 split (143 oxide, 195 sulphide) |
| SGS | one domain, SK mean per geological zone | oxide and sulphide simulated as separate domains |
| Mine plan | one staggered top-down front | two fronts (above and below the contact) at the Fig. 19a sulphide share of each period |
| Mine surge, stockpile pad | capped at 2× the mill rate and 2X | no cap |

**Two NaCN measures.** Every run records the SGS NaCN of the ore milled (`--nacn block`, the default) and the Ref04 Table 4–5 dose of each operating mode (`--nacn mode`). The option only chooses which one is the headline column and the NaCN cost. Over the 4,200 stage results of each model (2,100 runs × 2 stages), the `block` and `mode` runs differ only in `nacn_kgpt`, `nacn_t` and `nacn_cost_musd_per_yr`, so the tables below give both measures from one set of runs.

Base case unless stated otherwise: X = 5 kt in Stage 1 and 8 kt in Stage 2.
- **Ore 2 stockout**: the oxide pile ran out, so the plant was fed only sulphide (contingency of A or C, 3.2 kg/t in Tables 4–5).
- **Ore 1 stockout**: the sulphide pile ran out, so the plant was fed only oxide at 850 t/d (Stage 1) or 1,170 t/d (Stage 2). In B and D this is the likely stockout. In A and C it happens when the mine cannot surge for sulphide: the parcel being mined has none, or (model A) the pad is full.

**In model B the DRS outcome is the same in every realization.** The ore type is set by location and the plan is fixed, so every parcel has the same Ore 1 and Ore 2 tonnes in all 100 realizations. Throughput, stockouts, mode times and the mode-dose NaCN do not vary (P10 = P90). The geological uncertainty enters only through the SGS NaCN of the ore milled. In model A the ore split, and with it every KPI, changes with the realization.

### In short

| Stage 2, X = 8 kt, Y/X = 0% → 75% | Model A | Model B | Ref04 Tables 7–8 |
|---|---|---|---|
| Throughput (t/d) | 2,482 → 2,237 (−9.8%) | 2,658 → 2,611 (−1.8%) | 2,590 → 2,488 (−3.9%) |
| NaCN, SGS blocks (kg/t) | 2.338 → 2.326 (−0.5%) | 2.184 → 2.176 (−0.4%) | – |
| NaCN, Table 5 modes (kg/t) | 2.337 → 2.314 (−1.0%) | 2.300 → 2.294 (−0.3%) | 2.35 → 2.09 (−11%) |
| NaCN cost, Table 5 modes (USD M/yr) | 5.29 → 4.73 (−10.7%) | 5.58 → 5.47 (−2.0%) | 5.56 → 4.75 (−14.6%) |
| Ore 2 stockout days | 62 → 10 | 0 → 0 | – |
| Campaigns with an Ore 2 stockout | 60% → 13% | 0% → 0% | – |

Ref04 reports one NaCN value per policy. It describes its Stage 2 cost at Y/X = 0 as "a mass balance of the regular and contingency modes of Configuration C (See Table 5)" (p. 17), so its values are set against the Table 5 measure here.

- **Model A shows the Ref04 trade-off in both stages.** From Y/X = 0 to 75%, the Ore 2 stockout days fall from 134 to 23 in Stage 1 (throughput −10.2%) and from 62 to 10 in Stage 2 (−9.8%). Its throughput is within 6.3% of Ref04 Tables 6–7 on average (Y/X = 0–90%).
- **Model B shows it only in Stage 1** (100 → 15 Ore 2 stockout days, throughput −8.0%). In Stage 2, up to Y/X = 90%, the uncapped mine surges 83–96% of the time, so the plant runs C on its full blend and rate. Up to Y/X = 50% the plant never runs out of either ore and Ore 2 never falls to the trigger; at 75–90% the trigger fires once. The oxide dug along with the sulphide piles up to 163 kt (Section 3), and the policy has almost no effect.
- **Neither model reproduces the Ref04 NaCN reduction.** Between Y/X = 0 and 75% the NaCN per tonne changes by at most 1.3% in either stage, with either measure. The yearly NaCN saving follows the tonnes milled.

---

## 1. Synthetic vein and hard data

| Item | Both models |
|---|---|
| Vein (long section) | 1,200 m along strike × 470 m down dip, area 0.53 km², dip 70° |
| Vein true width | mean 2.76 m, pinching and swelling, thinning to the edges |
| Au (undiluted) | mean 5.08 g/t, CV 0.54, shoots plunging 60° |
| Stope blocks below 2.8 g/t AuEq (diluted) | 6.7% (left in place) |
| Drift blocks below cutoff | 27% (to the waste dump) |
| Ore in the plan | 3.46 Mt at 4.99 g/t Au and 110 g/t Ag; 0.35 Mt development waste; parcels of about 2 kt (1,730 in model A, 1,731 in model B) |

| Item | Model A | Model B | Ref04 |
|---|---|---|---|
| Ore 1 ground in the true vein | 38.6% at or above 2.4 kg/t | 33.4% below the contact | – |
| NaCN of the true vein | 2.18 kg/t; high-NaCN patches 3.20, the rest 1.62 | 2.14 kg/t; oxide 1.62, sulphide 3.18. 23% of the sulphide ground is below 2.4 kg/t and 18% of the oxide ground at or above it | Table 2: oxide 1.61, sulphide 3.22 |
| Samples, oxide / sulphide (in-situ ore type) | 186 / 152 | 143 / 195 (Table 2 quota) | 143 / 195 |
| Sample mean by ore type | oxide 1.62, sulphide 3.24 kg/t | oxide 1.51, sulphide 3.23 kg/t | 1.61, 3.22 |
| Raw mean, SD, range | 2.35, 1.26, 0.06–5.61 kg/t | 2.50, 1.33, 0.06–5.61 kg/t | raw mean 2.53 |
| Declustered mean | 2.27 kg/t (all data together, 110 m cells); truth 2.18 | each domain on its own: oxide 1.45 (40 m cells), sulphide 3.23 (80 m); weighted by vein share 2.04; truth 2.14 | 2.26 |

Faces in sulphide-rich ground are sampled up to 12 times more often than faces in oxide (README, "Hard data"). In model A, declustering removes 45% of the resulting bias (raw 2.35, declustered 2.27, truth 2.18). In model B the Table 2 quota fixes the split between the domains, and each domain is declustered on its own. Within the oxide domain the 143 samples average 1.51 kg/t against a true 1.62 kg/t, and declustering (the cell size with the minimum mean) lowers that to 1.45. The simulated oxide inherits this low mean (Section 2).

## 2. SGS validation

| Check | Model A | Model B |
|---|---|---|
| Hard data honoured (all 100 realizations) | max error 2.3 × 10⁻⁷ kg/t | max error 2.2 × 10⁻⁷ kg/t |
| KS distance to the declustered data, mean / max | 0.038 / 0.072 | 0.027 / 0.056 |
| χ², median over realizations | 3.01, p = 0.98 | 1.80, p = 1.00 |
| Realizations that pass χ² at 5% | 100 of 100 | 100 of 100 |
| Mean NaCN inside the vein: realizations / declustered data / truth | 2.19 / 2.27 / 2.18 kg/t | 2.05 / 2.04 / 2.14 kg/t |
| Oxide domain: realizations / declustered data / truth | – | 1.47 / 1.45 / 1.62 kg/t |
| Sulphide domain: realizations / declustered data / truth | – | 3.23 / 3.23 / 3.18 kg/t |
| Share of the vein at or above 2.4 kg/t: realizations / truth | 37.9% / 38.6% | 39.1% / 37.4% |
| Normal-score mean, variance | −0.061, 0.94 | 0.015, 0.97 |
| Variogram, major direction (model → realizations) at 11 / 53 / 98 / 142 m | 0.41 → 0.34; 0.73 → 0.71; 0.91 → 0.84; 1.00 → 0.91 | 0.41 → 0.41; 0.73 → 0.76; 0.91 → 0.93; 1.00 → 1.01 |

Ref04 reports χ² 11.22, p ≈ 0.19.

Both models honour the data and reproduce the declustered histogram. Model B follows the Ref04 Table 3 variogram within 0.04 at every lag; in model A the realizations sit below the model beyond 50 m (0.91 against 1.00 at 142 m). In model B the realizations inherit the low oxide mean of the samples: the simulated oxide is 0.15 kg/t below the truth, so the simulated vein is 0.09 kg/t below it. The contact shows as a sharp step in the E-type map (Figure 5).

## 3. Mine plan and feed

**Model A** mines the vein with one staggered top-down front (README, "How the vein is mined"). Its Ore 1 comes from high-NaCN patches in every zone, so the feed holds sulphide from the first month.

**Model B.** With the ore type set by location, a single top-down plan mines only oxide in P1–P26 and 58% sulphide in P27–P50 (`plan-compare`, legacy plan). Ref04's Fig. 19a has 26.6% sulphide in P1–P26 and 38.6% in P27–P50, so its mine works above and below the contact at the same time. The paper does not show where (its Fig. 18b panel starts at P19). Model B does the same with two fronts:
- **Oxide front:** the blocks above the contact, in the order of the staggered bench-and-fill plan.
- **Sulphide front:** the blocks below it, in the same order.
- **Each period** plans the nameplate tonnage (58 kt in Stage 1, 79.75 kt in Stage 2), of which the Fig. 19a sulphide share comes from the sulphide front. After P50 the share is the P27–P50 average.

Both plans are fixed and use no NaCN data, so they are the same for every realization, as in Ref04.

| | Model A | Model B | Ref04 Fig. 19 |
|---|---|---|---|
| Ore 1 share of the planned ore, P1–P26 / P27–P50 | 30.5% / 42.9% | 25.9% / 38.2% | 26.6% / 38.6% |
| Correlation of the Ore 1 share per period with Fig. 19a | 0.31 | 1.00 | – |
| NaCN of the planned ore (SGS blocks), P1–P26 / P27–P50 | 1.96 / 2.34 kg/t | 1.92 / 2.13 kg/t | 1.99 / 2.31 kg/t |
| Correlation of the NaCN per period with Fig. 19b | 0.44 | 0.70 | – |
| Planned ore, P1–P26 / P27–P50 | 1.51 / 1.91 Mt | 1.51 / 1.92 Mt | 0.85 / 1.56 Mt |
| Ore 1 share milled at Y/X = 0, Stage 1 / Stage 2 | 29.9% / 42.7% | 26.4% / 40.0% | – |
| Ore mined at Y/X = 0, Stage 1 / Stage 2 | 1.41 / 1.79 Mt | 1.29 / 2.05 Mt | – |

Sources: `output/plan-compare-<model>-block/fig19_comparison.csv` (100 realizations) and `output/full-<model>-block/kpi_runs.csv`. Model B's planned NaCN is 0.07 kg/t (P1–P26) and 0.18 kg/t (P27–P50) below Fig. 19b, partly because its simulated oxide is low (Section 2).

**Model A feed.** The plan supplies more sulphide than A (20%) and C (40%) need, so oxide is the short ore, as in Ref04. At Y/X = 0 the plant runs out of oxide 17% of the time in Stage 1 and 9% in Stage 2. B (45%) and D (55%) need more sulphide than the plan supplies, so every recuperative campaign draws down the sulphide pile and the Ore 1 stockouts rise with the trigger.

**Model B feed** (Figure 7; monthly ledger in `output/plan-compare-contact-block/monthly.csv`):
- **Start-up:** P1–P2 (116 kt) have no sulphide, because Fig. 19a has none. A cannot hold its 20% blend, so the plant runs on the all-oxide feed at 850 t/d until sulphide arrives, about day 135. This is almost all of the 131 Ore 1 stockout days of Stage 1 at Y/X = 0.
- **Rest of Stage 1:** the plan supplies about 26% sulphide and A uses 20%, so the sulphide pile holds 4–5 kt of the 5 kt target and the oxide pile runs low. The plant runs out of oxide in most months (100 Ore 2 stockout days at Y/X = 0).
- **Stage 2:** the plan supplies 38.2% sulphide and C needs 40%. When the sulphide pile empties, the mine surges to dig the sulphide C needs. Without a cap this always works, so at Y/X = 0 the plant runs C on its full blend for all of Stage 2 (2,750 t/d, 2,658 t/d with the shutdowns). The oxide dug along with the sulphide piles up. In the paired run (Stage 1 at Y/X = 0), the pad reaches 163 kt by P33, drains to 8 kt by P45 and holds 138 kt at day 1,500 (105 kt at Y/X = 75%).

---

## 4. Policy results

For model B, throughput, stockouts, surge days and the Table 5 mode dose are the same in every realization, so only the SGS-block NaCN has a spread, given as P10–P90. For model A, P10–P90 is given for throughput and both NaCN measures.

### 4.1 Stage 1 (configs A/B), X = 5 kt

**Model B**

| Y/X | Throughput t/d | Ore 1 share milled | NaCN, SGS blocks kg/t | NaCN, Table 5 modes kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr (blocks / modes) | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 1,650 | 26.4% | 1.923 (1.84–2.01) | 2.005 | 100 | 131 | 77% | 0 | 2.90 / 3.02 | 0.30 |
| 10% | 1,594 | 26.7% | 1.931 (1.85–2.02) | 2.010 | 49 | 164 | 46% | 2 | 2.81 / 2.92 | 0.15 |
| 25% | 1,536 | 27.2% | 1.942 (1.86–2.03) | 2.018 | 23 | 197 | 23% | 0 | 2.72 / 2.83 | 0.07 |
| 50% | 1,534 | 27.2% | 1.942 (1.86–2.03) | 2.018 | 12 | 198 | 19% | 0 | 2.72 / 2.83 | 0.03 |
| 75% | 1,519 | 27.0% | 1.938 (1.86–2.03) | 2.015 | 15 | 209 | 23% | 0 | 2.69 / 2.79 | 0.05 |
| 90% | 1,519 | 27.0% | 1.938 (1.86–2.03) | 2.015 | 15 | 209 | 23% | 0 | 2.69 / 2.79 | 0.05 |
| 100% | 1,187 | 27.7% | 1.954 (1.87–2.06) | 2.031 | 0 | 419 | 0% | 0 | 2.12 / 2.20 | 0.00 |

At X = 5 kt, Y/X = 75% and 90% give the same decision at every shutdown, so the two rows are identical.

**Model A**

| Y/X | Throughput t/d | Ore 1 share milled | NaCN, SGS blocks kg/t | NaCN, Table 5 modes kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr (blocks / modes) | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 1,804 (1,756–1,843) | 29.9% | 1.938 (1.80–2.07) | 2.061 (1.99–2.13) | 134 | 5 | 91% | 6 | 3.19 / 3.39 | 0.41 |
| 10% | 1,732 (1,695–1,777) | 29.7% | 1.929 (1.79–2.06) | 2.056 (1.99–2.13) | 63 | 50 | 54% | 44 | 3.05 / 3.25 | 0.19 |
| 25% | 1,689 (1,643–1,733) | 29.5% | 1.925 (1.78–2.05) | 2.054 (1.99–2.13) | 36 | 77 | 37% | 54 | 2.97 / 3.17 | 0.11 |
| 50% | 1,648 (1,598–1,691) | 29.3% | 1.918 (1.76–2.06) | 2.051 (1.99–2.12) | 28 | 104 | 31% | 60 | 2.89 / 3.09 | 0.09 |
| 75% | 1,620 (1,564–1,675) | 29.3% | 1.915 (1.75–2.06) | 2.051 (1.99–2.12) | 23 | 122 | 26% | 63 | 2.83 / 3.03 | 0.07 |
| 90% | 1,597 (1,551–1,645) | 29.2% | 1.912 (1.75–2.05) | 2.050 (1.98–2.13) | 20 | 138 | 23% | 66 | 2.79 / 2.99 | 0.06 |
| 100% | 1,223 (1,128–1,334) | 29.3% | 1.913 (1.75–2.06) | 2.056 (1.98–2.14) | 0 | 386 | 0% | 1 | 2.14 / 2.30 | 0.00 |

### 4.2 Stage 2 (configs C/D), X = 8 kt

**Model B**

| Y/X | Throughput t/d | Ore 1 share milled | NaCN, SGS blocks kg/t | NaCN, Table 5 modes kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr (blocks / modes) | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 2,658 | 40.0% | 2.184 (2.12–2.27) | 2.300 | 0 | 0 | 0% | 600 | 5.30 / 5.58 | 0.00 |
| 10% | 2,658 | 40.0% | 2.183 (2.11–2.27) | 2.300 | 0 | 0 | 0% | 691 | 5.30 / 5.58 | 0.00 |
| 25% | 2,658 | 40.0% | 2.183 (2.12–2.27) | 2.300 | 0 | 0 | 0% | 694 | 5.30 / 5.58 | 0.00 |
| 50% | 2,658 | 40.0% | 2.183 (2.12–2.27) | 2.300 | 0 | 0 | 0% | 694 | 5.30 / 5.58 | 0.00 |
| 75% | 2,611 | 39.7% | 2.176 (2.11–2.26) | 2.294 | 0 | 19 | 0% | 667 | 5.18 / 5.47 | 0.00 |
| 90% | 2,611 | 39.7% | 2.176 (2.11–2.26) | 2.294 | 0 | 19 | 0% | 667 | 5.18 / 5.47 | 0.00 |
| 100% | 1,540 | 29.2% | 1.966 (1.88–2.06) | 2.078 | 0 | 445 | 0% | 0 | 2.76 / 2.92 | 0.00 |

Up to Y/X = 50% the trigger never selects D, because after the first surge the oxide pile holds far more than Y. At 75% and 90% one campaign runs D. At 100% every campaign runs D, which needs 55% sulphide, and the plant spends 62% of Stage 2 on the all-oxide feed.

**Model A**

| Y/X | Throughput t/d | Ore 1 share milled | NaCN, SGS blocks kg/t | NaCN, Table 5 modes kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr (blocks / modes) | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 2,482 (2,328–2,569) | 42.7% | 2.338 (2.25–2.41) | 2.337 (2.29–2.37) | 62 | 40 | 60% | 77 | 5.30 / 5.29 | 0.28 |
| 10% | 2,396 (2,294–2,506) | 42.3% | 2.329 (2.25–2.39) | 2.326 (2.28–2.36) | 28 | 67 | 32% | 126 | 5.09 / 5.09 | 0.13 |
| 25% | 2,352 (2,226–2,471) | 42.2% | 2.327 (2.25–2.39) | 2.322 (2.28–2.36) | 18 | 82 | 23% | 135 | 5.00 / 4.98 | 0.08 |
| 50% | 2,282 (2,182–2,384) | 42.2% | 2.328 (2.24–2.39) | 2.318 (2.28–2.35) | 15 | 106 | 18% | 144 | 4.85 / 4.83 | 0.07 |
| 75% | 2,237 (2,120–2,332) | 42.1% | 2.326 (2.24–2.40) | 2.314 (2.27–2.35) | 10 | 121 | 13% | 153 | 4.75 / 4.73 | 0.04 |
| 90% | 2,193 (2,073–2,281) | 42.0% | 2.325 (2.24–2.40) | 2.311 (2.26–2.35) | 9 | 137 | 12% | 154 | 4.65 / 4.63 | 0.04 |
| 100% | 1,748 (1,647–1,854) | 38.7% | 2.217 (2.07–2.34) | 2.233 (2.16–2.30) | 0 | 316 | 0% | 1 | 3.54 / 3.57 | 0.00 |

The sweep uses the same Y/X in both stages, so each Stage 2 row starts from a different end-of-Stage-1 state and a different point of the plan (Section 4.6).

### 4.3 Effect of the stockpile size X

Each cell gives the throughput, then the Ore 2 / Ore 1 stockout days.

**Model B**

| Stage, X | Y/X = 0% | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 1, 4 kt | 1,648 t/d, 101 / 132 d | 1,518 t/d, 29 / 208 d | 1,497 t/d, 24 / 222 d | 1,473 t/d, 20 / 237 d |
| 1, 5 kt | 1,650 t/d, 100 / 131 d | 1,536 t/d, 23 / 197 d | 1,534 t/d, 12 / 198 d | 1,519 t/d, 15 / 209 d |
| 1, 6 kt | 1,652 t/d, 99 / 130 d | 1,588 t/d, 17 / 165 d | 1,543 t/d, 9 / 192 d | 1,534 t/d, 12 / 198 d |
| 2, 6 kt | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d |
| 2, 8 kt | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,611 t/d, 0 / 19 d |
| 2, 10 kt | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d | 2,658 t/d, 0 / 0 d |

**Model A**

| Stage, X | Y/X = 0% | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 1, 4 kt | 1,798 t/d, 135 / 9 d | 1,656 t/d, 43 / 100 d | 1,618 t/d, 34 / 125 d | 1,595 t/d, 29 / 140 d |
| 1, 5 kt | 1,804 t/d, 134 / 5 d | 1,689 t/d, 36 / 77 d | 1,648 t/d, 28 / 104 d | 1,620 t/d, 23 / 122 d |
| 1, 6 kt | 1,807 t/d, 134 / 4 d | 1,713 t/d, 32 / 61 d | 1,679 t/d, 23 / 83 d | 1,641 t/d, 17 / 108 d |
| 2, 6 kt | 2,438 t/d, 67 / 57 d | 2,267 t/d, 28 / 113 d | 2,211 t/d, 23 / 133 d | 2,163 t/d, 19 / 150 d |
| 2, 8 kt | 2,482 t/d, 62 / 40 d | 2,352 t/d, 18 / 82 d | 2,282 t/d, 15 / 106 d | 2,237 t/d, 10 / 121 d |
| 2, 10 kt | 2,511 t/d, 59 / 29 d | 2,400 t/d, 13 / 64 d | 2,332 t/d, 9 / 87 d | 2,278 t/d, 6 / 105 d |

- **Model A:** at every trigger and in both stages, a larger pad gives more throughput and fewer stockouts of both ores.
- **Model B, Stage 1:** the same holds: the 6 kt pad has the highest throughput and the fewest Ore 2 and Ore 1 stockout days at every trigger.
- **Model B, Stage 2:** X has no effect, because the uncapped surge already keeps both piles supplied.

### 4.4 Time in each mode (base X)

**Model B**

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout (all-sulphide feed) | Ore 1 stockout (all-oxide feed) | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 67% | 0% | – | – | 13% | 17% | 3% |
| 1, 25% | 40% | 0% | 29% | 0% | 3% | 25% | 3% |
| 1, 50% | 37% | 0% | 32% | 0% | 2% | 25% | 3% |
| 1, 75% | 37% | 0% | 31% | 0% | 2% | 27% | 3% |
| 2, 0% | 13% | 83% | – | – | 0% | 0% | 3% |
| 2, 25% | 0% | 96% | 0% | 0% | 0% | 0% | 3% |
| 2, 50% | 0% | 96% | 0% | 0% | 0% | 0% | 3% |
| 2, 75% | 0% | 93% | 1% | 0% | 0% | 3% | 3% |

**Model A**

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout (all-sulphide feed) | Ore 1 stockout (all-oxide feed) | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 78% | 1% | – | – | 17% | 1% | 3% |
| 1, 25% | 46% | 5% | 29% | 2% | 5% | 10% | 3% |
| 1, 50% | 41% | 6% | 32% | 2% | 4% | 13% | 3% |
| 1, 75% | 36% | 7% | 34% | 1% | 3% | 16% | 3% |
| 2, 0% | 72% | 11% | – | – | 9% | 6% | 3% |
| 2, 25% | 44% | 16% | 20% | 3% | 3% | 11% | 3% |
| 2, 50% | 35% | 17% | 25% | 3% | 2% | 15% | 3% |
| 2, 75% | 28% | 18% | 29% | 3% | 1% | 17% | 3% |

- **Model A:** raising the trigger moves time from the all-sulphide feed (17% → 3% in Stage 1, 9% → 1% in Stage 2) to the all-oxide feed (1% → 16%, 6% → 17%). At Y/X = 75% the mine surges 8% of the time in Stage 1 and 21% in Stage 2, within the 3–24% reported by Ref04.
- **Model B:** Stage 1 spends 17–27% of the time on the all-oxide feed: the start-up at every trigger, plus the B campaigns. In Stage 2 the mine surges 83–96% of the time at Y/X = 0–75%, at 1.07× the mill rate on average.

### 4.5 NaCN cost: Y/X = 0% vs 75% (Ref04 Table 8 format, mean over realizations)

**Model B**

| Stage | X | Cost at 0% → 75%, SGS blocks (USD M/yr) | Change | Cost at 0% → 75%, Table 5 modes | Change | Throughput change | NaCN per tonne change (blocks / modes) | Ore 1 share milled |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 kt | 2.89 → 2.61 | −9.7% | 3.02 → 2.72 | −10.0% | −10.6% | +1.0% / +0.7% | 26.4% → 27.3% |
| 1 | 5 kt | 2.90 → 2.69 | −7.2% | 3.02 → 2.79 | −7.5% | −8.0% | +0.8% / +0.5% | 26.4% → 27.0% |
| 1 | 6 kt | 2.90 → 2.72 | −6.2% | 3.02 → 2.83 | −6.5% | −7.2% | +1.0% / +0.7% | 26.3% → 27.2% |
| 2 | 6 kt | 5.30 → 5.30 | 0.0% | 5.58 → 5.58 | 0.0% | 0.0% | 0.0% / 0.0% | 40.0% → 40.0% |
| 2 | 8 kt | 5.30 → 5.18 | −2.1% | 5.58 → 5.47 | −2.0% | −1.8% | −0.4% / −0.3% | 40.0% → 39.7% |
| 2 | 10 kt | 5.30 → 5.30 | 0.0% | 5.58 → 5.58 | 0.0% | 0.0% | 0.0% / 0.0% | 40.0% → 40.0% |

**Model A**

| Stage | X | Cost at 0% → 75%, SGS blocks (USD M/yr) | Change | Cost at 0% → 75%, Table 5 modes | Change | Throughput change | NaCN per tonne change (blocks / modes) | Ore 1 share milled |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 kt | 3.18 → 2.79 | −12.3% | 3.38 → 2.99 | −11.7% | −11.3% | −1.3% / −0.6% | 30.0% → 29.2% |
| 1 | 5 kt | 3.19 → 2.83 | −11.1% | 3.39 → 3.03 | −10.5% | −10.2% | −1.2% / −0.5% | 29.9% → 29.3% |
| 1 | 6 kt | 3.19 → 2.87 | −10.0% | 3.40 → 3.07 | −9.5% | −9.2% | −1.0% / −0.4% | 29.9% → 29.3% |
| 2 | 6 kt | 5.20 → 4.59 | −11.8% | 5.20 → 4.56 | −12.2% | −11.3% | −0.6% / −1.1% | 42.5% → 41.9% |
| 2 | 8 kt | 5.30 → 4.75 | −10.3% | 5.29 → 4.73 | −10.7% | −9.8% | −0.5% / −1.0% | 42.7% → 42.1% |
| 2 | 10 kt | 5.36 → 4.84 | −9.7% | 5.36 → 4.82 | −10.1% | −9.3% | −0.5% / −0.9% | 42.7% → 42.2% |

Ref04 Table 8 (mean): 5.46 → 4.72 M$/yr (−13.6%) at X = 6 kt, 5.56 → 4.75 (−14.6%) at 8 kt, 5.58 → 4.88 (−12.5%) at 10 kt.

Model A's Stage 2 saving (9.7–12.2%) is close to Ref04's, but almost all of it comes from milling 9–11% less ore; the NaCN per tonne falls by at most 1.1%. Ref04 keeps the throughput within 4% and lowers the NaCN per tonne. Model B saves 0–2% in Stage 2, because the trigger hardly changes what the plant does.

### 4.6 NaCN per tonne: what the trigger changes

With the SGS block measure, a stage's NaCN per tonne is the NaCN of the ore the plant reaches. The plan is fixed, so the trigger can change it in only two ways:
1. **Timing.** A slower plant reaches less far into the plan, so it mills earlier, differently mixed ore.
2. **The pad.** Ore left on the pad at the end of the stage is not milled.

With the Table 5 measure, the NaCN per tonne follows the time in each mode: A/B/C/D (regular or surge) at 1.9/2.3/2.3/2.5 kg/t, the all-sulphide feed at 3.2 and the all-oxide feed at 1.6. Moving time from C to D raises it; moving time from the all-sulphide feed to D or to the all-oxide feed lowers it.

When both runs start Stage 2 from the same end-of-Stage-1 state (`plan-compare -n 100`, X = 8 kt, Y/X = 0 → 75%):

| | Throughput | NaCN, SGS blocks | NaCN, Table 5 modes |
|---|---|---|---|
| Model A | 2,482 → 2,260 t/d (−8.9%) | 2.339 → 2.339 kg/t (0.0%) | 2.338 → 2.324 kg/t (−0.6%) |
| Model B | 2,658 → 2,590 t/d (−2.6%) | 2.184 → 2.185 kg/t (+0.1%) | 2.300 → 2.300 kg/t (0.0%) |

NaCN here is pooled over the 100 realizations (total NaCN / total tonnes milled). The mean over realizations differs by less than 0.002 kg/t (`paper-compare` reports means: 2.338 → 2.338 and 2.337 → 2.323 for model A).

The Table 5 doses lie on the line 1.6 + 1.6 × (Ore 1 share of the feed). With the SGS block measure each run lies off that line (`nacn_dose_line.md`): model A from −0.33 to −0.03 kg/t in Stage 1 and −0.14 to +0.14 in Stage 2; model B from −0.25 to +0.07 and −0.25 to +0.11. In model B, 23% of the sulphide needs less than 2.4 kg/t, 18% of the oxide needs more, and the simulated oxide is low (Section 2). With the SGS block measure, the throughput alone explains 83–98% of the variance of the yearly NaCN cost across runs.

### 4.7 Keeping the throughput: the largest pad with a low trigger

**Model A**

| Stage, X | Y/X | Throughput (t/d) | Share of the Y/X = 0 throughput | NaCN, SGS blocks (kg/t) | Campaigns with an Ore 2 stockout | Ore 2 stockout days | Ore 1 stockout days |
|---|---|---|---|---|---|---|---|
| 1, 6 kt | 0% | 1,807 | 100.0% | 1.937 | 90% | 134 | 4 |
| 1, 6 kt | 10% | 1,742 | 96.4% | 1.932 | 47% | 52 | 43 |
| 1, 6 kt | 25% | 1,713 | 94.8% | 1.928 | 34% | 32 | 61 |
| 2, 10 kt | 0% | 2,511 | 100.0% | 2.339 | 56% | 59 | 29 |
| 2, 10 kt | 10% | 2,435 | 97.0% | 2.329 | 26% | 22 | 53 |
| 2, 10 kt | 25% | 2,400 | 95.6% | 2.327 | 17% | 13 | 64 |

**Model B, Stage 1** (Stage 2 runs at 2,658 t/d with no stockout at any X and Y/X ≤ 50%)

| Stage, X | Y/X | Throughput (t/d) | Share of the Y/X = 0 throughput | NaCN, SGS blocks (kg/t) | Campaigns with an Ore 2 stockout | Ore 2 stockout days | Ore 1 stockout days |
|---|---|---|---|---|---|---|---|
| 1, 6 kt | 0% | 1,652 | 100.0% | 1.922 | 81% | 99 | 130 |
| 1, 6 kt | 10% | 1,585 | 95.9% | 1.937 | 31% | 30 | 167 |
| 1, 6 kt | 25% | 1,588 | 96.1% | 1.936 | 27% | 17 | 165 |

- **A low trigger removes most of the Ore 2 stockouts for 3–5% of the throughput.** At X = 6 kt and Y/X = 25%, the share of Stage 1 campaigns with an Ore 2 stockout falls from 90% to 34% (model A) and from 81% to 27% (model B). At X = 10 kt and Y/X = 10–25%, it falls from 56% to 17–26% in Stage 2 (model A).
- **The throughput lost goes to the all-oxide feed.** Each recuperative campaign uses more sulphide than the plan supplies, so the Ore 1 stockout days rise.
- **NaCN per tonne moves by at most 0.8%** over Y/X = 0–25% in these rows.

---

## 5. Comparison with Ref04

### 5.1 Throughput (Ref04 Tables 6–7)

| | Y/X 0% | 10% | 25% | 50% | 75% | 90% | 100% |
|---|---|---|---|---|---|---|---|
| Stage 1, X = 5 kt: Ref04 Table 6 (t/d) | 1,770 | 1,806 | 1,760 | 1,749 | 1,753 | 1,711 | 1,398 |
| Model A | 1,804 | 1,732 | 1,689 | 1,648 | 1,620 | 1,597 | 1,223 |
| Difference | +1.9% | −4.1% | −4.0% | −5.7% | −7.6% | −6.7% | −12.6% |
| Model B | 1,650 | 1,594 | 1,536 | 1,534 | 1,519 | 1,519 | 1,187 |
| Difference | −6.8% | −11.7% | −12.7% | −12.3% | −13.4% | −11.2% | −15.1% |
| Stage 2, X = 8 kt: Ref04 Table 7 | 2,590 | 2,551 | 2,531 | 2,491 | 2,488 | 2,446 | 2,014 |
| Model A | 2,482 | 2,396 | 2,352 | 2,282 | 2,237 | 2,193 | 1,748 |
| Difference | −4.2% | −6.1% | −7.1% | −8.4% | −10.1% | −10.4% | −13.2% |
| Model B | 2,658 | 2,658 | 2,658 | 2,658 | 2,611 | 2,611 | 1,540 |
| Difference | +2.6% | +4.2% | +5.0% | +6.7% | +4.9% | +6.7% | −23.6% |

Over all three X and Y/X = 0–90%, the mean absolute difference is 6.3% for model A and 8.1% for model B. Model B's Stage 1 loses throughput to the all-oxide feed; its Stage 2 runs above Ref04 because the plant never leaves C.

### 5.2 Time in each mode (Ref04 Figs. 22–23, same X as the figures)

| Stage, X, Y/X | Source | Productive | Productive surge | Ore 2 stockout | Recuperative | Recuperative surge | Ore 1 stockout | Shutdown |
|---|---|---|---|---|---|---|---|---|
| 1, 6 kt, 25% | Ref04 Fig. 22a | 57% | 3% | 3% | 28% | 0% | 6% | 3% |
| | Model A | 48% | 5% | 4% | 30% | 2% | 8% | 3% |
| | Model B | 44% | 0% | 2% | 29% | 0% | 21% | 3% |
| 1, 6 kt, 75% | Ref04 Fig. 22b | 43% | 10% | 1% | 33% | 0% | 10% | 3% |
| | Model A | 37% | 7% | 2% | 35% | 1% | 14% | 3% |
| | Model B | 38% | 0% | 2% | 32% | 0% | 25% | 3% |
| 2, 10 kt, 25% | Ref04 Fig. 23a | 48% | 2% | 3% | 30% | 14% | 0% | 3% |
| | Model A | 48% | 16% | 2% | 19% | 3% | 9% | 3% |
| | Model B | 0% | 97% | 0% | 0% | 0% | 0% | 3% |
| 2, 10 kt, 75% | Ref04 Fig. 23b | 27% | 9% | 1% | 41% | 15% | 4% | 3% |
| | Model A | 30% | 19% | 1% | 29% | 3% | 15% | 3% |
| | Model B | 0% | 96% | 0% | 0% | 0% | 0% | 3% |

Ref04's mode times are read off its figures. In Ref04 the Ore 1 stockout is the contingency of B and D. Here it also includes the all-oxide feed that A and C fall back to when the mine cannot surge for sulphide.

### 5.3 NaCN per tonne

| | Stage 1, X = 5 kt, Y/X = 0 | Stage 2, X = 8 kt, Y/X = 0 | Stage 2, X = 8 kt, Y/X = 75% |
|---|---|---|---|
| Model A, SGS blocks | 1.94 kg/t | 2.34 kg/t | 2.33 kg/t |
| Model A, Table 5 modes | 2.06 kg/t | 2.34 kg/t | 2.31 kg/t |
| Model B, SGS blocks | 1.92 kg/t | 2.18 kg/t | 2.18 kg/t |
| Model B, Table 5 modes | 2.01 kg/t | 2.30 kg/t | 2.29 kg/t |
| Ref04 Tables 6–7 | 2.23 kg/t (2.19–2.24 over all X and Y/X) | 2.35 kg/t | 2.09 kg/t |

### 5.4 What the models reproduce

- **The critical Ore 2 stockout falls as Y/X rises.** At Y/X = 25–75% (base X) the plant is on the all-sulphide feed 1–5% of the time in model A and 0–3% in model B, against Ref04's 1–3%.
- **The SGS:** data honoured, histogram (χ² p = 0.98 and 1.00 against Ref04's 0.19) and, in model B, the Table 3 variogram reproduced.
- **The planned feed:** model B follows the Fig. 19a sulphide share of every period (correlation 1.00) and the shape of the Fig. 19b NaCN profile (0.70). Model A's planned NaCN is within 0.04 kg/t of Fig. 19b in each stage.
- **Time in recuperative regular mode in Stage 1:** 30–35% (model A) and 29–32% (model B) against 28–33%.
- **Throughput:** model A within 6.3% of Tables 6–7 on average (Y/X = 0–90%).
- **Stage 2 yearly NaCN cost saving** from Y/X = 0 to 75% in model A: 9.7–12.2% against 12.5–14.6% (Table 8), but for a different reason (Section 4.5).

### 5.5 Gap 1: the sulphide supply

- **Model A.** B and D run out of Ore 1 more often than in Ref04: 8–14% of the time against 6–10% in Stage 1, and 9–15% against 0–4% in Stage 2. In Stage 2, Ref04 surges with D (14–15% of the time); model A surges mostly with C (16–19%, and 3% with D). The all-oxide feed runs at 850 or 1,170 t/d, so the throughput gap grows with Y/X. Ref04's own tables imply that the sulphide share of the feed rises with Y/X (Stage 2: 43% at Y/X = 0, 48–49% at 100%), which one fixed plan cannot do (`WHY_RESULTS_DIFFER.md`, Section 3.3).
- **Model B.** The plan built on Fig. 19a has no sulphide in the first two months and supplies 38.2% in Stage 2, below C's 40%. In Stage 1 the plant therefore spends 17–27% of the time on the all-oxide feed. In Stage 2 the uncapped mine makes up the shortfall by surging 83–96% of the time (Y/X ≤ 90%) and piling up to 163 kt of oxide. Ref04 describes the stockpile as one that "temporarily exceeds the target level X, but soon returns to that level". With the 2× surge and 2X pad caps of model A, the same Stage 2 runs at 2,200 / 1,962 t/d at Y/X = 0 / 75% (`paper-compare`).

### 5.6 Gap 2: NaCN per tonne

- **Model A** matches Ref04's Stage 2 level at Y/X = 0 (2.34 against 2.35 kg/t), but the trigger lowers it by only 0.5–1.0%, against Ref04's 11%.
- **Model B** sits lower (2.18 with SGS blocks, 2.30 with Table 5 modes), because its simulated oxide is low, and the trigger barely changes the feed.
- **Stage 1:** Ref04 Table 6 reports 2.19–2.24 kg/t. At X = 5 kt and every Y/X, both models give 1.91–1.95 kg/t with SGS blocks and 2.01–2.06 kg/t with Table 5 modes. Ref04's own Fig. 22 mode times put through Table 4 give 2.03 kg/t (`WHY_RESULTS_DIFFER.md`, Section 3.1).

Neither dose measure can give Ref04's 11% drop at its throughput (`WHY_RESULTS_DIFFER.md`, Section 3).

---

## 6. Main findings

1. **The recuperative trigger cuts the critical Ore 2 stockout, as in Ref04, wherever oxide is the short ore.** From Y/X = 0 to 75% (base X):

   | | Model A, Stage 1 | Model A, Stage 2 | Model B, Stage 1 | Model B, Stage 2 |
   |---|---|---|---|---|
   | Ore 2 stockout days | 134 → 23 | 62 → 10 | 100 → 15 | 0 → 0 |
   | Campaigns with an Ore 2 stockout | 91% → 26% | 60% → 13% | 77% → 23% | 0% → 0% |
   | Throughput change | −10.2% | −9.8% | −8.0% | −1.8% |

2. **The trigger's price is the all-oxide feed.** B and D need more sulphide (45% and 55%) than either plan supplies, so the time on the all-oxide feed rises with Y/X: from 1% to 16% (Stage 1) and 6% to 17% (Stage 2) in model A.
3. **Most of the benefit comes from a low trigger.** Y/X = 25% removes 73% of the Ore 2 stockout days in Stage 1 of model A (134 → 36) for 6.3% of the throughput, 71% in its Stage 2 (62 → 18) for 5.2%, and 77% in Stage 1 of model B (100 → 23) for 6.9%. Beyond 25% the Ore 2 stockouts fall little further (in model B, Stage 1, not at all past 50%) while the throughput keeps falling.
4. **NaCN per tonne changes little.** From Y/X = 0 to 75% it changes by at most 1.3% in any stage, model or measure. The yearly NaCN saving (up to 12% in model A) follows the tonnes milled.
5. **An uncapped mine surge removes the Stage 2 trade-off, at the price of a pad Ref04 does not describe.** In model B Stage 2 (X = 8 kt, Y/X ≤ 90%) the mine surges 83–96% of the time and the pad holds up to 163 kt, 20 times the 8 kt target. Up to Y/X = 50% the plant never runs out of ore and Ore 2 never falls to Y; at 75–90% it falls to Y once. The trigger therefore has almost no effect.
6. **Optimised trigger.** Bayesian optimisation (`python -m sgs_drs optimize`, 20 realizations, base X, `optimization_samples.csv`) maximises throughput while keeping the share of campaigns with an Ore 2 stockout at or below 25%, with the other stage at Y/X = 50% (Figure 22):

   | Model, stage | Best Y/X | Throughput | Campaigns with an Ore 2 stockout | Ore 2 stockout days |
   |---|---|---|---|---|
   | A, Stage 1 | 82.7% | 1,619 t/d | 24.8% | 19.4 |
   | A, Stage 2 | 18.9% (best value found) | 2,371 t/d | 24.0% | 22.1 |
   | B, Stage 1 | 35.3% (same result at every value tried from 27% to 42%) | 1,542 t/d | 23.1% | 21.3 |
   | B, Stage 2 | 0% (every value tried from 0% to 75% gives the same result) | 2,658 t/d | 0% | 0 |

   The objective is a step function of Y/X (Section 4), so the optimum is an interval. Ref04 used Y/X = 75% in both stages.

**Suggested operating policy and design.**
- **Stage 1:** a low trigger (Y/X ≈ 25%) with the 6 kt pad keeps about 95–96% of the never-recuperative throughput and cuts the share of campaigns with an Ore 2 stockout from 81–90% to 27–34%, in both models (Section 4.7).
- **Stage 2:** in model A, Y/X = 10–25% with the 10 kt pad keeps 96–97% of the throughput and cuts that share from 56% to 17–26%. Model B's Stage 2 result depends on a surge capacity and a pad (up to 163 kt) that need their own engineering check before they can be relied on.
- **Before Stage 2:** evaluate a recuperative configuration with less sulphide than D's 55%, or a sulphide stockpile built up in Stage 1, because neither plan supplies the sulphide that D needs.

---

## 7. Assumptions and limitations

- The hard data and orebody are fictitious; absolute values depend on the synthetic geology (README, "Modelling choices").
- **How a simulated block becomes Ore 1.** Ref04 does not publish its rule. Model A uses a 2.4 kg/t threshold on the simulated NaCN; model B uses the location relative to a known contact. Under model B the DRS does not depend on the realization.
- **The contact (model B)** is the Ref04 Fig. 15 line moved up 28 m, a calibration so that both fronts last to P50. It is a single sharp line, where Ref04 describes oxide and sulphide alternating "within one single drift" near the contact.
- **One sulphide population (model B).** The supergene band and the primary zone share the Ref04 Table 2 sulphide distribution, because Table 2 gives only one.
- **Oxide sampling (model B).** The 143 oxide samples, declustered, average 1.45 kg/t against a true 1.62, so the simulated oxide is 0.15 kg/t low.
- **Mine plans.** Ref04 does not publish its full plan. Model A's top-down front and model B's two fronts at the Fig. 19a shares are calibrations, not the paper's plan.
- Au/Ag grades are deterministic; only NaCN is simulated (as in Ref04).
- 2D vein and one fixed mine plan for every realization, as in Ref04: the SGS → DRS link is one-way, with no short-interval control.
- **NaCN.** The SGS measure charges the simulated NaCN of the ore milled. Each pile is mixed, so the ore drawn has the pile's average NaCN. The Table 5 measure uses monthly mode averages, which Ref04 estimates understate consumption by 5–10%.
- During a contingency the mine slows to the contingency mill rate.
- **Surge and pad.** Model A caps the surge at 2× the mill rate and the pad at 2X; Ref04 does not cap the surge. Model B caps neither, and its Stage 2 pad reaches 163 kt.
- Metal prices (Au USD 2,500/oz, Ag USD 30/oz) and contingency recoveries are assumptions.

---

## 8. Figures for the report

Suggested numbering and captions. The files of the full run are in `output/full-contact-block/figures/` (model B) and `output/full-threshold-block/figures/` (model A); the `mode` runs draw the same figures with the Table 5 NaCN.

| Figure | File | Caption |
|---|---|---|
| 1 | `01_hard_data.png` | Fictitious hard data on the vein long section (338 workface NaCN roll tests, as in Ref04 Fig. 15) |
| 2 | `02_declustering.png` | Declustered mean NaCN vs. cell size, all data together (model B declusters each domain separately for the SGS) |
| 3 | `03_histograms.png` | Raw and declustered NaCN histograms, and normal scores (all data together) |
| 4 | `04_variograms.png` | Experimental normal-score variograms with the Ref04 Fig. 16 points and the Table 3 model (major 35°, minor 125°) |
| 5 | `05_sgs_maps.png` | SGS realizations 0 and 1, E-type mean and P(NaCN ≥ 2.4 kg/t) over 100 realizations (Ore 1 in model A; in model B the contact shows as the step between the two domains) |
| 6 | `06_histogram_reproduction.png` | Histogram reproduction: realization CDFs against the declustered data |
| 7 | `07_feed_profile.png` | Ore 1 share and NaCN along the mine plan (P10–P90, 100 realizations), with the blends of configurations A–D |
| 8 | `08_stage1_kpis.png` | Stage 1 KPIs vs. trigger Y/X for X = 4, 5, 6 kt |
| 9 | `08_stage2_kpis.png` | Stage 2 KPIs vs. trigger Y/X for X = 6, 8, 10 kt |
| 10 | `09_tradeoff.png` | Throughput vs. Ore 2 stockout days by trigger level (base X) |
| 11 | `10_costs.png` | NaCN cost and metal lost to lower recovery, per tonne milled, vs. Y/X |
| 12 | `11_mode_shares.png` | Share of time in each operating mode vs. Y/X |
| 13 | `12_trace.png` | Stockpile levels and operating mode over 1,500 days (one realization, Y/X = 75%) |
| 14 | `13_convergence.png` | Running mean and 95% CI of the KPIs vs. number of realizations |
| 15 | `14_grade_model.png` | Grade model: Au shoots, vein width, mine plan and NaCN zones |
| 16 | `15_grade_tonnage.png` | Grade–tonnage curve of the stope blocks |
| 17 | `16_sgs_uncertainty.png` | P10/P50/P90 of simulated NaCN and the P90−P10 spread |
| 18 | `17_samples_3d.png` | Vein and workface samples in 3D, coloured by SGS realization 0 |
| 19 | `18_cross_section.png` | Cross-section across the vein with nearby samples and the oxide/sulphide contact |
| 20 | `19_sgs_views.png` | One SGS realization seen as a long section, cross-sections and level plans |
| 21 | `20_mining_progress.png` | How the plan mines the vein: day each block was mined (model A: one top-down front; model B: oxide front above the contact, sulphide front below it), and the order of excavation within a level |
| 22 | `21_optimization.png` (in `output/optimize-<model>-block/figures/`) | Bayesian optimisation of the recuperative trigger Y/X per stage (GP surrogate and stockout risk) |
| 23 | `22_cholesky_benchmark.png` (in `output/benchmark/figures/`) | Expanding Cholesky vs. refactorising at every SGS step: identical values, about 820× faster for a 2,624-point panel in this run |
| 24 | `paper_compare_stage2.png` (in `output/paper-compare-<model>-block/figures/`) | Stage 2 KPIs at Y/X = 0 and 75% for the two sample splits, with and without the surge and pad caps, against Ref04 Table 7 |
| 25 | `p2_planned_feed_vs_fig19a.png`, `p3_nacn_profile_vs_fig19b.png` (in `output/plan-compare-contact-block/figures/`) | Planned feed against Ref04 Fig. 19a and 19b |
| – | `05b_truth_vs_realizations.png` | Synthetic truth vs. realizations (optional, appendix) |

## 9. Suggested report outline (5–10 pages)

1. **Project context**: a brownfield El Peñón-like narrow-vein mine entering its supergene and primary sulphide zones; a pre-feasibility study of stockpile and plant configuration design. Why 2D and one fixed mine plan are justified (narrow vein, bench-and-fill; Ref04 p. 12). Negative outcome: Ore 2 stockout, giving cyanide spikes, impurities and lost Ag recovery (Ref04).
2. **Data**: fictitious samples, the two ore-type models, declustering, normal scores and variogram (Figures 1–4, Sections 1–2).
3. **SGS**: Simple Kriging (one domain with zone means, or two domains), Fisher-Yates path, expanding Cholesky and its benchmark; validation (Figures 5–6, 17–20, 23, Section 2).
4. **Mine plan and DRS**: the two plans, parcels, stockpiles, configurations A–D, (X, Y) policy, contingency and surge (Figures 7, 13, 15–16, 21; Section 3; README).
5. **Results**: tables in Section 4; Figures 8–12, 14.
6. **Comparison with Ref04**: what is reproduced and the two gaps (Section 5, Figures 24–25; `WHY_RESULTS_DIFFER.md`).
7. **Design decision**: findings, optimised trigger and suggested policy (Section 6, Figure 22).
8. **Assumptions and limitations** (Section 7).
