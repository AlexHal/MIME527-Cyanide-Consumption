# MIME527-Cyanide-Consumption

MIME 527 term project (Fall 2026). Sequential Gaussian Simulation (SGS) is integrated into a Discrete Rate Simulation (DRS) to control cyanide (NaCN) consumption in a narrow-vein Au-Ag mine. The project follows Órdenes et al. (2026), *Applied Earth Science* (`Ref04_...pdf`), in an El Peñón-like setting.

- Brief and rubric: `2026 - Term Project - Description and Rubric.pdf`
- Parameter values and their sources: `MIME527_SGS-DRS_parameters.xlsx`, mirrored in [`sgs_drs/config.py`](sgs_drs/config.py)
- Results: every run writes its figures and tables to `output/<command>-<model>-<dose>/` (see Quick start); [`RESULTS.md`](RESULTS.md) is the write-up of the 100-realization run of both models (`python run_all_options.py -n 100`, 8 December 2026)
- Why the results differ from Ref04: [`WHY_RESULTS_DIFFER.md`](WHY_RESULTS_DIFFER.md)
- `Mining-Project/` is the earlier stockpile DRS, kept for reference only

## Two models

The code holds two models of how the ore type (Ore 1 sulphide / Ore 2 oxide) arises and how
the mine reaches it. Pick one with `--model` on any command (`config.MODELS`,
`config.model_config`). Both use the same grid, variogram (Ref04 Table 3), NaCN statistics
(Table 2), DRS logic, policies and economics.

| | Model A: `threshold` (the `sgs-drs` branch) | Model B: `contact` (default, `paper-alignment`) |
|---|---|---|
| Ore type of a block | simulated NaCN ≥ 2.4 kg/t, so it changes with the realization | location: below the oxide/sulphide contact is Ore 1, the same in every realization |
| Synthetic geology | high- and low-NaCN patches in every zone | oxide above the contact, sulphide below it |
| Oxide/sulphide contact | synthetic wavy, faulted paleo water table | Ref04 Fig. 15 line, moved up 28 m |
| Workface samples | preferential, no ore-type quota | Table 2 split, 143 oxide / 195 sulphide |
| SGS | one domain, SK mean per geological zone | oxide and sulphide simulated as separate domains |
| Mine plan | one staggered top-down front | two fronts at the Fig. 19a sulphide shares |
| Mine surge / stockpile pad | capped at 2× the mill rate / 2X | no cap (Ref04 p. 14 publishes none) |

Model A run on this code gives the same SGS realizations, hard data, throughput and NaCN as
the `sgs-drs` branch. The only differences are DRS bug fixes made since, such as no
zero-length campaign at day 1,500, which changes some campaign and surge counts by one.
Model B runs below Ref04 throughout Stage 1: its plan has no sulphide in the first two
months, and the plant spends much of the stage on the all-oxide feed. In Stage 2 it stays above Ref04 up to Y/X = 90% only because the uncapped mine surges
80–97% of the time and the pad grows far beyond Ref04's description (163 kt at X = 8 kt,
Y/X = 0). Neither model reproduces
Ref04's NaCN reduction (see [`WHY_RESULTS_DIFFER.md`](WHY_RESULTS_DIFFER.md)).

## Quick start

Works on Windows, Linux and macOS with Python 3.11 or newer.

```bash
pip install -r requirements.txt
python -m sgs_drs full                # final run: 100 realizations, about 19 min the first time, about 3.3 min once cached
python -m sgs_drs demo                # 3 realizations, about 1 min; use this for the live demo
python -m sgs_drs single --yx 0.75    # one realization and one policy; prints every KPI
python -m sgs_drs optimize            # Bayesian optimisation of Y/X per stage (about 3 min after the full run)
python -m sgs_drs benchmark           # expanding Cholesky vs. refactorising at every step (under 1 min)
python -m sgs_drs plan-compare -n 3   # two-front, legacy and Ref04 Fig. 18b plans, paired runs (-n 100: about 16 min)
python -m sgs_drs paper-compare -n 3  # isolate the sampling and surge-cap changes (-n 100: about 16 min the first time, 2.5 min once cached)
python -m sgs_drs paper-compare --plots-only  # redraw the paper-compare figures from the saved tables
python -m sgs_drs demo --nacn mode    # any command: charge the Table 5 mode doses, not the SGS block NaCN of the feed
python -m sgs_drs full --model threshold   # any command: model A instead of model B
python run_all_options.py -n 100      # every command, both models, both doses (benchmark first, then the models in parallel; about 1.4 h)
python -m pytest tests
```

Times are from the 8 December 2026 `run_all_options.py -n 100` run, with 6 workers per model and both models running at the same time.

How to read the result tables: [`HOW_TO_READ_RESULTS.md`](HOW_TO_READ_RESULTS.md).

In Python, `model_config("threshold")` or `model_config("contact")` from `sgs_drs.config` gives the full configuration of a model.

Outputs go to `output/<command>-<model>-<dose>/`, e.g. `output/full-contact-block/` or `output/plan-compare-threshold-mode/`. Each holds its tables and a `figures/` folder. The benchmark depends on neither the model nor the dose and goes to `output/benchmark/`. `run_all_options.py` also writes each command's console output to `output/logs/`.

The SGS realizations are cached per model in `output/sgs_realizations/<model>/sgs_<fingerprint>.npz`, so later runs only redo the DRS (about 3.3 min for `full`). The fingerprint covers the settings and the code that produce the realizations, so changing the geology, data, variogram or SGS settings, or that code, starts a fresh simulation. Each file stores its model name and fingerprint, which are checked when it is read, and has a `.json` note of its settings next to it. Files are written to a temporary name and then renamed, so the two models (or two runs of one model) can run at the same time without sharing or corrupting a cache. The full run also stops if the realizations do not honour the hard data.

---

## How the system works (no mining background needed)

### The vein

A narrow vein is a thin, flat sheet of ore cutting through barren rock. Picture a playing card pushed into the ground at a steep angle. Here the card is:

- about 1,200 m long (along strike), 470 m tall (down dip) and about 2.8 m thick, like the profile in Ref04 Fig. 15
- dipping 70° from horizontal
- gently wavy, so any slice through it (a level plan or a cross-section) shows a winding, snake-like line

Because the card is so thin, the standard simplification (Ref04) is to "unroll" it and work in its plane, the **long section**. All of the geostatistics happens on that 2D sheet, with x along strike and z as depth. The 3D position of the vein is only needed for the 3D and cross-section figures.

In long section the vein is a boxy outline with a slightly ragged edge that fills most of a 1,200 m × 480 m model rectangle (Ref04 Fig. 15). The SGS covers the whole rectangle, and the maps show the vein outline as a dotted line. Only the area inside the outline is sampled and mined.

### What we simulate: cyanide consumption

Every tonne of ore needs some NaCN (kg/t) to dissolve its gold and silver. Oxidised ore needs little (about 1.6 kg/t). Copper-sulphide ore needs a lot (about 3.2 kg/t), because copper minerals also consume cyanide.

At El Peñón the two are split by an old (paleo) water table. Both models have three zones:

| Zone | Position | Model B (`contact`) | Model A (`threshold`) |
|---|---|---|---|
| Oxide zone | above the contact | Table 2 oxide: mean 1.61 kg/t | high-NaCN patches (Table 2 sulphide values) on about 15% of the ground, Table 2 oxide values elsewhere |
| Supergene band | the first 50 m below the contact | Table 2 sulphide: mean 3.22 kg/t | patches on about 85% of the ground |
| Primary sulphide zone | deeper | same sulphide population; no separate distribution is published | patches on about 42% of the ground |

Model B's contact is the digitized Ref04 Fig. 15 line moved up 28 m. Model A's is a synthetic wavy, faulted water table (notes below).

The SGS produces 100 equally likely maps of NaCN consumption on the vein. Model B
simulates oxide and sulphide as separate domains, a modelling choice beyond the paper's
pooled data description; model A simulates one field with an SK mean per zone. Each block
is then assigned as:

- **Ore 1** (sulphide): model B, below the contact, whatever its simulated NaCN; model A, simulated NaCN ≥ 2.4 kg/t, wherever it is.
- **Ore 2** (oxide): the rest. This is the **critical ore** for blending.

Ref04 does not publish the algorithm used to classify simulated blocks.

### How the water table and the zones were chosen

The numbered notes below describe model A's synthetic geology (`ore_type_model="patches"`,
`contact="synthetic"`). Model B uses `ore_type_model="zone"` and the digitized Fig. 15
contact with a calibrated −28 m depth shift (`contact_shift`). The shift provides enough
ore of each type for the inferred two-front schedule; it is not a published geological
measurement.

The synthetic vein is fictitious, so every choice below is an assumption. Each one is matched to something Ref04 shows:

1. **Three zones, not two.** Ref04 Fig. 3 shows three zones: oxide (low cyanide), supergene Cu-sulphide enrichment just below the water table (high cyanide), and the primary sulphide zone deeper (moderate to high). The samples are still classed only as oxide or sulphide, as in Ref04 Table 2. A first version with two pure zones (all oxide above, all sulphide below) looked more like the samples in Fig. 15, but its mine feed went from about 15% to about 80% sulphide. Stage 1 then ran short of sulphide and Stage 2 short of oxide, so the Ref04 configurations A–D no longer fitted. With three mixed zones the feed is about 30% sulphide in Stage 1 and about 43% in Stage 2 (full run). Ref04 gives these shares indirectly: its Stage 1 mode times (Fig. 22) put through the Table 4 blends give 28%, and its Stage 2 throughput at Y/X = 0 (Table 7) needs about 43% to give the contingency time it implies.
2. **Depth of the water table: 240 m.** No source gives a depth. Ref04 Fig. 15 and Fig. 17 draw the boundary (dashed line) at about mid-height of the sampled profile, so the mean depth is set to the middle of the 480 m block. A shallower boundary (160 or 190 m) was tested and left Stage 1 short of sulphide.
3. **Shape of the water table.** A real paleo water table is not a regular wave. The undulation is a seeded sum of wavelengths from 1,200 m down to about 60 m, with smaller amplitudes at shorter wavelengths (RMS 12 m). This gives an irregular but smooth line.
4. **Faults.** Ref04 describes the boundary as fault-offset but gives no fault positions. Four faults are placed to copy the steps of the dashed line in Fig. 15, the largest one lifting the boundary by 60 m near 760 m along strike. Each throw is taken up over an 8 m drag zone, so the boundary bends sharply at a fault instead of jumping vertically. With the faults the boundary lies between 190 and 260 m deep.
5. **Share of high-NaCN ground in each zone** (oxide 15%, supergene 85%, primary 42%). The supergene band is strongly cyanicidal (chalcocite, covellite). The primary zone is mixed, because chalcopyrite is not cyanicidal but bornite and rhodochrosite are. The oxide and primary shares were set so that the feed matches the Ref04 shares in item 1.
6. **Supergene band thickness: 50 m**, about three levels. Ref04 Fig. 3 shows the band as a distinct layer below the water table but gives no thickness.

### How the vein is mined

Model B's `plan="fronts"` starts from the bench-and-fill order below and partitions it
into oxide and sulphide fronts, preserving each front's internal order. It mixes their
monthly deliveries at the Fig. 19a sulphide shares and nameplate tonnages. This is a
reconstruction, not the unpublished full mine schedule. Model A's `plan="legacy"` uses the
single-front order described below directly.

Bench-and-fill (Ref04 Fig. 14). The sequence is fixed in advance and the same for every realization:

1. The vein is divided into mining blocks of three 16 m levels (48 m). Blocks are taken from the top down over the life of the mine, so production moves from the oxide zone into the deeper sulphides, as at El Peñón (Ref04 p. 4: losses grew "as deeper veins were brought into production"). Inside a block the levels are mined from the bottom up, because in bench-and-fill the fill of one lift is the floor of the next (Ref04 Fig. 14 and Fig. 18b).
2. Five levels are worked at the same time, staggered, as in Ref04's deterministic schedule (Fig. 18b: in period 35 one drift row and four stope rows are active). Each level starts when the one before it in the order is a fifth done, by tonnage, and keeps its own drift-then-stopes order. The plan ignores the NaCN, as in Ref04: "the mining sequence is predetermined regardless of the incoming operational data", and "the feed variations are controlled (mainly) through blending and stockpiling" (p. 12). The policy therefore manages only the stockpiles and the plant configuration.
3. On each level, a 4 × 4 m tunnel (drift) is driven from the ramp at mid-strike out to both tips of the vein.
4. The 16 m of vein above the drift is then blasted in 16 m slices (stopes; Ref04 Fig. 14 shows 15 m), retreating from the tips back to the ramp.

Gold grades are fixed, the same in every realization. A block is mined only if its gold-equivalent grade, after dilution, is at least 2.8 g/t AuEq. Thin vein is mined at least 1.2 m wide, and drifts are always 4 m wide, so both mix in barren wall rock. About 7% of the stope blocks stay in the ground as sub-grade, and 27% of the drift blocks go to the waste dump. The plan holds 3.46 Mt of ore at 5.0 g/t Au, enough for the 1,500 days of Ref04's 50-month feeding plan.

The mined ore is grouped into **parcels** of about 2,000 t. In model B, geological routing
fixes the ore-type fractions, while each SGS realization supplies the NaCN values. In
model A, threshold routing also makes the fractions vary by realization. Parcels go to the DRS one at a time, in
mining order.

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

**X** is the target size of the two piles combined. A and B (and C and D) therefore alternate throughout each stage, driven by the stockpile levels. Y = 0 means "never recuperative". Y = X selects recuperative whenever Ore 2 is at or below X; excess inventory after a surge can change that decision. The study tests Y/X = 0, 10, 25, 50, 75, 90 and 100%, for X = 4/5/6 kt in Stage 1 and 6/8/10 kt in Stage 2.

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
2. To keep the 20% blend and regular mill throughput, the mine digs at the rate needed to supply sulphide. Model A caps that rate at 2× the mill rate (`max_surge_factor=2.0`); model B leaves it uncapped (`None`), following Ref04's rule. If the parcel has no sulphide at all, the model falls back to single-ore contingency, an assumption not specified by the paper.
3. The extra oxide dug along the way has nowhere to go but the stockpile, so the total climbs above X.
4. Once sulphide-rich ore returns, the mine slows below the mill rate and the total drains back to X.

Ref04 describes the same behaviour: the stockpile "temporarily exceeds the target level X, but soon returns to that level". The paper reports 3–24% of the time in mine surging. Our model reports surge time as a KPI so it can be compared with that range.

**Pad capacity.** Ref04 specifies a target X but no hard storage limit. Model B (`stockpile_capacity_factor=None`) therefore allows inventory above X without a cap. Model A adds an engineering limit of 2X: when the pad is full, the plant falls back to the single-ore contingency feed. In model B's Stage 2 the pad reaches 163 kt (X = 8 kt, Y/X = 0, period 33), so its closer throughput is not proof that the reconstructed feed plan matches Ref04.

### What the KPIs mean

Per stage, for every realization and policy ([`kpi.py`](sgs_drs/kpi.py)):

| KPI | Meaning |
|---|---|
| Tonnage excavated / processed | ore plus development waste dug; ore fed to the plant |
| Throughput (t/d) | ore processed over all days, including shutdowns (as in Ref04) |
| NaCN (kg/t) | headline value from the simulated NaCN of the blocks actually fed; `--nacn mode` selects the fixed Table 4–5 doses instead; both are recorded |
| NaCN cost (USD M/yr) | at USD 2,500/t NaCN (Ref04) |
| Ore 2 stockout days, events, P(campaign) | how long, how often, and in what share of campaigns the critical ore ran out |
| Time in each mode | productive / recuperative × regular / surge, Ore 2 and Ore 1 stockouts, shutdown |
| Metal lost to recovery | contingency feed recovers less Ag and Au (Ref04 Table 1) |
| Revenue deferred by lower throughput | ore not processed below the productive rate, valued at the recovered metal price |

Results are summarised across the 100 realizations as P10/P50/P90 and mean, the risk profile of each policy.

---

## How to read the figures

The figures of a run are in its `figures/` folder, e.g. `output/full-contact-block/figures/`.

**Geostatistics**

| Figure | What it shows |
|---|---|
| `01_hard_data.png` | The 338 fictitious workface samples on the vein long section, as in Ref04 Fig. 15, coloured by the in-situ ore type: blue = oxide (Ore 2), orange = sulphide (Ore 1). In model A these are the low- and high-NaCN patches. They lie in rows at the drift of each 16 m level, in small clusters (1–4 samples per sampled face). The grey area is the vein, dashed lines are SGS panels. |
| `02_declustering.png` | Declustered mean vs. cell size. Sampling is denser in high-NaCN ground, so the cell size with the lowest mean is chosen. |
| `03_histograms.png` | Raw vs. declustered histogram, and the normal scores that the SGS works with. |
| `04_variograms.png` | Experimental normal-score variograms of the 338 samples in the major (35°) and minor (125°) directions, drawn like Ref04 Fig. 16c/d (25 m lags to 500 m, pair counts on the points), with the Ref04 points (read off the figure) and the Table 3 model. Both reach the sill at about 100 m along 35° and sooner across it. |
| `05_sgs_maps.png` | Two SGS realizations, the E-type (average) map and the probability that NaCN ≥ 2.4 kg/t (the probability of Ore 1 in model A), with the hard data (white dots) and the vein outline (dotted). |
| `05b_truth_vs_realizations.png` | The synthetic truth next to three realizations. This comparison is only possible because the data are fictitious. |
| `06_histogram_reproduction.png` | The realizations reproduce the declustered data distribution. |
| `16_sgs_uncertainty.png` | P10/P50/P90 maps and the P90−P10 spread. Uncertainty is low near the samples and high far from them. |

**The vein in 3D: figures 17–19**

| Figure | How to read it |
|---|---|
| `17_samples_3d.png` | The coloured sheet is the vein (the "card"), coloured by NaCN from one realization, with the workface samples as dots on it. Panel (b) turns the scene to look along the vein, so it appears edge-on as a thin tilted sheet. |
| `18_cross_section.png` | A vertical slice across the vein, as if cut with a knife. The vein is the thick tilted line (70°), coloured by simulated NaCN. Also shown: the ground surface (black line at the top), the samples within 40 m of the slice, a level tunnel every 16 m (squares), and the oxide/sulphide contact (blue dashed, labelled "paleo water table"). |
| `19_sgs_views.png` | One realization seen three ways. (a) The vein face-on (long section), where the SGS is computed; the ellipses are the Table 3 ranges, lines A and B mark the cross-sections and L1–L3 the level plans. (b, c) Cross-sections where the vein is a tilted line. (d–f) Views from above at three depths where the vein is a winding line along strike (the wiggle is exaggerated); the colour is the NaCN a miner meets walking along that level. |

**Grades and mine plan**

| Figure | What it shows |
|---|---|
| `14_grade_model.png` | (a) Au grade with ore shoots plunging 60°; (b) vein width; (c) which blocks are mined or left in place; (d) the three geological zones and the oxide/sulphide contact. |
| `15_grade_tonnage.png` | Tonnes and grade above each cutoff; the project uses 2.8 g/t AuEq. |
| `07_feed_profile.png` | Ore 1 share and NaCN of the ore in mining order, with P10–P90 bands. The dashed lines are the blends that configs A–D need. |

**DRS results**

| Figure | What it shows |
|---|---|
| `08_stage1_kpis.png`, `08_stage2_kpis.png` | Throughput, NaCN, Ore 2 stockout time and the share of campaigns with a stockout vs. Y/X, for each X (line = P50, band = P10–P90). |
| `09_tradeoff.png` | Throughput against days of Ore 2 stockout, one point per Y/X: the trade-off the brief asks for. |
| `10_costs.png` | NaCN cost and metal lost to lower recovery, per tonne milled, vs. Y/X. |
| `11_mode_shares.png` | Share of time in each mode, vs. Y/X. |
| `00_drs_execution_graph.png` | How the DRS engine runs: call flow by file, and the operating modes with the events that switch them. |
| `12_trace.png` | Stockpile levels and operating mode over 1,500 days for one realization. |
| `12b_modes_plot.png`, `12c_ore_level_plot.png` | The same run in the original Mining-Project output format: stair-step modes plot and ore level plot. |
| `21_optimization.png` | Bayesian optimisation of Y/X per stage: DRS evaluations, the Gaussian-process surrogate, and the share of campaigns with an Ore 2 stockout against the tolerated 25%. |
| `22_cholesky_benchmark.png` | Run time of one sequential SGS pass with the expanding Cholesky factor vs. refactorising the covariance matrix at every node (same points, same random numbers, identical values). At 2,624 points (the largest panel factor: 2,400 nodes + up to 64 data + up to 160 border nodes): 1.2 s vs. about 960 s (refactorising timed up to 1,200 points, then extrapolated), about 820× faster. |
| `20_mining_progress.png` | How the DRS mines the vein in one run. (a) The day each block was mined. Model A: 48 m blocks go from the top down, each mined from the bottom up, with five levels worked at once, staggered. Model B: an oxide front above the contact and a sulphide front below it, mixed each period. Grey blocks are left in place; white blocks are not reached in 1,500 days. (b–e) Snapshots at days 180, 540, 900 and 1,260 showing the ore mined so far, coloured Ore 1 / Ore 2. (f) The order inside one level: the drift is driven out from the ramp, then the stopes retreat back toward it. |
| `13_convergence.png` | Running mean and 95% confidence interval vs. number of realizations. |

---

## Where each brief requirement is implemented

Line numbers are current as of this README. All paths are inside `sgs_drs/`.

### 1. Two-dimensional SGS integrated into a DRS

| Requirement | Where |
|---|---|
| **2D SGS**, panel by panel on the vein long section | [`sgs.py`](sgs_drs/sgs.py): `simulate_realization` ([L145](sgs_drs/sgs.py#L145)) loops over panels; `simulate_panel` ([L101](sgs_drs/sgs.py#L101)) does one panel. Grid and panels: [`grid.py`](sgs_drs/grid.py) |
| **Integration into the DRS** (SGS → parcels → DRS, one-way as in Ref04 Fig. 12) | [`pipeline.py`](sgs_drs/pipeline.py): `run_sgs` ([L244](sgs_drs/pipeline.py#L244)) simulates and caches; the fixed, staggered mine plan comes from [`mine_plan.py`](sgs_drs/mine_plan.py) `build_mining_sequence` ([L159](sgs_drs/mine_plan.py#L159)), split into model B's two fronts by [`fronts_plan.py`](sgs_drs/fronts_plan.py) `build_fronts_plan` ([L66](sgs_drs/fronts_plan.py#L66)) (`plan_mine` ([L273](sgs_drs/pipeline.py#L273)) and `blend_schedule` ([L114](sgs_drs/mine_plan.py#L114)) give an optional plan from the E-type map, off by default); `parcels_for` ([L305](sgs_drs/pipeline.py#L305)) turns a realization into parcels via `build_parcels` ([L280](sgs_drs/mine_plan.py#L280)); `run_experiment` runs the DRS on every realization. The DRS loads each parcel in [`drs/parcels.py`](sgs_drs/drs/parcels.py#L20) `load_parcel`, and the parcel's Ore 1 share sets the stockpile inflow rates in [`drs/get_rate.py`](sgs_drs/drs/get_rate.py#L18) `compute_rates` |
| **Fisher-Yates shuffling** | [`random_utils.py`](sgs_drs/random_utils.py) `fisher_yates_shuffle` ([L17](sgs_drs/random_utils.py#L17)), a hand-written Durstenfeld version. Used in [`sgs.py`](sgs_drs/sgs.py) for the random path through each panel, the random panel order and the border-node subset |
| **Simple Kriging** with context-supported means and neighbourhood parameters | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK.next_estimate` ([L128](sgs_drs/kriging.py#L128)): SK mean and variance at the next node; equations in the module docstring. Zone means (model A): [`sgs.py`](sgs_drs/sgs.py) `zone_sk_means` ([L77](sgs_drs/sgs.py#L77)), applied in [`pipeline.py`](sgs_drs/pipeline.py) `build_setup` ([L64](sgs_drs/pipeline.py#L64)). Oxide and sulphide domains (model B), each with its own declustering, normal-score transform and SK mean of zero: [`pipeline.py`](sgs_drs/pipeline.py) `sgs_domains` ([L104](sgs_drs/pipeline.py#L104)) and [`sgs.py`](sgs_drs/sgs.py) `simulate_domains` ([L162](sgs_drs/sgs.py#L162)). Neighbourhood (150 m search radius, up to 64 hard data, 12 m border strip): `SGSConfig` ([config.py L216](sgs_drs/config.py#L216)), applied in `simulate_panel`. Reference direct solver: `simple_kriging` ([L85](sgs_drs/kriging.py#L85)) |
| **Spherical variogram with nugget** | [`variogram.py`](sgs_drs/variogram.py) `VariogramModel` ([L48](sgs_drs/variogram.py#L48)) and `_spherical` ([L33](sgs_drs/variogram.py#L33)): nugget plus 2 anisotropic spherical structures. Parameters from Ref04 Table 3 in `VariogramConfig` ([config.py L193](sgs_drs/config.py#L193)). Residual variogram for zone means: `scaled_variogram` ([L38](sgs_drs/variogram.py#L38)). Exact covariance lookup for grid nodes: `NodeCovarianceTable` ([L84](sgs_drs/variogram.py#L84)) |
| **Sequentially expanding Cholesky factors** | [`kriging.py`](sgs_drs/kriging.py) `ExpandingCholeskySK._append` ([L134](sgs_drs/kriging.py#L134)): appends one row to L per simulated node, never refactorising; derivation in the module docstring. Row-by-row reference: `cholesky_by_row_appending` ([L68](sgs_drs/kriging.py#L68)). Checked in [`tests/test_geostats.py`](tests/test_geostats.py) (`test_expanding_factor_equals_full_cholesky`, `test_expanding_sk_matches_direct_sk`, `test_expanding_cholesky_matches_refactorising`). Efficiency measured in [`benchmark.py`](sgs_drs/benchmark.py) (`python -m sgs_drs benchmark`, figure `22_cholesky_benchmark.png`): about 820× faster than refactorising for the largest panel factor (2,624 points) |

### 2. Fictitious hard data, declustering and variogram

| Requirement | Where |
|---|---|
| **Fictitious sample points** from a random number generation scheme | [`synthetic_geology.py`](sgs_drs/synthetic_geology.py) `build_true_orebody` ([L210](sgs_drs/synthetic_geology.py#L210)) builds the seeded synthetic vein, with its outline from `vein_outline` ([L96](sgs_drs/synthetic_geology.py#L96)); [`hard_data.py`](sgs_drs/hard_data.py) `generate_hard_data` ([L43](sgs_drs/hard_data.py#L43)) samples it with workface samples only, as in Ref04. Seeding: [`random_utils.py`](sgs_drs/random_utils.py) `make_rng` ([L8](sgs_drs/random_utils.py#L8)). Settings: `HardDataConfig` ([config.py L144](sgs_drs/config.py#L144)). Output: `hard_data.csv`, figure `01_hard_data.png` |
| **Cell-weighted declustering** | [`declustering.py`](sgs_drs/declustering.py) `cell_weights` ([L22](sgs_drs/declustering.py#L22)) and `decluster` ([L50](sgs_drs/declustering.py#L50)): scans cell sizes and origin offsets and picks the minimum weighted mean. The weights feed the normal-score transform in [`normal_score.py`](sgs_drs/normal_score.py) `NormalScoreTransform` ([L18](sgs_drs/normal_score.py#L18)) and the zone means. Settings: `DeclusterConfig` ([config.py L168](sgs_drs/config.py#L168)). Figures `02_declustering.png`, `03_histograms.png` |
| **Spherical variogram with nugget**, checked against the data | Model as in section 1. Experimental variograms of the normal-score data: [`variogram.py`](sgs_drs/variogram.py) `experimental_variogram` ([L104](sgs_drs/variogram.py#L104)), figure `04_variograms.png`. Reproduction by the realizations: [`report.py`](sgs_drs/report.py) `sgs_validation` ([L181](sgs_drs/report.py#L181)), in `validation.json` |

### 3. Dynamic stockpile variables and the recuperative mode

| Requirement | Where |
|---|---|
| **Two ore stockpile levels** as DRS state variables | [`drs/drs_simulator.py`](sgs_drs/drs/drs_simulator.py#L53) `MiningSystemDRS`: `self.piles[0]` is Ore 1 and `self.piles[1]` is Ore 2 (critical). Rates: [`drs/state.py`](sgs_drs/drs/state.py#L31) `Rates.pile_rate`; linear advance between events: [`drs/simulation_advancement.py`](sgs_drs/drs/simulation_advancement.py#L21) `advance`; next threshold crossing: [`drs/threshold_characterization.py`](sgs_drs/drs/threshold_characterization.py#L59) `next_event` |
| **Buffer the plant from geological uncertainty** | In regular mode the mine runs at the mill rate, so the total stays at X while the Ore 1/Ore 2 split follows the SGS parcels ([`drs/get_rate.py`](sgs_drs/drs/get_rate.py#L18)). Mine surges handle the unlikely stockout (capped at 2× the mill rate with a 2X pad in model A, uncapped in model B) ([`drs/assignment_execution.py`](sgs_drs/drs/assignment_execution.py#L37) `handle_event`) |
| **Control of the feed blend** | Each configuration fixes the blend and throughput (Ref04 Tables 4–5): `OperatingConfiguration`, `default_stage1` and `default_stage2` in [`config.py`](sgs_drs/config.py); applied in `_rates` |
| **Critical ore below a policy threshold triggers the recuperative mode** | [`drs/rate_configuration.py`](sgs_drs/drs/rate_configuration.py#L46) `policy_says_recuperative`, called at every shutdown by [`drs/assignment_execution.py`](sgs_drs/drs/assignment_execution.py#L23) `start_campaign`: if Ore 2 ≤ Y, the next campaign runs B or D. X and Y per stage: `StageConfig` ([config.py L345](sgs_drs/config.py#L345)). Sweep of X and Y/X: [`pipeline.py`](sgs_drs/pipeline.py) `policy_grid` |
| **Stockout-related KPIs** | [`kpi.py`](sgs_drs/kpi.py) `stage_kpis` ([L60](sgs_drs/kpi.py#L60)). Risk profiles across realizations: [`report.py`](sgs_drs/report.py) `policy_summary` ([L13](sgs_drs/report.py#L13)) |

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

**Execution graph.** `00_drs_execution_graph.png` (in the `figures/` folder of any `demo` or `full` run) shows (a) the call flow of one run and (b) the operating modes and the events that switch them. The same flow as a diagram:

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
    MineSurge --> Ore2Stockout: pad full (2X, model A), sulphide left
    MineSurge --> Ore1Stockout: pad full (2X, model A), oxide left
    Ore2Stockout --> Regular: 1-day re-check, or Ore 1 empty
    Ore1Stockout --> Regular: 1-day re-check, or Ore 2 empty
```

---

## Pipeline and modules

```
synthetic vein ─► 338 fictitious samples ─► cell declustering ─► normal scores ─► SK means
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
| `config.py` | All parameters, with sources, and the two model presets (`MODELS`, `model_config`) |
| `grid.py` | 1,200 m × 480 m long section, 4 m nodes, 15 panels of 2,400 nodes, 30 levels of 16 m |
| `synthetic_geology.py` | The fictitious "truth": vein outline, NaCN zones, Au/Ag grades, vein width |
| `hard_data.py` | 338 workface samples, as in Ref04, preferentially in sulphide-rich zones (model B: Table 2 split, 143 oxide / 195 sulphide) |
| `declustering.py` | Cell declustering over many cell sizes and origin offsets |
| `normal_score.py` | Weighted normal-score transform and back transform |
| `variogram.py` | Spherical model with nugget and anisotropy, experimental variograms, covariance lookup table |
| `kriging.py` | Simple Kriging and the sequentially expanding Cholesky factor |
| `benchmark.py` | Timing of the expanding Cholesky factor against refactorising at every step |
| `random_utils.py` | Fisher-Yates shuffle and reproducible seeding |
| `sgs.py` | Panel-by-panel SGS, with zone means (model A) or separate oxide and sulphide domains (model B) |
| `mine_plan.py` | Dilution, cutoff, bench-and-fill sequence and parcels |
| `fronts_plan.py` | Model B's two-front plan: oxide and sulphide fronts mixed at the Fig. 19a shares |
| `ref04_plan.py` | Reconstruction of the Ref04 Fig. 18b plan (used in `plan-compare`) and the Fig. 19a monthly tonnages |
| `plan_compare.py`, `plan_plots.py` | Paired comparison of the mine plans (`plan-compare`) and its figures |
| `drs/` | The DRS engine, one file per job (see "The DRS engine" below) |
| `kpi.py` | KPIs per stage |
| `geometry3d.py` | Places the vein and the samples in 3D, for figures only |
| `pipeline.py` | Setup, parallel cached SGS, parallel DRS sweep |
| `optimize.py` | Bayesian optimisation of Y/X |
| `report.py`, `plots.py` | Tables, validation and figures |
| `__main__.py` | Command line (`demo`, `full`, `single`, `optimize`, `benchmark`, `plan-compare`, `paper-compare`; `--model`, `--nacn`) |
| `paper_compare.py`, `paper_plots.py` | Sampling and surge-cap comparison and its figures |
| `../run_all_options.py` | Every command on both models and both doses |

---

## Modelling choices and assumptions

**Geostatistics**

- **Fictitious data.** The hard data are sampled from a synthetic vein built to resemble El Peñón, as the brief allows. Gold sits in ore shoots plunging 60° (vein mean 5.1 g/t, CV 0.5; mined ore 5.0 g/t after dilution and the cutoff). The vein width pinches and swells around 2.8 m and thins toward the edges. The NaCN fields follow the Ref04 Table 3 variogram, the grade and width fields an exponential covariance (both made with the spectral method). As in Ref04 (338 samples, Fig. 15), all 338 samples are workface samples: short drill cores or channel samples taken at drift and bench faces and classified in situ. They lie in rows at the drift of each level, on both sides of the oxide/sulphide boundary, in clusters of 1–4 per sampled face. Faces in sulphide-rich zones are sampled more often. Model A: raw mean 2.35 kg/t, declustered 2.27 kg/t, true mean of the synthetic vein 2.18 kg/t. Model B (Table 2 split): raw 2.50 kg/t, declustered 2.04 kg/t (domains weighted by vein share), true 2.14 kg/t; its oxide samples decluster to 1.45 kg/t against a true 1.62 kg/t. Ref04: raw 2.53, declustered 2.26.
- **Simple Kriging with separate domains (model B).** Oxide and sulphide are simulated as two domains split at the contact, each with its own data, declustering and normal-score transform, and an SK mean of zero. Ref04 describes one pooled data set.
- **Simple Kriging with context-supported means (model A).** Each zone (oxide, supergene, primary) gets its own declustered normal-score mean. The zone boundaries come from the paleo water table, which in practice is interpreted from the in-situ classification of the samples (Ref04 Fig. 15). The model uses the synthetic water table itself, so it assumes this interpretation is correct. SK works on residuals from that mean, with the variogram sill rescaled to the residual variance. With one global mean the supergene band faded away from the samples; with zone means it shows as a faulted band in every realization. Ref04 used Ordinary Kriging; the brief requires SK. Set `SGSConfig.zone_means = False` for one global mean.
- **Variogram.** Exactly Ref04 Table 3: nugget 0.15; spherical 0.31 with ranges 25/60 m; spherical 0.54 with ranges 150/90 m. Its two directions (azimuth 0°/dip 35° and azimuth 0°/dip 125°) lie in one north–south vertical plane, which for a north-striking vein is the long section. The model therefore uses a major axis 35° below strike and a minor axis at 125°. The anisotropy is mild, so the texture inside each zone is roundish.
- **Expanding Cholesky.** Each panel keeps one Cholesky factor L. When a node is simulated it joins the conditioning data by appending one row to L, namely the vector y = L⁻¹k already computed for kriging. The SK mean is yᵀv and the variance C(0) − yᵀy. A panel costs O(P³/6) with P up to 2,624, instead of refactorising at every node.
- **Neighbourhood.** Hard data within 150 m of the panel (at most 64), plus already-simulated nodes in a 12 m border strip of neighbouring panels, so panels join without seams.

**Mining and DRS**

- **2D and fixed sequence.** Justified for narrow-vein bench-and-fill: the vein dictates where mining goes, so feed variability is handled by stockpiling and blending, not by changing the sequence (Ref04). The SGS → DRS link is one-way.
- **Gold grades** are deterministic, the same in every realization (Ref04). Only NaCN consumption is simulated.
- **Dilution** is assumed to take the NaCN class of the vein it surrounds.
- **Two NaCN measures.** By default (`--nacn block`) the NaCN charged is the simulated NaCN of the blocks milled. `--nacn mode` charges the Ref04 Tables 4–5 dose of each operating mode instead (monthly averages); Ref04 notes that ignoring hourly variability may understate NaCN by 5–10%. Both measures are recorded in every run (`nacn_block_kgpt`, `nacn_mode_kgpt`); the choice only changes the headline NaCN, the tonnes of NaCN and the NaCN cost.
- **Surge cap.** Model A caps a mine surge at 2× the mill rate and the pad at 2X. Model B caps neither, as Ref04 lets the mine surge "to whatever level ensures regular downstream processing".
- **Economic values** are assumptions, set in `EconomicsConfig`: Au USD 2,500/oz, Ag USD 30/oz (conservative, below 2025–26 market prices); recoveries are the means of Ref04 Table 1.

**Other modelling choices**

- **Ore types.** Model B: a block is Ore 1 (sulphide) when it lies below the contact, otherwise Ore 2 (oxide, the critical ore). Model A: a block is Ore 1 when its simulated NaCN is ≥ 2.4 kg/t, otherwise Ore 2; 2.4 kg/t is roughly the midpoint of the Ref04 oxide and sulphide means (1.61 and 3.22).
- **SGS over the full rectangle.** The whole 1200 × 480 m model is simulated so the maps show context around the vein; only nodes inside the vein outline are sampled or mined.
- **Two separate stockpiles, each blended inside.** Ore 1 and Ore 2 are always kept on separate piles; the plant takes from each at the rates of the current configuration. Inside one pile the parcels are not tracked one by one (first in, first out): the ore drawn from the Ore 1 pile has the average NaCN and Au/Ag of the Ore 1 pile, and likewise for Ore 2. The DRS itself only needs the tonnes on each pile, so this assumption affects only the block-based NaCN KPI (`nacn_block_kgpt`, the headline NaCN with `--nacn block`) and the recovered gold and silver, not throughput or stockouts.
- **Deterministic DRS.** One DRS run per SGS realization (the xlsx baseline: 1 replica). All the randomness is geological (SGS path and node values). There is no random downtime or mining-rate variability, so the risk profiles show geological risk only.
- **Lost throughput** is counted against the productive regular rate of the stage (A: 2,000 t/d, C: 2,750 t/d) and valued at the average revenue per tonne milled. **Recovery loss** is counted only on single-ore contingency days, using the Ref04 Table 1 recoveries.
- **Stage switch.** Stage 2 starts at the first shutdown after day 780 (start of period 27); the stockpiles are then topped up to the Stage 2 target X.

### Where every parameter comes from

All parameters are in [`sgs_drs/config.py`](sgs_drs/config.py). **Source** is one of: *Ref04* (Órdenes et al. 2026), *xlsx* (`MIME527_SGS-DRS_parameters.xlsx`, which cites the literature it took each value from), *NI 43-101* (El Peñón technical report, 2024), or *Assumption* (chosen by the group; the reason is given). The synthetic-orebody assumptions only shape the fictitious "true" vein that the hard data are drawn from. The SGS never sees them: it only uses the 338 samples and the Ref04 Table 3 variogram.

**Grid**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Node spacing | 4 m | Ref04, xlsx | Ref04 re-blocks to 4 m; matches the 4 × 4 m drifts |
| Model extent | 1200 × 480 m (300 × 120 nodes) | Ref04 Fig. 15 | The extent of the Ref04 sampling profile (about 1,200 m along strike, 400–500 m of levels) |
| Panel size | 60 × 40 = 2,400 nodes | xlsx (2,000–3,000) | Computational limit of one dense Cholesky factor |
| Level spacing | 16 m | NI 43-101, xlsx | El Peñón level interval and stope height |

**Synthetic orebody (fictitious truth)**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Random seed | 20261201 | Assumption | Any fixed number; makes the orebody reproducible |
| Vein outline: centre, half-length, half-height | (600, 240) m, 590 m, 234 m | Ref04 Fig. 15 | Fills the block like the mined profile in Fig. 15 (about 92% of the rectangle) |
| Outline shape exponent, roughness, taper | 6.0, 0.03, 5% | Assumption | Boxy outline with a slightly ragged edge; the width thins to zero over the last 5% |
| Oxide/sulphide contact (model B) | Ref04 Fig. 15 line, digitized, moved up 28 m (`contact="fig15"`, `contact_shift=-28`) | Ref04 Fig. 15; shift: calibration | The shift gives the vein enough ore of each type for the two-front plan to follow Fig. 19a ([`WHY_RESULTS_DIFFER.md`](WHY_RESULTS_DIFFER.md), Section 2.3) |
| Paleo water table (model A): mean depth, undulation RMS, longest wavelength | 240 m, 12 m, 1,200 m (seeded sum of 20 wavelengths down to about 60 m) | Assumption read off Ref04 Fig. 15 and 17 | No source gives a depth. Ref04 draws the boundary at about mid-height of the sampled profile, irregular and fault-offset. With the faults it lies between 190 and 260 m depth. See [How the water table and the zones were chosen](#how-the-water-table-and-the-zones-were-chosen) |
| Faults (model A): position along strike, throw, drag zone | (180 m, −15), (450 m, +20), (760 m, −60), (1080 m, +35); 8 m | Assumption, shaped on Ref04 Fig. 15 | Ref04 describes the water table as fault-offset but gives no positions. The steps follow the dashed line of Fig. 15 (largest step, up to the east, near 780 m), so a drift can cross from oxide to sulphide within metres |
| Supergene band thickness | 50 m | Assumption | A distinct, strongly cyanicidal band just below the water table (Ref04 Fig. 3) |
| Zone boundary width | 4 m | Assumption | Sharp boundaries, one node wide, as described at El Peñón |
| Share of Ore 1 ground (model A): oxide / supergene / primary zone | 0.15 / 0.85 / 0.42 | Assumption, guided by Ref04 Fig. 3, 19a, 22 and Table 7 | Oxide is mostly low NaCN with sulphide relics (0.15 gives a Stage 1 feed of about 30% sulphide, close to the 28% that Ref04 Fig. 22 implies; 0.42 in the primary zone gives the about 43% Stage 2 feed that Table 7 implies; with pure zones Stage 1 ran short of sulphide and Stage 2 of oxide); the supergene band (chalcocite, covellite) is strongly cyanicidal; the primary zone is mixed (chalcopyrite is not cyanicidal, bornite and rhodochrosite are) |
| High-NaCN patches (model A) | Latent field with the Ref04 Table 3 model without its nugget (spherical 25/60 m and 150/90 m, major axis 35°) | Ref04 Table 3 | Patches stretch about 150 m along the 35° axis and 90 m across it, so the samples show the El Peñón variogram (Ref04 Fig. 16, figure `04_variograms.png`) |
| NaCN by ore type: oxide / sulphide mean, SD, min, max | 1.61 / 3.22, 0.84 / 1.08, 0.064–3.49 / 0.63–5.61 kg/t | Ref04 Table 2, xlsx | Measured roll-test statistics |
| NaCN inside a patch (model A) | Correlation 0.9 with the patch field, plus a Table 3 field with its nugget; ranked per ore type and zone | Table 3; 0.9: Assumption | Values change gradually toward a patch edge. With 0.9 the true NaCN follows Table 3 within about 0.1 up to 100 m. The ranking keeps the Table 2 statistics of each ore type in every zone |
| NaCN within each zone (model B) | A Table 3 field with its nugget, ranked per zone | Ref04 Table 3 | No patches: the ore type is the location, and the ranking gives each zone the Table 2 statistics of its ore type |
| Au: log-mean, log-SD | 1.5 (median 4.5 g/t), 0.5 (CV about 0.55 on 4 m blocks) | Assumption | Ref04 gives no grades or tonnage for the block, but its 50-month feeding plan at the Table 6–7 throughputs needs about 3.3 Mt of ore. With every xlsx value kept (width, density, cutoff), these grades leave 7% of the stope blocks below cutoff and give 3.46 Mt at 5.0 g/t Au, within the 3.6–10.9 g/t of Ref04 Table 1. A first version (CV 1.3) left 27% below cutoff, and Stage 2 ran out of ore around day 1,340 |
| Ore shoots: ranges, plunge, variance share | 160 / 35 m, 60°, 65% | Assumption | Gold concentrated in plunging ore shoots, as in most narrow epithermal veins |
| Short-scale grade range, nugget share | 15 m, 15% | Assumption | Grade variability at the stope scale |
| Ag/Au ratio | 22 | Ref04 Table 1 (about 20–30) | Silver follows gold |
| Vein width: mean, log-SD, min–max, range | 3.0 m, 0.35, 0.2–4.0 m, 40 m | Mean: xlsx high case; rest: Assumption | The Fig. 15 block needs the high case to hold the 1,500-day plan. The vein pinches and swells; it can pinch below the mining width |

**Hard data**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Number of samples | 338 | Ref04 (xlsx range 150–350) | |
| Sample split | Model B: 143 oxide / 195 sulphide. Model A: no quota (186 / 152 drawn) | Model B: Ref04 Table 2 | Model B samples within fixed ore-type quotas; model A keeps the draw of the `sgs-drs` branch (`oxide_sample_fraction=None`) |
| Minimum sample spacing | 3 m | Ref04, xlsx | |
| Sample type | Workface samples only (drill core or channel at drift and bench faces) | Ref04 (338 samples, Fig. 15) | The paper's data set; no exploration or infill drilling is added |
| Sample locations | A random level and a random position along strike, at the height of the level's drift, inside the vein | Assumption | Samples line up in rows over the whole vein, on both sides of the oxide/sulphide boundary, like Ref04 Fig. 15 |
| Samples per face | 1–4, within ±10 m along strike and ±1 m vertically | Assumption | Consecutive faces of an advancing heading are sampled together, so samples come in small clusters |
| Preferential sampling | A face is kept with probability (1 + 11p)/12, where p is the high-NaCN probability of its zone | Assumption | Model B applies it within the Table 2 ore-type quotas (raw mean 2.503 kg/t); count matching does not remove the within-domain sampling bias. Model A applies it without quotas (raw mean 2.346 kg/t) |
| Measurement noise | 0.10 kg/t | Assumption | Roll-test repeatability. Each measured value is then kept inside the Ref04 Table 2 range of its ore type |

**Declustering, variogram and SGS**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| Cell sizes tested | 24 sizes from 5 to 120 m, 9 origin offsets each | Assumption (xlsx gives 5–60 m) | Range widened so the minimum of the curve is clearly inside it |
| Cell size rule | Minimum weighted mean | xlsx (Esri; Wilde and Deutsch 2007) | Sampling is preferential toward high values |
| Variogram | Nugget 0.15; spherical 0.31 (25/60 m); spherical 0.54 (150/90 m); major axis 35° | Ref04 Table 3, xlsx | Used unchanged |
| SK mean | Model B: zero in each independently transformed oxide/sulphide domain (`domains="contact"`). Model A: the declustered normal-score mean of each zone (`domains="none"`, `zone_means=True`) | Modelling choice | Simple Kriging is required by the brief |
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
| Ore routing | Model B: geological contact. Model A: threshold 2.4 kg/t | Geological interpretation; threshold from xlsx | The paper does not publish simulated-block classification logic |
| Stope slice length | 16 m (4 nodes) | Ref04 Fig. 14 | Fig. 14 shows 15 m bench stopes; 16 m is the nearest multiple of the 4 m grid |
| Mine plan | Model A: fixed bench-and-fill schedule, 5 levels worked at once, staggered. Model B: the same order split into an oxide and a sulphide front, mixed each period at the Fig. 19a sulphide share and nameplate tonnage | Ref04 Fig. 18b, Fig. 19a and p. 12 | Ref04 fixes the sequence "regardless of the incoming operational data" and controls the feed through blending and stockpiling; Fig. 18b shows one drift row and four stope rows active in period 35. Each level starts when the one before it is a fifth done, by tonnage. Mean throughput error against Ref04 Tables 6–7 at Y/X 0–90%: one level at a time 10.7% (demo); this plan 5.4% (demo) and 6.3% (full run). A plan made from the E-type map to hold the stage's average blend (`blend_plan`, off; not in Ref04) gave 4.9% and 6.3% |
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
| Maximum surge rate | Model B: uncapped (`None`). Model A: 2× the mill rate (`max_surge_factor=2.0`) | Ref04 p. 14 (uncapped); 2×: Assumption | Ref04 lets the mine surge "to whatever level ensures regular downstream processing"; model A keeps the engineering limit of the `sgs-drs` branch |
| Stockpile pad capacity | Model B: uncapped (`None`). Model A: 2X (`stockpile_capacity_factor=2.0`) | No hard limit published; 2X: Assumption | Model B's Stage 2 pad reaches 163 kt (X = 8 kt, Y/X = 0) |
| Response to the likely stockout | Single-ore contingency feed | Ref04 p. 15 | The option `surge_on_likely_stockout` (mine surge instead) is outside Ref04's rules; it is off and not used in any result |

**Economics and metallurgy**

| Parameter | Value | Source | Reason |
|---|---|---|---|
| NaCN price | USD 2,500/t | Ref04, xlsx (1,800–3,000) | |
| Au, Ag price | USD 2,500/oz, USD 30/oz | Assumption | Conservative round values, below 2025–26 market prices; they only scale the $ KPIs |
| Recoveries: regular / sulphide-only / oxide-only | Au 93.5 / 92.7 / 93.5%, Ag 85.7 / 84.0 / 85.7% | Ref04 Table 1 | Means of the oxide-only days (1–6) and the all-sulphide days (7–10). A regular blend is assumed to recover like the oxide feed the plant was designed for. Ag fell to 77% by day 10, so a long sulphide contingency may lose more than this mean |

**3D views** (`Geometry3DConfig`): vein dip 70° and undulations are assumptions used only to draw `17_samples_3d.png`, `18_cross_section.png` and `19_sgs_views.png`. They do not affect the simulation.

## Reproducibility

Every random draw comes from `numpy.random.SeedSequence` keys (master seed, realization, panel). Realization *i* is always the same, however many realizations or workers are used.

The worker processes run single-threaded BLAS (`pipeline._workers` sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` to 1). On 8 December 2026, realizations 0 and 99 of both models were recomputed this way and matched the cached float32 values exactly. With multi-threaded BLAS they differed by up to 1.3 × 10⁻⁴ kg/t, from the different order of floating-point sums.
