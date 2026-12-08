# Why our results differ from Ref04

This note explains why our model does not reproduce the main result of Órdenes et al. (2026) (Ref04). In Ref04 Stage 2, going from Y/X = 0% to 75% keeps the throughput within 4% (2,590 → 2,488 t/d) and lowers the NaCN from 2.35 to 2.09 kg/t (−11%). Our model loses 10–14% of the throughput and lowers the NaCN by only 1–4%.

The differences come from our reconstruction. We rebuilt the orebody, the mine plan and the plant logic from what the paper reports, and several of our choices are probably not the ones Ref04 made.

**What we rebuilt, and where we may have modelled it wrong**

1. **The orebody.** Ref04 worked with the real El Peñón data. Ours is a synthetic vein built from the paper's figures and tables, so every feature not given in numbers is our assumption: the vein outline, the faults, the gold grades and the vein width.
2. **The ore type of a simulated block.** We tried two rules: Ore 1 when the simulated NaCN is at least 2.4 kg/t, and Ore 1 when the block is below the oxide/sulphide contact. Ref04 states that "the result from each SGS replica is individually converted into a sequence of parcels" (p. 12), which suggests that its Ore 1 / Ore 2 split changes from one replica to the next. Under our location rule it does not: every realization gives the same throughput and stockouts. Our rule is therefore probably not the one Ref04 used.
3. **The contact.** Ours is one sharp line: the Fig. 15 line, moved up 28 m so that the vein holds enough of each ore type for Fig. 19a. Ref04 describes ore that changes from oxide to sulphide and back "within one single drift" near the contact (p. 6). A sharp contact sends the plant long runs of one ore type, which a 5–10 kt stockpile cannot buffer. The 28 m shift is a calibration and may put the contact at the wrong depth.
4. **NaCN within each ore type.** We give the supergene band and the primary zone the same sulphide distribution (Ref04 Table 2). Ref04 describes the supergene copper sulphides as the most cyanicidal and the deeper chalcopyrite zones as moderating the consumption (Fig. 3, p. 20), so our sulphide is probably too uniform.
5. **Sampling.** Our preferential sampling leaves 52 oxide samples, against 143 in Ref04. Our simulated oxide is therefore 0.21 kg/t below the true value of our vein, and our NaCN profile sits 0.1–0.2 kg/t below Ref04 Fig. 19b.
6. **The mine plan.** Our two-front plan is our guess at how the mine reaches both ore types. It follows the Fig. 19a sulphide share of each month at the nameplate tonnage. This gives no sulphide in the first two months, and in Stage 2 a share that swings between 16% and 58% around a 39% average, below what C (40%) and D (55%) need. Our plant therefore runs out of sulphide 16–40% of the time, which Ref04 does not report. Ref04's actual feed was probably richer in sulphide, and steadier, than our reading of Fig. 19a.
7. **The plant and stockpile rules.** Our DRS is our reading of the rules on pp. 13–15. Several details are our own choices: the opening stockpiles, a daily check to leave contingency, the mine slowing down during contingency, a surge cap of 2× the mill rate and a pad of 2X. Ref04's Arena model may handle these differently, in particular the opening stockpile, which decides how Stage 1 starts.
8. **The NaCN dose.** We charge either the Table 5 dose of each operating mode or the simulated NaCN of the ore milled. Neither reaches 2.09 kg/t at 2,488 t/d with our model:
   - the cheapest mix of the Table 5 modes gives 2.26 kg/t;
   - with one fixed plan the ore milled is the ore mined, so even if the 73 kt not milled were all at the highest NaCN sample, the dose would fall by at most 5.7%.

   Ref04's dose calculation therefore includes something we have not modelled, and we have not identified it.

The throughput gap comes mainly from points 3 and 6 (the plant running out of sulphide). The NaCN per tonne gap comes mainly from point 8.

---

## 1. Results side by side

Stage 2, X = 8 kt, Y/X = 0% → 75%:

| Model | Throughput (t/d) | NaCN (kg/t) | NaCN cost |
|---|---|---|---|
| Ref04 Table 7–8 | 2,590 → 2,488 (−3.9%) | 2.35 → 2.09 (−11%) | −12.5 to −15.6% |
| **Model 1**: ore type from the simulated NaCN (≥ 2.4 kg/t = Ore 1), Table 5 doses. `main` branch, full run, 100 realizations ([`RESULTS.md`](RESULTS.md)) | 2,482 → 2,237 (−9.8%) | 2.34 → 2.31 (−1.0%) | −10.7% |
| **Model 2**: ore type from location (below the oxide/sulphide contact = Ore 1), NaCN of the blocks milled. `block-nacn` branch, demo, 3 realizations, both runs from the same end-of-Stage-1 state (`output/plan-compare/summary.csv`) | 2,200 → 1,962 (−10.8%) | 2.15 → 2.14 (−0.6%) | −11.3% |

Both models give a cost saving similar to Ref04's, but for a different reason. In our models the saving comes from milling 10–11% less ore, not from a lower dose per tonne. Ref04 keeps the throughput and lowers the dose.

What both models do reproduce:
- the recuperative trigger cuts the time in the critical Ore 2 stockout (Model 2: 70 → 2 days in Stage 2)
- the SGS honours the data and reproduces the histogram and the Table 3 variogram (Model 2: KS 0.046, χ² p = 0.97; Ref04: χ² 11.22, p ≈ 0.19)
- Model 2 follows the Fig. 19a sulphide share per period (correlation 1.00) and the Fig. 19b NaCN profile (correlation 0.73)

---

## 2. The orebody is not the paper's orebody

### 2.1 Real data against a synthetic vein

| | Ref04 | This project |
|---|---|---|
| Data | 338 roll-test samples from El Peñón workfaces | 338 samples drawn from a synthetic vein |
| Samples, oxide / sulphide | 143 / 195 | Model 2: 52 / 286 |
| Mean NaCN, raw → declustered | 2.53 → 2.26 kg/t | Model 2: 2.92 → 2.00 kg/t (true mean of the synthetic vein: 2.14) |
| SGS | Ordinary Kriging, SGeMS, 1 m × 1 m blocks re-blocked to 4 m × 4 m | Simple Kriging (required by the brief), 4 m nodes |
| Domains | One field over all the data | Model 2: one field per side of the contact, each with its own data, declustering and normal-score transform |

The vein outline, the contact, the faults, the gold grades and the width are read off Ref04 Fig. 15 or assumed (README, "Where every parameter comes from"). The SGS only sees the 338 samples and the Table 3 variogram, but the samples come from our vein, so the results inherit its assumptions.

**Too few oxide samples.** Our preferential sampling favours sulphide ground much more than Ref04's did: 52 oxide samples against 143. With so few data, the oxide realizations average 1.45 kg/t against a true 1.62 kg/t, and the Ref04 Table 2 oxide mean is 1.61. This is why the Model 2 NaCN profile sits below Fig. 19b: 1.89 / 2.11 kg/t in Stage 1 / Stage 2 against 1.99 / 2.31. Matching Ref04's 143 / 195 split would remove most of this bias, and it stays within the paper's data.

### 2.2 How a block becomes Ore 1 or Ore 2

Ref04 classifies each sample in situ, from the mineral assemblage at the workface (oxide or sulphide). It then sets Ore 1 = sulphide and Ore 2 = oxide, and notes that "this simplification is most reliable surrounding the copper supergene enrichment zone" (p. 13). The SGS simulates only the NaCN consumption. The paper does not say how a simulated block is then assigned to Ore 1 or Ore 2.

We tried both readings:

| | Model 1 | Model 2 |
|---|---|---|
| Ore 1 (sulphide) | simulated NaCN ≥ 2.4 kg/t | below the oxide/sulphide contact |
| Ore 2 (oxide) | simulated NaCN < 2.4 kg/t | above the contact |
| Low-NaCN sulphide | none, by definition | 23% of the sulphide ground is below 2.4 kg/t |
| High-NaCN oxide | none, by definition | 18% of the oxide ground is at or above 2.4 kg/t |

Model 2 follows the geology the paper describes: oxide above the paleo water table, then the supergene band, then the primary sulphides, with no oxide below the band. It also matches the paper's remark that the deeper zones, where non-cyanicidal chalcopyrite dominates, may "moderate the cyanide consumption" (p. 20). Under Model 1 a sulphide block can never be low-NaCN, so the ore types and the doses are tied together by construction.

### 2.3 The contact

| | Ref04 | Model 2 |
|---|---|---|
| Shape | Fig. 15, drawn from the in-situ classification of the samples | Fig. 15 line, digitized |
| Height | Not tied to the level numbers in the paper | Calibrated: Fig. 15 line moved up 28 m |
| Detail | "Within one single drift, over a matter of meters", ore can go from oxide to sulphide and back (p. 6); fault offsets | One sharp line; a block is wholly above or below it |
| Zones below the contact | Supergene band (chalcocite, covellite) and primary sulphides (chalcopyrite, bornite, rhodochrosite), Fig. 3 | One sulphide population: Table 2 gives only one |

The 28 m shift is a calibration. At the line's published height, the vein holds only 928 kt of sulphide ore and the sulphide front runs out in P42. Fig. 19a needs at least 1,121 kt of sulphide and 2,305 kt of oxide ore over P1–P50 at nameplate tonnage. Any shift from −25 to −29 m meets both.

A sharp contact makes the feed cleaner than at El Peñón. Ref04's switching back and forth near the contact mixes the two ore types within a parcel, which smooths the feed that the stockpiles see. Ours arrives in longer runs of one type.

---

## 3. What our dose models can reach

These checks use only the numbers published in Ref04, so they hold for any orebody we could build. They test our two readings of the dose, not the paper.

### 3.1 Dose from the Table 5 modes (Model 1)

The Table 5 modes of Stage 2 charge:

| Mode | Throughput (t/d) | NaCN (kg/t) |
|---|---|---|
| C regular / surge | 2,750 | 2.3 |
| D regular / surge | 2,340 | 2.5 |
| C contingency (all sulphide) | 1,790 | 3.2 |
| D contingency (all oxide) | 1,170 | 1.6 |

To mill 2,488 t/d, with 1 shutdown day in 30, the lowest dose any mix of these modes can give is **2.26 kg/t** (C regular plus a little all-oxide contingency; `output/plan-compare/checks.json`, `fixed_mode_bounds`). If Ref04's Fig. 23 mode times are put through Table 5 in the same way, they give 2.40 kg/t. Ref04's 2.09 kg/t therefore comes from a dose calculation that is more detailed than the monthly mode averages we use.

### 3.2 Dose from the NaCN of the ore milled (Model 2)

If the dose is the NaCN of the ore actually milled, the plant can only lower its kg/t by leaving high-NaCN ore unmilled. Over Stage 2 (720 days):
- at 2,590 t/d the plant mills 1,865 kt at 2.35 kg/t
- at 2,488 t/d it mills 1,791 kt, i.e. 73 kt less (3.9%)

Assume the 73 kt left unmilled is all high-NaCN ore:

| NaCN of the 73 kt not milled | Stage 2 kg/t | Change |
|---|---|---|
| 3.22 kg/t (sulphide mean, Table 2) | 2.31 | −1.5% |
| 5.61 kg/t (highest sample, Table 2) | 2.22 | −5.7% |
| Ref04 Table 7 | 2.09 | −11% |

The stockpiles cannot absorb the rest. Even a full 2X pad (16 kt) is 0.9% of the Stage 2 ore. With one fixed mine plan, the ore milled over a stage is the ore mined minus what is left on the pad. In our DRS the policy only changes when each tonne is milled and how far into the plan the plant gets.

Hence, with either dose method, our model cannot lower the NaCN per tonne by 11% while keeping the throughput. Ref04's result depends on information we do not have: how the dose is computed in its Arena model, and the full feed calendar behind Tables 6–7. This is the main reason neither model reproduces the saving, and the orebody changes in Section 2 cannot fix it.

### 3.3 Fig. 19a as the feed calendar

| | P1–P26 (Stage 1) | P27–P50 (Stage 2) |
|---|---|---|
| Ore in Fig. 19a | 849 kt | 1,558 kt |
| Ore milled in Table 6 (X = 5 kt, Y/X = 0) / Table 7 (X = 8 kt, Y/X = 75%) | 1,381 kt | 1,791 kt |
| Difference | 532 kt | 233 kt (13%) |
| Sulphide share in Fig. 19a | 26.6% | 38.6% |
| Sulphide share implied by the Table 6–7 throughputs and the Fig. 22–23 mode times ([`RESULTS.md`](RESULTS.md), 5.4) | 28–37% | 43–49% |

Fig. 19a holds less ore than Tables 6–7 mill, and the opening stockpiles (5–8 kt) are far smaller than the difference. Fig. 19a therefore most likely shows part of the feed, for example the modelled panel, and the rest of the feeding plan is not in the paper. We cannot use Fig. 19a as the full feed calendar. Model 2 keeps the Fig. 19a sulphide share of each period but plans the tonnage at the nameplate rate (58 kt per period in Stage 1, 79.75 kt in Stage 2).

### 3.4 Our Fig. 19a feed and the C and D blends

When we take Fig. 19a as the sulphide share of the feed, Stage 2 receives 38.6% sulphide, while C needs 40% and D needs 55%. Under Model 2 the plant therefore runs short of **sulphide**. Ref04's policy is built around oxide (Ore 2) as the scarce ore, which suggests that Ref04's actual feed was richer in sulphide than our reading of Fig. 19a (43–49% from its throughputs, table above). Two more features of our feed add to the shortage:
- **Start-up:** P1 and P2 have 0% sulphide, but A needs 20% from day one. Our plant starts on the all-oxide contingency feed and stays on it until the plan reaches P3, about four months in. Ref04 does not state its opening stockpile contents, which could cover this.
- **Monthly swings:** the Stage 2 share moves from 16% to 58% from one period to the next. An 8 kt pile is about three days of feed, so it cannot carry the plant through a low-sulphide month.

This is why Model 2 runs at 2,200 t/d at Y/X = 0 against Ref04's 2,590. At Y/X = 0 it spends 166 days of Stage 2 without sulphide.

---

## 4. Mine plan and DRS choices

| | Ref04 | This project |
|---|---|---|
| Mine plan | Fixed bench-and-fill schedule. One panel shown (Fig. 18b, 180 cells, from P19) and the monthly profile (Fig. 19a) | Model 1: top-down, 5 staggered levels. Model 2: two fronts (above and below the contact) mixed each month at the Fig. 19a share. Both are calibrations, not the paper's plan |
| Mine surge | "to whatever level ensures regular downstream processing" | Capped at 2× the mill rate, pad at 2X |
| DRS software | Rockwell Arena; the logic is described in words only | Python; our reading of the rules on p. 13–15 |
| Contingency | Likely stockout → single-ore feed | Same; the plant re-checks once a day, and the mine slows to the contingency rate |
| Time step | Monthly averages; the paper estimates this understates NaCN by 5–10% | Same |
| Realizations | 100 | 100 in the full run; 3 in the demo numbers above |

With ore type set by location, a single top-down plan (our old plan or our Fig. 18b reconstruction) mines almost no sulphide in Stage 1 (0–1%), and the plant spends most of the stage on the all-oxide contingency feed. Ref04's mine must work above and below the contact at the same time, but the paper does not show where. The two-front plan is our guess at that.

---

## 5. What could still be changed

Within the paper's data and parameters:
1. **Sample split.** Draw 143 oxide and 195 sulphide samples, as in Ref04 Table 2. This removes most of the oxide bias (Section 2.1) and should bring the NaCN profile closer to Fig. 19b.
2. **Start-up pile.** Open Stage 1 with a pile that holds A's 20% sulphide, so the P1–P2 all-oxide months do not start the plant in contingency.
3. **Smoother monthly share.** Plan the fronts on a moving average of the Fig. 19a share rather than the monthly values, so the 8 kt piles can absorb the swings.

None of these can close the gap in Section 3. At Ref04's throughputs, a lower dose per tonne needs a more detailed dose calculation than the two we can build from the published tables.

---

## 6. Where the numbers come from

| Number | Source |
|---|---|
| Ref04 throughputs, NaCN, costs | Ref04 Tables 6–8 |
| Model 1 | `results/policy_summary.csv` (`main` branch, `python -m sgs_drs full`) |
| Model 2, paired Stage 2 runs | `output/plan-compare/summary.csv` (`python -m sgs_drs plan-compare -n 3`) |
| Model 2, Fig. 19 comparison | `output/plan-compare/fig19_comparison.csv` |
| Table 5 bound, Fig. 19a gaps | `output/plan-compare/checks.json` |
| SGS validation | `output/demo/validation.json` (`python -m sgs_drs demo`) |

The Model 2 numbers are from 3 realizations. For 100, run `python -m sgs_drs plan-compare -n 100` (and `python -m sgs_drs full` for the policy sweep).
