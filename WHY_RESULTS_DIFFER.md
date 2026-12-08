# Why our results differ from Ref04

This note explains why neither of our two models reproduces the main result of Órdenes et al. (2026) (Ref04). In Ref04 Stage 2 (X = 8 kt), going from Y/X = 0% to 75% keeps the throughput within 4% (2,590 → 2,488 t/d) and lowers the NaCN from 2.35 to 2.09 kg/t (−11%). Our numbers come from the 100-realization run of 8 December 2026 described in [`RESULTS.md`](RESULTS.md).

- **Model A (`threshold`)** loses 9–10% of the throughput and lowers the NaCN by 0–1%.
- **Model B (`contact`)** keeps its throughput above Ref04's at both Y/X values, but only because the mine surges for 83–96% of Stage 2 and the pad grows to 163 kt. Its NaCN does not change.

The differences come from our reconstruction. We rebuilt the orebody, the mine plan and the plant logic from what the paper reports, and several of our choices are probably not the ones Ref04 made.

**What we rebuilt, and where we may have modelled it wrong**

1. **The orebody.** Ref04 worked with the real El Peñón data. Ours is a synthetic vein built from the paper's figures and tables, so every feature not given in numbers is our assumption: the vein outline, the faults, the gold grades and the vein width.
2. **The ore type of a simulated block.** The paper does not say how a simulated block is assigned to Ore 1 or Ore 2. We built one model on each of two readings: Ore 1 when the simulated NaCN is at least 2.4 kg/t (model A), and Ore 1 when the block is below the oxide/sulphide contact (model B). Ref04 states that "the result from each SGS replica is individually converted into a sequence of parcels" (p. 12). Under model A the Ore 1 / Ore 2 split changes from one replica to the next; under model B it does not, and every realization gives the same throughput and stockouts. The quote does not settle which reading is right, because parcel NaCN values vary between realizations even when the split is fixed.
3. **The contact.** Model B uses one sharp line: the Fig. 15 line, moved up 28 m so that the vein holds enough of each ore type for Fig. 19a. Ref04 describes ore that changes from oxide to sulphide and back "within one single drift" near the contact (p. 6). A sharp contact sends the plant long runs of one ore type, which a 5–10 kt stockpile cannot buffer. The 28 m shift is a calibration and may put the contact at the wrong depth. Model A uses a synthetic wavy, faulted water table with high-NaCN patches in every zone.
4. **NaCN within each ore type.** Model B gives the supergene band and the primary zone the same sulphide distribution (Ref04 Table 2). Ref04 describes the supergene copper sulphides as the most cyanicidal and the deeper chalcopyrite zones as moderating the consumption (Fig. 3, p. 20), so our sulphide is probably too uniform.
5. **Sampling.** Model B draws Ref04's 143 oxide and 195 sulphide samples (Table 2), but its oxide samples still average 1.51 kg/t and decluster to 1.45 kg/t against a true 1.62. Its simulated oxide is 0.15 kg/t low, and its NaCN profile averages 0.07 kg/t (Stage 1) and 0.18 kg/t (Stage 2) below Ref04 Fig. 19b. Model A applies no quota and draws 186 oxide and 152 sulphide samples.
6. **The mine plan.** Model A mines the vein with one top-down front. Model B's two-front plan is our guess at how the mine reaches both ore types. It follows the Fig. 19a sulphide share of each month at the nameplate tonnage. This gives no sulphide in the first two months, and in Stage 2 a share that swings between 16% and 58% around a 38% average, below what C (40%) and D (55%) need. Ref04's actual feed was probably richer in sulphide, and steadier, than our reading of Fig. 19a.
7. **The plant and stockpile rules.** Our DRS is our reading of the rules on pp. 13–15. Several details are our own choices: the opening stockpiles, a daily check to leave contingency, the mine slowing down during contingency, and the surge and pad limits (2× the mill rate and 2X in model A, none in model B). Ref04's Arena model may handle these differently, in particular the opening stockpile, which decides how Stage 1 starts.
8. **The NaCN dose.** We charge either the Table 5 dose of each operating mode or the simulated NaCN of the ore milled. Neither reaches 2.09 kg/t at 2,488 t/d with our model:
   - the cheapest mix of the Table 5 modes gives 2.26 kg/t;
   - with one fixed plan the ore milled is the ore mined, so even if the 73 kt not milled were all at the highest NaCN sample, the dose would fall by at most 5.7%.

   Ref04's dose calculation therefore includes something we have not modelled, and we have not identified it.

The throughput gap of model A comes mainly from points 6 and 7: B and D run out of sulphide more often than in Ref04. Model B loses throughput in Stage 1 for the reasons in points 3 and 6, and matches Ref04 in Stage 2 only through the uncapped surge of point 7. The NaCN per tonne gap comes mainly from point 8.

---

## 1. Results side by side

Stage 2, X = 8 kt, Y/X = 0% → 75%. The policy sweep (`full`) uses the same Y/X in both stages; the paired runs (`plan-compare`) start both Stage 2 runs from the same end-of-Stage-1 state (Stage 1 at Y/X = 0). Sweep values are means over realizations; paired NaCN values are pooled (total NaCN / total tonnes), which differs from the mean by less than 0.002 kg/t.

| Model | Throughput (t/d) | NaCN, SGS blocks (kg/t) | NaCN, Table 5 modes (kg/t) | NaCN cost, Table 5 modes |
|---|---|---|---|---|
| Ref04 Tables 7–8 | 2,590 → 2,488 (−3.9%) | – | 2.35 → 2.09 (−11%) | −14.6% (Table 8, mean) |
| Model A, sweep | 2,482 → 2,237 (−9.8%) | 2.338 → 2.326 (−0.5%) | 2.337 → 2.314 (−1.0%) | −10.7% |
| Model A, paired | 2,482 → 2,260 (−8.9%) | 2.339 → 2.339 (0.0%) | 2.338 → 2.324 (−0.6%) | −9.5% |
| Model B, sweep | 2,658 → 2,611 (−1.8%) | 2.184 → 2.176 (−0.4%) | 2.300 → 2.294 (−0.3%) | −2.0% |
| Model B, paired | 2,658 → 2,590 (−2.6%) | 2.184 → 2.185 (+0.1%) | 2.300 → 2.300 (0.0%) | −2.6% |

Ref04 describes its Stage 2 cost at Y/X = 0 as "a mass balance of the regular and contingency modes of Configuration C (See Table 5)" (p. 17), so its NaCN is set against our Table 5 measure.

Model A's yearly saving is close to Ref04's, but it comes from milling about 10% less ore, not from a lower dose per tonne. Ref04 keeps the throughput and lowers the dose. Model B saves little because its trigger hardly fires in Stage 2 (Section 4).

What the models do reproduce:
- the recuperative trigger cuts the time in the critical Ore 2 stockout wherever oxide is the short ore (model A, Stage 2: 62 → 10 days; model B, Stage 1: 100 → 15 days)
- the SGS honours the data and reproduces the histogram (KS 0.038 and 0.027; χ² p = 0.98 and 1.00, against Ref04's χ² 11.22, p ≈ 0.19); model B also reproduces the Table 3 variogram
- model B follows the Fig. 19a sulphide share per period (correlation 1.00) and the Fig. 19b NaCN profile (correlation 0.70)
- model A's throughput is within 6.3% of Ref04 Tables 6–7 on average (Y/X = 0–90%)

---

## 2. The orebody is not the paper's orebody

### 2.1 Real data against a synthetic vein

| | Ref04 | Model A | Model B |
|---|---|---|---|
| Data | 338 roll-test samples from El Peñón workfaces | 338 samples drawn from a synthetic vein | 338 samples drawn from a synthetic vein |
| Samples, oxide / sulphide | 143 / 195 | 186 / 152 | 143 / 195 |
| Mean NaCN, raw → declustered | 2.53 → 2.26 kg/t | 2.35 → 2.27 kg/t (true mean 2.18) | 2.50 → 2.04 kg/t, domains weighted by vein share (true mean 2.14) |
| SGS | Ordinary Kriging, SGeMS, 1 m × 1 m blocks re-blocked to 4 m × 4 m | Simple Kriging (required by the brief), 4 m nodes, one field with an SK mean per zone | Simple Kriging, 4 m nodes, one field per side of the contact, each with its own data, declustering and normal-score transform |

The vein outline, the contact, the faults, the gold grades and the width are read off Ref04 Fig. 15 or assumed (README, "Where every parameter comes from"). The SGS only sees the 338 samples and the Table 3 variogram, but the samples come from our vein, so the results inherit its assumptions.

**Low oxide samples (model B).** Model B draws Ref04's 143 / 195 split. Its 143 oxide samples average 1.51 kg/t (Table 2: 1.61), and declustering lowers that to 1.45 kg/t against a true 1.62 kg/t. The oxide realizations average 1.47 kg/t. This is part of why the model B NaCN profile sits below Fig. 19b: 1.92 / 2.13 kg/t in Stage 1 / Stage 2 against 1.99 / 2.31. The earlier split (52 oxide, 286 sulphide) gave 1.41 kg/t, so matching the Table 2 counts raised the simulated oxide by only 0.06 kg/t (Section 5).

### 2.2 How a block becomes Ore 1 or Ore 2

Ref04 classifies each sample in situ, from the mineral assemblage at the workface (oxide or sulphide). It then sets Ore 1 = sulphide and Ore 2 = oxide, and notes that "this simplification is most reliable surrounding the copper supergene enrichment zone" (p. 13). The SGS simulates only the NaCN consumption. The paper does not say how a simulated block is then assigned to Ore 1 or Ore 2.

| | Model A | Model B |
|---|---|---|
| Ore 1 (sulphide) | simulated NaCN ≥ 2.4 kg/t | below the oxide/sulphide contact |
| Ore 2 (oxide) | simulated NaCN < 2.4 kg/t | above the contact |
| Low-NaCN sulphide | none, by definition | 23% of the sulphide ground is below 2.4 kg/t |
| High-NaCN oxide | none, by definition | 18% of the oxide ground is at or above 2.4 kg/t |

Model B follows the geology the paper describes: oxide above the paleo water table, then the supergene band, then the primary sulphides, with no oxide below the band. It also matches the paper's remark that the deeper zones, where non-cyanicidal chalcopyrite dominates, may "moderate the cyanide consumption" (p. 20). Under model A a sulphide block can never be low-NaCN, so the ore types and the doses are tied together by construction.

### 2.3 The contact (model B)

| | Ref04 | Model B |
|---|---|---|
| Shape | Fig. 15, drawn from the in-situ classification of the samples | Fig. 15 line, digitized |
| Height | Not tied to the level numbers in the paper | Calibrated: Fig. 15 line moved up 28 m |
| Detail | "Within one single drift, over a matter of meters", ore can go from oxide to sulphide and back (p. 6); fault offsets | One sharp line; a block is wholly above or below it |
| Zones below the contact | Supergene band (chalcocite, covellite) and primary sulphides (chalcopyrite, bornite, rhodochrosite), Fig. 3 | One sulphide population: Table 2 gives only one |

The 28 m shift is a calibration. At the line's published height, the vein holds only 928 kt of sulphide ore and the sulphide front runs out in P42. Fig. 19a needs at least 1,121 kt of sulphide and 2,305 kt of oxide ore over P1–P50 at nameplate tonnage. Any shift from −25 to −29 m meets both.

A sharp contact makes the feed cleaner than at El Peñón. Ref04's switching back and forth near the contact mixes the two ore types within a parcel, which smooths the feed that the stockpiles see. Ours arrives in longer runs of one type.

---

## 3. What our dose models can reach

These checks use only the numbers published in Ref04, so they hold for any orebody we could build. They test our two dose measures, not the paper.

### 3.1 Dose from the Table 4–5 modes

The Table 5 modes of Stage 2 charge:

| Mode | Throughput (t/d) | NaCN (kg/t) |
|---|---|---|
| C regular / surge | 2,750 | 2.3 |
| D regular / surge | 2,340 | 2.5 |
| C contingency (all sulphide) | 1,790 | 3.2 |
| D contingency (all oxide) | 1,170 | 1.6 |

To mill 2,488 t/d, with 1 shutdown day in 30, the lowest dose any mix of these modes can give is **2.26 kg/t** (C regular plus a little all-oxide contingency; `output/plan-compare-contact-block/checks.json`, `fixed_mode_bounds`). If Ref04's Fig. 23 mode times are put through Table 5 in the same way, they give 2.40 kg/t, at 2,458 t/d (Y/X = 25%) and 2,365 t/d (Y/X = 75%). Ref04's 2.09 kg/t therefore comes from a dose calculation that is more detailed than the monthly mode averages we use.

Stage 1 shows the same gap in the other direction. Table 6 reports 2.19–2.24 kg/t. Ref04's Fig. 22 mode times put through Table 4 give 2.03 kg/t, and the Table 6 throughputs at Y/X = 0 and 100%, read as a mix of the regular and contingency modes of A or of B, give 2.07–2.18 kg/t.

### 3.2 Dose from the NaCN of the ore milled

If the dose is the NaCN of the ore actually milled, the plant can only lower its kg/t by leaving high-NaCN ore unmilled. Over Stage 2 (720 days):
- at 2,590 t/d the plant mills 1,865 kt at 2.35 kg/t
- at 2,488 t/d it mills 1,791 kt, i.e. 73 kt less (3.9%)

Assume the 73 kt left unmilled is all high-NaCN ore:

| NaCN of the 73 kt not milled | Stage 2 kg/t | Change |
|---|---|---|
| 3.22 kg/t (sulphide mean, Table 2) | 2.31 | −1.5% |
| 5.61 kg/t (highest sample, Table 2) | 2.22 | −5.7% |
| Ref04 Table 7 | 2.09 | −11% |

The stockpiles cannot absorb the rest. In model A a full 2X pad (16 kt) is 0.9% of the Stage 2 ore. Model B has no pad limit, but the ore that piles up there is oxide, so the ore left unmilled is the low-NaCN ore, not the high-NaCN ore this argument needs. With one fixed mine plan, the ore milled over a stage is the ore mined minus what is left on the pad. In our DRS the policy only changes when each tonne is milled and how far into the plan the plant gets.

Hence, with either dose measure, our models cannot lower the NaCN per tonne by 11% while keeping the throughput. Ref04's result depends on information we do not have: how the dose is computed in its Arena model, and the full feed calendar behind Tables 6–7. This is the main reason neither model reproduces the saving, and the orebody changes in Section 2 cannot fix it.

### 3.3 Fig. 19a as the feed calendar

| | P1–P26 (Stage 1) | P27–P50 (Stage 2) |
|---|---|---|
| Ore in Fig. 19a | 849 kt | 1,558 kt |
| Ore milled in Table 6 (X = 5 kt, Y/X = 0) / Table 7 (X = 8 kt, Y/X = 75%) | 1,381 kt | 1,791 kt |
| Difference | 532 kt | 233 kt (13%) |
| Sulphide share in Fig. 19a | 26.6% | 38.6% |

Fig. 19a holds less ore than Tables 6–7 mill, and the opening stockpiles (5–8 kt) are far smaller than the difference. Fig. 19a therefore most likely shows part of the feed, for example the modelled panel, and the rest of the feeding plan is not in the paper. We cannot use Fig. 19a as the full feed calendar. Model B keeps the Fig. 19a sulphide share of each period but plans the tonnage at the nameplate rate (58 kt per period in Stage 1, 79.75 kt in Stage 2).

With the Table 4–5 modes, a stage's throughput fixes the share of time in contingency, and therefore the sulphide share of the feed:

| Feed Ore 1 share implied by Ref04 | Stage 1 | Stage 2 |
|---|---|---|
| Y/X = 0 (Tables 6–7, all X) | 30–34% | 43–44% |
| Y/X = 25% and 75% (Figs. 22–23 mode times) | 28% | 48% |
| Y/X = 100% (Tables 6–7, all X) | 36–37% | 48–49% |
| Model A (base X, all policies) | 29–30% | 39–43% |
| Model B (base X, all policies) | 26–28% | 29–40% |

With one fixed mine plan, the feed can only shift by a few points between policies, and a slower plant reaches less far into the plan, so its feed becomes less sulphidic, not more (model A, Stage 2: 42.7% at Y/X = 0, 38.7% at 100%). No single orebody and plan can therefore give both ends of Ref04's tables.

### 3.4 Our Fig. 19a feed and the C and D blends

When we take Fig. 19a as the sulphide share of the feed, Stage 2 receives 38.6% sulphide, while C needs 40% and D needs 55%. Under model B the plant therefore runs short of **sulphide**. Ref04's policy is built around oxide (Ore 2) as the scarce ore, which suggests that Ref04's actual feed was richer in sulphide than our reading of Fig. 19a (43–49% from its throughputs, table above). Two more features of our feed add to the shortage:
- **Start-up:** P1 and P2 have 0% sulphide, but A needs 20% from day one. The plant starts on the all-oxide contingency feed and stays on it until sulphide arrives, about day 135. Ref04 does not state its opening stockpile contents, which could cover this.
- **Monthly swings:** the Stage 2 share moves from 16% to 58% from one period to the next. An 8 kt pile is about three days of feed, so it cannot carry the plant through a low-sulphide month.

With the 2× surge and 2X pad caps, model B runs at 2,200 t/d at Y/X = 0 and spends 166 of Stage 2's 720 days without sulphide (`paper-compare`, Section 5). Without them (its default), the mine surges for the sulphide and the plant runs at 2,658 t/d, but the oxide that comes with it piles up to 163 kt by P33 (RESULTS.md, Section 3).

---

## 4. Mine plan and DRS choices

| | Ref04 | This project |
|---|---|---|
| Mine plan | Fixed bench-and-fill schedule. One panel shown (Fig. 18b, 180 cells, from P19) and the monthly profile (Fig. 19a) | Model A: top-down, 5 staggered levels. Model B: two fronts (above and below the contact) mixed each month at the Fig. 19a share. Both are calibrations, not the paper's plan |
| Mine surge | "to whatever level ensures regular downstream processing" (p. 14) | Model A: capped at 2× the mill rate, pad at 2X. Model B: no cap |
| DRS software | Rockwell Arena; the logic is described in words only | Python; our reading of the rules on pp. 13–15 |
| Contingency | Likely stockout → single-ore feed | Same; the plant re-checks once a day, and the mine slows to the contingency rate |
| Time step | Monthly averages; the paper estimates this understates NaCN by 5–10% | Same for the Table 5 measure |
| Realizations | 100 | 100 (the optimiser uses 20) |

With ore type set by location, a single top-down plan (our old plan or our Fig. 18b reconstruction) mines almost no sulphide in Stage 1 (0–1%), and the plant spends most of the stage on the all-oxide contingency feed. Ref04's mine must work above and below the contact at the same time, but the paper does not show where. Model B's two-front plan is our guess at that.

**Model B's Stage 2 trigger hardly fires.** Without a surge cap, every time the sulphide pile empties the mine surges for the sulphide that C needs and piles up the oxide that comes with it. Ore 2 then stays far above Y, so at X = 8 kt the plant never selects D up to Y/X = 50%, and selects it once at 75–90%. The trigger therefore has almost no effect on throughput, stockouts or NaCN in Stage 2 (RESULTS.md, Section 4.2).

---

## 5. The 8 December 2026 review: sample split and surge cap

The review checked the supplied paper's SGS description (pp. 7, 11–12), Table 2 and operating rules (pp. 13–16), and Tables 4–7. Model B's defaults address two discrepancies that can be resolved from those sources:

- **Sampling:** Table 2 gives 143 oxide and 195 sulphide samples. The generator enforces that split using the in-situ ore type, retaining workface clusters, 3 m minimum spacing and measurements from the synthetic truth. It does not adjust measured values to force the Table 2 means. Other sample counts use the same proportions; `oxide_sample_fraction=None` restores the earlier draw (model A). An incomplete draw raises an error instead of silently returning fewer samples.
- **Mine surging:** p. 14 specifies enough mining to maintain the regular plant blend and throughput. The 2× mine-rate cap and 2X storage cap are additional engineering assumptions. Model B sets both to `None` (unlimited); model A keeps `max_surge_factor=2.0` and `stockpile_capacity_factor=2.0`. No finite surge can supply ore absent from a parcel. Such parcels use single-ore contingency, with daily retries. That fallback remains an explicit reconstruction assumption, since the paper does not specify this case.

The review also led to numerical fixes: contingency retries reset their timer even when they remain in contingency, sub-tonne stockpiles retain their NaCN/Au/Ag content when mixing, and rounding at the horizon cannot start a zero-duration campaign that overwrites the final period's configuration. Tests check mass and NaCN conservation as well as the operating rules.

`python -m sgs_drs paper-compare -n 100` (add `--model threshold` for model A) isolates the two changes in `output/paper-compare-<model>-<dose>/`. It keeps the model's mine plan, contact, ore routing and dose measure; each sample split has its own SGS realizations, reused for both surge settings. Stage 1 uses X = 5 kt and Y/X = 0, and the Stage 2 policy pair starts from the same saved state within each case.

| Stage 2, X = 8 kt, Y/X = 0 / 75% | Throughput (t/d) | NaCN, SGS blocks (kg/t) | NaCN, Table 5 modes (kg/t) | Pad at day 1,500 (kt) |
|---|---|---|---|---|
| Model B, previous split, capped | 2,200 / 1,962 | 2.120 / 2.106 | 2.285 / 2.264 | 8 / 8 |
| Model B, Table 2 split, capped | 2,200 / 1,962 | 2.180 / 2.174 | 2.285 / 2.264 | 8 / 8 |
| Model B, previous split, uncapped | 2,658 / 2,590 | 2.139 / 2.138 | 2.300 / 2.300 | 138 / 105 |
| **Model B** (Table 2 split, uncapped) | 2,658 / 2,590 | 2.184 / 2.185 | 2.300 / 2.300 | 138 / 105 |
| **Model A** (previous split, capped) | 2,482 / 2,260 | 2.338 / 2.338 | 2.337 / 2.323 | 9 / 10 |
| Model A, previous split, uncapped | 2,582 / 2,423 | 2.346 / 2.346 | 2.345 / 2.335 | 12 / 16 |
| Model A, Table 2 split, capped | 2,474 / 2,320 | 2.416 / 2.419 | 2.421 / 2.407 | 8 / 8 |
| Model A, Table 2 split, uncapped | 2,479 / 2,344 | 2.417 / 2.419 | 2.422 / 2.407 | 8 / 9 |
| Ref04 Table 7 | 2,590 / 2,488 | – | 2.35 / 2.09 | – |

Values are means over realizations, so model A's NaCN here sits up to 0.0013 kg/t below the pooled values in Section 1.

**Closer throughput does not establish reproduction.** Uncapped, model B ends with 138 kt / 105 kt on the pad and spends 600 / 560 of Stage 2's 720 days in surge. Ref04 describes brief excursions above X. The result exposes the incompatibility of our reconstructed feed with that description; the extra stockpile inventory is not evidence for a feasible plant design.

**Model A without the caps** comes closest to Ref04's throughput: 2,582 / 2,423 t/d against 2,590 / 2,488, with 12 / 16 kt on the pad at day 1,500. Its NaCN per tonne still does not fall (2.346 / 2.346 kg/t with SGS blocks, 2.345 / 2.335 with Table 5 modes).

**Sampling.** In model B the Table 2 split moves the raw mean from 2.918 to 2.503 kg/t (paper: 2.53). It does **not** remove most of the oxide bias: the simulated oxide mean only rises from 1.405 to 1.466 kg/t, against a synthetic truth of 1.616. The earlier prediction that sample counts alone would fix the profile was too strong. The hard-data error stays below 10⁻⁶ kg/t, and the mean histogram KS statistic improves from 0.038 to 0.027. In model A the same quota raises the declustered mean from 2.27 to 2.43 kg/t and the simulated mean from 2.19 to 2.30 kg/t, against a truth of 2.18, so model A keeps its own split. These checks validate the simulation against its input data, not against the unavailable El Peñón data.

Remaining differences and limits of the evidence:

- Ref04 applies Ordinary Kriging; the course brief explicitly requires Simple Kriging, so SK remains. Model B's separate contact domains and direct 4 m simulation also remain departures from the paper's pooled data description and 1 m simulation followed by reblocking.
- The shifted sharp contact, identical sulphide distributions in both deeper zones, inferred feed schedule, opening inventory and daily contingency retry remain assumptions. Smoothing Fig. 19a or adding a sulphide opening pile would require further assumptions; neither was introduced simply to improve the fit. A 1 kt sulphide opening pile would cover only 2.5 productive days at A's 400 t/d sulphide demand, not the 135-day all-oxide start-up.
- The fixed Table 5 mode doses still cannot reach 2.09 kg/t at 2,488 t/d (Section 3.1), and the SGS block measure does not reproduce the reduction either. The full feed calendar, routing logic and Arena dose accounting are needed to resolve that discrepancy. No policy-specific dose multiplier has been introduced.

---

## 6. What could still be changed

Within the paper's data and parameters:
1. **Start-up pile.** Open Stage 1 with a pile that holds A's 20% sulphide, so the P1–P2 all-oxide months do not start the plant in contingency.
2. **Smoother monthly share.** Plan the fronts on a moving average of the Fig. 19a share rather than the monthly values, so the 8 kt piles can absorb the swings.

The Table 2 sample split, proposed in an earlier version of this note, is now model B's default; it raised the simulated oxide by only 0.06 kg/t (Section 5).

None of these can close the gap in Section 3. At Ref04's throughputs, a lower dose per tonne needs a more detailed dose calculation than the two we can build from the published tables.

---

## 7. Where the numbers come from

All from `python run_all_options.py -n 100` (8 December 2026). `<model>` is `threshold` (A) or `contact` (B).

| Number | Source |
|---|---|
| Ref04 throughputs, NaCN, costs | Ref04 Tables 6–8 |
| Policy sweeps | `output/full-<model>-block/policy_summary.csv` and `kpi_runs.csv` (`python -m sgs_drs full`) |
| Paired Stage 2 runs | `output/plan-compare-<model>-block/summary.csv` (`python -m sgs_drs plan-compare -n 100`) |
| Fig. 19 comparison | `output/plan-compare-<model>-block/fig19_comparison.csv` |
| Model B monthly ledger (start-up, pad) | `output/plan-compare-contact-block/monthly.csv` |
| Table 5 bound, Fig. 19a gaps | `output/plan-compare-<model>-block/checks.json` |
| Sample split and surge cap | `output/paper-compare-<model>-block/summary.csv`, `sampling.csv`, `validation.json` |
| SGS validation | `output/full-<model>-block/validation.json` |
