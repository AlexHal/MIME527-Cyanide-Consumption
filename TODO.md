# TODO: final fixes before the Dec 4 programming deadline

Checked against Ref04 (Órdenes et al. 2026), `MIME527_SGS-DRS_parameters.xlsx` and the term project brief. Done in this order.

## 1. Fix values that do not match the sources

- [x] **Stope slice length.** Code and README use 20 m ("Assumption"), but Ref04 Fig. 14 shows 15 m bench stopes. Use 16 m (4 nodes), the nearest multiple of the 4 m grid, and cite Fig. 14.
- [x] **Recoveries.** The sulphide-only Ag recovery is 80%, but the mean of the all-sulphide days in Ref04 Table 1 (days 7–10) is 84.0%. Use the Table 1 means: oxide feed (days 1–6) Au 93.5%, Ag 85.7%; sulphide feed (days 7–10) Au 92.7%, Ag 84.0%.
- [x] **Stale text.** `GridConfig` docstring says the vein is about 2 m wide (now about 2.8 m). README says 44% of the vein stays in the ground (re-measure on the new block).
- [x] **Hard data out of range.** Roll-test noise pushed some samples outside the Ref04 Table 2 ranges (oxide 0.064–3.49, sulphide 0.63–5.61 kg/t). Clip each measured value to the range of its ore type.
- [x] **SK zone boundaries.** The SK zone means use the synthetic water table, i.e. the boundary is assumed to be interpreted correctly from the samples (Ref04 Fig. 15). Say so in the README.

## 2. Add the missing check from Ref04

- [x] **χ² histogram test.** Ref04 validates realizations with χ² (11.22, p ≈ 0.19); the code only has KS. Add χ² and its p-value to `validation.json`.

## 3. Clean the code

- [x] Remove unused code: `rbf_kernel` (optimize.py), `_in_vein` and the unused `xs`/`zs` (plots.py), the unused config fields `is_recuperative` and `contingency_sulphide_fraction`, unused imports (benchmark.py, tests).
- [x] Delete the stale `results/figures/17_drillholes_3d.png`.

## 4. Rerun with the final model

- [x] **SGS cache bug.** The cache key held only config values, so the hard-data clipping (a code change) reused the old realizations (hard data error 0.31 kg/t). The key now also hashes the code that produces the realizations, and the full run stops if the hard data are not honoured.
- [x] **Sample variograms unlike Ref04 Fig. 16.** The synthetic NaCN used 50-70 m exponential fields, so it reached the sill at 40-60 m in every direction. The truth now follows the Table 3 model (35°, 150/90 m), ranked per ore type and zone so Table 2 holds in every zone. `04_variograms.png` is drawn like Fig. 16c/d with the Ref04 points. Tests check Table 2, the zone order and the Table 3 variogram. Checked on the demo.
- [x] **Mine plan too small for 1,500 days.** 2.71 Mt of ore, so Stage 2 ran out of ore around day 1,340 and policies were compared over different time windows. Alex chose: keep every xlsx value and change only the assumed gold model (Au log-mean 1.5, log-SD 0.5): 3.46 Mt at 5.0 g/t. A test checks the plan lasts 1,500 days, and the full run warns if a stage runs out of ore. Checked on the demo (no stage runs out).
- [x] Run the tests (43 pass) and the demo.
- [x] `python -m sgs_drs full`: 391 s, exported to `results/`. No stage runs out of ore (0 of 4,200 stage runs). Hard data error 2.4e-7 kg/t, χ² p = 0.996.
- [x] Realizations 0 and 99 recomputed from scratch equal the cached ones exactly (single-threaded BLAS, as in the workers).
- [x] `python -m sgs_drs benchmark` (largest size now follows the config: 2,400 + 64 + 160 = 2,624 points): 1.1 s vs. about 414 s, 362× faster.
- [x] `python -m sgs_drs optimize`: Stage 1 best Y/X 100%, Stage 2 best Y/X 75% (both about 25% of campaigns with a stockout; the penalty is soft).
- [x] **Fig. 10 showed savings that are only lower throughput.** NaCN per tonne is flat, so NaCN per year falls only because less ore is milled. `10_costs.png` now shows costs per tonne milled.
- [x] **Ref04's 14% NaCN saving (xlsx reference 13–16%).** Ours is 11% per year at Stage 2, X = 8 kt, almost all from 10% lower throughput; NaCN per tonne falls 1.4%. In Ref04 it is 2.35 → 2.09 kg/t (−11%). Checked: the Table 4/5 doses follow NaCN ≈ 1.6 + 1.6 × sulphide share, and no mix of the Table 5 modes gives under 2.24 kg/t at Ref04's 2,446–2,491 t/d (2.13 at the very lowest if averaged by day). Ref04's other values (Y/X = 0 and 100%, and all of Stage 1) are within 0.02 kg/t of the reachable range. Keep the model; explain this in `RESULTS.md`.

## 4b. Reproduce Ref04's DRS results (Alex: the policy should cut time in contingency A and C as in Ref04)

- [x] **Feed too sulphidic and too swingy in Stage 1.** Ref04 Fig. 22 mode times put through the Table 4 blends give a 28% sulphide Stage 1 feed (ours 38%), and Table 7 at Y/X = 0 implies about 43% in Stage 2. Set the high-NaCN share to oxide 0.15, primary 0.42 (feed about 26% / 43% on the SGS).
- [x] **Mine plan from the E-type map** (Alex). One deterministic plan for every realization, made after the SGS from the expected Ore 1 share of each block: five levels open (Ref04 Fig. 18b), and at each step the drift round or stope slice that keeps the expected feed at the stage's average share. Demo vs Ref04 Tables 6–7, mean throughput error at Y/X 0–90%: one level at a time 10.7%, this plan 4.9%. Contingency A and C now 1–3% of the time as in Figs. 22–23 (before: up to 14%).
- [x] Tests: the plan keeps every block, drifts first, and the campaign feed swings less (44 pass).
- [x] **Mine plan back to Ref04's method** (Alex: "I do think it just managed stockpiles"). Ref04 p. 12: "the mining sequence is predetermined regardless of the incoming operational data ... the feed variations are controlled (mainly) through blending and stockpiling"; p. 18: "a predetermined mining sequence". The plan is now the fixed bench-and-fill schedule of Fig. 18b: five levels worked at once, staggered (each starts when the one before it is a fifth done), with no NaCN input. The E-type plan is kept as an option, off. Mean throughput error vs Ref04 at Y/X 0–90%: demo 5.4% (E-type 4.9%), full run 6.3% (E-type 6.3%). Test added (45 pass). Full run redone (56 s, SGS cached; no stage runs out of ore), optimizer redone (Stage 1 Y/X 83%, Stage 2 Y/X 19%), RESULTS.md, HOW_TO_READ_RESULTS.md and README updated.
- [x] Left as is, explained in `RESULTS.md` Section 5.4: B/D run out of sulphide more often than in Ref04 (full run: 9–16% vs 6–10% in Stage 1, 6–13% vs 0–4% in Stage 2), so throughput is 7–12% low at Y/X 50–90% and 13–15% low at Y/X 100%. Ref04's own numbers imply different feeds at each end of its tables (Stage 1: 30–34% at Y/X = 0, 28% in Fig. 22, 36–37% at Y/X = 100%; Stage 2: 43%, 48%, 48–49%), which one fixed mine plan cannot give.
- [x] Not reproducible, explained in `RESULTS.md` Section 5.5: Ref04's Stage 2 NaCN of 2.07–2.14 kg/t at Y/X 50–90% (and the 14% saving built on it). With Ref04's own Fig. 23 mode times, Table 5 gives 2.40 kg/t; with 1 shutdown day in 30, no mix of the Table 5 modes gives under 2.25–2.27 kg/t at 2,446–2,531 t/d. Ref04's Stage 1 NaCN (2.2 kg/t) also does not follow from its Fig. 22 and Table 4 (2.03 kg/t).
- [x] Rerun `full` (407 s; hard data error 2.3e-7 kg/t, χ² p = 0.98, no stage runs out of ore; mean throughput error vs Ref04 6.3% at Y/X 0–90%), then `optimize` (Stage 1 Y/X 86%, Stage 2 Y/X 26%), then reproducibility (realizations 0 and 99 equal the cache exactly).

## 4c. Keep the throughput and manage only the stockpiles (Alex: "what we must have solved for the report")

- [x] **Why NaCN per tonne cannot fall at a constant throughput.** The doses of Ref04 Tables 4–5 lie within −0.02/+0.06 kg/t of NaCN = 1.6 + 1.6 s (s = sulphide share milled), in all 4,200 stage runs of the full sweep. The fixed plan sets s, so the yearly NaCN cost follows the throughput (R² 0.95 and 0.99).
- [x] **Within the paper's rules.** Ref04 has the plant drop to the contingency feed on the likely stockout and the mine surge only on the unlikely one (p. 15), with no pad size or surge cap; we keep our 2X pad and 2× cap. The levers are then X and Y/X: the largest X with Y/X 10–25% keeps 95–97% of the throughput (full run), and the yearly NaCN cost falls only with the throughput. Written up in `RESULTS.md` Section 4, "Keeping the throughput"; the dose-line check is now part of every run (`nacn_dose_line.csv`).
- [x] **Dropped (Alex: stay within the paper's parameters, 2X only).** A mine surge on the likely stockout, 3X pads and 1.5×/3× surge caps were tried on the demo and are not reported. The option `DRSConfig.surge_on_likely_stockout` stays in the code, off, with its tests (49 pass). New KPIs kept: mean mining rate during surges and share of surge time above 1.5×.

## 5. Update the documents with the final numbers

- [x] `RESULTS.md`: every table, finding, Ref04 comparison and figure caption.
- [x] `results/HOW_TO_READ_RESULTS.md`: the example numbers.
- [x] `README.md`: numbers that depend on the run, and the code line links (45 links OK).
- [x] Commit in steps.

## 6. Hand-in

- [ ] Merge `sgs-drs` into `main` (Alex approves).

## After the deadline (report and presentation, mid-December)

- [ ] Project context: site state, project phase, why 2D and a fixed sequence are adequate, technical focus, link from stockout to the design decision (stockpile pad capacity X, trigger Y).
- [ ] State the simplifications: SK instead of OK, one-way SGS→DRS link, deterministic Au/Ag, monthly-averaged modes (Ref04: 5–10% under-estimate of NaCN), block mining order.
- [ ] 30–40 min talk with a live demo (`python -m sgs_drs demo`); 5–10 page report.
