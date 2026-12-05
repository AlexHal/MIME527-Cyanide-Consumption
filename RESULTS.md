# Results: SGS-DRS cyanide consumption study

Final run: 100 SGS realizations × 21 operating policies × 2 stages (4,200 DRS runs), produced with `python -m sgs_drs full` (about 7 min on 13 cores with a new SGS; 56 s with the SGS cached, of which 41 s for the DRS sweep). All numbers below come from [`results/`](results/): `policy_summary.csv`, `nacn_savings.csv`, `kpi_runs.csv`, `validation.json` and `optimization_samples.csv`. Figures are in [`results/figures/`](results/figures/). The README explains the model and how to read each figure.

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

Ref04 does not plan the mine around the geology. Its sequence is the deterministic bench-and-fill schedule of Fig. 18b, the same for every realization: "the mining sequence is predetermined regardless of the incoming operational data. This simplification is reasonable for the narrow vein context, in which the feed variations are controlled (mainly) through blending and stockpiling" (p. 12). The discussion repeats that the study considers "a predetermined mining sequence" (p. 18). The (X, Y) policy therefore manages only the stockpiles and the plant configuration.

This study does the same:
- 48 m blocks are taken from the top down, and the levels of each block from the bottom up.
- Five levels are worked at once, staggered: each level starts when the one before it is a fifth done, by tonnage. About one drift and four stope levels are therefore active at a time, as in Fig. 18b, period 35.
- On each level the drift is driven first, from the ramp out to both ends; the stopes then retreat back toward the ramp.
- The plan uses no NaCN data, so it is the same for every realization.

| | Stage 1 | Stage 2 |
|---|---|---|
| Feed Ore 1 share at Y/X = 0 (mean over realizations) | 29.9% | 42.7% |
| Implied by Ref04 | 28% (Fig. 22 mode times, Table 4 blends) | 43% (Table 7 at Y/X = 0) |
| Ore processed at Y/X = 0 | 1.41 Mt | 1.79 Mt |

Mean throughput error against Ref04 Tables 6–7 at Y/X 0–90%:

| Mine plan | Demo (3 realizations) | Full run (100 realizations) |
|---|---|---|
| One level at a time | 10.7% | – |
| Five levels, staggered (this study, as in Ref04) | 5.4% | 6.3% |
| Planned from the E-type map to hold the stage's average blend (option, not in Ref04) | 4.9% | 6.3% |

Planning the order from the E-type map does not improve the match on the full run, so the study keeps Ref04's fixed sequence. The E-type plan remains in the code as an option (`MineConfig.blend_plan`, off).

The feed profile (Figure 7) steps up at about 1.3 Mt, where mining passes below the water table. In Stage 2 the Ore 1 share swings between about 30% and 55% from one 50 kt bin to the next, as in Ref04 Fig. 19a. The deepest levels are not finished by day 1,500 (white in Figure 21a): 0.26 Mt of ore remains at Y/X = 0, and more at higher triggers, which mill less.

## 4. Policy results

### Stage 1 (configs A/B), X = 5 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Time in contingency A | Time in contingency B | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 1,804 (1,756–1,843) | 2.061 | 17.2% | 0.7% | 134 (189) | 91% | 6 | 3.39 | 0.41 |
| 10% | 1,732 (1,695–1,777) | 2.056 | 8.1% | 6.5% | 63 (90) | 54% | 44 | 3.25 | 0.19 |
| 25% | 1,689 (1,643–1,733) | 2.054 | 4.6% | 9.9% | 34 (59) | 37% | 54 | 3.17 | 0.11 |
| 50% | 1,648 (1,598–1,691) | 2.051 | 3.6% | 13.4% | 26 (46) | 31% | 60 | 3.09 | 0.09 |
| 75% | 1,620 (1,564–1,675) | 2.051 | 2.9% | 15.7% | 21 (37) | 26% | 63 | 3.03 | 0.07 |
| 90% | 1,597 (1,551–1,645) | 2.050 | 2.5% | 17.7% | 19 (33) | 23% | 66 | 2.99 | 0.06 |
| 100% | 1,223 (1,128–1,334) | 2.056 | 0.0% | 49.5% | 0 (0) | 0% | 1 | 2.30 | 0.00 |

### Stage 2 (configs C/D), X = 8 kt

| Y/X | Throughput t/d (P10–P90) | NaCN kg/t | Time in contingency C | Time in contingency D | Ore 2 stockout days P50 (P90) | Campaigns with Ore 2 stockout | Surge days | NaCN cost USD M/yr | Metal lost to recovery USD M/yr |
|---|---|---|---|---|---|---|---|---|---|
| 0% | 2,482 (2,328–2,569) | 2.337 | 8.7% | 5.5% | 62 (89) | 60% | 77 | 5.29 | 0.28 |
| 10% | 2,396 (2,294–2,506) | 2.326 | 3.9% | 9.4% | 27 (41) | 32% | 126 | 5.09 | 0.13 |
| 25% | 2,352 (2,226–2,471) | 2.322 | 2.6% | 11.4% | 18 (29) | 23% | 135 | 4.98 | 0.08 |
| 50% | 2,282 (2,182–2,384) | 2.318 | 2.0% | 14.7% | 14 (24) | 18% | 144 | 4.83 | 0.07 |
| 75% | 2,237 (2,120–2,332) | 2.314 | 1.4% | 16.8% | 8 (19) | 13% | 153 | 4.73 | 0.04 |
| 90% | 2,193 (2,073–2,281) | 2.311 | 1.3% | 19.1% | 7 (21) | 12% | 154 | 4.63 | 0.04 |
| 100% | 1,748 (1,647–1,854) | 2.233 | 0.0% | 43.9% | 0 (0) | 0% | 1 | 3.57 | 0.00 |

At Y/X = 0, contingency B/D time is not zero: a mine surge that fills the pad (2X) also ends in the single-ore feed.

### Effect of the stockpile size X

Each cell gives the mean throughput (t/d) and the median number of Ore 2 stockout days.

| Stage, X | Y/X = 0% | Y/X = 25% | Y/X = 50% | Y/X = 75% |
|---|---|---|---|---|
| 1, 4 kt | 1,798 t/d, 135 days | 1,656 t/d, 40 days | 1,618 t/d, 32 days | 1,595 t/d, 28 days |
| 1, 5 kt | 1,804 t/d, 134 days | 1,689 t/d, 34 days | 1,648 t/d, 26 days | 1,620 t/d, 21 days |
| 1, 6 kt | 1,807 t/d, 134 days | 1,713 t/d, 31 days | 1,679 t/d, 21 days | 1,641 t/d, 16 days |
| 2, 6 kt | 2,438 t/d, 67 days | 2,267 t/d, 24 days | 2,211 t/d, 21 days | 2,163 t/d, 18 days |
| 2, 8 kt | 2,482 t/d, 62 days | 2,352 t/d, 18 days | 2,282 t/d, 14 days | 2,237 t/d, 8 days |
| 2, 10 kt | 2,511 t/d, 56 days | 2,400 t/d, 12 days | 2,332 t/d, 8 days | 2,278 t/d, 4 days |

### Time in each mode (base X)

| Stage, Y/X | Productive regular | Productive surge | Recuperative regular | Recuperative surge | Ore 2 stockout (A/C contingency) | Ore 1 stockout (B/D contingency) | Shutdown |
|---|---|---|---|---|---|---|---|
| 1, 0% | 78% | 1% | – | – | 17% | 1% | 3% |
| 1, 50% | 41% | 6% | 32% | 2% | 4% | 13% | 3% |
| 1, 75% | 36% | 7% | 34% | 1% | 3% | 16% | 3% |
| 2, 0% | 72% | 11% | – | – | 9% | 6% | 3% |
| 2, 50% | 35% | 17% | 25% | 3% | 2% | 15% | 3% |
| 2, 75% | 28% | 18% | 29% | 3% | 1% | 17% | 3% |

At Y/X = 75% the mine surges 8% of the time in Stage 1 and 21% in Stage 2, within the 3–24% reported by Ref04.

### NaCN cost: Y/X = 0% vs 75% (Ref04 Table 8 format, mean over realizations)

| Stage | X | Cost at 0% → 75% (USD M/yr) | Change | Throughput change | NaCN per tonne change | Ref04 Table 8 (mean) |
|---|---|---|---|---|---|---|
| 1 | 4 kt | 3.38 → 2.99 | −11.7% | −11.3% | −0.6% | – |
| 1 | 5 kt | 3.39 → 3.03 | −10.5% | −10.2% | −0.5% | – |
| 1 | 6 kt | 3.40 → 3.07 | −9.5% | −9.2% | −0.4% | – |
| 2 | 6 kt | 5.20 → 4.56 | −12.2% | −11.3% | −1.1% | 5.46 → 4.72 (−13.6%) |
| 2 | 8 kt | 5.29 → 4.73 | −10.7% | −9.8% | −1.0% | 5.56 → 4.75 (−14.6%) |
| 2 | 10 kt | 5.36 → 4.82 | −10.1% | −9.3% | −0.9% | 5.58 → 4.88 (−12.5%) |

The yearly savings are close to Ref04's, but they come from milling less ore, not from less cyanide per tonne (Section 5.5).

### Keeping the throughput: what the stockpiles can and cannot do

Can the stockpile policy keep the throughput and still cut the NaCN cost? Two results answer this.

**1. At a given throughput, the ore sets the NaCN per tonne.** The doses of Ref04 Tables 4–5 lie close to the straight line between the all-oxide feed (1.6 kg/t) and the all-sulphide feed (3.2 kg/t):

NaCN ≈ 1.6 + 1.6 s (kg/t), where s is the Ore 1 (sulphide) share of the feed.

| Feed | s | Tables 4–5 dose (kg/t) | Line (kg/t) | Difference |
|---|---|---|---|---|
| Contingency B/D (all oxide) | 0 | 1.6 | 1.60 | 0 |
| A | 0.20 | 1.9 | 1.92 | −0.02 |
| C | 0.40 | 2.3 | 2.24 | +0.06 |
| B | 0.45 | 2.3 | 2.32 | −0.02 |
| D | 0.55 | 2.5 | 2.48 | +0.02 |
| Contingency A/C (all sulphide) | 1 | 3.2 | 3.20 | 0 |

- **Every run of the full sweep follows this line.** The 4,200 stage runs fall within −0.02 to +0.06 kg/t of it.
- **The feed is the ore mined.** Over a stage, the feed equals the ore mined, apart from the 2X or less left on the pad. The plan is fixed, so at a given throughput the mine sends the same ore whatever the policy.
- **What the policy can change.** It can only move NaCN per tonne within the band of the line, plus the effect of the pad. That is at most about 2% in Stage 1 and 3% in Stage 2.
- **The yearly cost follows the tonnes milled.** In the full run, throughput alone explains 95% (Stage 1) and 99% (Stage 2) of the variance of the yearly NaCN cost.
- **What would lower it at the same throughput:** a lower sulphide share milled, through what is mined or a long-term stockpile for high-NaCN ore, or lower doses per configuration.

**2. Mining rates: a mine surge instead of the contingency feed (demo, 3 realizations).** Two changes were tested, on the same fixed plan:
- **Surge on the likely stockout** (`DRSConfig.surge_on_likely_stockout`). The mine surges to refill the empty pile, as it already does on the unlikely stockout. The mill keeps its regular blend, and its regular rate as far as the surge cap allows. The single-ore feed is used only once the pad is full.
- **A 3X pad** instead of 2X.

`python -m sgs_drs mine-response` gives, at Ref04's X (6 kt and 10 kt):

| Stage | Policy | Throughput (t/d) | NaCN (kg/t) | NaCN cost (USD M/yr) | Campaigns with an Ore 2 stockout | Median stockout days | Recovery loss (USD M/yr) |
|---|---|---|---|---|---|---|---|
| 1 | Y/X = 0, contingency, pad 2X | 1,842 | 2.015 | 3.39 | 82% | 114 | 0.30 |
| 1 | Y/X = 75%, contingency, pad 2X (Ref04) | 1,639 | 2.002 | 2.99 | 17% | 11 | 0.03 |
| 1 | Y/X = 25%, surge, pad 3X | 1,768 | 2.005 | 3.23 | 3% | 0 | 0.00 |
| 2 | Y/X = 0, contingency, pad 2X | 2,557 | 2.366 | 5.52 | 69% | 80 | 0.35 |
| 2 | Y/X = 75%, contingency, pad 2X (Ref04) | 2,319 | 2.336 | 4.94 | 8% | 5 | 0.02 |
| 2 | Y/X = 25%, surge, pad 3X | 2,500 | 2.354 | 5.37 | 0% | 0 | 0.00 |

- **Stockouts almost disappear at nearly the same throughput.** The surge with a 3X pad and Y/X = 25% removes almost every Ore 2 stockout. It keeps 96% (Stage 1) and 98% (Stage 2) of the never-recuperative throughput, against 89% and 91% for Ref04's Y/X = 75%. At the base X the result is similar: 1,727 t/d with 3% of campaigns affected in Stage 1, and 2,422 t/d with 1% in Stage 2.
- **NaCN per tonne barely moves.** It falls by only 0.5% from the never-recuperative value. The yearly NaCN cost therefore falls mainly with the throughput, by 4.5% (Stage 1) and 2.8% (Stage 2).
- **The surge and the trigger work together.** Without the trigger (Y/X = 0), the surge does worse than the contingency: 2,347 against 2,557 t/d in Stage 2. The mine piles up the ore that the blend does not need until the pad is full, and the plant then drops to the single-ore feed anyway. The recuperative campaigns use up that ore.
- **The surges are mostly mild.**
  - With the surge and a 3X pad, the mine is in surge 38–49% of the time at Y/X = 25–75%.
  - During a surge it runs on average at 0.95–0.99× the mill rate, since it only covers the short ore's share of the feed.
  - It exceeds 1.5× the mill rate in 10–19% of the surge time.
  - With a 2X pad, a 1.5× cap instead of 2× lowers the throughput by up to 3.6%; a 3× cap changes it by less than 3%.
- **The cost is a larger pad.** At Ref04's X, the pad grows to 18 kt (Stage 1) and 30 kt (Stage 2), against 12 and 20 kt.

Hence, with a fixed plan and the doses of Tables 4–5, the stockpile policy cannot keep the throughput and cut the NaCN cost at the same time. If the throughput must be kept, the policy's job is to prevent the Ore 2 stockouts and their recovery losses. Of the options tested, the mine surge with a 3X pad and a low trigger does this best. These are demo results; confirm them with `python -m sgs_drs mine-response -n 100` before quoting them in the report.

---

## 5. Comparison with Ref04

### 5.1 Throughput (Ref04 Tables 6–7)

| | Y/X 0% | 10% | 25% | 50% | 75% | 90% | 100% |
|---|---|---|---|---|---|---|---|
| Stage 1, X = 5 kt: this study (t/d) | 1,804 | 1,732 | 1,689 | 1,648 | 1,620 | 1,597 | 1,223 |
| Ref04 Table 6 | 1,770 | 1,806 | 1,760 | 1,749 | 1,753 | 1,711 | 1,398 |
| Stage 2, X = 8 kt: this study | 2,482 | 2,396 | 2,352 | 2,282 | 2,237 | 2,193 | 1,748 |
| Ref04 Table 7 | 2,590 | 2,551 | 2,531 | 2,491 | 2,488 | 2,446 | 2,014 |
| Mean error over the three X, Stage 1 | +0.9% | −2.6% | −4.1% | −5.4% | −6.3% | −6.5% | −12.0% |
| Mean error over the three X, Stage 2 | −4.2% | −6.3% | −7.5% | −9.2% | −10.9% | −11.2% | −13.7% |

The mean absolute error is 6.3% for Y/X 0–90% and 7.2% with Y/X = 100%.

What Ref04 says about throughput:
- **Stage 1:** the policies keep "a throughput of roughly 1.7 kt/day" (p. 16), with "not so much overall variation" in throughput (p. 17).
- **Stage 2:** the policy can "enhance cyanide efficacity in Stage 2, while maintaining the throughput" (p. 17).
- **Where throughput is lost:** only when Y is set "above 90% of X", which causes "losses in throughput in both stages" (p. 16).
- **What carries the throughput:** mine surging. Stage 1 surges 10% of the time at Y = 4,500 t, which "may not be sustainable". Stage 2 surges 16% and 24% of the time at Y = 2,500 and 7,500 t, so the cyanide saving "may then be at the expense of periods of high-intensity usage of mine equipment" (p. 17).

### 5.2 Time in each mode (Ref04 Figs. 22–23, same X as the figures)

| Stage, X, Y/X | Source | Productive | Productive surge | Contingency A/C | Recuperative | Recuperative surge | Contingency B/D | Shutdown |
|---|---|---|---|---|---|---|---|---|
| 1, 6 kt, 25% | this study | 48% | 5% | 4% | 30% | 2% | 8% | 3% |
| | Ref04 Fig. 22a | 57% | 3% | 3% | 28% | 0% | 6% | 3% |
| 1, 6 kt, 75% | this study | 37% | 7% | 2% | 35% | 1% | 14% | 3% |
| | Ref04 Fig. 22b | 43% | 10% | 1% | 33% | 0% | 10% | 3% |
| 2, 10 kt, 25% | this study | 48% | 16% | 2% | 19% | 3% | 9% | 3% |
| | Ref04 Fig. 23a | 48% | 2% | 3% | 30% | 14% | 0% | 3% |
| 2, 10 kt, 75% | this study | 30% | 19% | 1% | 29% | 3% | 15% | 3% |
| | Ref04 Fig. 23b | 27% | 9% | 1% | 41% | 15% | 4% | 3% |

### 5.3 What the model reproduces

- **Time in contingency A/C** (the critical Ore 2 stockout): 1–4% against Ref04's 1–3%, falling as Y/X rises, as in Figs. 22–23. This is the outcome the recuperative policy is meant to deliver.
- **Throughput with the productive configuration only** (Y/X = 0): within +0.9% in Stage 1 and −4.2% in Stage 2.
- **Feed composition:** 30% and 43% Ore 1, as implied by Fig. 22 and by Table 7 at Y/X = 0.
- **Time in recuperative regular mode in Stage 1:** 30–35% against 28–33%.
- **Total time in mine surge:**
  - Stage 2: 19% and 22% at Y/X = 25% and 75%, against Ref04's 16% and 24%.
  - Stage 1: 7% and 8%, against 3% and 10%.
- **NaCN at Y/X = 0 in Stage 2:** 2.34 kg/t against 2.32–2.36.

### 5.4 Gap 1: the recuperative configurations run out of sulphide more often

B and D run out of Ore 1 more than in Ref04: 8–14% of the time against 6–10% in Stage 1, and 9–15% against 0–4% in Stage 2. In Stage 2, Ref04 surges with D instead (14–15% of the time), so most of its surging keeps the recuperative blend; most of ours keeps the productive one. The all-oxide feed runs at only 850 t/d (B) or 1,170 t/d (D), so the throughput gap grows with Y/X.

The cause lies in Ref04's own numbers. With the Table 4–5 modes, a stage's throughput fixes the share of time in contingency, and therefore the sulphide share of the feed. Over a whole stage the feed equals what was mined, because the pad holds at most 2X:

| Feed Ore 1 share implied by Ref04 | Stage 1 | Stage 2 |
|---|---|---|
| Y/X = 0 (Tables 6–7) | 30–34% | 43% |
| Y/X = 25% and 75% (Figs. 22–23 mode times) | 28% | 48% |
| Y/X = 100% (Tables 6–7) | 36–37% | 48–49% |
| This study (all policies) | 30% | 42% |

With one fixed mine plan, the feed can only shift by a few points between policies. A lower throughput reaches less far into the plan, so the feed becomes less sulphidic, not more. No single orebody can therefore give both ends of Ref04's tables.

This study matches the Y/X = 0 end and Fig. 22. At Y/X = 100%, mass balance alone sets the throughput: with a 30% Ore 1 feed, config B (45% Ore 1) must spend half its time on the all-oxide feed, which gives 1,223 t/d. Ref04's 1,398 t/d requires a 37% feed.

### 5.5 Gap 2: NaCN per tonne, and the 14% saving

Ref04 Table 7 has Stage 2 NaCN falling from 2.35 kg/t (Y/X = 0) to 2.07–2.14 kg/t (Y/X 50–90%). Table 8 builds its 13–15% saving on that drop, together with 3–4% less throughput. A DRS that uses the Table 5 doses cannot reach these values:
- **Lowest reachable value:** at Ref04's 2,446–2,531 t/d, with 1 shutdown day in 30, no mix of the Table 5 modes gives less than 2.25–2.27 kg/t. Even that bound requires running only C regular and D on its all-oxide contingency.
- **Ref04's own Fig. 23 mode times:** put through Table 5, they give 2.40 kg/t, at 2,458 t/d (Y/X = 25%) and 2,365 t/d (Y/X = 75%).
- **Stage 1:** Table 6 reports 2.19–2.24 kg/t. Fig. 22 with Table 4 gives 2.03 kg/t, and the Y/X = 0 and 100% throughputs give 2.07–2.18 kg/t. This study gives 2.05–2.06 kg/t.

In this study the Stage 2 NaCN per tonne falls by 0.9–1.1% from Y/X = 0 to 75%. The 10–12% yearly saving comes from milling 9–11% less ore.

---

## 6. Main findings

1. **The recuperative trigger cuts the time in contingency A/C, as in Ref04.** From Y/X = 0 to 75%:

   | | Stage 1 | Stage 2 |
   |---|---|---|
   | Time in Ore 2 stockout | 17% → 3% | 9% → 1% |
   | Median Ore 2 stockout days | 134 → 21 | 62 → 8 |
   | Campaigns with an Ore 2 stockout | 91% → 26% | 60% → 13% |
   | Throughput change | −10.2% | −9.8% |

2. **Most of the benefit comes from a low trigger.**
   - In Stage 1, Y/X = 25% already removes three quarters of the stockout days (134 → 34) for 6.4% of throughput.
   - In Stage 2, Y/X = 25% removes 71% of them (62 → 18) for 5.2% of throughput.
   - Beyond 75%, the extra protection costs a lot of throughput, and Y/X = 100% (always recuperative) loses 30–32% (Figure 9).
3. **A larger stockpile pad makes the trigger cheaper.** At Y/X = 50%, raising X from the smallest to the largest pad:

   | Stage, X range | Median stockout days | Throughput |
   |---|---|---|
   | Stage 2, 6 → 10 kt | 21 → 8 | +121 t/d |
   | Stage 1, 4 → 6 kt | 32 → 21 | +61 t/d |

   The pad capacity is therefore a large-scale design decision with a measurable payoff.
4. **The price of the trigger is the recuperative contingency.** Config B is set for a 45% Ore 1 feed, but the Stage 1 ground gives 30%. B therefore runs out of sulphide and drops to the all-oxide feed at 850 t/d for 13–18% of the time at Y/X 50–90%; D does the same for 15–19% of the time in Stage 2. This is where the throughput goes. The blend and rate of the recuperative configuration matter as much as the trigger.
5. **NaCN per tonne barely changes.**
   - From Y/X = 0 to 75%, it falls by 0.5% in Stage 1 and 1.0% in Stage 2.
   - The 10–12% yearly NaCN saving (Section 4) follows the drop in tonnes milled. Figure 11 therefore shows costs per tonne.
   - The reason lies in the doses of Tables 4–5: NaCN per tonne ≈ 1.6 + 1.6 × the sulphide share milled, and the fixed plan sets that share. Hence, no stockpile policy can keep the throughput and cut the NaCN cost at the same time (Section 4, "Keeping the throughput").
   - The benefit of the policy shows up instead in the metal lost to low contingency recovery: it falls from USD 0.41M to 0.07M/yr in Stage 1, and from 0.28M to 0.04M/yr in Stage 2.
6. **Lower throughput defers revenue.** In Stage 2 at X = 8 kt, going from Y/X = 0 to 75% changes three amounts:
   - The value of the ore not milled, measured against the productive regular rate, rises from USD 30M to 70M/yr.
   - The NaCN bill falls by USD 0.56M/yr.
   - The recovery loss falls by USD 0.24M/yr.

   The ore is not lost, but its revenue comes later. Hence, the case for the recuperative mode rests on avoiding the stockout's operating problems (cyanide spikes, Cu and Mn impurities, lower Ag recovery; Ref04), not on cyanide cost alone.
7. **Optimised trigger.** Bayesian optimisation (`python -m sgs_drs optimize`, 20 realizations, `results/optimization_samples.csv`) maximises throughput while keeping the share of campaigns with an Ore 2 stockout at or below 25% (Figure 22). Ref04 used Y/X = 75% in both stages.

   | Stage | Best Y/X | Throughput | Campaigns affected | Stockout days |
   |---|---|---|---|---|
   | 1 | 83% | 1,619 t/d | 25% | 19 |
   | 2 | 19% | 2,371 t/d | 24% | 22 |

**Suggested operating policy and design.** Use the larger pads (X = 6 kt in Stage 1, 10 kt in Stage 2):

| Stage | Trigger | Throughput | Median stockout days | Campaigns affected |
|---|---|---|---|---|
| 2 | Y/X ≈ 25% | 2,400 t/d (4.4% below never recuperative) | 12 | 17% |
| 1 | Y/X ≈ 75–90% | 1,616–1,641 t/d | 13–16 | 18–21% |

Before Stage 1 production, evaluate a recuperative configuration whose blend is closer to the 30% Ore 1 the ground supplies.

If the throughput must be kept, also let the mine surge on the likely stockout, with a 3X pad and Y/X ≈ 25%. In the demo this keeps 96–98% of the never-recuperative throughput with almost no Ore 2 stockouts (Section 4, "Keeping the throughput"). It does not lower the NaCN per tonne.

---

## 7. Assumptions and limitations

- The hard data and orebody are fictitious; absolute values depend on the synthetic geology (README, "Modelling choices").
- Au/Ag grades are deterministic; only NaCN is simulated (as in Ref04).
- 2D vein and one fixed mine plan for every realization, as in Ref04: the SGS → DRS link is one-way, with no short-interval control, so the mine never changes its sequence to help the stockpiles.
- NaCN per mode uses the monthly averages of Ref04 Tables 4–5. Ref04 estimates that this understates consumption by 5–10%.
- During a contingency the mine slows to the contingency mill rate, as in the base Mining-Project code.
- Surges are capped at 2× the mill rate and the pad at 2X; Ref04 does not cap the surge. The mine-response study (demo only) also tests 1.5× and 3× caps and a 3X pad.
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
| 7 | `07_feed_profile.png` | Ore 1 share and NaCN along the mine plan (P10–P90, 100 realizations), with the blends of configurations A–D |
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
| 21 | `20_mining_progress.png` | How the DRS mines the vein with five levels worked at once (Ref04 Fig. 18b): day each block was mined, progress snapshots, and the order of excavation within a level |
| 22 | `21_optimization.png` | Bayesian optimisation of the recuperative trigger Y/X per stage (GP surrogate and stockout risk) |
| 23 | `22_cholesky_benchmark.png` | Expanding Cholesky vs. refactorising at every SGS step: identical values, about 360× faster for a 2,624-point panel |
| – | `05b_truth_vs_realizations.png` | Synthetic truth vs. realizations (optional, appendix) |

## 9. Suggested report outline (5–10 pages)

1. **Project context**: a brownfield El Peñón-like narrow-vein mine entering its supergene and primary sulphide zones; a pre-feasibility study of stockpile and plant configuration design. Why 2D and one fixed mine plan are justified (narrow vein, bench-and-fill; Ref04 p. 12). Negative outcome: Ore 2 stockout, giving cyanide spikes, impurities and lost Ag recovery (Ref04).
2. **Data**: fictitious samples, declustering, normal scores and variogram (Figures 1–4, Sections 1–2).
3. **SGS**: Simple Kriging with zone means, Fisher-Yates path, expanding Cholesky and its benchmark; validation (Figures 5–6, 17–20, 23, Section 2).
4. **Mine plan and DRS**: fixed staggered mine plan, parcels, stockpiles, configurations A–D, (X, Y) policy, contingency and surge (Figures 7, 13, 15–16, 21; Section 3; README).
5. **Results**: tables in Section 4; Figures 8–12, 14.
6. **Comparison with Ref04**: what is reproduced and the two gaps (Section 5).
7. **Design decision**: findings, optimised trigger and suggested policy (Section 6, Figure 22). Why the stockpiles cannot keep the throughput and cut the NaCN cost at the same time, and what a mine surge on the likely stockout adds (Section 4, "Keeping the throughput").
8. **Assumptions and limitations** (Section 7).
