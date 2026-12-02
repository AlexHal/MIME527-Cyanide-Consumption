# MIME527-Cyanide-Consumption

MIME 527 term project (Fall 2026): Sequential Gaussian Simulation (SGS) integrated into a Discrete Rate Simulation (DRS), applied to cyanide (NaCN) consumption control in a narrow-vein Au-Ag mine. The project follows Órdenes et al. (2026), *Applied Earth Science* (`Ref04_...pdf`), set in an El Peñón-like operation.

The brief and rubric are in `2026 - Term Project - Description and Rubric.pdf`. Parameter values and their sources are in `MIME527_SGS-DRS_parameters.xlsx`, and they are mirrored in `sgs_drs/config.py`. `Mining-Project/` is the earlier stockpile DRS, kept for reference only.

## Quick start

```bash
pip install -r requirements.txt
python -m sgs_drs demo            # 4 realizations, full policy sweep, a few minutes on first run
python -m sgs_drs full            # 100 realizations, about 30 min for the SGS the first time (then cached)
python -m sgs_drs single --yx 0.75   # one realization and one policy; prints every KPI
python -m pytest tests            # 25 tests
```

Outputs are written to `output/<command>/`:
- `figures/`: hard data map, declustering, histograms, variograms, realizations, histogram reproduction, feed profile, KPIs vs. policy, trade-off, costs, mode shares, stockpile trace
- `kpi_runs.csv`: one row per realization × policy × stage
- `policy_summary.csv` / `.md`: Ref04 Table 6-7 style summary with P10/P50/P90
- `nacn_savings.csv` / `.md`: Ref04 Table 8 style comparison of Y/X = 0 against Y/X = 75%
- `validation.json`: checks that realizations honour the hard data, histogram and variogram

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
| `grid.py` | 1600 m × 768 m vein long section, 4 m nodes, 32 panels of 2,400 nodes, 48 levels of 16 m |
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
| `kpi.py` | KPIs per stage |
| `pipeline.py` | Setup, parallel cached SGS, parallel DRS sweep |
| `report.py`, `plots.py` | Tables, validation and figures |

## Synthetic orebody

The hard data are fictitious, as the brief allows. They are sampled from a synthetic narrow vein built to resemble El Peñón (see figures 14 and 15):

- **NaCN zoning (Ref04 Fig. 3).** A wavy paleo water table, offset by four faults, separates three zones:
  - an oxide zone above it, about 10% high-NaCN ground
  - a 50 m supergene band just below it (cyanicidal chalcocite/covellite), about 82% high-NaCN
  - a deeper primary sulphide zone, about 49% high-NaCN, because chalcopyrite is not cyanicidal while bornite strands and rhodochrosite are

  Zone boundaries are sharp, and high- and low-NaCN strands alternate over about 12 m (median) along a drift.
- **Gold.** It sits in ore shoots plunging 60° in the vein plane, plus short-scale structure and a nugget: mean 4.3 g/t, coefficient of variation 1.3. Au and Ag are deterministic, the same in every realization (Ref04).
- **Vein width.** It pinches and swells (mean 2.0 m, P10–P90 1.2–2.9 m). Stopes are mined at least 1.2 m wide and drifts at 4 m, so thin vein and drifts are diluted with wall rock.
- **Result.** About 41% of stope blocks and about two thirds of drift blocks fall below the 2.8 g/t AuEq cutoff. The plan yields about 3.6 Mt of ore at about 6 g/t Au and 134 g/t Ag.

The random fields use an exponential covariance (spectral method), so the textures are rough rather than smooth.

## Key modelling choices

- **Simple Kriging (SK) in normal-score space with mean 0.** That is the mean of the declustered distribution, as the brief requires. Ref04 used Ordinary Kriging. SK assumes a stationary mean, so it smooths out the depth trend in sulphide content wherever data are sparse. This should be discussed in the report.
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
