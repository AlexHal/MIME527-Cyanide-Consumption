# TODO: SGS-DRS for cyanide consumption control (MIME 527 term project)

**Programming effort is due Dec 4.** Report and presentation are due mid-December.

Sources:
- Brief + rubric: `2026 - Term Project - Description and Rubric.pdf`
- Base paper: `Ref04_OrdenesPearceBaiPenaToroNavarra_2026.pdf` (Órdenes et al. 2026, El Peñón)
- Parameter values and ranges: `MIME527_SGS-DRS_parameters.xlsx`
- Existing DRS engine: `Mining-Project/` (submodule, Python port of the Arena DRS)

Priority: **P0** = required by the rubric, must work by Dec 4. **P1** = needed for good KPI and report results. **P2** = nice to have.

---

## 0. Decisions (settled)

- [x] **Where the code lives:** a new folder in this repo. `Mining-Project/` stays as a reference only; DRS code from it is reused where useful.
- [x] **Grid:** panels of about 2,500 nodes. Each panel runs its own expanding Cholesky over hard data within the search radius plus the nodes already simulated in that panel.
- [x] **Stages:** one 1500-day run with a `Stage` variable. Stage 1 (configs A/B) covers P1–P26 and Stage 2 (configs C/D) covers P27–P50, with 30-day periods.
- [x] **Ore definitions:** Ore 1 = sulphide (high NaCN), Ore 2 = oxide (low NaCN, the critical ore). A block is Ore 1 if its simulated NaCN is ≥ 2.4 kg/t.
- [x] **Kriging:** Simple Kriging, as the brief requires (the paper used OK).
- [x] **Stockout consequence:** lost throughput and lost recovered metal (Au/Ag), on top of the NaCN spike. Exact site context is flexible.
- [x] **DRS engine:** plain Python DRS (levels, rates, threshold crossings, rate configurations), with no Excel expression strings or `eval()`.
- [x] **Libraries:** hand-code the Cholesky row-append, the Fisher–Yates shuffle, the SK system and the declustering. numpy for arrays; scipy only for triangular solves, the normal CDF and similar helpers.
- [x] **NaCN KPI:** report both. The headline uses the mode-average kg/t from Tables 4–5; the secondary one uses the feed-weighted simulated block NaCN.
- [x] **Stockout reporting:** both physical units (lost tonnes, stockout days, kg NaCN) and dollars (lost tonnes × grade × recovery × metal price).
- [x] **Orebody size:** full size, about 3.5 Mt (about 18 panels of 2,500 nodes at 4 m), with SGS results cached to disk.
- [x] **Environment:** Python 3.11+ with numpy, scipy, matplotlib and pandas, listed in `requirements.txt`.
- [x] **Work split:** Claude writes the pipeline; the group reviews it, runs it, and does the report and presentation.
- [x] **Git:** a feature branch (`sgs-drs`) with commits at each milestone; Alex merges.

---

## 1. Fictitious hard data (sample generation)

- [x] **P0** Define the 2D long section: x along strike, z elevation, drift levels every 16 m, plus the vein extent.
- [x] **P0** Generate about 300 sample locations (range 150–350; the paper used 338), clustered the way real sampling is:
  - dense along drifts (workface samples, ≥ 3 m apart)
  - sparse on a 30 m infill / 60 m exploration drill grid
  - preferential clustering in sulphide / high-NaCN areas, so declustering has something to correct
- [x] **P0** Assign NaCN values from a geological model: oxide above a faulted paleo-water-table surface, sulphide below. Oxide ~ 1.61 ± 0.84 kg/t, clipped to [0.064, 3.49]. Sulphide ~ 3.22 ± 1.08, clipped to [0.63, 5.61]. Use a seeded RNG.
- [x] **P1** Add some spatial correlation to the samples, for example by drawing them from one unconditional Gaussian field, so the experimental variogram looks like Table 3 rather than pure nugget.
- [x] **P1** Generate deterministic Au and Ag grade fields for the 2.8 g/t AuEq cutoff (AuEq = Au + Ag/60). These stay fixed across all realizations.
- [x] **P1** Save the hard data to CSV and plot the sample locations (the analogue of Fig. 15).

## 2. Cell declustering

- [x] **P0** Implement cell declustering: weight = 1 / (number of samples in the cell × number of occupied cells).
- [x] **P0** Sweep the cell size from 5 to 60 m and pick the size that minimises the weighted mean, since sampling is preferential toward high values. Average over several grid-origin offsets.
- [x] **P1** Plot declustered mean vs. cell size. Target a declustered mean near 2.26 kg/t, against a naive mean of 2.53.

## 3. Normal score transform

- [x] **P0** Build a forward transform from the declustering-weighted CDF to N(0,1), and its back transform. Handle ties and extrapolate the tails to the min/max from Table 2.
- [x] **P1** Plot raw vs. normal-score histograms (the analogue of Fig. 16a/b).

## 4. Variogram (spherical + nugget)

- [x] **P0** Implement the variogram model: nugget 0.15, spherical 0.31 with ranges 25/60 m, spherical 0.54 with ranges 150/90 m. Include 2D geometric anisotropy, with the major axis at 35° in the vein plane. Convert it to covariance as C(h) = sill − γ(h).
- [x] **P1** Compute experimental variograms of the normal scores in the major and minor directions and overlay the model (Fig. 16c/d).
- [ ] **P2** Sensitivity runs using the xlsx ranges: nugget 0.1–0.3, long range ±30%.

## 5. SGS core (SK + Fisher–Yates + expanding Cholesky)

- [x] **P0** **Durstenfeld Fisher–Yates shuffle** written by hand (do not call `np.random.permutation`). Use a new random path for each realization.
- [x] **P0** **Simple Kriging** in normal-score space with mean 0. Neighbourhood: 150 m search radius and up to 48 conditioning data (range 12–64). Use the hard data within the radius plus the nodes already simulated.
  - SK mean = Σλᵢyᵢ, SK variance = C(0) − Σλᵢ C(xᵢ, x₀)
- [x] **P0** **Sequentially expanding Cholesky factor.** When a simulated node joins the conditioning set, append one row to L instead of refactorising:
  - l = L⁻¹ c (forward substitution), d = √(C(0) − lᵀl), new row = [lᵀ, d]
  - reuse L to solve each kriging system with two triangular solves
  - comment on, or test, the cost difference compared with a full refactorisation
- [x] **P0** Draw each node value from N(μ_SK, σ²_SK) with a seeded RNG, then add the node to the conditioning set.
- [x] **P0** Back-transform each realization to kg/t NaCN.
- [x] **P0** Run 100 realizations (range 20–200), with seeds recorded so results are reproducible.
- [x] **P1** Check the realizations:
  - hard data are honoured
  - histogram reproduction (χ² or KS against the declustered input; the paper reports χ² = 11.22, p ≈ 0.19)
  - variogram reproduction
  - include a few realization maps
- [x] **P1** Re-block to 4 m × 4 m to match the drifts and stopes, unless you simulate at 4 m directly.
- [x] **P2** Unit tests: covariance symmetric and positive-definite, Cholesky update equals the full Cholesky, SK at a data location returns that value, and the shuffle is a valid permutation.

## 6. Mine plan → parcel sequence (SGS → DRS interface)

- [x] **P0** Fixed bench-and-fill sequence: develop the 4 × 4 m drifts on each level, then mine stopes 1–6 in order (Fig. 14 / 18b). The sequence is the same for every realization.
- [x] **P0** Classify waste blocks deterministically with the AuEq cutoff and exclude them.
- [x] **P0** Convert each block to tonnes: area × vein width (2 m) × density (2.45 t/m³). Tag each block oxide or sulphide using its realization's NaCN value. Also record the actual NaCN.
- [x] **P0** Group blocks into parcels of about 1–10 kt. Each parcel stores mass, % Ore2 (oxide), and mean NaCN by ore type. Write one parcel file per realization so SGS runs once, ahead of the DRS (one-way link, Fig. 12).
- [x] **P1** Plot the oxide/sulphide feed profile over the 50 periods and a P10/P50/P90 NaCN envelope (Fig. 19).

## 7. DRS changes (`Mining-Project` engine)

Done as a new engine in `sgs_drs/drs/` (split into one file per job, mirroring Mining-Project) (plain Python, no Excel expressions). Each item below maps onto it, and the old-engine-specific items (expression hooks, the `output_statistics.py` bug, `eval` speed) no longer apply.

- [x] **P0** **Replace random parcel generation.** Assignment sequences 4, 5 and 6 currently draw facies from `parameterVector_GeostatisticalModelParameters`. Use the empty `external_code_1/2` hooks in `assignment_execution.py` to load the next SGS parcel instead, setting `MassOfCurrentParcel` and `PercentageOfOre2InCurrentParcel`.
- [x] **P0** **Recalibrate `config.py` to Tables 4 and 5.** Ore1 = sulphide, Ore2 = oxide.

  | Mode | Stage 1 (t/d) | Stage 2 (t/d) |
  |---|---|---|
  | Productive regular, Ore1/Ore2 | A: 400 / 1600 | C: 1100 / 1650 |
  | Productive contingency, Ore1 only | A: 1300 | C: 1790 |
  | Recuperative regular, Ore1/Ore2 | B: 765 / 935 | D: 1287 / 1053 |
  | Recuperative contingency, Ore2 only | B: 850 | D: 1170 |

  Mine surging uses the same rates as the regular mode.
- [x] **P0** Campaigns of 29 days (currently 34) with 1-day shutdowns.
- [x] **P0** Control variables per stage: X (target total stockpile) and Y (critical Ore2 level), with Y ≤ X. The recuperative config is chosen at the shutdown if Ore2 ≤ Y (this logic already exists).
- [x] **P0** Remove hardcoded initial levels (60000 / 42000 / 18000 in the xlsx). Derive them from X and the first parcel.
- [x] **P0** Termination: stop at the horizon (1500 d, or the stage length) or when the parcel list runs out. Do not use `parameter_TotalOreToBeExtracted`.
- [x] **P0** Add accumulator levels:
  - `OreProcessed_Level` (mill feed)
  - `NaCNConsumed_Level`, with rate = mill rate × mode NaCN (1.9 / 3.2 / 2.3 / 1.6 for Stage 1; 2.3 / 3.2 / 2.5 / 1.6 for Stage 2)
  - optionally, NaCN from the actual block values in the feed
- [x] **P0** Track stockouts: the number of contingency entries (each is a stockout event), stockout duration, and Ore2 deficit. Most of this already exists as timers.
- [x] **P1** Fix the suspected statistics bug noted in `output_statistics.py` ("feels like i have an error in my stats"). Check one run by hand against the mass balance.
- [x] **P1** Speed: `build_env` and `eval` are called on every event. Time one run, then estimate the full sweep (100 realizations × 7 Y/X × 3 X × 2 stages ≈ 4,200 runs). Parallelise with `multiprocessing`, or precompile the expressions if needed.
- [ ] **P2** Stochastic operational dynamics, such as a random mining rate or random downtime, with more than one DRS replica per SGS realization (xlsx range 1–10).

## 8. Monte Carlo experiment + KPIs

- [x] **P0** Experiment driver: loop over realization × X × Y/X ∈ {0, 10, 25, 50, 75, 90, 100}%, using X ∈ {4, 5, 6} kt for Stage 1 and {6, 8, 10} kt for Stage 2. Save all results to CSV.
- [x] **P0** KPIs for each run (the rubric names these explicitly):
  - tonnage excavated
  - tonnage processed
  - average throughput (t/d)
  - average NaCN (kg/t)
  - NaCN cost per year at $2,500/t (range $1,800–3,000)
  - share of time in each mode: productive, recuperative, contingency (stockout), mine surging, shutdown
  - number and duration of stockouts
  - P(stockout) in each campaign
- [x] **P0** Risk profiles across realizations: P10/P50/P90 and mean, with min/max as in Tables 6 and 7.
- [x] **P1** Plots:
  - throughput and NaCN vs. Y/X for each X (Fig. 20/21)
  - NaCN cost vs. Y/X (Fig. 24)
  - pie or stacked-bar charts of mode time (Fig. 22/23)
  - stockpile levels over time for one realization (existing `out_plot.py`)
- [x] **P1** Throughput vs. stockout-risk trade-off chart. The brief explicitly requires quantifying this trade-off, and it supports the design decision in the report (stockpile capacity X, trigger Y).
- [x] **P1** Sanity check: results should roughly match the paper, with about 14% NaCN savings at Y/X ≈ 75% in Stage 2 and mine surging 3–24% of the time.
  - Final numbers are in `RESULTS.md` (100 realizations).
- [x] **P2** Convergence check: confidence interval width vs. number of realizations (`13_convergence.png`).

## 9. Code quality and demo (rubric: "Quality and Structure")

- [x] **P0** Module layout, for example `hard_data.py`, `declustering.py`, `normal_score.py`, `variogram.py`, `sgs.py` (SK, Cholesky, shuffle), `mine_plan.py`, the `drs/` package, `experiment.py`, `kpi.py`, `plots.py`, and `main.py`.
- [x] **P0** One YAML or dataclass config holding every parameter from the xlsx, with its source noted.
- [x] **P0** Docstrings and comments explaining the maths (SK equations, the Cholesky update).
- [x] **P0** README with install steps (`requirements.txt`), a run command, and expected outputs.
- [x] **P0** A quick demo mode for the presentation (for example 5 realizations, one X/Y pair, in under a minute).
- [x] **P1** Clean up: `.gitignore` added. `Mining-Project/` stays as an untouched reference submodule and is not part of the deliverable.
- [x] **P2** Basic `pytest` suite (see §5).

## 10. Changes made after the first build

- [x] Synthetic orebody made to look like a narrow vein: a lens-shaped outline, three NaCN zones (oxide, supergene, primary) split by a faulted paleo water table, Au ore shoots, and a vein width that pinches and swells, with dilution.
- [x] SK with context-supported means (one declustered mean per zone), keeping the Ref04 Table 3 variogram unchanged.
- [x] SGS over the full model rectangle, with the vein outline drawn dotted; sampling and mining stay inside the vein.
- [x] Stockpile pad capped at 2X; contingency reported by the ore that ran out. Mine surges kept as in Ref04.
- [x] 3D drillhole view, cross-section, and an SGS figure seen from three directions.
- [x] README explains the model in plain language and maps each brief requirement to its code.

## 11. Report and presentation

Material: `RESULTS.md` has the key tables, findings, comparison with Ref04, limitations, figure captions and a report outline; `README.md` explains the model in plain language; figures and tables are in `results/`.

- [x] Final run with 100 realizations (`python -m sgs_drs full`), results exported to `results/`.

- [ ] Write up the project context: site state, project phase, justification for 2D and a fixed sequence, the technical focus, and how stockout links to a large-scale design decision (stockpile pad capacity, or the plant flexibility to run configs A–D).
- [ ] Explain why SK is used where the paper used OK, and state assumptions and simplifications: one-way SGS→DRS coupling, deterministic Au/Ag, monthly-averaged modes (with the paper's 5–10% under-estimation caveat).
- [ ] Prepare a 30–40 minute talk in which every member speaks, plus a live demo. The report is 5–10 pages.
- [ ] Merge `sgs-drs` into `main` before submitting (Alex).
- [ ] Live demo: `python -m sgs_drs demo` (about 2 min with the cache) or `python -m sgs_drs single --yx 0.75`.
