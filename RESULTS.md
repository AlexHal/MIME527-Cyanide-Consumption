# Results: SGS-DRS cyanide consumption study

Final run: 100 SGS realizations × 21 operating policies × 2 stages (4,200 DRS runs), produced with `python -m sgs_drs full` on the `block-nacn` branch (916 s on 13 cores with a new SGS, of which 119 s for the DRS sweep). All numbers below come from that run's `policy_summary.csv`, `nacn_savings.csv`, `kpi_runs.csv`, `validation.json` and `optimization_samples.csv`, and the figures from its `figures/` folder. They were kept in `results/` at commit `b5bd0c5` (e.g. `git show b5bd0c5:results/policy_summary.csv`); that folder has since been removed. The model of that run is close to, but not the same as, model B (`contact`) of the current code, which also uses the Table 2 sample split and no surge or pad cap, so a new run gives different numbers (`output/full-contact-block/`). Why the results differ from Ref04 is discussed in [`WHY_RESULTS_DIFFER.md`](WHY_RESULTS_DIFFER.md).

**Model (this branch's defaults).**
- **Ore type by location.** Ore 1 (sulphide) is the ground below the oxide/sulphide contact (the supergene band and the primary zone), and Ore 2 (oxide) is the ground above it. The contact is the Ref04 Fig. 15 line, moved up 28 m (a calibration; see `WHY_RESULTS_DIFFER.md`, Section 2.3).
- **NaCN charged = SGS value of the ore milled.** Each parcel carries the simulated NaCN of its blocks, and the plant is charged the NaCN of the ore it draws from each pile. The Ref04 Table 4–5 mode doses are kept as a second KPI (`nacn_mode_kgpt`).
- **SGS by domain.** Oxide and sulphide are simulated separately, each from its own samples, with a hard boundary at the contact.
- **Two-front mine plan.** One front above the contact and one below it, mixed each period at the Ref04 Fig. 19a sulphide share.

The results of the earlier model (ore type from a 2.4 kg/t NaCN threshold, Table 5 doses, one top-down plan) are in `RESULTS.md` on the `main` branch.

Base case unless stated otherwise: X = 5 kt in Stage 1 and 8 kt in Stage 2.
- **Ore 2 stockout**: the oxide pile ran out, so the plant was fed only sulphide (contingency A or C, 3.2 kg/t in Table 5).
- **Ore 1 stockout**: the sulphide pile ran out, so the plant was fed only oxide at 850 t/d (Stage 1) or 1,170 t/d (Stage 2). In B and D this is the likely stockout. In A and C it happens when a mine surge cannot bring the sulphide back before the pad is full.

**The DRS outcome is the same in every realization.** The ore type of every block is set by its position relative to the contact, and the mine plan is fixed. Every parcel therefore has the same Ore 1 and Ore 2 tonnes in all 100 realizations. Throughput, stockouts and time in each mode do not vary across realizations (their P10 and P90 are equal), and the geological uncertainty enters only through the NaCN of the ore milled. This follows from treating the contact as known. Ref04 draws its contact from the in-situ classification of the samples (Fig. 15).

---

## 1. Synthetic vein and hard data

| Item | Value |
|---|---|
| Vein (long section) | 1,200 m along strike × 470 m down dip, area 0.53 km², dip 70° |
| Vein true width | mean 2.76 m, pinching and swelling, thinning to the edges |
| Au (undiluted) | mean 5.08 g/t, CV 0.54, shoots plunging 60° |
| Stope blocks below 2.8 g/t AuEq (diluted) | 6.7% (left in place) |
| Drift blocks below cutoff | 27% (to the waste dump) |
| Mine plan | 3.46 Mt ore at 4.99 g/t Au and 110 g/t Ag; 0.35 Mt development waste; 1,731 parcels of about 2 kt that never span two periods |
| Contact | Ref04 Fig. 15 line moved up 28 m; 66.6% of the vein is oxide, 33.4% sulphide |
| NaCN of the true vein | oxide 1.62 kg/t, sulphide 3.18 kg/t, overall 2.14 kg/t (Ref04 Table 2: 1.61 and 3.22). 23% of the sulphide ground is below 2.4 kg/t and 18% of the oxide ground is at or above it |
| Hard data | 338 workface samples (as in Ref04): 52 oxide and 286 sulphide (Ref04: 143 and 195); raw mean 2.92 kg/t, SD 1.21, range 0.06–5.61 |
| Declustering (each domain separately) | oxide 1.41 kg/t, sulphide 3.19 kg/t; weighted by vein share 2.00 kg/t (true mean 2.14; Ref04: raw 2.53 → declustered 2.26) |

Faces in sulphide ground are sampled up to 12 times more often than faces in oxide (README, "Hard data"). Under the location rule this leaves only 52 oxide samples. Declustering each domain separately removes the bias between the domains: the sulphide samples are 85% of the data but the sulphide ground is 33% of the vein. The 52 oxide samples, however, average 1.41 kg/t against a true 1.62 kg/t, and declustering cannot correct that. Ref04's 143 oxide samples would make this bias smaller.

## 2. SGS validation

| Check | Result |
|---|---|
| Hard data honoured | max error 2.4 × 10⁻⁷ kg/t (all 100 realizations) |
| Histogram reproduction | KS distance to the declustered data: mean 0.038, max 0.080. χ² (10 classes): median 2.25, p = 0.99; all 100 realizations pass at 5% (Ref04: χ² 11.22, p ≈ 0.19) |
| Mean NaCN inside the vein | realizations 2.00 kg/t; declustered data 2.00; truth 2.14 |
| Oxide domain | realizations 1.41 kg/t; declustered data 1.41; truth 1.62 |
| Sulphide domain | realizations 3.19 kg/t; declustered data 3.19; truth 3.18 |
| Normal-score moments (domain-weighted) | mean −0.002, variance 0.94 |
| Variogram, major direction (model → realizations, domain-weighted) | 11 m: 0.41 → 0.39; 53 m: 0.73 → 0.73; 98 m: 0.91 → 0.90; 142 m: 1.00 → 0.97 |

The realizations honour the data, reproduce the declustered histogram of each domain and follow the Ref04 Table 3 variogram. They inherit the low mean of the 52 oxide samples: the simulated oxide is 0.21 kg/t below the truth, so the simulated vein is 0.14 kg/t below it. The contact shows as a sharp step in the E-type map (Figure 5).

## 3. Mine plan and feed

With the ore type set by location, a single top-down plan mines only oxide in P1–P26 and 58% sulphide in P27–P50. Ref04's Fig. 19a has 26.6% sulphide in P1–P26 and 38.6% in P27–P50, so its mine works above and below the contact at the same time. The paper does not show where (its Fig. 18b panel starts at P19). The plan here does the same with two fronts:
- **Oxide front:** the blocks above the contact, in the order of the staggered bench-and-fill plan (README, "How the vein is mined").
- **Sulphide front:** the blocks below it, in the same order.
- **Each period** plans the nameplate tonnage (58 kt in Stage 1, 79.75 kt in Stage 2), of which the Fig. 19a sulphide share comes from the sulphide front. After P50 the share is the P27–P50 average.

The plan is fixed and uses no NaCN data, so it is the same for every realization, as in Ref04.

| | Stage 1 | Stage 2 |
|---|---|---|
| Ore 1 share of the planned ore (P1–P26 / P27–P50) | 25.9% (Fig. 19a: 26.6%) | 38.2% (Fig. 19a: 38.6%) |
| Ore 1 share milled at Y/X = 0 | 26.4% | 39.8% |
| Ore mined at Y/X = 0 | 1.30 Mt | 1.59 Mt |
| Planned ore by the end of the stage | 1.51 Mt (P1–P26) | 3.42 Mt (P1–P50) |

The plant does not keep up with the plan: 0.58 Mt of ore is still in the ground at day 1,500 at Y/X = 0. The NaCN of the planned ore follows Ref04 Fig. 19b with a correlation of 0.73 per period, but runs lower: 1.89 / 2.11 kg/t in Stage 1 / Stage 2 against 1.99 / 2.31 (3 realizations, `python -m sgs_drs plan-compare`). The gap is the low oxide mean of Section 2.

The feed profile (Figure 7) has three features that drive the results:
- **Start-up:** the first two periods (116 kt) have no sulphide, because Fig. 19a has none in P1–P2.
- **Monthly swings:** from one 50 kt bin to the next the Ore 1 share moves between about 16% and 58%, as in Fig. 19a.
- **Blend fit:** Stage 1 supplies about 27% Ore 1, between A (20%) and B (45%). Stage 2 supplies about 39%, just below C (40%) and far below D (55%). In Stage 2, sulphide is therefore the short ore.

The last bins reach 100% Ore 1 because the oxide front runs out of ore before the sulphide front; they are not reached by day 1,500.

---

## 4. Policy results

Throughput, stockouts, surge days and costs other than NaCN are the same in every realization (see the note at the top). Only the NaCN per tonne has a spread, given as P10–P90.

### Stage 1 (configs A/B), X = 5 kt

| Y/X | Throughput t/d | Ore 1 share milled | NaCN kg/t, mean (P10–P90) | Table 5 mode dose kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 1,655 | 26.4% | 1.839 (1.74–1.94) | 2.005 | 99 | 126 | 77% | 6 | 2.78 | 0.30 |
| 10% | 1,579 | 27.0% | 1.851 (1.75–1.95) | 2.015 | 33 | 168 | 35% | 6 | 2.67 | 0.10 |
| 25% | 1,554 | 27.1% | 1.854 (1.75–1.95) | 2.017 | 18 | 183 | 23% | 6 | 2.63 | 0.05 |
| 50% | 1,536 | 27.2% | 1.856 (1.75–1.95) | 2.018 | 12 | 195 | 19% | 6 | 2.60 | 0.03 |
| 75% | 1,521 | 27.0% | 1.853 (1.75–1.95) | 2.015 | 16 | 206 | 23% | 6 | 2.57 | 0.05 |
| 90% | 1,521 | 27.0% | 1.853 (1.75–1.95) | 2.015 | 16 | 206 | 23% | 6 | 2.57 | 0.05 |
| 100% | 1,187 | 27.7% | 1.868 (1.75–1.97) | 2.031 | 0 | 419 | 0% | 0 | 2.02 | 0.00 |

At X = 5 kt, Y/X = 75% and 90% give the same decision at every shutdown, so the two rows are identical.

### Stage 2 (configs C/D), X = 8 kt

| Y/X | Throughput t/d | Ore 1 share milled | NaCN kg/t, mean (P10–P90) | Table 5 mode dose kg/t | Ore 2 stockout days | Ore 1 stockout days | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| 0% | 2,200 | 39.8% | 2.120 (2.05–2.19) | 2.285 | 70 | 166 | 54% | 15 | 4.26 | 0.32 |
| 10% | 1,997 | 38.3% | 2.077 (2.00–2.15) | 2.248 | 18 | 238 | 12% | 126 | 3.78 | 0.08 |
| 25% | 1,992 | 37.8% | 2.063 (1.98–2.14) | 2.241 | 29 | 246 | 21% | 74 | 3.75 | 0.13 |
| 50% | 1,921 | 36.9% | 2.041 (1.96–2.12) | 2.220 | 2 | 273 | 4% | 140 | 3.58 | 0.01 |
| 75% | 1,891 | 36.8% | 2.040 (1.96–2.12) | 2.220 | 21 | 285 | 8% | 132 | 3.52 | 0.10 |
| 90% | 1,834 | 36.6% | 2.035 (1.96–2.11) | 2.210 | 0 | 302 | 0% | 136 | 3.41 | 0.00 |
| 100% | 1,540 | 29.2% | 1.887 (1.81–1.98) | 2.078 | 0 | 445 | 0% | 0 | 2.65 | 0.00 |

The Stage 2 rows use the same Y/X in Stage 1, so each row starts Stage 2 from a different point of the plan (Section 4, "NaCN per tonne").

The results do not always change smoothly with Y/X (for example, Stage 2 Ore 2 stockout days at 25% and 75%). Each row is one deterministic run of the plan, so a small change in the trigger can move a campaign switch across one of the monthly swings of the feed. Nothing averages this out, because the ore split does not vary across realizations.

### Effect of the stockpile size X

Each cell gives the throughput, then the Ore 2 / Ore 1 stockout days.

| Stage, X | Y/X = 0% | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 1, 4 kt | 1,652 t/d, 100 / 128 d | 1,530 t/d, 25 / 199 d | 1,511 t/d, 20 / 211 d | 1,520 t/d, 15 / 207 d |
| 1, 5 kt | 1,655 t/d, 99 / 126 d | 1,554 t/d, 18 / 183 d | 1,536 t/d, 12 / 195 d | 1,521 t/d, 16 / 206 d |
| 1, 6 kt | 1,659 t/d, 98 / 124 d | 1,594 t/d, 16 / 159 d | 1,547 t/d, 9 / 187 d | 1,545 t/d, 9 / 190 d |
| 2, 6 kt | 2,209 t/d, 69 / 163 d | 2,014 t/d, 28 / 240 d | 1,911 t/d, 9 / 280 d | 1,879 t/d, 14 / 287 d |
| 2, 8 kt | 2,200 t/d, 70 / 166 d | 1,992 t/d, 29 / 246 d | 1,921 t/d, 2 / 273 d | 1,891 t/d, 21 / 285 d |
| 2, 10 kt | 2,193 t/d, 70 / 169 d | 2,069 t/d, 15 / 213 d | 1,915 t/d, 1 / 274 d | 1,963 t/d, 1 / 252 d |

At every trigger above 0, the largest pad has the fewest Ore 2 stockout days in both stages. In Stage 1 it also has the fewest Ore 1 stockout days and the highest throughput at every trigger. In Stage 2 the effect on throughput is mixed: the largest pad (10 kt) is the best at Y/X = 25% and 75%, but not at 0% or 50%.

### Time in each mode (base X)

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout (all-sulphide feed) | Ore 1 stockout (all-oxide feed) | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 67% | 1% | – | – | 13% | 16% | 3% |
| 1, 25% | 40% | 1% | 30% | 0% | 2% | 24% | 3% |
| 1, 50% | 37% | 1% | 32% | 0% | 2% | 25% | 3% |
| 1, 75% | 37% | 1% | 31% | 0% | 2% | 26% | 3% |
| 2, 0% | 62% | 2% | – | – | 10% | 23% | 3% |
| 2, 25% | 32% | 5% | 16% | 5% | 4% | 34% | 3% |
| 2, 50% | 20% | 6% | 19% | 13% | 0% | 38% | 3% |
| 2, 75% | 16% | 11% | 20% | 7% | 3% | 40% | 3% |

The plant spends 16–40% of the time on the all-oxide feed. Even at Y/X = 0, when it never runs B or D, it runs out of sulphide 16% (Stage 1) and 23% (Stage 2) of the time:
- **Stage 1 start-up.** The first two periods of the plan have no sulphide, so A cannot hold its 20% blend. The mine surges until the pad (2X) is full of oxide, and the plant then falls back to the all-oxide feed until sulphide arrives (about day 135; Figure 13).
- **Stage 2.** The plan supplies about 39% sulphide, while C needs 40% and D 55%.
- **Monthly swings.** In a low-sulphide month an 8 kt pile, about three days of feed, cannot hold the blend.

At Y/X = 75% the mine surges 1% of the time in Stage 1 and 18% in Stage 2, against the 3–24% reported by Ref04.

### NaCN cost: Y/X = 0% vs 75% (Ref04 Table 8 format, mean over realizations)

| Stage | X | Cost at 0% → 75% (USD M/yr) | Change | Throughput change | NaCN per tonne change | Ore 1 share milled | Ref04 Table 8 (mean) |
|---|---|---|---|---|---|---|---|
| 1 | 4 kt | 2.77 → 2.57 | −7.3% | −8.0% | +0.7% | 26.4% → 26.9% | – |
| 1 | 5 kt | 2.78 → 2.57 | −7.4% | −8.1% | +0.8% | 26.4% → 27.0% | – |
| 1 | 6 kt | 2.78 → 2.61 | −6.1% | −6.9% | +0.8% | 26.3% → 27.0% | – |
| 2 | 6 kt | 4.27 → 3.50 | −18.1% | −14.9% | −3.7% | 39.8% → 37.0% | 5.46 → 4.72 (−13.6%) |
| 2 | 8 kt | 4.26 → 3.52 | −17.3% | −14.0% | −3.8% | 39.8% → 36.8% | 5.56 → 4.75 (−14.6%) |
| 2 | 10 kt | 4.24 → 3.69 | −13.1% | −10.5% | −2.9% | 39.8% → 37.7% | 5.58 → 4.88 (−12.5%) |

The Stage 2 yearly saving is as large as Ref04's, but most of it comes from milling 10–15% less ore. Ref04 keeps the throughput within 4% and lowers the NaCN per tonne.

### NaCN per tonne: what the trigger changes

With the NaCN of the ore milled as the dose, the stage's NaCN per tonne is the NaCN of the ore the plant reaches. The plan is fixed, and the pad holds at most 2X (under 1% of a stage's ore). The trigger can therefore change the NaCN per tonne in only two ways:
1. **Timing.** A slower plant reaches less far into the plan, so it mills earlier, differently mixed ore.
2. **The pad.** At most 2X of one ore type can be left over at the end of the stage.

The Stage 2 drop of 3.8% (X = 8 kt) is the timing effect:
- In the sweep the same Y/X runs in both stages. At 75%, Stage 1 is 8% slower, so Stage 2 begins at an earlier point of the plan and mills ore that is 3 points less sulphidic (39.8% → 36.8%).
- When both runs start Stage 2 from the same Stage 1 state, the drop is only 0.6% (2.150 → 2.137 kg/t, throughput −10.8%; `python -m sgs_drs plan-compare`, 3 realizations).
- Across the 100 realizations, the paired Stage 2 drop in the sweep ranges from −1.5% to −5.7% (mean −3.8%).

In Stage 1 the NaCN per tonne rises slightly with the trigger (+0.8%), because B mills more of the sulphide pile.

The doses are not on the line 1.6 + 1.6 × (Ore 1 share) that the Table 5 doses follow. Each run lies 0.44 kg/t below to 0.10 kg/t above it (`nacn_dose_line.md`), because 23% of the sulphide needs less than 2.4 kg/t, 18% of the oxide needs more, and the simulated oxide is low (Section 2). The Table 5 mode dose of the same runs is 0.16–0.19 kg/t higher than the NaCN of the ore milled (2.28 against 2.12 kg/t at Stage 2, Y/X = 0).

### Keeping the throughput: the largest pad with a low trigger

| Stage, X | Y/X | Throughput (t/d) | Share of the Y/X = 0 throughput | NaCN (kg/t) | NaCN cost (USD M/yr) | Campaigns with an Ore 2 stockout | Ore 2 stockout days | Ore 1 stockout days |
|---|---|---|---|---|---|---|---|---|
| 1, 6 kt | 0% | 1,659 | 100% | 1.837 | 2.78 | 81% | 98 | 124 |
| 1, 6 kt | 10% | 1,610 | 97.1% | 1.845 | 2.71 | 38% | 33 | 150 |
| 1, 6 kt | 25% | 1,594 | 96.0% | 1.849 | 2.69 | 23% | 16 | 159 |
| 2, 10 kt | 0% | 2,193 | 100% | 2.119 | 4.24 | 54% | 70 | 169 |
| 2, 10 kt | 10% | 2,042 | 93.1% | 2.089 | 3.89 | 17% | 13 | 219 |
| 2, 10 kt | 25% | 2,069 | 94.3% | 2.084 | 3.93 | 17% | 15 | 213 |

- **A low trigger removes most of the Ore 2 stockouts for 3–7% of the throughput.** At X = 6 kt and Y/X = 25%, the share of Stage 1 campaigns with an Ore 2 stockout falls from 81% to 23%. At X = 10 kt and Y/X = 10–25%, it falls from 54% to 17% in Stage 2.
- **The throughput lost goes to the all-oxide feed.** Each recuperative campaign uses more sulphide, and the plan does not supply it, so the Ore 1 stockout days rise.
- **NaCN per tonne moves by at most 1.7%** over Y/X 0–25%, and over all X and Y/X up to 90% it stays within 1.84–1.86 kg/t in Stage 1 and 2.02–2.12 kg/t in Stage 2.

---

## 5. Comparison with Ref04

### 5.1 Throughput (Ref04 Tables 6–7)

| | Y/X 0% | 10% | 25% | 50% | 75% | 90% | 100% |
|---|---|---|---|---|---|---|---|
| Stage 1, X = 5 kt: this study (t/d) | 1,655 | 1,579 | 1,554 | 1,536 | 1,521 | 1,521 | 1,187 |
| Ref04 Table 6 | 1,770 | 1,806 | 1,760 | 1,749 | 1,753 | 1,711 | 1,398 |
| Difference | −6.5% | −12.5% | −11.7% | −12.2% | −13.3% | −11.1% | −15.1% |
| Stage 2, X = 8 kt: this study | 2,200 | 1,997 | 1,992 | 1,921 | 1,891 | 1,834 | 1,540 |
| Ref04 Table 7 | 2,590 | 2,551 | 2,531 | 2,491 | 2,488 | 2,446 | 2,014 |
| Difference | −15.0% | −21.7% | −21.3% | −22.9% | −24.0% | −25.0% | −23.6% |

Over all three X and Y/X 0–90%, the mean absolute difference is 15.9% (the earlier threshold model on `main`: 6.3%). The throughput is lost to the all-oxide feed (Section 4, "Time in each mode").

### 5.2 Time in each mode (Ref04 Figs. 22–23, same X as the figures)

| Stage, X, Y/X | Source | Productive | Productive surge | Ore 2 stockout | Recuperative | Recuperative surge | Ore 1 stockout | Shutdown |
|---|---|---|---|---|---|---|---|---|
| 1, 6 kt, 25% | this study | 44% | 1% | 2% | 29% | 0% | 20% | 3% |
| | Ref04 Fig. 22a | 57% | 3% | 3% | 28% | 0% | 6% | 3% |
| 1, 6 kt, 75% | this study | 38% | 1% | 1% | 32% | 0% | 24% | 3% |
| | Ref04 Fig. 22b | 43% | 10% | 1% | 33% | 0% | 10% | 3% |
| 2, 10 kt, 25% | this study | 32% | 8% | 2% | 18% | 6% | 30% | 3% |
| | Ref04 Fig. 23a | 48% | 2% | 3% | 30% | 14% | 0% | 3% |
| 2, 10 kt, 75% | this study | 16% | 12% | 0% | 21% | 12% | 35% | 3% |
| | Ref04 Fig. 23b | 27% | 9% | 1% | 41% | 15% | 4% | 3% |

In Ref04 the Ore 1 stockout is the contingency of B and D. Here it also includes the all-oxide feed that A and C fall back to when a surge fills the pad.

### 5.3 What the model reproduces

- **Time in the critical Ore 2 stockout:** 0–4% at Y/X = 25–75% (base X), against Ref04's 1–3%. As in Ref04, it falls as Y/X rises.
- **The SGS:** data honoured, histogram (χ² p = 0.99 against Ref04's 0.19) and Table 3 variogram reproduced.
- **The planned feed:** the Fig. 19a sulphide share of every period (within 1 point), and the shape of the Fig. 19b NaCN profile (correlation 0.73).
- **Time in recuperative regular mode in Stage 1:** 29–32% against 28–33%.
- **Stage 2 yearly NaCN cost saving** from Y/X = 0 to 75%: 13–18% against 12.5–14.6% (Table 8), but for a different reason (Section 5.5).

### 5.4 Gap 1: the plant runs out of sulphide

Ref04 treats oxide (Ore 2) as the scarce ore and reports the all-oxide feed only in B and D, for 0–10% of the time. Here the all-oxide feed takes 16–40% of the time, because the plan built on Fig. 19a supplies less sulphide than the A–D blends need at the start of Stage 1 and through Stage 2 (Section 3). The all-oxide feed runs at 850 or 1,170 t/d, so throughput is 6–25% below Ref04's. Ref04's Stage 2 throughputs imply a feed with 43–49% sulphide (`main` branch RESULTS.md, Section 5.4), more than the 38.6% of Fig. 19a.

### 5.5 Gap 2: NaCN per tonne

| | Stage 1, Y/X = 0 | Stage 2, Y/X = 0 | Stage 2, Y/X = 75% |
|---|---|---|---|
| This study, NaCN of the ore milled | 1.84 kg/t | 2.12 kg/t | 2.04 kg/t |
| This study, Table 5 mode doses of the same runs | 2.01 kg/t | 2.28 kg/t | 2.22 kg/t |
| Ref04 Tables 6–7 | 2.19–2.24 kg/t (all Y/X) | 2.35 kg/t | 2.09 kg/t |

- **The level is lower** because the simulated oxide is 0.21 kg/t below the truth (Section 2) and because the plan reaches less sulphide than Ref04's throughputs imply.
- **The drop is smaller.** Ref04's Stage 2 NaCN falls 11% for 3.9% less throughput. Here the timing effect gives 3.8% for 14% less throughput, and 0.6% when Stage 2 starts from the same state. With the NaCN of the ore milled as the dose, leaving even the 73 kt that Ref04 does not mill entirely in the highest-NaCN ore would lower the Stage 2 NaCN by at most 5.7% (`WHY_RESULTS_DIFFER.md`, Section 3.2).

---

## 6. Main findings

1. **With the ore type set by location, geological uncertainty affects only the NaCN bill.** Every parcel has the same Ore 1 and Ore 2 tonnes in every realization, so throughput, stockouts and mode times are fixed by the mine plan and the policy. The 100 realizations spread the NaCN per tonne by about ±0.1 kg/t (P10–P90: 1.74–1.94 kg/t in Stage 1 and 2.05–2.19 kg/t in Stage 2 at Y/X = 0).
2. **The recuperative trigger cuts the critical Ore 2 stockout, as in Ref04.** From Y/X = 0 to 75%:

   | | Stage 1 | Stage 2 |
   |---|---|---|
   | Ore 2 stockout days | 99 → 16 | 70 → 21 |
   | Campaigns with an Ore 2 stockout | 77% → 23% | 54% → 8% |
   | Throughput change | −8.1% | −14.0% |

3. **The trigger's price is the all-oxide feed.** In this plan sulphide is the short ore: the plant runs out of it 16% (Stage 1) and 23% (Stage 2) of the time even at Y/X = 0, and 26% and 40% at Y/X = 75%. Each recuperative campaign uses more sulphide than the plan supplies, so throughput falls.
4. **Most of the benefit comes from a low trigger.** In Stage 1, Y/X = 25% already removes 82% of the Ore 2 stockout days (99 → 18) for 6.1% of throughput. Beyond 25% the Ore 2 stockouts hardly fall further, while the throughput keeps falling.
5. **NaCN per tonne changes little.** From Y/X = 0 to 75% it rises 0.8% in Stage 1 and falls 3.8% in Stage 2. The Stage 2 fall comes from timing (a slower Stage 1 leaves Stage 2 on less sulphidic periods of the plan), not from the dose: from the same Stage 1 state it is 0.6%. The yearly NaCN saving (7% in Stage 1, 17% in Stage 2) follows the tonnes milled.
6. **Optimised trigger.** Bayesian optimisation (`python -m sgs_drs optimize`, 20 realizations, `optimization_samples.csv`) maximises throughput while keeping the share of campaigns with an Ore 2 stockout at or below 25%, with the other stage at Y/X = 50% (Figure 22). The objective is a step function of Y/X (Section 4), so the optimum is an interval:

   | Stage | Best Y/X | Throughput | Campaigns with an Ore 2 stockout | Ore 2 stockout days |
   |---|---|---|---|---|
   | 1 | 25% (same result over 25–30%) | 1,554 t/d | 23% | 18 |
   | 2 | 25% (same result over 25–33%) | 2,034 t/d | 13% | 15 |

   Ref04 used Y/X = 75% in both stages.

**Suggested operating policy and design.** A low trigger (Y/X ≈ 25%) with the larger pads (X = 6 kt in Stage 1, 10 kt in Stage 2) keeps 94–96% of the never-recuperative throughput and cuts the share of campaigns with an Ore 2 stockout to 17–23% (Section 4, "Keeping the throughput"). Before Stage 2, evaluate a recuperative configuration with less sulphide than D's 55%, or a sulphide stockpile built up in Stage 1, because the plan supplies about 39% sulphide in Stage 2.

---

## 7. Assumptions and limitations

- The hard data and orebody are fictitious; absolute values depend on the synthetic geology (README, "Modelling choices").
- **Ore type by location with a known contact.** The contact is the Ref04 Fig. 15 line moved up 28 m, a calibration so that both fronts last to P50. It is a single sharp line, where Ref04 describes oxide and sulphide alternating "within one single drift" near the contact. Because the contact is assumed known, the DRS does not depend on the realization.
- **One sulphide population.** The supergene band and the primary zone share the Ref04 Table 2 sulphide distribution, because Table 2 gives only one.
- **Oxide sampling.** Only 52 of the 338 samples are oxide (Ref04: 143), so the simulated oxide is 0.21 kg/t below the truth.
- **Two-front plan.** Ref04 does not publish its full plan. The two fronts follow the Fig. 19a sulphide share at the nameplate tonnage; this is a calibration, not the paper's plan.
- Au/Ag grades are deterministic; only NaCN is simulated (as in Ref04).
- 2D vein and one fixed mine plan for every realization, as in Ref04: the SGS → DRS link is one-way, with no short-interval control.
- NaCN is charged at the simulated value of the ore milled. Each pile is mixed, so the ore drawn has the pile's average NaCN. Ref04 estimates that monthly averaging understates consumption by 5–10%.
- During a contingency the mine slows to the contingency mill rate.
- Surges are capped at 2× the mill rate and the pad at 2X; Ref04 does not cap the surge.
- Metal prices (Au USD 2,500/oz, Ag USD 30/oz) and contingency recoveries are assumptions.

---

## 8. Figures for the report

Suggested numbering and captions. Files are in the run's `figures/` folder (`results/figures/` at commit `b5bd0c5`).

| Figure | File | Caption |
|---|---|---|
| 1 | `01_hard_data.png` | Fictitious hard data on the vein long section (338 workface NaCN roll tests, as in Ref04 Fig. 15) |
| 2 | `02_declustering.png` | Declustered mean NaCN vs. cell size, all data together (the SGS declusters each domain separately) |
| 3 | `03_histograms.png` | Raw and declustered NaCN histograms, and normal scores (all data together) |
| 4 | `04_variograms.png` | Experimental normal-score variograms with the Ref04 Fig. 16 points and the Table 3 model (major 35°, minor 125°) |
| 5 | `05_sgs_maps.png` | SGS realizations 0 and 1, E-type mean and P(NaCN ≥ 2.4 kg/t) over 100 realizations. The contact shows as the step between the two domains |
| 6 | `06_histogram_reproduction.png` | Histogram reproduction: realization CDFs against the declustered data |
| 7 | `07_feed_profile.png` | Ore 1 share (set by location) and NaCN along the two-front plan (P10–P90, 100 realizations), with the blends of configurations A–D |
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
| 21 | `20_mining_progress.png` | How the two-front plan mines the vein: day each block was mined (oxide front above the contact, sulphide front below it), and the order of excavation within a level |
| 22 | `21_optimization.png` | Bayesian optimisation of the recuperative trigger Y/X per stage (GP surrogate and stockout risk) |
| 23 | `22_cholesky_benchmark.png` | Expanding Cholesky vs. refactorising at every SGS step: identical values, about 360× faster for a 2,624-point panel |
| – | `05b_truth_vs_realizations.png` | Synthetic truth vs. realizations (optional, appendix) |

Some text inside the figures still describes the earlier model and should be corrected before they go in the report:
- Figure 5: the last panel's title says P(NaCN ≥ 2.4) is Ore 1; under the location rule Ore 1 is the ground below the contact.
- Figure 21: panel (a)'s subtitle describes 48 m blocks mined from the top down, and the Ore 1 / Ore 2 colours in panels (b)–(e) use the 2.4 kg/t threshold, not the contact.

## 9. Suggested report outline (5–10 pages)

1. **Project context**: a brownfield El Peñón-like narrow-vein mine entering its supergene and primary sulphide zones; a pre-feasibility study of stockpile and plant configuration design. Why 2D and one fixed mine plan are justified (narrow vein, bench-and-fill; Ref04 p. 12). Negative outcome: Ore 2 stockout, giving cyanide spikes, impurities and lost Ag recovery (Ref04).
2. **Data**: fictitious samples, ore type by location, declustering per domain, normal scores and variogram (Figures 1–4, Sections 1–2).
3. **SGS**: Simple Kriging by domain, Fisher-Yates path, expanding Cholesky and its benchmark; validation (Figures 5–6, 17–20, 23, Section 2).
4. **Mine plan and DRS**: two-front plan calibrated to Fig. 19a, parcels, stockpiles, configurations A–D, (X, Y) policy, contingency and surge (Figures 7, 13, 15–16, 21; Section 3; README).
5. **Results**: tables in Section 4; Figures 8–12, 14.
6. **Comparison with Ref04**: what is reproduced and the two gaps (Section 5; `WHY_RESULTS_DIFFER.md`).
7. **Design decision**: findings, optimised trigger and suggested policy (Section 6, Figure 22).
8. **Assumptions and limitations** (Section 7).
