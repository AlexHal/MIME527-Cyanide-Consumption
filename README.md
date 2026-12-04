# MIME527-Cyanide-Consumption

MIME 527 term project (Fall 2026). Sequential Gaussian Simulation (SGS) is integrated into a Discrete Rate Simulation (DRS) to control cyanide (NaCN) consumption in a narrow-vein Au-Ag mine. The project follows Órdenes et al. (2026), *Applied Earth Science* (`Ref04_...pdf`), in an El Peñón-like setting.

- Brief and rubric: `2026 - Term Project - Description and Rubric.pdf`
- Parameter values and their sources: `MIME527_SGS-DRS_parameters.xlsx`, mirrored in [`sgs_drs/config.py`](sgs_drs/config.py)
- Results for the report: [`RESULTS.md`](RESULTS.md) and the figures and tables in [`results/`](results/)
- `Mining-Project/` is the earlier stockpile DRS, kept for reference only

## Quick start

Works on Windows, Linux and macOS with Python 3.11 or newer.

```bash
pip install -r requirements.txt
python -m sgs_drs full                # final run: 100 realizations, about 50 min on 13 cores the first time, then cached
python -m sgs_drs demo                # 3 realizations, about 2 min; use this for the live demo
python -m sgs_drs single --yx 0.75    # one realization and one policy; prints every KPI
python -m sgs_drs optimize            # Bayesian optimisation of Y/X per stage (about 5 min)
python -m sgs_drs benchmark           # expanding Cholesky vs. refactorising at every step (about 2 min)
python -m pytest tests                # 36 tests
```

How to read the result tables: [`results/HOW_TO_READ_RESULTS.md`](results/HOW_TO_READ_RESULTS.md).

Outputs go to `output/<command>/`. The SGS realizations are cached in `output/`, so later runs only redo the DRS (about 2 min). The cache file name is a fingerprint of the settings, so changing the geology, data, variogram or SGS settings starts a fresh simulation.

---

## How the system works (no mining background needed)

### The vein

A narrow vein is a thin, flat sheet of ore cutting through barren rock. Picture a playing card pushed into the ground at a steep angle. Here the card is:

- about 1,700 m long (along strike), 900 m tall (down dip) and about 1.8 m thick
- dipping 70° from horizontal
- gently wavy, so any slice through it (a level plan or a cross-section) shows a winding, snake-like line

Because the card is so thin, the standard simplification (Ref04) is to "unroll" it and work in its plane, the **long section**. All of the geostatistics happens on that 2D sheet, with x along strike and z as depth. The 3D position of the vein is only needed for the drillhole and cross-section figures.

In long section the vein outline is a ragged lens inside a 2,000 m × 960 m model rectangle. The SGS covers the whole rectangle, and the maps show the vein outline as a dotted line. Only the area inside the outline is sampled and mined.

### What we simulate: cyanide consumption

Every tonne of ore needs some NaCN (kg/t) to dissolve its gold and silver. Oxidised ore needs little (about 1.6 kg/t). Copper-sulphide ore needs a lot (about 3.2 kg/t), because copper minerals also consume cyanide.

At El Peñón the two are split by an old (paleo) water table:

| Zone | Position | High-NaCN ground |
|---|---|---|
| Oxide zone | above the paleo water table (about 340 m deep, offset by 4 faults) | about 10% |
| Supergene band | the first 50 m below the water table (chalcocite, covellite) | about 85% |
| Primary sulphide zone | deeper (chalcopyrite, which is not cyanicidal, mixed with bornite and rhodochrosite, which are) | about 49% |

The SGS produces 100 equally likely maps of NaCN consumption on the vein. Each block is then classed as:

- **Ore 1** (high NaCN, "sulphide"): simulated NaCN ≥ 2.4 kg/t
- **Ore 2** (low NaCN, "oxide"): below 2.4 kg/t. This is the **critical ore**, because it is what keeps the cyanide dose down.

### How the vein is mined

Bench-and-fill (Ref04 Fig. 14). The sequence is fixed in advance and the same for every realization:

1. Levels are mined from the top down, one every 16 m.
2. On each level, a 4 × 4 m tunnel (drift) is driven from the ramp at mid-strike out to both tips of the vein.
3. The 16 m of vein above the drift is then blasted in 20 m slices (stopes), retreating from the tips back to the ramp.

Gold grades are fixed, the same in every realization. A block is mined only if its gold-equivalent grade, after dilution, is at least 2.8 g/t AuEq. Thin vein is mined at least 1.2 m wide, and drifts are always 4 m wide, so both mix in barren wall rock. About 44% of the vein stays in the ground as sub-grade.

The mined ore is grouped into **parcels** of about 2,000 t. For each parcel the SGS realization says how much is Ore 1 and how much is Ore 2. The parcels go to the DRS one at a time, in mining order.

### Stockpiles and plant configurations (the DRS)

Ore goes onto two stockpiles, Ore 1 and Ore 2. The plant draws a fixed blend from them. The blend and throughput depend on the plant configuration (Ref04 Tables 4 and 5):

| Stage | Configuration | Role | Mill t/d | Sulphide (Ore 1) in feed | NaCN kg/t |
|---|---|---|---|---|---|
| 1 (days 0–780) | **A** | productive | 2,000 | 20% | 1.9 |
| 1 | **B** | recuperative | 1,700 | 45% | 2.3 |
| 2 (days 780–1,500) | **C** | productive | 2,750 | 40% | 2.3 |
| 2 | **D** | recuperative | 2,340 | 55% | 2.5 |

- **Productive** (A, C) processes more ore but uses mostly Ore 2, so the Ore 2 pile slowly empties.
- **Recuperative** (B, D) processes less ore and leans on Ore 1, so the Ore 2 pile can refill.
- Stage 2 is the deeper, higher-throughput part of the mine life. C and D are the paper's Stage 2 versions of A and B.

**The operating policy (X, Y).** The plant runs 29-day campaigns separated by 1-day shutdowns. At every shutdown it picks the configuration for the next campaign:

- if the Ore 2 pile is at or below **Y** → recuperative (B or D)
- otherwise → productive (A or C)

**X** is the target size of the two piles combined. A and B (and C and D) therefore alternate throughout each stage, driven by the stockpile levels. Y = 0 means "never recuperative" and Y = X means "always recuperative". The study tests Y/X = 0, 10, 25, 50, 75, 90 and 100%, for X = 4/5/6 kt in Stage 1 and 6/8/10 kt in Stage 2.

### Normal running: the total stays at X

In normal running the mine digs exactly as fast as the plant processes, so the combined pile stays at X. Only the split between Ore 1 and Ore 2 moves, following the geology of the parcels being mined. These are the flat stretches at 5 kt and 8 kt in the stockpile trace (`12_trace.png`).

### When a pile runs out: contingency and mine surge

Each configuration has one **likely** stockout and one **unlikely** one (Ref04, p. 13).

**Likely stockout → contingency.** The plant cannot keep its blend and runs on the single ore it has left, at reduced throughput:

| Configuration | Likely stockout | Contingency feed |
|---|---|---|
| A, C | Ore 2 runs out | all sulphide: 1,300 / 1,790 t/d at 3.2 kg/t. This is the cyanide spike the study tries to avoid, and is reported as **Ore 2 stockout**. |
| B, D | Ore 1 runs out | all oxide: 850 / 1,170 t/d at 1.6 kg/t |

The plant re-checks every day and returns to its normal blend as soon as it can.

**Unlikely stockout → mine surge.** This is why the total is sometimes above X:

1. Example: in config A the feed needs 20% sulphide, but the mine is in oxide-rich ground, so the sulphide pile empties.
2. To keep the 20% blend, the mine digs faster, up to 2× the mill rate, until it brings out enough sulphide.
3. The extra oxide dug along the way has nowhere to go but the stockpile, so the total climbs above X.
4. Once sulphide-rich ore returns, the mine slows below the mill rate and the total drains back to X.

Ref04 describes the same behaviour: the stockpile "temporarily exceeds the target level X, but soon returns to that level". The paper reports 3–24% of the time in mine surging. Our model reports surge time as a KPI so it can be compared with that range.

**Pad capacity.** The stockpile pad holds at most 2X. If a surge fills it, the mine cannot keep the blend any longer, and the plant falls back to the contingency feed of the ore that is still available. That is why the spikes in the trace have flat tops at 10 kt and 16 kt. The pad size is a design decision: `DRSConfig.stockpile_capacity_factor` in [`config.py`](sgs_drs/config.py).

### What the KPIs mean

Per stage, for every realization and policy ([`kpi.py`](sgs_drs/kpi.py)):

| KPI | Meaning |
|---|---|
| Tonnage excavated / processed | ore plus development waste dug; ore fed to the plant |
| Throughput (t/d) | ore processed over all days, including shutdowns (as in Ref04) |
| NaCN (kg/t) | headline value from the mode averages in Ref04 Tables 4–5; a second value uses the simulated NaCN of the blocks actually fed |
| NaCN cost (USD M/yr) | at USD 2,500/t NaCN (Ref04) |
| Ore 2 stockout days, events, P(campaign) | how long, how often, and in what share of campaigns the critical ore ran out |
| Time in each mode | productive / recuperative × regular / surge, Ore 2 and Ore 1 stockouts, shutdown |
| Metal lost to recovery | contingency feed recovers less Ag and Au (Ref04 Table 1) |
| Revenue deferred by lower throughput | ore not processed below the productive rate, valued at the recovered metal price |

Results are summarised across the 100 realizations as P10/P50/P90 and mean, the risk profile of each policy.

---

## How to read the figures

All figures are in `output/full/figures/`, with copies in `results/figures/`.

**Geostatistics**

| Figure | What it shows |
|---|---|
| `01_hard_data.png` | The 300 fictitious samples on the vein long section: exploration drill intercepts (circles), infill holes over the worst zone (squares), and channel samples along 4 drifts (triangles). The grey area is the vein, dashed lines are SGS panels. |
| `02_declustering.png` | Declustered mean vs. cell size. Sampling is denser in high-NaCN ground, so the cell size with the lowest mean is chosen. |
| `03_histograms.png` | Raw vs. declustered histogram, and the normal scores that the SGS works with. |
| `04_variograms.png` | Experimental variograms of the samples in the major (35°) and minor (125°) directions, against the Ref04 Table 3 model. |
| `05_sgs_maps.png` | Two SGS realizations, the E-type (average) map and the probability of Ore 1, with the hard data (white dots) and the vein outline (dotted). |
| `05b_truth_vs_realizations.png` | The synthetic truth next to three realizations. This comparison is only possible because the data are fictitious. |
| `06_histogram_reproduction.png` | The realizations reproduce the declustered data distribution. |
| `16_sgs_uncertainty.png` | P10/P50/P90 maps and the P90−P10 spread. Uncertainty is low near the samples and high far from them. |

**The vein in 3D: figures 17–19**

| Figure | How to read it |
|---|---|
| `17_drillholes_3d.png` | The coloured sheet is the vein (the "card"), coloured by NaCN from one realization. Grey lines are drillholes, from surface and from one underground drill station, ending where they hit the vein. Orange lines are the sampled drifts. Panel (b) turns the scene to look along the vein, so it appears edge-on as a thin tilted sheet. |
| `18_cross_section.png` | A vertical slice across the vein, as if cut with a knife. The vein is the thick tilted line (70°), coloured by simulated NaCN. Also shown: the ground surface (black line at the top), the drillholes and samples, a level tunnel every 16 m (squares), and the paleo water table (blue dashed). |
| `19_sgs_views.png` | One realization seen three ways. (a) The vein face-on (long section), where the SGS is computed; the ellipses are the Table 3 ranges, lines A and B mark the cross-sections and L1–L3 the level plans. (b, c) Cross-sections where the vein is a tilted line. (d–f) Views from above at three depths where the vein is a winding line along strike (the wiggle is exaggerated); the colour is the NaCN a miner meets walking along that level. |

**Grades and mine plan**

| Figure | What it shows |
|---|---|
| `14_grade_model.png` | (a) Au grade with ore shoots plunging 60°; (b) vein width; (c) which blocks are mined or left in place; (d) the three NaCN zones and the paleo water table. |
| `15_grade_tonnage.png` | Tonnes and grade above each cutoff; the project uses 2.8 g/t AuEq. |
| `07_feed_profile.png` | Ore 1 share and NaCN of the ore in mining order, with P10–P90 bands. The dashed lines are the blends that configs A–D need. |

**DRS results**

| Figure | What it shows |
|---|---|
| `08_stage1_kpis.png`, `08_stage2_kpis.png` | Throughput, NaCN, Ore 2 stockout time and the share of campaigns with a stockout vs. Y/X, for each X (line = P50, band = P10–P90). |
| `09_tradeoff.png` | Throughput against days of Ore 2 stockout, one point per Y/X: the trade-off the brief asks for. |
| `10_costs.png` | NaCN cost, metal lost to recovery and revenue deferred, vs. Y/X. |
| `11_mode_shares.png` | Share of time in each mode, vs. Y/X. |
| `00_drs_execution_graph.png` | How the DRS engine runs: call flow by file, and the operating modes with the events that switch them. |
| `12_trace.png` | Stockpile levels and operating mode over 1,500 days for one realization. |
| `12b_modes_plot.png`, `12c_ore_level_plot.png` | The same run in the original Mining-Project output format: stair-step modes plot and ore level plot. |
| `21_optimization.png` | Bayesian optimisation of Y/X per stage: DRS evaluations, the Gaussian-process surrogate, and the share of campaigns with an Ore 2 stockout against the tolerated 25%. |
| `22_cholesky_benchmark.png` | Run time of one sequential SGS pass with the expanding Cholesky factor vs. refactorising the covariance matrix at every node (same points, same random numbers, identical values). At 2,600 points (one panel): 3.6 s vs. about 430 s. |
| `20_mining_progress.png` | How the DRS mines the vein in one run. (a) The day each block was mined: levels go from the top down, grey blocks are left in place, and the bottom is not reached in 1,500 days. (b–e) Snapshots at days 180, 540, 900 and 1,260 showing the ore mined so far, coloured Ore 1 / Ore 2. (f) The order inside one level: the drift is driven out from the ramp, then the stopes retreat back toward it. |
| `13_convergence.png` | Running mean and 95% confidence interval vs. number of realizations. |

---

## Where each brief requirement is implemented

Line numbers are current as of this README. All paths are inside `sgs_drs/`.

### 1. Two-dimensional SGS integrated into a DRS

| Requirement | Where |
|---|---|
| **2D SGS**, panel by panel on the vein long section | [`sgs.py`](sgs_drs/sgs.py): `simulate_realization` ([L144](sgs_drs/sgs.py#L144)) loops over panels; `simulate_panel` ([L100](sgs_drs/sgs.py#L100)) does one panel. Grid and panels: [`grid.py`](sgs_drs/grid.py) |
| **Integration into the DRS** (SGS → parcels → DRS, one-way as in Ref04 Fig. 12) | [`pipeline.py`](sgs_drs/pipeline.py): `run_sgs` ([L115](sgs_drs/pipeline.py#L115)) simulates and caches; `parcels_for` ([L145](sgs_drs/pipeline.py#L145)) turns a realization into parcels via [`mine_plan.py`](sgs_drs/mine_plan.py) `build_mining_sequence` ([L82](sgs_drs/mine_plan.py#L82)) and `build_parcels` ([L148](sgs_drs/mine_plan.py#L148)); `run_experiment` runs the DRS on every realization. The DRS loads each parcel in [`drs/parcels.py`](sgs_drs/drs/parcels.py#L20) `load_parcel`, and the parcel's Ore 1 share sets the stockpile inflow rates in [`drs/get_rate.py`](sgs_drs/drs/get_rate.py#L18) `compute_rates` |
| **Fisher-Yates shuffling** | [`random_utils.py`](sgs_drs/random_utils.py) `fisher_yates_shuffle` ([L17](sgs_drs/random_utils.py#L17)), a hand-written Durstenfeld version. Used in [`sgs.py`](sgs_drs/sgs.py) for the random path through each panel, the random panel order and the border-node subset |
| **Simple Kriging** with context-supported means and neighbourhood parameters | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK.next_estimate` ([L128](sgs_drs/kriging.py#L128)): SK mean and variance at the next node; equations in the module docstring. Zone means: [`sgs.py`](sgs_drs/sgs.py) `zone_sk_means` ([L76](sgs_drs/sgs.py#L76)), applied in [`pipeline.py`](sgs_drs/pipeline.py) `build_setup` ([L49](sgs_drs/pipeline.py#L49)). Neighbourhood (150 m search radius, up to 64 hard data, 12 m border strip): `SGSConfig` ([config.py L195](sgs_drs/config.py#L195)), applied in `simulate_panel`. Reference direct solver: `simple_kriging` ([L85](sgs_drs/kriging.py#L85)) |
| **Spherical variogram with nugget** | [`variogram.py`](sgs_drs/variogram.py) `VariogramModel` ([L48](sgs_drs/variogram.py#L48)) and `_spherical` ([L33](sgs_drs/variogram.py#L33)): nugget plus 2 anisotropic spherical structures. Parameters from Ref04 Table 3 in `VariogramConfig` ([config.py L172](sgs_drs/config.py#L172)). Residual variogram for zone means: `scaled_variogram` ([L38](sgs_drs/variogram.py#L38)). Exact covariance lookup for grid nodes: `NodeCovarianceTable` ([L84](sgs_drs/variogram.py#L84)) |
| **Sequentially expanding Cholesky factors** | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK._append` ([L134](sgs_drs/kriging.py#L134)): appends one row to L per simulated node, never refactorising; derivation in the module docstring. Row-by-row reference: `cholesky_by_row_appending` ([L68](sgs_drs/kriging.py#L68)). Checked in [`tests/test_geostats.py`](tests/test_geostats.py) (`test_expanding_factor_equals_full_cholesky`, `test_expanding_sk_matches_direct_sk`, `test_expanding_cholesky_matches_refactorising`). Efficiency measured in [`benchmark.py`](sgs_drs/benchmark.py) (`python -m sgs_drs benchmark`, figure `22_cholesky_benchmark.png`): about 120× faster than refactorising for one 2,600-point panel |

### 2. Fictitious hard data, declustering and variogram

| Requirement | Where |
|---|---|
| **Fictitious sample points** from a random number generation scheme | [`synthetic_geology.py`](sgs_drs/synthetic_geology.py) `build_true_orebody` ([L122](sgs_drs/synthetic_geology.py#L122)) builds the seeded synthetic vein, with its outline from `vein_outline` ([L63](sgs_drs/synthetic_geology.py#L63)); [`hard_data.py`](sgs_drs/hard_data.py) `generate_hard_data` ([L60](sgs_drs/hard_data.py#L60)) samples it with three campaigns (exploration, infill, drift). Seeding: [`random_utils.py`](sgs_drs/random_utils.py) `make_rng` ([L8](sgs_drs/random_utils.py#L8)). Settings: `HardDataConfig` ([config.py L121](sgs_drs/config.py#L121)). Output: `hard_data.csv`, figure `01_hard_data.png` |
| **Cell-weighted declustering** | [`declustering.py`](sgs_drs/declustering.py) `cell_weights` ([L22](sgs_drs/declustering.py#L22)) and `decluster` ([L50](sgs_drs/declustering.py#L50)): scans cell sizes and origin offsets and picks the minimum weighted mean. The weights feed the normal-score transform in [`normal_score.py`](sgs_drs/normal_score.py) `NormalScoreTransform` ([L18](sgs_drs/normal_score.py#L18)) and the zone means. Settings: `DeclusterConfig` ([config.py L147](sgs_drs/config.py#L147)). Figures `02_declustering.png`, `03_histograms.png` |
| **Spherical variogram with nugget**, checked against the data | Model as in section 1. Experimental variograms of the normal-score data: [`variogram.py`](sgs_drs/variogram.py) `experimental_variogram` ([L104](sgs_drs/variogram.py#L104)), figure `04_variograms.png`. Reproduction by the realizations: [`report.py`](sgs_drs/report.py) `sgs_validation` ([L68](sgs_drs/report.py#L68)), in `validation.json` |

### 3. Dynamic stockpile variables and the recuperative mode

| Requirement | Where |
|---|---|
| **Two ore stockpile levels** as DRS state variables | [`drs/drs_simulator.py`](sgs_drs/drs/drs_simulator.py#L53) `MiningSystemDRS`: `self.piles[0]` is Ore 1 and `self.piles[1]` is Ore 2 (critical). Rates: [`drs/state.py`](sgs_drs/drs/state.py#L32) `Rates.pile_rate`; linear advance between events: [`drs/simulation_advancement.py`](sgs_drs/drs/simulation_advancement.py#L21) `advance`; next threshold crossing: [`drs/threshold_characterization.py`](sgs_drs/drs/threshold_characterization.py#L59) `next_event` |
| **Buffer the plant from geological uncertainty** | In regular mode the mine runs at the mill rate, so the total stays at X while the Ore 1/Ore 2 split follows the SGS parcels ([`drs/get_rate.py`](sgs_drs/drs/get_rate.py#L18)). Mine surges and the 2X pad capacity handle the unlikely stockout ([`drs/assignment_execution.py`](sgs_drs/drs/assignment_execution.py#L35) `handle_event`) |
| **Control of the feed blend** | Each configuration fixes the blend and throughput (Ref04 Tables 4–5): `OperatingConfiguration`, `default_stage1` and `default_stage2` in [`config.py`](sgs_drs/config.py); applied in `_rates` |
| **Critical ore below a policy threshold triggers the recuperative mode** | [`drs/rate_configuration.py`](sgs_drs/drs/rate_configuration.py#L37) `policy_says_recuperative`, called at every shutdown by [`drs/assignment_execution.py`](sgs_drs/drs/assignment_execution.py#L23) `start_campaign`: if Ore 2 ≤ Y, the next campaign runs B or D. X and Y per stage: `StageConfig` ([config.py L260](sgs_drs/config.py#L260)). Sweep of X and Y/X: [`pipeline.py`](sgs_drs/pipeline.py) `policy_grid` |
| **Stockout-related KPIs** | [`kpi.py`](sgs_drs/kpi.py) `stage_kpis` ([L49](sgs_drs/kpi.py#L49)). Risk profiles across realizations: [`report.py`](sgs_drs/report.py) `policy_summary` ([L13](sgs_drs/report.py#L13)) |

---

## The DRS engine (`sgs_drs/drs/`)

The engine is split like Mining-Project, one file per job:

| File | Job | Mining-Project parallel |
|---|---|---|
| [`drs_simulator.py`](sgs_drs/drs/drs_simulator.py) | `MiningSystemDRS`: holds the state and runs the main loop | `DRS_Simulator.py` |
| [`state.py`](sgs_drs/drs/state.py) | constants, `Rates`, `StageTotals`, `DRSResult` | `init_data.py` |
| [`initialization.py`](sgs_drs/drs/initialization.py) | fill the piles to X, choose the first configuration | `initialization.py` |
| [`parcels.py`](sgs_drs/drs/parcels.py) | load the next SGS parcel | assignment sequences 4–6 |
| [`get_rate.py`](sgs_drs/drs/get_rate.py) | mill, mine and feed rates of the current mode | `get_rate.py` |
| [`threshold_characterization.py`](sgs_drs/drs/threshold_characterization.py) | earliest threshold crossing | `threshold_characterization.py` |
| [`simulation_advancement.py`](sgs_drs/drs/simulation_advancement.py) | move every level by rate × Δt | `simulation_advancement.py` |
| [`assignment_execution.py`](sgs_drs/drs/assignment_execution.py) | action for each event, start of a campaign | `assignment_execution.py` |
| [`rate_configuration.py`](sgs_drs/drs/rate_configuration.py) | mode switches and the (X, Y) rule | `rate_configuration.py` |

**Execution graph.** `results/figures/00_drs_execution_graph.png` shows (a) the call flow of one run and (b) the operating modes and the events that switch them. The same flow as a diagram:

```mermaid
flowchart TD
    P["SGS realization → parcels<br/>pipeline.parcels_for · mine_plan.build_parcels"] --> S["MiningSystemDRS(parcels, X, Y)<br/>drs_simulator.py"]
    S --> I["initialize: fill piles to X, choose A or B<br/>initialization.py · rate_configuration.py"]
    I --> R
    subgraph LOOP ["main loop: drs_simulator.run, one pass per event"]
        R["1. compute_rates<br/>get_rate.py"] --> N["2. next_event: earliest threshold crossing<br/>threshold_characterization.py"]
        N --> A["3. advance by Δt<br/>simulation_advancement.py"]
        A --> H["4. handle_event<br/>assignment_execution.py · parcels.py · rate_configuration.py"]
        H -->|next event| R
    end
    H -->|horizon or plan exhausted| O["DRSResult → kpi.run_kpis → risk profiles"]
```

```mermaid
stateDiagram-v2
    Regular --> Shutdown: campaign timer (29 d, from any mode)
    Shutdown --> Regular: end of shutdown, apply (X, Y) rule
    Regular --> Ore2Stockout: A/C, Ore 2 empty
    Regular --> Ore1Stockout: B/D, Ore 1 empty
    Regular --> MineSurge: A/C Ore 1 empty, or B/D Ore 2 empty
    MineSurge --> Regular: total back to X, or other pile empty
    MineSurge --> Ore2Stockout: pad full (2X), sulphide left
    MineSurge --> Ore1Stockout: pad full (2X), oxide left
    Ore2Stockout --> Regular: 1-day re-check, or Ore 1 empty
    Ore1Stockout --> Regular: 1-day re-check, or Ore 2 empty
```

---

## Pipeline and modules

```
synthetic vein ─► 300 fictitious samples ─► cell declustering ─► normal scores ─► zone means
                                                                                     │
          variogram: nugget + 2 spherical (Ref04 Table 3) ───────────────────────────┤
                                                                                     ▼
          SGS, panel by panel: Fisher-Yates path, Simple Kriging, expanding Cholesky factor
                                                                                     │  100 realizations (cached)
                                                                                     ▼
          bench-and-fill sequence + dilution + AuEq cutoff ─► parcels (~2 kt, Ore 1 / Ore 2 split)
                                                                                     │  one-way link (Ref04 Fig. 12)
                                                                                     ▼
          DRS: mine ─► Ore 1 / Ore 2 stockpiles ─► plant (A/B in stage 1, C/D in stage 2)
                                                                                     │  21 (X, Y/X) policies
                                                                                     ▼
                         KPIs ─► risk profiles (P10/P50/P90) ─► tables and figures
```

| Module | What it does |
|---|---|
| `config.py` | All parameters, with sources |
| `grid.py` | 2,000 m × 960 m long section, 4 m nodes, 50 panels of 2,400 nodes, 60 levels of 16 m |
| `synthetic_geology.py` | The fictitious "truth": vein outline, NaCN zones, Au/Ag grades, vein width |
| `hard_data.py` | 300 samples: exploration grid, infill over the worst zone, drift channel samples (preferentially in high-NaCN ground) |
| `declustering.py` | Cell declustering over many cell sizes and origin offsets |
| `normal_score.py` | Weighted normal-score transform and back transform |
| `variogram.py` | Spherical model with nugget and anisotropy, experimental variograms, covariance lookup table |
| `kriging.py` | Simple Kriging and the sequentially expanding Cholesky factor |
| `benchmark.py` | Timing of the expanding Cholesky factor against refactorising at every step |
| `random_utils.py` | Fisher-Yates shuffle and reproducible seeding |
| `sgs.py` | Panel-by-panel SGS with zone means |
| `mine_plan.py` | Dilution, cutoff, bench-and-fill sequence and parcels |
| `drs/` | The DRS engine, one file per job (see "The DRS engine" below) |
| `kpi.py` | KPIs per stage |
| `geometry3d.py` | Places the vein and drillholes in 3D, for figures only |
| `pipeline.py` | Setup, parallel cached SGS, parallel DRS sweep |
| `optimize.py` | Bayesian optimisation of Y/X |
| `report.py`, `plots.py` | Tables, validation and figures |
| `__main__.py` | Command line (`demo`, `full`, `single`) |

---

## Modelling choices and assumptions

**Geostatistics**

- **Fictitious data.** The hard data are sampled from a synthetic vein built to resemble El Peñón, as the brief allows. Gold sits in ore shoots plunging 60° (mean 4.3 g/t, CV 1.3). The vein width pinches and swells around 1.8 m and thins toward the edges. Random fields use an exponential covariance (spectral method). The samples are 97 exploration intercepts (holes that miss the vein give none), 72 infill holes and 131 drift channel samples on the levels around the oxide/sulphide transition.
- **Simple Kriging with context-supported means.** Each zone (oxide, supergene, primary) gets its own declustered normal-score mean, with the boundaries taken from the interpreted paleo water table. SK works on residuals from that mean, with the variogram sill rescaled to the residual variance. With one global mean the supergene band faded away from the samples; with zone means it shows as a faulted band in every realization. Ref04 used Ordinary Kriging; the brief requires SK. Set `SGSConfig.zone_means = False` for one global mean.
- **Variogram.** Exactly Ref04 Table 3: nugget 0.15; spherical 0.31 with ranges 25/60 m; spherical 0.54 with ranges 150/90 m. Its two directions (azimuth 0°/dip 35° and azimuth 0°/dip 125°) lie in one north–south vertical plane, which for a north-striking vein is the long section. The model therefore uses a major axis 35° below strike and a minor axis at 125°. The anisotropy is mild, so the texture inside each zone is roundish.
- **Expanding Cholesky.** Each panel keeps one Cholesky factor L. When a node is simulated it joins the conditioning data by appending one row to L, namely the vector y = L⁻¹k already computed for kriging. The SK mean is yᵀv and the variance C(0) − yᵀy. A panel costs O(P³/6) with P ≈ 2,600, instead of refactorising at every node.
- **Neighbourhood.** Hard data within 150 m of the panel (at most 64), plus already-simulated nodes in a 12 m border strip of neighbouring panels, so panels join without seams.

**Mining and DRS**

- **2D and fixed sequence.** Justified for narrow-vein bench-and-fill: the vein dictates where mining goes, so feed variability is handled by stockpiling and blending, not by changing the sequence (Ref04). The SGS → DRS link is one-way.
- **Gold grades** are deterministic, the same in every realization (Ref04). Only NaCN consumption is simulated.
- **Dilution** is assumed to take the NaCN class of the vein it surrounds.
- **Mode averages.** NaCN per mode comes from Ref04 Tables 4–5 (monthly averages). Ref04 notes that ignoring hourly variability may understate NaCN by 5–10%.
- **Surge cap.** A mine surge is capped at 2× the mill rate and the pad at 2X; Ref04 lets the mine surge "to whatever level ensures regular downstream processing".
- **Economic values** are assumptions, set in `EconomicsConfig`: Au USD 2,500/oz, Ag USD 30/oz; recoveries from Ref04 Table 1.

**Other modelling choices**

- **Ore types.** A block is Ore 1 (sulphide, high NaCN) when its simulated NaCN is ≥ 2.4 kg/t, otherwise Ore 2 (oxide, the critical ore). 2.4 kg/t is roughly the midpoint of the Ref04 oxide and sulphide means (1.61 and 3.22).
- **SGS over the full rectangle.** The whole 2000 × 960 m model is simulated so the maps show context around the vein; only nodes inside the vein outline are sampled or mined.
- **Two separate stockpiles, each blended inside.** Ore 1 and Ore 2 are always kept on separate piles; the plant takes from each at the rates of the current configuration. Inside one pile the parcels are not tracked one by one (first in, first out): the ore drawn from the Ore 1 pile has the average NaCN and Au/Ag of the Ore 1 pile, and likewise for Ore 2. The DRS itself only needs the tonnes on each pile, so this assumption affects only the block-based NaCN KPI (`nacn_block_kgpt`) and the recovered gold and silver, not throughput, stockouts or the headline NaCN KPI.
- **Deterministic DRS.** One DRS run per SGS realization (the xlsx baseline: 1 replica). All the randomness is geological (SGS path and node values). There is no random downtime or mining-rate variability, so the risk profiles show geological risk only.
- **Lost throughput** is counted against the productive regular rate of the stage (A: 2,000 t/d, C: 2,750 t/d) and valued at the average revenue per tonne milled. **Recovery loss** is counted only on single-ore contingency days, using the Ref04 Table 1 recoveries.
- **Stage switch.** Stage 2 starts at the first shutdown after day 780 (start of period 27); the stockpiles are then topped up to the Stage 2 target X.

### Where every parameter comes from

All parameters are in [`sgs_drs/config.py`](sgs_drs/config.py). **Source** is one of: *Ref04* (Órdenes et al. 2026), *xlsx* (`MIME527_SGS-DRS_parameters.xlsx`, which cites the literature it took each value from), *NI 43-101* (El Peñón technical report, 2024), or *Assumption* (chosen by the group; the reason is given). The synthetic-orebody assumptions only shape the fictitious "true" vein that the hard data are drawn from. The SGS never sees them: it only uses the ~300 samples and the Ref04 Table 3 variogram.

**Grid**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Node spacing | 4 m | Ref04, xlsx | Ref04 re-blocks to 4 m; matches the 4 × 4 m drifts |
| Model extent | 2000 × 960 m (500 × 240 nodes) | Assumption | Large enough for a vein of about 3.4 Mt over 1,500 days |
| Panel size | 50 × 48 = 2,400 nodes | xlsx (2,000–3,000) | Computational limit of one dense Cholesky factor |
| Level spacing | 16 m | NI 43-101, xlsx | El Peñón level interval and stope height |

**Synthetic orebody (fictitious truth)**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Random seed | 20261201 | Assumption | Any fixed number; makes the orebody reproducible |
| Vein outline: centre, half-length, half-height | (1000, 490) m, 860 m, 450 m | Assumption | A lens about 1.7 km along strike and 900 m down dip, typical of an El Peñón vein |
| Outline shape exponent, roughness, taper | 2.5, 0.07, 15% | Assumption | Lens with a ragged edge that thins to zero at its tips |
| Paleo water table depth, wave amplitude, wave length | 340 m, 20 m, 520 m | Assumption | Places the oxide/sulphide transition about a third of the way down, with a gentle undulation (Ref04 Fig. 3 shows a wavy, faulted boundary). With the fault throws added, the water table lies between 325 and 415 m depth |
| Faults (position along strike, throw) | (300 m, +45), (700 m, −40), (1120 m, +50), (1420 m, −30) | Assumption | Ref04 describes the water table as fault-offset but gives no positions. Four faults with 30–50 m throws make the boundary step up and down, so a drift can cross from oxide to sulphide within metres |
| Supergene band thickness | 50 m | Assumption | A distinct, strongly cyanicidal band just below the water table (Ref04 Fig. 3) |
| Zone boundary width | 4 m | Assumption | Sharp boundaries, one node wide, as described at El Peñón |
| Share of Ore 1 ground: oxide / supergene / primary zone | 0.10 / 0.85 / 0.48 | Assumption, guided by Ref04 | Oxide is mostly low NaCN with a few sulphide relics; the supergene band (chalcocite, covellite) is strongly cyanicidal; the primary zone is mixed (chalcopyrite is not cyanicidal, bornite and rhodochrosite are) |
| High-NaCN patch range | 70 m | Assumption | Patches of tens of metres, about one stope block |
| Patch anisotropy angle | 35° | Ref04 Table 3 | Same major direction as the variogram |
| Patch anisotropy ratio | 0.5 | Assumption | Patches twice as long along the major axis |
| NaCN by ore type: oxide / sulphide mean, SD, min, max | 1.61 / 3.22, 0.84 / 1.08, 0.064–3.49 / 0.63–5.61 kg/t | Ref04 Table 2, xlsx | Measured roll-test statistics |
| NaCN correlation range within a facies, spatial share | 50 m, 75% | Assumption | Values vary smoothly inside a patch, with 25% short-scale noise |
| Au: log-mean, log-SD | 0.97 (median 2.6 g/t), 1.0 (CV about 1.3) | Assumption | Skewed narrow-vein gold grades that give an average mined grade near 6 g/t after the cutoff |
| Ore shoots: ranges, plunge, variance share | 160 / 35 m, 60°, 65% | Assumption | Gold concentrated in plunging ore shoots, as in most narrow epithermal veins |
| Short-scale grade range, nugget share | 15 m, 15% | Assumption | Grade variability at the stope scale |
| Ag/Au ratio | 22 | Ref04 Table 1 (about 20–30) | Silver follows gold |
| Vein width: mean, log-SD, min–max, range | 2.0 m, 0.35, 0.2–4.0 m, 40 m | Mean: xlsx; rest: Assumption | The vein pinches and swells; it can pinch below the mining width |

**Hard data**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Number of samples | 300 | xlsx (150–350); Ref04 used 338 | |
| Minimum sample spacing | 3 m | Ref04, xlsx | |
| Exploration spacing | About 117 m (jittered grid over the vein) | Assumption | Set so the exploration campaign uses its share of the 300-sample budget. The El Peñón 60 m grid (NI 43-101, xlsx) would need about 350 holes on this vein, more than the whole budget. `HardDataConfig.exploration_grid` (60 m) is therefore not used |
| Infill spacing and location | 30 m grid, 12 × 6 holes (360 × 180 m window) placed on the highest-NaCN part of the vein | Spacing: NI 43-101, xlsx. Location: Assumption | Geometallurgical follow-up drilling of a known problem zone; it is the main source of preferential sampling that declustering corrects |
| Samples per set | 95 exploration, 70 infill, the rest drift samples | Assumption | Realistic mix: sparse drilling plus dense workface sampling where the mine is already developed |
| Drift levels sampled | levels 8, 13, 17, 21 (drifts at 142, 222, 286 and 350 m depth) | Assumption | The upper levels already developed in a brownfield mine; the deepest one reaches the top of the oxide/sulphide transition (water table at 325–415 m) |
| Preferential sampling weight | 3× in sulphide ground | Assumption | Creates the sampling bias that declustering must correct (Ref04: naive mean 2.53, declustered 2.26 kg/t) |
| Measurement noise | 0.10 kg/t | Assumption | Roll-test repeatability |

**Declustering, variogram and SGS**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Cell sizes tested | 24 sizes from 5 to 120 m, 9 origin offsets each | Assumption (xlsx gives 5–60 m) | Range widened so the minimum of the curve is clearly inside it |
| Cell size rule | Minimum weighted mean | xlsx (Esri; Wilde and Deutsch 2007) | Sampling is preferential toward high values |
| Variogram | Nugget 0.15; spherical 0.31 (25/60 m); spherical 0.54 (150/90 m); major axis 35° | Ref04 Table 3, xlsx | Used unchanged |
| SK mean | One declustered mean per zone (oxide, supergene, primary) | Modelling choice | The rubric's "context-supported means"; the xlsx baseline is a global mean of 0 |
| Search radius | 150 m | xlsx (Zanon and Leuangthong 2003) | Equals the long variogram range |
| Max hard data per panel | 64 | xlsx upper bound (baseline 48) | A whole panel of 2,400 nodes is kriged with one data set, so it needs more data than a single node |
| Border strip, max border nodes | 12 m, 160 | Assumption | Conditions each panel on its already-simulated neighbours so panels join without seams |
| Realizations | 100 | xlsx (20–200), Ref04 | |
| SGS master seed | 527 | Assumption | Any fixed number; realization *i* is always the same |

**Mine plan**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Density | 2.45 t/m³ | NI 43-101, xlsx | |
| Cutoff | 2.8 g/t AuEq, AuEq = Au + Ag/60 | Ref04, xlsx | |
| Minimum mining width | 1.2 m | NI 43-101 minimum shape width, xlsx | Thinner vein is mined at 1.2 m, diluting the grade |
| Ore 1 / Ore 2 threshold | 2.4 kg/t | xlsx (derived: midpoint of the Ref04 means) | |
| Stope slice length | 20 m (5 nodes) | Assumption | Typical bench-and-fill stope panel |
| Ramp access | Mid-strike (x = 1,000 m) | Assumption | Each level's drift is developed from the access outward; stopes then retreat from both ends back toward the access |
| Parcel size | About 2,000 t | Assumption | About one day of mill feed, fine enough to follow the geology |

**DRS**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Configurations A, B, C, D: throughput, sulphide share, NaCN, contingency throughput and NaCN | See `default_stage1` / `default_stage2` | Ref04 Tables 4–5, xlsx | |
| Target stockpile X | 5 kt (Stage 1), 8 kt (Stage 2); swept 4–6 and 6–10 kt | Ref04, xlsx | |
| Trigger Y/X | 0.75; swept 0, 0.10, 0.25, 0.50, 0.75, 0.90, 1 | Ref04, xlsx | |
| Campaign, shutdown | 29 d, 1 d | Ref04, xlsx | |
| Horizon, Stage 2 start | 1,500 d (50 periods), day 780 (period 27) | Ref04 | |
| Contingency re-check interval | 1 d | Assumption | The plant tries to return to the blend once a day |
| Maximum surge rate | 2× the mill rate | Assumption | Ref04 lets the mine surge "to whatever level"; a cap keeps it physical |
| Stockpile pad capacity | 2X | Assumption | Pad size as a design parameter; a surge stops when the pad is full |

**Economics and metallurgy**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| NaCN price | USD 2,500/t | Ref04, xlsx (1,800–3,000) | |
| Au, Ag price | USD 2,500/oz, USD 30/oz | Assumption | Round values near recent prices; they only scale the $ KPIs |
| Recoveries: regular / sulphide-only / oxide-only | Au 93 / 92 / 93%, Ag 86 / 80 / 86% | Ref04 Table 1 | |

**3D views** (`Geometry3DConfig`): vein dip 70°, undulations, drillhole angles and drill-station positions are assumptions used only to draw `17_drillholes_3d.png` and `18_cross_section.png`. They do not affect the simulation.

## Reproducibility

Every random draw comes from `numpy.random.SeedSequence` keys (master seed, realization, panel). Realization *i* is always the same, however many realizations or workers are used.
