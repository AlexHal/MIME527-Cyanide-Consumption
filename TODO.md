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
- [x] Run the tests.
- [ ] `python -m sgs_drs full` (new hard data, so the SGS runs again, about 17 min; exports to `results/`).
- [ ] Check that a realization recomputed from scratch equals the cached one (reproducibility on the final data).
- [ ] `python -m sgs_drs benchmark` (the saved benchmark is from 3 Dec; its largest size now follows the config: 2,400 panel nodes + 64 data + 160 border nodes = 2,624 points). Run on an idle machine.
- [ ] `python -m sgs_drs optimize` (the optimisation results in `results/` are from the old geometry).

## 5. Update the documents with the final numbers

- [ ] `RESULTS.md`: every table, finding, Ref04 comparison and figure caption.
- [ ] `results/HOW_TO_READ_RESULTS.md`: the example numbers.
- [ ] `README.md`: numbers that depend on the run, and the code line links.
- [ ] Commit in steps.

## 6. Hand-in

- [ ] Merge `sgs-drs` into `main` (Alex approves).

## After the deadline (report and presentation, mid-December)

- [ ] Project context: site state, project phase, why 2D and a fixed sequence are adequate, technical focus, link from stockout to the design decision (stockpile pad capacity X, trigger Y).
- [ ] State the simplifications: SK instead of OK, one-way SGS→DRS link, deterministic Au/Ag, monthly-averaged modes (Ref04: 5–10% under-estimate of NaCN), block mining order.
- [ ] 30–40 min talk with a live demo (`python -m sgs_drs demo`); 5–10 page report.
