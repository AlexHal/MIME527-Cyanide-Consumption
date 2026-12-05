# Results: SGS-DRS cyanide consumption study

Final run: 100 SGS realizations × 21 operating policies × 2 stages (4,200 DRS runs), produced with `python -m sgs_drs full` (407 s on 13 cores, of which 44 s for the DRS sweep). All numbers below come from [`results/`](results/): `policy_summary.csv`, `nacn_savings.csv`, `kpi_runs.csv`, `validation.json` and `optimization_samples.csv`. Figures are in [`results/figures/`](results/figures/). The README explains the model and how to read each figure.

Base case unless stated otherwise: X = 5 kt in Stage 1 and 8 kt in Stage 2.
- **Ore 2 stockout** (contingency A or C): the critical low-NaCN ore ran out, so the plant was fed only sulphide at 3.2 kg/t.
- **Ore 1 stockout** (contingency B or D): the sulphide ran out during a recuperative campaign, so the plant was fed only oxide, at 850 t/d (B) or 1,170 t/d (D).

The run is reproducible: realizations 0 and 99, recomputed from scratch, equal the cached ones exactly.

---

## 1. Synthetic vein and hard data

| Item | Value |
|---|---|
| Vein (long section) | 1,200 m along strike × 470 m down dip, area 0.53 km², dip 70° |
| Vein true width | mean 2.76 m, pinching and swelling, thinning to the edges |
| Au (undiluted) | mean 5.08 g/t, CV 0.54, shoots plunging 60° |
| Stope blocks below 2.8 g/t AuEq (diluted) | 6.7% (left in place) |
| Drift blocks below cutoff | 27% (to the waste dump) |
| Mine plan | 3.46 Mt ore at 4.99 g/t Au and 110 g/t Ag; 0.35 Mt development waste; 1,730 parcels of about 2 kt |
| Hard data | 338 workface samples (as in Ref04), in rows at the drift of each level; 45% high-NaCN; raw mean 2.35 kg/t, SD 1.26, range 0.06–5.61 |
| Declustering | cell 110 m; naive mean 2.35 kg/t → declustered 2.27 (true mean 2.18; Ref04: 2.53 → 2.26) |
| Samples per zone (oxide / supergene / primary) | 76 / 93 / 169; the zones cover 46% / 11% / 43% of the vein |
| SK zone means (normal scores) | oxide −0.31, supergene +0.65, primary −0.02; residual sill 0.88 |

Cell declustering removes about half of the bias created by sampling the high-NaCN ground more densely (Figures 1–2). The zone means correct most of the rest: the supergene band holds 28% of the samples but only 11% of the vein, and the SK applies each zone mean only to its own area.

## 2. SGS validation

| Check | Result |
|---|---|
| Hard data honoured | max error 2.3 × 10⁻⁷ kg/t (all 100 realizations) |
| Histogram reproduction | KS distance to the declustered data: mean 0.038, max 0.072. χ² (10 classes): median 3.0, p = 0.98; all 100 realizations pass at 5% (Ref04: χ² 11.22, p ≈ 0.19) |
| Mean NaCN inside the vein | realizations 2.19 kg/t; declustered data 2.27; truth 2.18 |
| Normal-score moments | mean −0.06, variance 0.94 |
| Ore 1 share inside the vein | realizations 38%; truth 35% |
| Variogram, major direction (model → realizations) | 11 m: 0.41 → 0.34; 53 m: 0.73 → 0.71; 98 m: 0.91 → 0.84; 142 m: 1.00 → 0.91 |

The realizations honour the data, reproduce the declustered histogram and follow the Ref04 Table 3 variogram. They sit slightly below the model at every lag, because the zone means carry part of the variance (residual sill 0.88). The supergene band appears as a continuous, faulted band in the E-type and probability maps (Figure 5). Uncertainty is lowest around the drift samples (Figure 17).

## 3. Mine plan and feed

The mine plan is made once, after the SGS, from the E-type map, as Ref04 used one deterministic feeding plan for every realization (Fig. 18b):
- The E-type value of a block is the share of the 100 realizations in which it is Ore 1.
- Five levels are open at a time (Ref04 Fig. 18b, period 35: one drift row and four stope rows).
- At each step the plan takes the next drift round or stope slice, among the open levels, that keeps the expected feed closest to the stage's average Ore 1 share. The stockpiles therefore stay balanced, and campaigns see less of a swing between oxide-rich and sulphide-rich ground.
- The same plan is used for every realization, so each realization still departs from the expected blend. That departure is the geological risk the DRS measures.

| | Stage 1 | Stage 2 |
|---|---|---|
| Expected Ore 1 share of the ore mined in the stage at Y/X = 0 | 29.6% | 42.8% |
| Feed Ore 1 share at Y/X = 0 (mean over realizations) | 29.4% | 42.8% |
| Implied by Ref04 | 28% (Fig. 22 mode times, Table 4 blends) | 43% (Table 7 at Y/X = 0) |
| Ore processed at Y/X = 0 | 1.41 Mt | 1.80 Mt |

The plan mines the same blocks as a fixed level-by-level order, and the stage averages are unchanged (29.9% and 42.9% in the fixed order). Only the order inside each stage changes.

On the demo (3 realizations), the mean throughput error against Ref04 Tables 6–7 at Y/X 0–90% was:

| Mine order | Mean throughput error |
|---|---|
| One level at a time | 10.7% |
| Five levels in a fixed stagger | 5.4% |
| E-type plan | 4.9% |

The feed profile (Figure 7) is flat within each stage and steps up at about 1.33 Mt, where the plan moves from the Stage 1 to the Stage 2 target as mining passes below the water table. At day 1,500 about 0.24 Mt of ore is still unmined. It is mostly deep primary ground plus part of supergene level 14, at 47.5% expected Ore 1 (44.6% for the same tonnage in the fixed order): the plan leaves a few sulphide-rich stopes until last (white in Figure 21a).

## 4. Policy results

### Stage 1 (configs A/B), X = 5 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Time in contingency A | Time in contingency B | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 1,802 (1,759–1,840) | 2.053 | 16% | 1% | 129 (180) | 87% | 12 | 3.37 | 0.39 |
| 10% | 1,729 (1,677–1,771) | 2.044 | 9% | 7% | 67 (101) | 57% | 50 | 3.23 | 0.21 |
| 25% | 1,669 (1,611–1,719) | 2.041 | 5% | 12% | 36 (63) | 39% | 59 | 3.11 | 0.12 |
| 50% | 1,625 (1,563–1,673) | 2.041 | 4% | 15% | 25 (47) | 30% | 68 | 3.03 | 0.09 |
| 75% | 1,582 (1,508–1,632) | 2.041 | 3% | 19% | 21 (40) | 26% | 72 | 2.95 | 0.07 |
| 90% | 1,550 (1,469–1,613) | 2.042 | 3% | 21% | 20 (36) | 23% | 74 | 2.89 | 0.06 |
| 100% | 1,214 (1,114–1,320) | 2.050 | 0% | 50% | 0 (0) | 0% | 3 | 2.28 | 0.00 |

### Stage 2 (configs C/D), X = 8 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Time in contingency C | Time in contingency D | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 2,505 (2,409–2,574) | 2.340 | 8% | 4% | 59 (86) | 63% | 66 | 5.35 | 0.28 |
| 10% | 2,450 (2,343–2,539) | 2.334 | 4% | 6% | 28 (46) | 36% | 104 | 5.22 | 0.13 |
| 25% | 2,403 (2,293–2,486) | 2.327 | 2% | 8% | 15 (27) | 22% | 120 | 5.10 | 0.07 |
| 50% | 2,338 (2,242–2,444) | 2.318 | 1% | 11% | 7 (12) | 13% | 141 | 4.95 | 0.03 |
| 75% | 2,252 (2,149–2,354) | 2.309 | 1% | 16% | 3 (10) | 8% | 151 | 4.75 | 0.02 |
| 90% | 2,176 (2,060–2,269) | 2.301 | 1% | 20% | 3 (8) | 7% | 144 | 4.57 | 0.02 |
| 100% | 1,727 (1,634–1,817) | 2.219 | 0% | 46% | 0 (0) | 0% | 0 | 3.50 | 0.00 |

At Y/X = 0, contingency B/D time is not zero: a mine surge that fills the pad (2X) also ends in the single-ore feed.

### Effect of the stockpile size X

Each cell gives the mean throughput (t/d) and the median number of Ore 2 stockout days.

| Stage, X | Y/X = 0% | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 1, 4 kt | 1,791 t/d, 128 days | 1,641 t/d, 44 days | 1,594 t/d, 35 days | 1,552 t/d, 29 days |
| 1, 5 kt | 1,802 t/d, 129 days | 1,669 t/d, 36 days | 1,625 t/d, 25 days | 1,582 t/d, 21 days |
| 1, 6 kt | 1,807 t/d, 129 days | 1,698 t/d, 33 days | 1,656 t/d, 22 days | 1,611 t/d, 15 days |
| 2, 6 kt | 2,464 t/d, 65 days | 2,328 t/d, 24 days | 2,250 t/d, 14 days | 2,177 t/d, 10 days |
| 2, 8 kt | 2,505 t/d, 59 days | 2,403 t/d, 15 days | 2,338 t/d, 7 days | 2,252 t/d, 3 days |
| 2, 10 kt | 2,523 t/d, 56 days | 2,439 t/d, 10 days | 2,388 t/d, 4 days | 2,303 t/d, 2 days |

### Time in each mode (base X)

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout (A/C contingency) | Ore 1 stockout (B/D contingency) | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 78% | 2% | – | – | 16% | 1% | 3% |
| 1, 50% | 40% | 7% | 29% | 2% | 4% | 15% | 3% |
| 1, 75% | 35% | 7% | 31% | 2% | 3% | 19% | 3% |
| 2, 0% | 75% | 9% | – | – | 8% | 4% | 3% |
| 2, 50% | 41% | 18% | 24% | 2% | 1% | 11% | 3% |
| 2, 75% | 31% | 19% | 29% | 2% | 1% | 16% | 3% |

At Y/X = 75% the mine surges 9% of the time in Stage 1 and 21% in Stage 2, within the 3–24% reported by Ref04.

### NaCN cost: Y/X = 0% vs 75% (Ref04 Table 8 format, mean over realizations)

| Stage | X | Cost at 0% → 75% (USD M/yr) | Change | Throughput change | NaCN per tonne change | Ref04 Table 8 (mean) |
|---|---|---|---|---|---|---|
| 1 | 4 kt | 3.35 → 2.89 | −13.7% | −13.3% | −0.5% | – |
| 1 | 5 kt | 3.37 → 2.95 | −12.6% | −12.2% | −0.6% | – |
| 1 | 6 kt | 3.38 → 3.00 | −11.3% | −10.8% | −0.6% | – |
| 2 | 6 kt | 5.26 → 4.57 | −13.1% | −11.6% | −1.6% | 5.46 → 4.72 (−13.6%) |
| 2 | 8 kt | 5.35 → 4.75 | −11.3% | −10.1% | −1.3% | 5.56 → 4.75 (−14.6%) |
| 2 | 10 kt | 5.39 → 4.87 | −9.7% | −8.7% | −1.0% | 5.58 → 4.88 (−12.5%) |

The yearly savings are close to Ref04's, but they come from milling less ore, not from less cyanide per tonne (Section 5.5).

---

## 5. Comparison with Ref04

### 5.1 Throughput (Ref04 Tables 6–7)

| | Y/X 0% | 10% | 25% | 50% | 75% | 90% | 100% |
|---|---|---|---|---|---|---|---|
| Stage 1, X = 5 kt: this study (t/d) | 1,802 | 1,729 | 1,669 | 1,625 | 1,582 | 1,550 | 1,214 |
| Ref04 Table 6 | 1,770 | 1,806 | 1,760 | 1,749 | 1,753 | 1,711 | 1,398 |
| Stage 2, X = 8 kt: this study | 2,505 | 2,450 | 2,403 | 2,338 | 2,252 | 2,176 | 1,727 |
| Ref04 Table 7 | 2,590 | 2,551 | 2,531 | 2,491 | 2,488 | 2,446 | 2,014 |
| Mean error over the three X, Stage 1 | +0.7% | −2.8% | −5.0% | −6.8% | −8.5% | −9.1% | −12.6% |
| Mean error over the three X, Stage 2 | −3.4% | −4.2% | −5.5% | −7.2% | −10.2% | −11.8% | −14.7% |

The mean absolute error is 6.3% for Y/X 0–90% and 7.3% with Y/X = 100%. The demo gave 4.9% for two reasons: its three realizations have a less sulphidic Stage 1 feed (26% instead of 29%; the same three realizations give 5.7% in the full run), and its mine plan was made from those three realizations only.

### 5.2 Time in each mode (Ref04 Figs. 22–23, same X as the figures)

| Stage, X, Y/X | Source | Productive | Productive surge | Contingency A/C | Recuperative | Recuperative surge | Contingency B/D | Shutdown |
|---|---|---|---|---|---|---|---|---|
| 1, 6 kt, 25% | this study | 49% | 6% | 4% | 26% | 2% | 9% | 3% |
| | Ref04 Fig. 22a | 57% | 3% | 3% | 28% | 0% | 6% | 3% |
| 1, 6 kt, 75% | this study | 36% | 8% | 2% | 32% | 2% | 16% | 3% |
| | Ref04 Fig. 22b | 43% | 10% | 1% | 33% | 0% | 10% | 3% |
| 2, 10 kt, 25% | this study | 53% | 15% | 2% | 20% | 1% | 6% | 3% |
| | Ref04 Fig. 23a | 48% | 2% | 3% | 30% | 14% | 0% | 3% |
| 2, 10 kt, 75% | this study | 33% | 21% | 0% | 28% | 1% | 13% | 3% |
| | Ref04 Fig. 23b | 27% | 9% | 1% | 41% | 15% | 4% | 3% |

### 5.3 What the model reproduces

- **Time in contingency A/C** (the critical Ore 2 stockout): 0–4% against Ref04's 1–3%, falling as Y/X rises, as in Figs. 22–23. This is the outcome the recuperative policy is meant to deliver.
- **Throughput with the productive configuration only** (Y/X = 0): within +0.7% in Stage 1 and −3.4% in Stage 2.
- **Feed composition:** 29% and 43% Ore 1, as implied by Fig. 22 and by Table 7 at Y/X = 0.
- **Time in recuperative regular mode in Stage 1:** 26–32% against 28–33%.
- **Time in mine surge** at Y/X = 75%: 9% and 21%, within Ref04's 3–24%.
- **NaCN at Y/X = 0 in Stage 2:** 2.34 kg/t against 2.32–2.36.

### 5.4 Gap 1: the recuperative configurations run out of sulphide more often

B and D run out of Ore 1 more than in Ref04: 9–16% of the time against 6–10% in Stage 1, and 6–13% against 0–4% in Stage 2. In Stage 2, Ref04 instead spends 14–15% of the time with D in mine surge. The all-oxide feed runs at only 850 t/d (B) or 1,170 t/d (D), so the throughput gap grows with Y/X.

The cause lies in Ref04's own numbers. With the Table 4–5 modes, a stage's throughput fixes the share of time in contingency, and therefore the sulphide share of the feed. Over a whole stage the feed equals what was mined, because the pad holds at most 2X:

| Feed Ore 1 share implied by Ref04 | Stage 1 | Stage 2 |
|---|---|---|
| Y/X = 0 (Tables 6–7) | 30–34% | 43% |
| Y/X = 25% and 75% (Figs. 22–23 mode times) | 28% | 48% |
| Y/X = 100% (Tables 6–7) | 36–37% | 48–49% |
| This study (all policies) | 29% | 42% |

With one fixed mine plan, the feed can only shift by a few points between policies. A lower throughput reaches less far into the plan, so the feed becomes less sulphidic, not more. No single orebody can therefore give both ends of Ref04's tables.

This study matches the Y/X = 0 end and Fig. 22. At Y/X = 100%, mass balance alone sets the throughput: with a 29% Ore 1 feed, config B (45% Ore 1) must spend half its time on the all-oxide feed, which gives 1,214 t/d. Ref04's 1,398 t/d requires a 37% feed.

### 5.5 Gap 2: NaCN per tonne, and the 14% saving

Ref04 Table 7 has Stage 2 NaCN falling from 2.35 kg/t (Y/X = 0) to 2.07–2.14 kg/t (Y/X 50–90%). Table 8 builds its 13–15% saving on that drop, together with 3–4% less throughput. A DRS that uses the Table 5 doses cannot reach these values:
- **Lowest reachable value:** at Ref04's 2,446–2,531 t/d, with 1 shutdown day in 30, no mix of the Table 5 modes gives less than 2.25–2.27 kg/t. Even that bound requires running only C regular and D on its all-oxide contingency.
- **Ref04's own Fig. 23 mode times:** put through Table 5, they give 2.40 kg/t, at 2,458 t/d (Y/X = 25%) and 2,365 t/d (Y/X = 75%).
- **Stage 1:** Table 6 reports 2.19–2.24 kg/t. Fig. 22 with Table 4 gives 2.03 kg/t, and the Y/X = 0 and 100% throughputs give 2.07–2.18 kg/t. This study gives 2.04–2.05 kg/t.

In this study the Stage 2 NaCN per tonne falls by 1.0–1.6% from Y/X = 0 to 75%. The 10–13% yearly saving comes from milling 9–12% less ore.

---

## 6. Main findings

1. **The recuperative trigger cuts the time in contingency A/C, as in Ref04.** From Y/X = 0 to 75%:

   | | Stage 1 | Stage 2 |
   |---|---|---|
   | Time in Ore 2 stockout | 16% → 3% | 8% → 1% |
   | Median Ore 2 stockout days | 129 → 21 | 59 → 3 |
   | Campaigns with an Ore 2 stockout | 87% → 26% | 63% → 8% |
   | Throughput change | −12.2% | −10.1% |

2. **Most of the benefit comes from a low trigger.**
   - In Stage 2, Y/X = 25% already removes three quarters of the stockout days (59 → 15) for 4.1% of throughput.
   - In Stage 1, Y/X = 25% removes 72% of them (129 → 36) for 7.4% of throughput.
   - Beyond 75%, the extra protection costs a lot of throughput, and Y/X = 100% (always recuperative) loses 31–33% (Figure 9).
3. **A larger stockpile pad makes the trigger cheaper.** At Y/X = 50%, raising X from the smallest to the largest pad:

   | Stage, X range | Median stockout days | Throughput |
   |---|---|---|
   | Stage 2, 6 → 10 kt | 14 → 4 | +138 t/d |
   | Stage 1, 4 → 6 kt | 35 → 22 | +62 t/d |

   The pad capacity is therefore a large-scale design decision with a measurable payoff.
4. **The price of the trigger is the recuperative contingency.** Config B is set for a 45% Ore 1 feed, but the Stage 1 ground gives 29%. B therefore runs out of sulphide and drops to the all-oxide feed at 850 t/d for 15–21% of the time at Y/X 50–90%, and this is where the Stage 1 throughput goes. The blend and rate of the recuperative configuration matter as much as the trigger.
5. **NaCN per tonne barely changes.**
   - From Y/X = 0 to 75%, it falls by 0.6% in Stage 1 and 1.3% in Stage 2.
   - The 10–14% yearly NaCN saving (Section 4) follows the drop in tonnes milled. Figure 11 therefore shows costs per tonne.
   - The benefit of the policy shows up instead in the metal lost to low contingency recovery: it falls from USD 0.39M to 0.07M/yr in Stage 1, and from 0.28M to 0.02M/yr in Stage 2.
6. **Lower throughput defers revenue.** In Stage 2 at X = 8 kt, going from Y/X = 0 to 75% changes three amounts:
   - The value of the ore not milled, measured against the productive regular rate, rises from USD 26M to 68M/yr.
   - The NaCN bill falls by USD 0.6M/yr.
   - The recovery loss falls by USD 0.26M/yr.

   The ore is not lost, but its revenue comes later. Hence, the case for the recuperative mode rests on avoiding the stockout's operating problems (cyanide spikes, Cu and Mn impurities, lower Ag recovery; Ref04), not on cyanide cost alone.
7. **Optimised trigger.** Bayesian optimisation (`python -m sgs_drs optimize`, 20 realizations, `results/optimization_samples.csv`) maximises throughput while keeping the share of campaigns with an Ore 2 stockout at or below 25% (Figure 22). Ref04 used Y/X = 75% in both stages.

   | Stage | Best Y/X | Throughput | Campaigns affected | Stockout days |
   |---|---|---|---|---|
   | 1 | 86% | 1,580 t/d | 24% | 22 |
   | 2 | 26% | 2,395 t/d | 20% | 13 |

**Suggested operating policy and design.** Use the larger pads (X = 6 kt in Stage 1, 10 kt in Stage 2):

| Stage | Trigger | Throughput | Median stockout days | Campaigns affected |
|---|---|---|---|---|
| 2 | Y/X ≈ 25% | 2,439 t/d (3.3% below never recuperative) | 10 | 16% |
| 1 | Y/X ≈ 75–90% | 1,580–1,611 t/d | 12–15 | 18–22% |

Before Stage 1 production, evaluate a recuperative configuration whose blend is closer to the 29% Ore 1 the ground supplies.

---

## 7. Assumptions and limitations

- The hard data and orebody are fictitious; absolute values depend on the synthetic geology (README, "Modelling choices").
- Au/Ag grades are deterministic; only NaCN is simulated (as in Ref04).
- 2D vein and one deterministic mine plan made from the E-type map: the SGS → DRS link is one-way, with no short-interval control. The plan leaves 0.24 Mt of slightly more sulphidic ore (47.5% expected Ore 1) for after day 1,500.
- NaCN per mode uses the monthly averages of Ref04 Tables 4–5. Ref04 estimates that this understates consumption by 5–10%.
- During a contingency the mine slows to the contingency mill rate, as in the base Mining-Project code.
- Surges are capped at 2× the mill rate and the pad at 2X; Ref04 does not cap the surge.
- Simple Kriging relies on zone means taken from the interpreted paleo water table; an error in that surface would bias the zoning.
- Metal prices (Au USD 2,500/oz, Ag USD 30/oz) and contingency recoveries are assumptions.

---

## 8. Figures for the report

Suggested numbering and captions. Files are in `results/figures/`.

| Figure | File | Caption |
|---|---|---|
| 1 | `01_hard_data.png` | Fictitious hard data on the vein long section (338 workface NaCN roll tests, as in Ref04 Fig. 15) |
| 2 | `02_declustering.png` | Declustered mean NaCN vs. cell size (chosen cell 110 m) |
| 3 | `03_histograms.png` | Raw and declustered NaCN histograms, and declustered normal scores |
| 4 | `04_variograms.png` | Experimental normal-score variograms with the Ref04 Fig. 16 points and the Table 3 model (major 35°, minor 125°) |
| 5 | `05_sgs_maps.png` | SGS realizations 0 and 1, E-type mean and P(Ore 1) over 100 realizations |
| 6 | `06_histogram_reproduction.png` | Histogram reproduction: realization CDFs against the declustered data |
| 7 | `07_feed_profile.png` | Ore 1 share and NaCN along the E-type mine plan (P10–P90, 100 realizations), with the blends of configurations A–D |
| 8 | `08_stage1_kpis.png` | Stage 1 KPIs vs. trigger Y/X for X = 4, 5, 6 kt |
| 9 | `08_stage2_kpis.png` | Stage 2 KPIs vs. trigger Y/X for X = 6, 8, 10 kt |
| 10 | `09_tradeoff.png` | Throughput vs. Ore 2 stockout days by trigger level (base X) |
| 11 | `10_costs.png` | NaCN cost and metal lost to lower recovery, per tonne milled, vs. Y/X |
| 12 | `11_mode_shares.png` | Share of time in each operating mode vs. Y/X |
| 13 | `12_trace.png` | Stockpile levels and operating mode over 1,500 days (realization 0, Y/X = 75%) |
| 14 | `13_convergence.png` | Running mean and 95% CI of the KPIs vs. number of realizations |
| 15 | `14_grade_model.png` | Grade model: Au shoots, vein width, mine plan and NaCN zones |
| 16 | `15_grade_tonnage.png` | Grade–tonnage curve of the stope blocks |
| 17 | `16_sgs_uncertainty.png` | P10/P50/P90 of simulated NaCN and the P90−P10 spread |
| 18 | `17_samples_3d.png` | Vein and workface samples in 3D, coloured by SGS realization 0 |
| 19 | `18_cross_section.png` | Cross-section across the vein with nearby samples and the paleo water table |
| 20 | `19_sgs_views.png` | One SGS realization seen as a long section, cross-sections and level plans |
| 21 | `20_mining_progress.png` | How the DRS mines the vein with the E-type plan: day each block was mined, progress snapshots, and the order of excavation within a level |
| 22 | `21_optimization.png` | Bayesian optimisation of the recuperative trigger Y/X per stage (GP surrogate and stockout risk) |
| 23 | `22_cholesky_benchmark.png` | Expanding Cholesky vs. refactorising at every SGS step: identical values, about 360× faster for a 2,624-point panel |
| – | `05b_truth_vs_realizations.png` | Synthetic truth vs. realizations (optional, appendix) |

## 9. Suggested report outline (5–10 pages)

1. **Project context**: a brownfield El Peñón-like narrow-vein mine entering its supergene and primary sulphide zones; a pre-feasibility study of stockpile and plant configuration design. Why 2D and one deterministic mine plan are justified (narrow vein, bench-and-fill). Negative outcome: Ore 2 stockout, giving cyanide spikes, impurities and lost Ag recovery (Ref04).
2. **Data**: fictitious samples, declustering, normal scores and variogram (Figures 1–4, Sections 1–2).
3. **SGS**: Simple Kriging with zone means, Fisher-Yates path, expanding Cholesky and its benchmark; validation (Figures 5–6, 17–20, 23, Section 2).
4. **Mine plan and DRS**: E-type mine plan, parcels, stockpiles, configurations A–D, (X, Y) policy, contingency and surge (Figures 7, 13, 15–16, 21; Section 3; README).
5. **Results**: tables in Section 4; Figures 8–12, 14.
6. **Comparison with Ref04**: what is reproduced and the two gaps (Section 5).
7. **Design decision**: findings, optimised trigger and suggested policy (Section 6, Figure 22).
8. **Assumptions and limitations** (Section 7).
