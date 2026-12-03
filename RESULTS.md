# Results: SGS-DRS cyanide consumption study

Final run: 100 SGS realizations × 21 operating policies × 2 stages (4,200 DRS runs), produced with `python -m sgs_drs full` (51 min on 13 cores). All numbers below come from [`results/`](results/): `policy_summary.csv`, `nacn_savings.csv`, `kpi_runs.csv` and `validation.json`. Figures are in [`results/figures/`](results/figures/). The README explains the model and how to read each figure.

Base case unless stated otherwise: X = 5 kt in Stage 1 and 8 kt in Stage 2. "Ore 2 stockout" means the critical (low-NaCN) ore ran out and the plant was fed only sulphide at 3.2 kg/t.

---

## 1. Synthetic vein and hard data

| Item | Value |
|---|---|
| Vein (long section) | lens about 1,700 m × 900 m, area 1.31 km², dip 70° |
| Vein true width | mean 1.79 m, pinching and swelling, thinning to the tips |
| Au (undiluted) | mean 4.28 g/t, CV 1.32, shoots plunging 60° |
| Stope blocks below 2.8 g/t AuEq (diluted) | 44% (left in place) |
| Drift blocks below cutoff | 73% (to the waste dump) |
| Mine plan | 3.44 Mt ore at 5.93 g/t Au and 131 g/t Ag; 2.33 Mt development waste; 1,722 parcels of about 2 kt |
| Hard data | 300 samples: 97 exploration intercepts, 72 infill, 131 drift channel samples; 40% high-NaCN |
| Declustering | cell 70 m; naive mean 2.28 kg/t → declustered 2.22 kg/t (true mean 2.22 kg/t) |
| SK zone means (normal scores) | oxide −0.25, primary +0.12, supergene +0.82; residual sill 0.905 |

The declustered mean matches the true mean. Hence, the cell declustering removes the bias created by sampling the high-NaCN ground more densely (Figures 1–2).

## 2. SGS validation

| Check | Result |
|---|---|
| Hard data honoured | max error 0.0 kg/t (all 100 realizations) |
| Histogram reproduction | KS distance to the declustered data: mean 0.031, max 0.067 |
| Mean NaCN inside the vein | realizations 2.28 kg/t; declustered data 2.22; truth 2.22 |
| Normal-score moments | mean 0.06, variance 0.95 |
| Ore 1 share inside the vein | realizations 39%; truth 38% |
| Variogram, major direction (model → realizations) | 11 m: 0.40 → 0.42; 53 m: 0.73 → 0.69; 98 m: 0.91 → 0.89; 142 m: 1.00 → 0.94 |

The realizations honour the data and reproduce the declustered histogram and the Ref04 Table 3 variogram up to about 100 m. Beyond that the variogram stays slightly below the sill, because the zone means carry part of the variability. The supergene band appears as a continuous, faulted band in the E-type and probability maps (Figure 5). Uncertainty is lowest around the drift and infill samples (Figure 16).

## 3. Feed composition

The share of Ore 1 in the mined ore is 34% in Stage 1 and 42% in Stage 2 (mean over realizations at Y/X = 0). The feed profile (Figure 7) shows a sulphide peak about 1 Mt into the sequence, where mining crosses the supergene band. That is the hardest period for Ore 2 supply.

## 4. Policy results

### Stage 1 (configs A/B), X = 5 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|
| 0% | 1,725 (1,664–1,769) | 2.136 | 189 (224) | 86% | 16 | 3.36 | 1.40 |
| 10% | 1,678 (1,613–1,727) | 2.127 | 125 (149) | 65% | 78 | 3.26 | 0.90 |
| 25% | 1,645 (1,577–1,698) | 2.121 | 94 (121) | 50% | 85 | 3.19 | 0.69 |
| 50% | 1,615 (1,556–1,660) | 2.117 | 81 (107) | 42% | 88 | 3.12 | 0.59 |
| 75% | 1,577 (1,516–1,620) | 2.107 | 63 (89) | 35% | 93 | 3.03 | 0.47 |
| 90% | 1,538 (1,482–1,579) | 2.097 | 52 (76) | 31% | 90 | 2.95 | 0.38 |
| 100% | 1,186 (1,129–1,251) | 2.029 | 0 (0) | 0% | 0 | 2.20 | 0.00 |

### Stage 2 (configs C/D), X = 8 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|
| 0% | 2,327 (2,071–2,522) | 2.319 | 69 (110) | 64% | 106 | 4.93 | 0.79 |
| 10% | 2,315 (2,123–2,470) | 2.322 | 40 (74) | 41% | 139 | 4.91 | 0.46 |
| 25% | 2,294 (2,160–2,453) | 2.326 | 23 (51) | 29% | 155 | 4.87 | 0.29 |
| 50% | 2,268 (2,103–2,391) | 2.326 | 11 (31) | 18% | 165 | 4.82 | 0.16 |
| 75% | 2,225 (2,090–2,327) | 2.330 | 8 (27) | 13% | 167 | 4.73 | 0.12 |
| 90% | 2,178 (2,056–2,275) | 2.335 | 7 (29) | 11% | 159 | 4.64 | 0.12 |
| 100% | 1,903 (1,816–1,999) | 2.342 | 3 (31) | 7% | 37 | 4.07 | 0.11 |

### Effect of the stockpile size X (Stage 2)

| X | Y/X = 0%: t/d, stockout days P50 | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 6 kt | 2,304, 73 | 2,272, 35 | 2,243, 23 | 2,197, 18 |
| 8 kt | 2,327, 69 | 2,294, 23 | 2,268, 11 | 2,225, 8 |
| 10 kt | 2,344, 64 | 2,311, 16 | 2,284, 6 | 2,240, 3 |

In Stage 1 the effect of X is smaller. At Y/X = 50%, stockout days go from 87 to 81 to 77 days for X = 4, 5 and 6 kt.

### Time in each mode (base X)

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout | Ore 1 stockout | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 67% | 2% | – | – | 25% | 3% | 3% |
| 1, 50% | 38% | 6% | 25% | 5% | 11% | 12% | 3% |
| 1, 75% | 32% | 7% | 28% | 5% | 8% | 16% | 3% |
| 2, 0% | 59% | 15% | – | – | 10% | 14% | 3% |
| 2, 50% | 33% | 18% | 25% | 5% | 2% | 14% | 3% |
| 2, 75% | 26% | 18% | 31% | 6% | 2% | 15% | 3% |

Mine surging takes 12% of the time in Stage 1 and 23% in Stage 2 at Y/X = 75%. That is within the 3–24% reported by Ref04.

### NaCN cost: Y/X = 0% vs 75% (Ref04 Table 8 format, mean over realizations)

| Stage | X | Cost at 0% (USD M/yr) | Cost at 75% | Change | Throughput change |
|---|---|---|---|---|---|
| 1 | 4 kt | 3.35 | 2.96 | −11.7% | −10.2% |
| 1 | 5 kt | 3.36 | 3.03 | −9.8% | −8.6% |
| 1 | 6 kt | 3.37 | 3.07 | −8.8% | −7.8% |
| 2 | 6 kt | 4.88 | 4.68 | −4.1% | −4.7% |
| 2 | 8 kt | 4.93 | 4.73 | −4.0% | −4.4% |
| 2 | 10 kt | 4.96 | 4.76 | −4.1% | −4.5% |

---

## 5. Main findings

1. **The recuperative trigger trades throughput for stockout risk.** Raising Y/X from 0% to 75% cuts the median Ore 2 stockout time by 67% in Stage 1 (189 → 63 days) and 88% in Stage 2 (69 → 8 days). The share of campaigns with a critical stockout falls from 86% to 35% and from 64% to 13%. Throughput falls by 8.6% and 4.4%.
2. **Most of the benefit comes from a low trigger.** In Stage 2, Y/X = 25% already removes two thirds of the stockout days (69 → 23) for a 1.4% throughput loss. Beyond 75% throughput drops sharply, and Y/X = 100% (always recuperative) loses 18–31% of throughput (Figure 9).
3. **A larger stockpile pad makes the trigger more effective.** In Stage 2 at Y/X = 50%, increasing X from 6 to 10 kt cuts the median stockout from 23 to 6 days and raises throughput by 41 t/d. The stockpile pad size is therefore a large-scale design decision with a measurable payoff.
4. **Stage 1 stays stockout-prone.** Even at Y/X = 90%, the median is 52 Ore 2 stockout days. The supergene band (Figure 7) delivers long sulphide-rich runs that config B (45% sulphide) cannot absorb. Fixing this needs a design change, not a different trigger: a larger pad, a more sulphide-tolerant recuperative configuration, or blending in ore from a second heading.
5. **NaCN per tonne barely changes.** Across the useful policies it varies by under 2%. The NaCN cost savings (4–12%) follow the drop in tonnes processed, unlike Ref04's 14% at constant throughput. The benefit of the policy shows up instead in avoided cyanide spikes and lost recovery: metal lost to low contingency recovery falls from USD 1.40M to 0.47M/yr in Stage 1 and from 0.79M to 0.12M/yr in Stage 2.
6. **Lower throughput defers revenue.** At Y/X = 75% the plant processes about 4–9% less ore per year. That ore is not lost, but its revenue is deferred, which is larger in dollar terms than the cyanide savings. Hence, the case for the recuperative mode rests on avoiding stockout-related operating problems (cyanide spikes, Cu and Mn impurities, lower Ag recovery, Ref04), not on cyanide cost alone.

7. **Optimised trigger.** Bayesian optimisation (`python -m sgs_drs optimize`, 20 realizations, `results/optimization_samples.csv`) maximises throughput while keeping the share of campaigns with a critical stockout at or below 25%. Stage 2: best Y/X ≈ 43% at 2,315 t/d, with 24% of campaigns affected and about 24 stockout days. Stage 1: no trigger meets 25% without losing most throughput; the optimum (Y/X ≈ 94%, 1,509 t/d) still leaves 28% of campaigns affected. This confirms finding 4 (Figure 22).

**Suggested operating policy and design.** Use a larger stockpile pad (X = 6 kt in Stage 1, 10 kt in Stage 2) with a trigger of Y/X ≈ 25–50%. In Stage 2 this keeps throughput within 1–3% of the maximum while reducing the median critical stockout to 6–16 days. For Stage 1, evaluate a recuperative configuration with more sulphide tolerance before production enters the supergene band.

---

## 6. Comparison with Ref04

| Item | Ref04 | This study |
|---|---|---|
| Kriging | Ordinary Kriging (SGeMS) | Simple Kriging with zone means, own code with an expanding Cholesky factor |
| Variogram | Table 3 | same values |
| Hard data | 338 El Peñón samples | 300 fictitious samples from a synthetic vein |
| NaCN at Y/X = 75%, Stage 2 | 2.07–2.13 kg/t | 2.33 kg/t |
| NaCN cost saving, Stage 2 | about 14% at constant throughput | 4% with 4.4% less throughput |
| Mine surge time | 3–24% | 12% (Stage 1), 23% (Stage 2) |
| Throughput, Stage 2 | 2,446–2,590 t/d | 2,178–2,344 t/d |

Our synthetic geology swings more sharply between oxide and sulphide (narrow strands, a 50 m supergene band) than the profile behind Ref04 Fig. 19. Hence the plant spends more time in contingency and surge, and the configurations change the per-tonne NaCN less.

## 7. Assumptions and limitations

- The hard data and orebody are fictitious; absolute values depend on the synthetic geology (README, "Modelling choices").
- Au/Ag grades are deterministic; only NaCN is simulated (as in Ref04).
- 2D vein and a fixed mining sequence: the SGS → DRS link is one-way, with no short-interval control.
- NaCN per mode uses the monthly averages of Ref04 Tables 4–5. Ref04 estimates that this understates consumption by 5–10%.
- Surges are capped at 2× the mill rate and the pad at 2X; Ref04 does not cap the surge.
- Simple Kriging relies on zone means taken from the interpreted paleo water table; an error in that surface would bias the zoning.
- Metal prices (Au USD 2,500/oz, Ag USD 30/oz) and contingency recoveries are assumptions.

---

## 8. Figures for the report

Suggested numbering and captions. Files are in `results/figures/`.

| Figure | File | Caption |
|---|---|---|
| 1 | `01_hard_data.png` | Fictitious hard data on the vein long section (300 NaCN roll tests; exploration, infill and drift campaigns) |
| 2 | `02_declustering.png` | Declustered mean NaCN vs. cell size (chosen cell 70 m) |
| 3 | `03_histograms.png` | Raw and declustered NaCN histograms, and declustered normal scores |
| 4 | `04_variograms.png` | Experimental normal-score variograms and the Ref04 Table 3 model (major 35°, minor 125°) |
| 5 | `05_sgs_maps.png` | SGS realizations 0 and 1, E-type mean and P(Ore 1) over 100 realizations |
| 6 | `06_histogram_reproduction.png` | Histogram reproduction: realization CDFs against the declustered data |
| 7 | `07_feed_profile.png` | Ore 1 share and NaCN along the mining sequence (P10–P90, 100 realizations) |
| 8 | `08_stage1_kpis.png` | Stage 1 KPIs vs. trigger Y/X for X = 4, 5, 6 kt |
| 9 | `08_stage2_kpis.png` | Stage 2 KPIs vs. trigger Y/X for X = 6, 8, 10 kt |
| 10 | `09_tradeoff.png` | Throughput vs. Ore 2 stockout days by trigger level (base X) |
| 11 | `10_costs.png` | NaCN cost, metal lost to recovery and deferred revenue vs. Y/X |
| 12 | `11_mode_shares.png` | Share of time in each operating mode vs. Y/X |
| 13 | `12_trace.png` | Stockpile levels and operating mode over 1,500 days (realization 0, Y/X = 75%) |
| 14 | `13_convergence.png` | Running mean and 95% CI of the KPIs vs. number of realizations |
| 15 | `14_grade_model.png` | Grade model: Au shoots, vein width, mine plan and NaCN zones |
| 16 | `15_grade_tonnage.png` | Grade–tonnage curve of the stope blocks |
| 17 | `16_sgs_uncertainty.png` | P10/P50/P90 of simulated NaCN and the P90−P10 spread |
| 18 | `17_drillholes_3d.png` | Vein and drillholes in 3D, coloured by SGS realization 0 |
| 19 | `18_cross_section.png` | Cross-section across the vein with drillholes and the paleo water table |
| 20 | `19_sgs_views.png` | One SGS realization seen as a long section, cross-sections and level plans |
| 21 | `20_mining_progress.png` | How the DRS mines the vein: day each block was mined, progress snapshots, and the order of excavation within a level |
| 22 | `21_optimization.png` | Bayesian optimisation of the recuperative trigger Y/X per stage (GP surrogate and stockout risk) |
| 23 | `22_cholesky_benchmark.png` | Expanding Cholesky vs. refactorising at every SGS step: identical values, about 120× faster for a 2,600-point panel |
| – | `05b_truth_vs_realizations.png` | Synthetic truth vs. realizations (optional, appendix) |

## 9. Suggested report outline (5–10 pages)

1. **Project context**: a brownfield El Peñón-like narrow-vein mine entering its supergene and primary sulphide zones; a pre-feasibility study of stockpile and plant configuration design. Why 2D and a fixed sequence are justified (narrow vein, bench-and-fill). Negative outcome: Ore 2 stockout, giving cyanide spikes, impurities and lost Ag recovery (Ref04).
2. **Data**: fictitious samples, declustering, normal scores and variogram (Figures 1–4, sections 1–2).
3. **SGS**: Simple Kriging with zone means, Fisher-Yates path, expanding Cholesky and its benchmark; validation (Figures 5–6, 17–20, 23, section 2).
4. **Mine plan and DRS**: sequence, parcels, stockpiles, configurations A–D, (X, Y) policy, contingency and surge (Figures 7, 13, 15–16, 21; README).
5. **Results**: tables in section 4; Figures 8–12, 14.
6. **Design decision**: findings and suggested policy (section 5).
7. **Assumptions, limitations and comparison with Ref04** (sections 6–7).
