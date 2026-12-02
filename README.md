# MIME527-Cyanide-Consumption

MIME 527 term project (Fall 2026): Sequential Gaussian Simulation (SGS) integrated into a Discrete Rate Simulation (DRS), applied to cyanide (NaCN) consumption control in a narrow-vein Au-Ag mine. The project follows Órdenes et al. (2026), *Applied Earth Science* (`Ref04_...pdf`), set in an El Peñón-like operation.

The brief and rubric are in `2026 - Term Project - Description and Rubric.pdf`. Parameter values and their sources are in `MIME527_SGS-DRS_parameters.xlsx`, and they are mirrored in `sgs_drs/config.py`. `Mining-Project/` is the earlier stockpile DRS, kept for reference only.

## Quick start

```bash
pip install -r requirements.txt
python -m sgs_drs demo            # 3 realizations, full policy sweep, a few minutes on first run
python -m sgs_drs full            # 3 realizations during development (SGSConfig.n_realizations)
python -m sgs_drs full -n 100     # final run: 100 realizations, about 30 min the first time (then cached)
python -m sgs_drs single --yx 0.75   # one realization and one policy; prints every KPI
python -m pytest tests            # 31 tests
```

Outputs are written to `output/<command>/`:
- `figures/`:
  - geostatistics: hard data map, declustering, histograms, variograms, SGS maps (`05_sgs_maps.png`), truth vs. realizations, histogram reproduction, P10/P50/P90 uncertainty (`16_sgs_uncertainty.png`), 3D vein and drillholes (`17_drillholes_3d.png`), cross-section across the vein (`18_cross_section.png`), one realization seen from three directions: long section, cross-sections and level plans (`19_sgs_views.png`)
  - grades and mine plan: grade model (`14_grade_model.png`), grade–tonnage curve, feed profile
  - DRS results: KPIs vs. policy, trade-off, costs, mode shares, stockpile trace, convergence
- `kpi_runs.csv`: one row per realization × policy × stage
- `policy_summary.csv` / `.md`: Ref04 Table 6-7 style summary with P10/P50/P90
- `nacn_savings.csv` / `.md`: Ref04 Table 8 style comparison of Y/X = 0 against Y/X = 75%
- `validation.json`: checks that realizations honour the hard data, histogram and variogram

## Where each brief requirement is implemented

Line numbers are current as of this README. All paths are inside `sgs_drs/`.

### 1. Two-dimensional SGS integrated into a DRS

| Requirement | Where |
|---|---|
| **2D SGS**, panel by panel on the vein long section | [`sgs.py`](sgs_drs/sgs.py): `simulate_realization` ([L115](sgs_drs/sgs.py#L115)) loops over panels; `simulate_panel` ([L72](sgs_drs/sgs.py#L72)) does one panel. Grid and panels: [`grid.py`](sgs_drs/grid.py) |
| **Integration into the DRS** (SGS → parcels → DRS, one-way as in Ref04 Fig. 12) | [`pipeline.py`](sgs_drs/pipeline.py): `run_sgs` ([L101](sgs_drs/pipeline.py#L101)) simulates and caches; `parcels_for` ([L131](sgs_drs/pipeline.py#L131)) converts a realization into parcels via [`mine_plan.py`](sgs_drs/mine_plan.py) `build_mining_sequence` ([L82](sgs_drs/mine_plan.py#L82)) and `build_parcels` ([L148](sgs_drs/mine_plan.py#L148)); `run_experiment` ([L179](sgs_drs/pipeline.py#L179)) runs the DRS on every realization. The DRS loads parcels in [`drs/engine.py`](sgs_drs/drs/engine.py) `_load_parcel` ([L148](sgs_drs/drs/engine.py#L148)), and the parcel's Ore 1 share sets the stockpile inflow rates in `_rates` ([L186](sgs_drs/drs/engine.py#L186)) |
| **Fisher-Yates shuffling** | [`random_utils.py`](sgs_drs/random_utils.py) `fisher_yates_shuffle` ([L17](sgs_drs/random_utils.py#L17)), hand-written Durstenfeld version. Used in [`sgs.py`](sgs_drs/sgs.py) for the random path through each panel, the random panel order, and the border-node subset |
| **Simple Kriging** | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK.next_estimate` ([L128](sgs_drs/kriging.py#L128)): SK mean and variance at the next node; SK equations in the module docstring. The SK mean (0 in normal scores = the declustered mean) and the neighbourhood (150 m search radius, up to 64 hard data, 12 m border strip) are in `SGSConfig` ([config.py L195](sgs_drs/config.py#L195)) and applied in `simulate_panel`. Reference direct solver: `simple_kriging` ([L85](sgs_drs/kriging.py#L85)) |
| **Spherical variogram with nugget** | [`variogram.py`](sgs_drs/variogram.py) `VariogramModel` ([L38](sgs_drs/variogram.py#L38)) and `_spherical` ([L33](sgs_drs/variogram.py#L33)): nugget + 2 anisotropic spherical structures. Parameters from Ref04 Table 3 in `VariogramConfig` ([config.py L172](sgs_drs/config.py#L172)). Exact covariance lookup for grid nodes: `NodeCovarianceTable` ([L74](sgs_drs/variogram.py#L74)) |
| **Sequentially expanding Cholesky factors** | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK._append` ([L134](sgs_drs/kriging.py#L134)): appends one row to L per simulated node, never refactorising; derivation in the module docstring. Row-by-row reference: `cholesky_by_row_appending` ([L68](sgs_drs/kriging.py#L68)). Checked in [`tests/test_geostats.py`](tests/test_geostats.py) (`test_expanding_factor_equals_full_cholesky`, `test_expanding_sk_matches_direct_sk`) |

### 2. Fictitious hard data, declustering and variogram

| Requirement | Where |
|---|---|
| **Fictitious sample points** from a random number generation scheme | [`synthetic_geology.py`](sgs_drs/synthetic_geology.py) `build_true_orebody` ([L122](sgs_drs/synthetic_geology.py#L122)) builds the seeded synthetic vein; [`hard_data.py`](sgs_drs/hard_data.py) `generate_hard_data` ([L60](sgs_drs/hard_data.py#L60)) samples it with three campaigns (exploration, infill, drift). Seeding: [`random_utils.py`](sgs_drs/random_utils.py) `make_rng` ([L8](sgs_drs/random_utils.py#L8)). Settings: `HardDataConfig` ([config.py L121](sgs_drs/config.py#L121)). Output: `output/<run>/hard_data.csv`, figure `01_hard_data.png` |
| **Cell-weighted declustering** | [`declustering.py`](sgs_drs/declustering.py) `cell_weights` ([L22](sgs_drs/declustering.py#L22)) and `decluster` ([L50](sgs_drs/declustering.py#L50)): scans cell sizes and origin offsets and picks the minimum weighted mean. The weights feed the normal-score transform in [`normal_score.py`](sgs_drs/normal_score.py) `NormalScoreTransform` ([L18](sgs_drs/normal_score.py#L18)). Settings: `DeclusterConfig` ([config.py L147](sgs_drs/config.py#L147)). Figures `02_declustering.png`, `03_histograms.png` |
| **Spherical variogram with nugget** (checked against the data) | Model as in section 1. Experimental variograms of the normal-score data: [`variogram.py`](sgs_drs/variogram.py) `experimental_variogram` ([L94](sgs_drs/variogram.py#L94)), figure `04_variograms.png`. Reproduction by the realizations: [`report.py`](sgs_drs/report.py) `sgs_validation`, in `validation.json` |

### 3. Dynamic stockpile variables and the recuperative mode

| Requirement | Where |
|---|---|
| **Two ore stockpile levels** as DRS state variables | [`drs/engine.py`](sgs_drs/drs/engine.py) `MiningSystemDRS` ([L90](sgs_drs/drs/engine.py#L90)): `self.piles[0]` is Ore 1 (high NaCN) and `self.piles[1]` is Ore 2 (low NaCN, critical). Rates: `Rates.pile_rate` ([L54](sgs_drs/drs/engine.py#L54)); linear advance between events: `_advance` ([L238](sgs_drs/drs/engine.py#L238)); next threshold crossing: `_next_event` ([L212](sgs_drs/drs/engine.py#L212)) |
| **Buffer the plant from geological uncertainty** | In regular mode the mine runs at the mill rate, so the total pile stays at the target X while the Ore 1/Ore 2 split follows the SGS parcels (`_rates`, [L186](sgs_drs/drs/engine.py#L186)). Mine surges and the pad capacity (2X) handle the unlikely stockout (`_handle`, [L335](sgs_drs/drs/engine.py#L335)) |
| **Control of the feed blend** | Each plant configuration fixes the blend and throughput (Ref04 Tables 4–5): `OperatingConfiguration` and `default_stage1` / `default_stage2` in [`config.py`](sgs_drs/config.py); applied in `_rates` |
| **Critical ore below a policy threshold triggers the recuperative mode** | `_policy_says_recuperative` ([L311](sgs_drs/drs/engine.py#L311)), called at every shutdown by `_start_campaign` ([L320](sgs_drs/drs/engine.py#L320)): if Ore 2 ≤ Y, the next campaign runs the recuperative config (B or D). Y and X per stage: `StageConfig` ([config.py L254](sgs_drs/config.py#L254)). Sweep of X and Y/X: [`pipeline.py`](sgs_drs/pipeline.py) `policy_grid` ([L135](sgs_drs/pipeline.py#L135)) |
| **Stockout-related KPIs** | [`kpi.py`](sgs_drs/kpi.py) `stage_kpis` ([L42](sgs_drs/kpi.py#L42)): tonnage excavated and processed, throughput, NaCN, time in each mode, stockout days and events, share of campaigns with a stockout, recovery and throughput losses. Risk profiles across realizations: [`report.py`](sgs_drs/report.py) `policy_summary` |

## Pipeline

```
synthetic orebody ─► fictitious hard data (300 samples) ─► cell declustering ─► normal scores
                                                                                    │
     variogram model (nugget + 2 spherical, Ref04 Table 3) ─────────────────────────┤
                                                                                    ▼
         SGS, panel by panel: Fisher-Yates path, Simple Kriging, expanding Cholesky factor
                                                                                    │  100 realizations (cached)
                                                                                    ▼
      fixed bench-and-fill sequence + AuEq cutoff ─► parcels (~2 kt, % Ore 1 / Ore 2)
                                                                                    │  one-way link (Ref04 Fig. 12)
                                                                                    ▼
      DRS: mine ─► Ore 1 / Ore 2 stockpiles ─► plant (configs A/B in stage 1, C/D in stage 2)
                                                                                    │  21 (X, Y/X) policies
                                                                                    ▼
                     KPIs ─► risk profiles (P10/P50/P90) ─► tables and figures
```

| Module | What it does |
|---|---|
| `config.py` | All parameters, with sources |
| `grid.py` | 2000 m × 960 m long section, 4 m nodes, 50 panels of 2,400 nodes, 60 levels of 16 m; the vein is a lens inside it |
| `synthetic_geology.py` | The fictitious "truth" (see "Synthetic orebody" below) |
| `hard_data.py` | 300 samples: exploration grid, infill over the worst zone, and drift channel samples that favour sulphide (preferential, so declustering matters) |
| `declustering.py` | Cell declustering over many cell sizes and origin offsets; picks the minimum weighted mean |
| `normal_score.py` | Weighted normal-score transform and back transform |
| `variogram.py` | Anisotropic spherical model with nugget, experimental variograms, exact node covariance lookup table |
| `kriging.py` | Simple Kriging and the sequentially expanding Cholesky factor (maths in the module docstring) |
| `random_utils.py` | Durstenfeld Fisher-Yates shuffle and reproducible seeding |
| `sgs.py` | Panel-by-panel SGS: random panel order and random path inside each panel |
| `mine_plan.py` | Dilution to the 1.2 m minimum mining width and 4 m drifts, the AuEq cutoff, the top-down bench-and-fill sequence (drift first, then stopes retreating to the access), and the parcel builder |
| `drs/engine.py` | DRS of the mine, the two stockpiles and the plant: regular, contingency, mine-surge and shutdown modes, plus the (X, Y) rule |
| `geometry3d.py` | Places the 2D long section in 3D (vein dipping 70°, drillhole collars) for the 3D and cross-section figures |
| `kpi.py` | KPIs per stage |
| `pipeline.py` | Setup, parallel cached SGS, parallel DRS sweep |
| `report.py`, `plots.py` | Tables, validation and figures |

## Synthetic orebody

The hard data are fictitious, as the brief allows. They are sampled from a synthetic narrow vein built to resemble El Peñón (see figures 14 and 15):

- **Vein outline.** In long section the vein is a ragged lens about 1,700 m along strike and 900 m down dip, inside the model rectangle. The SGS covers the whole rectangle (`SGSConfig.simulate_full_rectangle`), and the maps show the vein outline as a dotted line. Only nodes inside the outline are sampled and mined; drifts end at the vein tips.
- **NaCN zoning (Ref04 Fig. 3).** A wavy paleo water table at about 340 m depth, offset by four faults, separates three zones:
  - an oxide zone above it, about 10% high-NaCN ground
  - a 50 m supergene band just below it (cyanicidal chalcocite/covellite), about 82% high-NaCN
  - a deeper primary sulphide zone, about 49% high-NaCN, because chalcopyrite is not cyanicidal while bornite strands and rhodochrosite are

  Zone boundaries are sharp, and high- and low-NaCN strands alternate over about 12 m (median) along a drift.
- **Gold.** It sits in ore shoots plunging 60° in the vein plane, plus short-scale structure and a nugget: mean 4.3 g/t, coefficient of variation 1.3. Au and Ag are deterministic, the same in every realization (Ref04).
- **Vein width.** It pinches and swells (mean about 1.8 m) and thins toward the edges of the lens. Stopes are mined at least 1.2 m wide and drifts at 4 m, so thin vein and drifts are diluted with wall rock.
- **Result.** About 44% of stope blocks and most drift blocks fall below the 2.8 g/t AuEq cutoff. The plan yields about 3.4 Mt of ore, enough for the 1,500-day horizon. Stage 1 feed is about 32% Ore 1 and Stage 2 about 45%.
- **Samples.** Of the 300 samples, 97 are exploration intercepts (holes that miss the vein give none), 72 are infill holes over the highest-NaCN zone, and 131 are drift channel samples on the levels around the oxide/sulphide transition. The naive mean is 2.28 kg/t and the declustered mean 2.22 kg/t, equal to the true mean.

The random fields use an exponential covariance (spectral method), so the textures are rough rather than smooth.

## Key modelling choices

- **Simple Kriging (SK) with context-supported means.** SK needs a known mean. Each geological zone gets its own declustered normal-score mean: the oxide zone, the supergene band and the primary sulphide zone, separated by the interpreted paleo water table. SK then works on residuals from that mean, with the variogram sill rescaled to the residual variance. With one global mean (Ref04 used Ordinary Kriging instead), the faulted supergene band faded away from the data. With zone means it shows as a band in every realization. Set `SGSConfig.zone_means = False` for a single global mean of 0.
- **Variogram.** Exactly Ref04 Table 3. Its two directions (azimuth 0°/dip 35° and azimuth 0°/dip 125°) lie in one vertical north–south plane, which for a north-striking vein is the long section, so the model uses a major axis 35° below strike and a minor axis at 125°. The ranges are only mildly anisotropic (150 × 90 m), so the texture inside each zone is roundish; the vein's shape shows in the 3D, cross-section and level-plan views.
- **Expanding Cholesky.** Each panel has one Cholesky factor L of its covariance matrix. When a node is simulated, it joins the conditioning data by appending one row to L, namely the vector y = L⁻¹k that was already computed for kriging. The factor is never recomputed. The SK mean is yᵀv and the variance is C(0) − yᵀy. A panel costs O(P³/6), with P ≈ 2,600 (2,400 nodes plus up to 64 hard data plus up to 160 border nodes from neighbouring panels).
- **Neighbourhood.** Hard data within a 150 m search radius of the panel (at most 64), plus already-simulated nodes in a 12 m border strip of neighbouring panels, so panels join without seams.
- **Ore types.** A block is Ore 1 (sulphide, high NaCN) if its simulated NaCN is at least 2.4 kg/t, otherwise Ore 2 (oxide, the critical ore).
- **DRS.**
  - One 1,500-day run per realization and policy. Stage 1 (configs A/B, Ref04 Table 4) lasts until day 780; Stage 2 (configs C/D, Table 5) follows.
  - Campaigns last 29 days, followed by a 1-day shutdown. At each shutdown, the recuperative configuration is chosen if Ore 2 ≤ Y.
  - A mine surge is capped at 2× the mill rate, and the stockpile pad holds at most 2X. When a surge fills the pad, the blend can't be held, and the plant falls back to a single-ore contingency feed.
  - Contingency time is reported by the ore that ran out. An Ore 2 stockout means an all-sulphide feed at 3.2 kg/t (the critical event); an Ore 1 stockout means an all-oxide feed at 1.6 kg/t.
- **NaCN KPI.** The headline value uses the mode averages from Ref04 Tables 4-5. A second value uses the simulated NaCN of the blocks actually fed (with mixed-pile composition).
- **Cost of a stockout.** Reported as days and events, the share of campaigns with a critical stockout, lost throughput (t and USD), and metal lost to lower contingency recovery (USD).

## Reproducibility

Every random draw comes from `numpy.random.SeedSequence` keys (master seed, realization, panel). Realization *i* is therefore always the same, regardless of how many realizations are run or how many workers are used.
