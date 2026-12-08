"""Central configuration for the SGS-DRS project.

Every number used by the pipeline lives here, grouped by subsystem. Baseline values
come from ``MIME527_SGS-DRS_parameters.xlsx``; the source of each value is noted in
the comment next to it ("Ref04" = Ordenes et al. 2026, Applied Earth Science).

Units: metres, tonnes, days, kg NaCN per tonne of ore (kg/t), USD.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple


# --------------------------------------------------------------------------------------
# Geometry of the vein long section
# --------------------------------------------------------------------------------------
@dataclass
class GridConfig:
    """2D long section of the vein: x = along strike, z = depth below the top level.

    The vein is narrow (about 3 m), so it is represented by its plane. Nodes are 4 m apart,
    which matches the 4 m x 4 m drift cross-section and the paper's 4 m re-block (Ref04).
    """

    node_spacing: float = 4.0          # m  (Ref04: 4 m re-block)
    # Model block sized like the Ref04 Fig. 15 profile (about 1,200 m along strike and
    # 400-500 m of levels around the oxide/sulphide boundary).
    nx: int = 300                      # nodes along strike -> 1200 m model extent
    nz: int = 120                      # nodes down dip     -> 480 m (30 levels of 16 m)
    # The vein fills most of this block (SyntheticGeologyConfig.vein_*); nodes outside it
    # are not sampled or mined.
    panel_nx: int = 60                 # nodes per panel along strike
    panel_nz: int = 40                 # nodes per panel down dip -> 2400 nodes / panel
    level_spacing: float = 16.0        # m  (El Penon NI 43-101: 16 m levels; Ref04 stope height)

    @property
    def length(self) -> float:
        return self.nx * self.node_spacing

    @property
    def depth(self) -> float:
        return self.nz * self.node_spacing


# --------------------------------------------------------------------------------------
# Synthetic ("true") geology used only to generate fictitious hard data and grades
# --------------------------------------------------------------------------------------
@dataclass
class SyntheticGeologyConfig:
    """Parameters of the fictitious orebody from which the hard data and grades come.

    NaCN zoning follows the profile in Ref04 Fig. 3: oxide zone above the paleo water table,
    supergene band (chalcocite/covellite) just below it, primary sulphide zone deeper.

    ore_type_model "zone" (default): the ore type is the location. Everything above the
    contact is oxide, everything below it (supergene band and primary zone) is sulphide; no
    oxide lies deeper. NaCN follows Ref04 Table 2 per ore type (oxide 1.61 +- 0.84, sulphide
    3.22 +- 1.08 kg/t), so sulphide can need little NaCN (Table 2 minimum 0.63 kg/t, e.g.
    chalcopyrite) and oxide a lot (maximum 3.49 kg/t).
    ore_type_model "patches" (the earlier model): high- and low-NaCN patches in every zone, in
    the shares p_high_*; the ore type is then the high-NaCN facies, not the location.
    NaCN within each zone has the Ref04 Table 3 spatial structure.
    """

    seed: int = 20261201
    # Vein outline in the long section: a boxy superellipse with a slightly ragged edge that
    # fills most of the block, like the mined profile of Ref04 Fig. 15
    vein_center_x: float = 600.0                 # m
    vein_center_z: float = 240.0                 # m
    vein_half_length: float = 590.0              # m along strike
    vein_half_height: float = 234.0              # m down dip
    vein_shape_exponent: float = 6.0             # 2 = ellipse, larger = boxier
    vein_outline_roughness: float = 0.03         # relative amplitude of the ragged edge
    vein_taper_fraction: float = 0.05            # width thins to zero over this last share of the outline
    ore_type_model: str = "zone"                 # "zone" | "patches" (see the docstring)
    # Oxide/sulphide contact (paleo water table, top of the supergene band):
    #   "fig15": the dashed line digitized from Ref04 Fig. 15 (Level, m), placed on the grid
    #            with Level = contact_level_datum - depth (no published datum: grid top = Level 600,
    #            the same assumption as Ref04PlanConfig.level_datum)
    #   "synthetic": the wavy, fault-offset line below (water_table_depth, waves and faults)
    contact: str = "fig15"
    contact_level_datum: float = 600.0           # m, Level of the grid top (must equal Ref04PlanConfig.level_datum)
    # m, added to the contact depth (+ = deeper). Ref04 gives the contact's shape (Fig. 15) but
    # no datum for our grid, so its height is a free assumption. -28 m (calibration): the vein
    # then holds the sulphide and oxide ore that the Fig. 19a shares need over P1-P50 at the
    # nameplate tonnage (fronts plan: >= 1,121 kt sulphide and >= 2,305 kt oxide; -25 to -29 m
    # works). At 0 m the sulphide front runs out in P42.
    contact_shift: float = -28.0
    # Paleo water table for contact = "synthetic": mean depth, undulation and fault throws.
    # A negative throw lifts the boundary east of the fault (as at about 780 m in Fig. 15).
    water_table_depth: float = 240.0             # m below the top; no published depth, read off Ref04 Fig. 15/17 (mid-profile)
    water_table_wave_amplitude: float = 12.0     # m, RMS of the irregular undulation
    water_table_wave_length: float = 1200.0      # m, longest wavelength (shortest about 60 m)
    fault_drag_width: float = 8.0                # m, each throw is taken up over a short drag zone
    faults: Tuple[Tuple[float, float], ...] = ((180.0, -15.0), (450.0, 20.0), (760.0, -60.0), (1080.0, 35.0))
    # Three zones as in Ref04 Fig. 3: oxide above the water table, a supergene Cu-sulphide band
    # just below it, and the primary sulphide zone deeper.
    supergene_thickness: float = 50.0            # m, band below the water table
    boundary_width: float = 4.0                  # m, sharpness of zone boundaries
    # Share of high-NaCN (Ore 1) ground in each zone (ore_type_model "patches" only)
    p_high_oxide_zone: float = 0.15              # sulphide relics; Stage 1 feed about 30% sulphide (Ref04 Figs. 19a, 22: about 28-30%)
    p_high_supergene: float = 0.85               # chalcocite, covellite: strongly cyanicidal
    p_high_primary: float = 0.42                 # chalcopyrite (not cyanicidal) mixed with bornite, rhodochrosite;
                                                 # Stage 2 feed about 43% sulphide (Ref04 Table 7 at Y/X = 0: about 43%)
    # The high-NaCN patches and the NaCN values follow the Ref04 Table 3 variogram (see
    # build_true_orebody). Correlation between the NaCN value and the latent facies field:
    nacn_facies_correlation: float = 0.9       # gives the Table 3 variogram within about 0.05
    # NaCN consumption per ore type (Ref04 Table 2)
    oxide_nacn_mean: float = 1.61
    oxide_nacn_sd: float = 0.84
    oxide_nacn_min: float = 0.064
    oxide_nacn_max: float = 3.49
    sulphide_nacn_mean: float = 3.22
    sulphide_nacn_sd: float = 1.08
    sulphide_nacn_min: float = 0.63
    sulphide_nacn_max: float = 5.61
    # Au / Ag grades (deterministic for all realizations, Ref04). Narrow-vein gold sits in
    # plunging ore shoots separated by low-grade vein, with a large short-scale component.
    # Chosen so the Fig. 15 block holds Ref04's 50-month feeding plan: about 3.3 Mt of ore at
    # the Ref04 throughputs (Tables 6-7). Ref04 gives no grades or tonnage for the block.
    au_log_mean: float = 1.5                     # ln(g/t); median Au about 4.5 g/t
    au_log_sd: float = 0.5                       # coefficient of variation near 0.55 (4 m blocks)
    shoot_range_major: float = 160.0             # m, along the shoot plunge
    shoot_range_minor: float = 35.0              # m, across the shoot
    shoot_plunge_deg: float = 60.0               # deg below horizontal, in the vein plane
    shoot_variance_share: float = 0.65           # share of log-variance in the shoots
    local_grade_range: float = 15.0              # m, short-scale structure
    grade_nugget_share: float = 0.15             # share of log-variance that is pure nugget
    ag_to_au_ratio: float = 22.0                 # Ag g/t per Au g/t (Ref04 Table 1 is about 20-30)
    # Vein true width: pinches and swells around the mean (lognormal, correlated)
    width_mean: float = 3.0                      # m (xlsx high case; fills the 1,500-day plan)
    width_log_sd: float = 0.35
    width_min: float = 0.2                       # m, the vein can pinch below the mining width
    width_max: float = 4.0                       # m
    width_correlation_range: float = 40.0        # m


# --------------------------------------------------------------------------------------
# Hard data (fictitious workface samples)
# --------------------------------------------------------------------------------------
@dataclass
class HardDataConfig:
    """Fictitious workface samples (xlsx 'Hard data' section; Ref04 Fig. 15).

    As in Ref04, all samples are workface samples (drill core or channel samples taken at
    mining faces and classified in situ), scattered over the levels of the vein. Sulphide
    ground is sampled more often, so cell declustering has a bias to correct (Ref04: naive
    mean 2.53, declustered mean 2.26 kg/t).
    """

    n_samples: int = 338                       # Ref04: 338 (xlsx range 150-350)
    # Table 2 in-situ ore types; scale with n_samples, rounded to nearest integer.
    # None reproduces the old unstratified draw.
    oxide_sample_fraction: float | None = 143 / 338
    min_spacing: float = 3.0                   # m (Ref04)
    preferential_sulphide_weight: float = 12.0 # faces in all-sulphide zones are 12x likelier to be sampled
    max_samples_per_face: int = 4              # 1-4 samples per sampled face
    face_spread: float = 10.0                  # m along strike around the face
    measurement_noise_sd: float = 0.10         # kg/t, roll-test repeatability


# --------------------------------------------------------------------------------------
# Declustering
# --------------------------------------------------------------------------------------
@dataclass
class DeclusterConfig:
    """Cell declustering (xlsx 'Declustering'; Deutsch's cell declustering)."""

    min_cell: float = 5.0          # m
    max_cell: float = 120.0        # m
    n_cells: int = 24              # number of cell sizes tested
    n_offsets: int = 9             # grid origin offsets averaged per cell size
    # Sampling is preferential toward high values, so pick the cell size with the minimum
    # weighted mean (Esri Geostatistical Analyst / Deutsch).
    choose: str = "min"


# --------------------------------------------------------------------------------------
# Variogram (normal-score units)
# --------------------------------------------------------------------------------------
@dataclass
class VariogramStructure:
    """One spherical structure with 2D geometric anisotropy."""

    sill: float
    range_major: float
    range_minor: float


@dataclass
class VariogramConfig:
    """Nugget + two spherical structures (Ref04 Table 3).

    Ref04 gives the major direction as azimuth 0 / dip 35 deg in 3D. In the 2D vein plane
    this becomes an axis inclined 35 deg from horizontal. Total sill = 1 (normal scores).
    """

    nugget: float = 0.15                                      # xlsx: 0.15 (0.10-0.30)
    structures: Tuple[VariogramStructure, ...] = (
        VariogramStructure(sill=0.31, range_major=25.0, range_minor=60.0),
        VariogramStructure(sill=0.54, range_major=150.0, range_minor=90.0),
    )
    major_angle_deg: float = 35.0  # angle of the major axis below horizontal, in the vein plane

    @property
    def total_sill(self) -> float:
        return self.nugget + sum(s.sill for s in self.structures)


# --------------------------------------------------------------------------------------
# Sequential Gaussian Simulation
# --------------------------------------------------------------------------------------
@dataclass
class SGSConfig:
    """SGS with Simple Kriging and an expanding Cholesky factor, one panel at a time.

    Neighbourhood: each panel is kriged with every node already simulated in that panel,
    plus hard data within ``search_radius`` of the panel and the nodes of already-simulated
    neighbouring panels inside a ``border_width`` strip (stops seams between panels).
    """

    sk_mean: float = 0.0               # global SK mean in normal-score space (declustered N(0,1))
    # Simulation domains:
    #   "contact" (default; needs SyntheticGeologyConfig.ore_type_model = "zone"): a hard boundary
    #     at the mapped oxide/sulphide contact. The oxide and the sulphide domain are each
    #     declustered, normal-score transformed (tails at their Table 2 range) and simulated
    #     with only their own data, then merged. The usual treatment of a sharp, known contact.
    #   "none": one domain for the whole vein (the earlier setting, with zone_means)
    domains: str = "contact"
    # Context-supported means (domains = "none" only): one declustered SK mean per geological
    # zone (oxide, supergene, primary), with the zone boundaries taken from the paleo water table.
    zone_means: bool = True
    # Simulate the whole model rectangle (True) or only the nodes inside the vein outline.
    # Only vein nodes are ever sampled or mined either way.
    simulate_full_rectangle: bool = True
    search_radius: float = 150.0       # m (xlsx; equals the long variogram range)
    max_hard_data: int = 64            # cap on hard data per panel (xlsx: 48, range 12-64)
    border_width: float = 12.0         # m strip of neighbouring panel nodes used as data
    max_border_nodes: int = 160        # cap on border nodes (keeps the factor at most 2400 + 64 + 160 = 2624)
    n_realizations: int = 100          # xlsx: 100 (range 20-200); `python -m sgs_drs demo` uses 3
    master_seed: int = 527


# --------------------------------------------------------------------------------------
# Mine plan
# --------------------------------------------------------------------------------------
@dataclass
class MineConfig:
    """Bench-and-fill mine plan (Ref04 Fig. 14 and 18; El Penon NI 43-101)."""

    density: float = 2.45              # t/m3 (El Penon NI 43-101)
    cutoff_aueq: float = 2.8           # g/t AuEq, AuEq = Au + Ag/60 (Ref04), after dilution
    min_mining_width: float = 1.2      # m (El Penon NI 43-101 minimum shape width); thinner
                                       # vein is mined at this width, diluting the grade
    ag_to_aueq_divisor: float = 60.0
    ore_type_threshold: float = 2.4    # kg/t NaCN: >= threshold is Ore 1 (sulphide) (xlsx)
    stope_length_nodes: int = 4        # 16 m stope slices along strike (Ref04 Fig. 14: 15 m stopes;
                                       # 16 m is the nearest multiple of the 4 m grid)
    access_x: float = 600.0            # m, ramp access at mid-strike (vein centre)
    levels_per_block: int = 3          # 48 m mining blocks: taken top-down, levels bottom-up inside
    open_levels: int = 5               # levels worked at once, staggered (Ref04 Fig. 18b, period 35:
                                       # one drift row and four stope rows active)
    # Option, off as in Ref04: plan the order from the E-type map (mine_plan.blend_schedule)
    # to hold the expected feed blend steady. Ref04 fixes the sequence regardless of the NaCN.
    blend_plan: bool = False
    plan_stage1_tpd: float = 1700.0    # t/d planned in Stage 1 (Ref04 p. 16: "roughly 1.7 kt/day")
    plan_target: str = "steady"        # "steady": hold each stage's expected average Ore 1 share;
                                       # "productive": hold the A / C blend (20% / 40%), which starves
                                       # B and D of sulphide (tested: further from Ref04)
    parcel_target_tonnes: float = 2000.0
    # Mine plan of the main runs: "fronts" (fronts_plan.py: an oxide front above the contact
    # and a sulphide front below it, mixed per period in the Fig. 19a sulphide shares) or
    # "legacy" (one staggered top-down front, build_mining_sequence)
    plan: str = "fronts"
    plan_capacity: str = "nameplate"   # ore per period of the "fronts" plan: "nameplate" or "fig19"
    # Which pile each block goes to: "zone" (by location: below the contact is Ore 1),
    # "threshold" (SGS NaCN >= ore_type_threshold) or "facies" (synthetic Ore 1 ground; the
    # same as "zone" when SyntheticGeologyConfig.ore_type_model = "zone")
    ore_routing: str = "zone"


@dataclass
class Ref04PlanConfig:
    """Reconstruction of the Ref04 Fig. 18b schedule (ref04_plan.py). Not used by the legacy
    plan; ``python -m sgs_drs plan-compare`` runs both.

    Datum: Ref04 Fig. 15 gives Level (m, up) from 100 to 600 and North 0-1,200 m; the model
    grid has depth z (m, down) from its top. Assumed: grid top z = 0 is Level ``level_datum``,
    so Level = level_datum - z (600 -> the grid covers Levels 120-600). North = model x.
    """

    level_datum: float = 600.0          # Level (m) of the grid top; assumption, no published datum
    # Panel of Fig. 18b: 15 columns x 6 lifts (each lift: a stope row above a drift row)
    panel_center_x: float = 600.0       # m; centred on the ramp access (MineConfig.access_x), so
                                        # Fig. 18b's access column 8 is the ramp
    placement: str = "crossing"         # "crossing" | "above" | "below" the synthetic contact, or "manual"
    panel_top_level: float = 0.0        # Level of the panel top for placement = "manual"
    column_nodes: int = 4               # 16 m columns (Fig. 14: 15 m stopes; nearest 4 m multiple)
    stope_rows: int = 3                 # 12 m stope above a 4 m drift = one 16 m level (legacy grid);
                                        # 4 gives 16 m stopes + 4 m drift = 20 m lifts
    drift_rows: int = 1                 # 4 m x 4 m development (Fig. 14)
    # Ore/waste decision: "cell" (each 4 m node, the legacy rule) or "unit" (one decision per
    # physically mined stope or drift segment, on its tonnage-weighted diluted AuEq)
    cutoff_unit: str = "cell"
    # Planned ore per period for the inferred part of the schedule: "nameplate" (productive
    # regular rate x campaign days: A 2,000 x 29 in P1-P26, C 2,750 x 29 from P27) or "fig19"
    # (Ref04 Fig. 19a totals; a calibration, labelled as such)
    capacity: str = "nameplate"
    # Order of delivery inside a period: "round_robin" (one mining unit from each active
    # heading in turn), "heading" (drain each heading before the next) or "blend" (the
    # period's ore delivered as one uniform mix)
    delivery_order: str = "round_robin"
    # Access of the rest of the section on the levels the panel crosses: "panel" (the panel is
    # on the ramp, so those levels open only when the panel's drift reaches its edge, P19-P35)
    # or "independent" (those levels have their own access and keep the legacy timing)
    remainder_access: str = "panel"
    max_periods: int = 400              # inferred periods are numbered on past P50 until the plan is empty



# --------------------------------------------------------------------------------------
# Discrete Rate Simulation
# --------------------------------------------------------------------------------------
@dataclass
class OperatingConfiguration:
    """One plant configuration (Ref04 Tables 4 and 5).

    Regular mode: mill at ``throughput`` with ``sulphide_fraction`` of Ore 1 in the feed.
    Contingency mode: the likely stockout has happened, so the feed is a single ore type
    at ``contingency_throughput``: all sulphide in the productive configurations (A, C),
    all oxide in the recuperative ones (B, D). Mine surging uses the regular columns.
    """

    name: str
    throughput: float                 # t/d
    sulphide_fraction: float          # share of Ore 1 (sulphide) in the regular feed
    nacn: float                       # kg/t, regular and mine surging
    contingency_throughput: float     # t/d
    contingency_nacn: float           # kg/t


@dataclass
class StageConfig:
    productive: OperatingConfiguration
    recuperative: OperatingConfiguration
    target_stock: float               # X, t (total of both stockpiles)
    critical_ore2: float              # Y, t (oxide level that triggers the recuperative config)


def default_stage1() -> StageConfig:
    return StageConfig(
        productive=OperatingConfiguration("A", 2000, 0.20, 1.9, 1300, 3.2),
        recuperative=OperatingConfiguration("B", 1700, 0.45, 2.3, 850, 1.6),
        target_stock=5000.0,
        critical_ore2=0.75 * 5000.0,
    )


def default_stage2() -> StageConfig:
    return StageConfig(
        productive=OperatingConfiguration("C", 2750, 0.40, 2.3, 1790, 3.2),
        recuperative=OperatingConfiguration("D", 2340, 0.55, 2.5, 1170, 1.6),
        target_stock=8000.0,
        critical_ore2=0.75 * 8000.0,
    )


@dataclass
class DRSConfig:
    """DRS settings.

    Follows the Parameters / ControlVars dataclasses of Mining-Project/config.py:
      parameter_DurationOfProductionCampaigns -> campaign_days (34 there, 29 here per Ref04)
      parameter_DurationOfShutdowns           -> shutdown_days
      controlVariable_DurationOfContingencySegments -> contingency_segment_days
      controlVariable_TargetOreStockLevel     -> StageConfig.target_stock (X)
      controlVariable_CriticalOre2Level       -> StageConfig.critical_ore2 (Y)
      parameter_Mode{A,B}Ore{1,2}MillingRate  -> OperatingConfiguration throughput x blend
    """

    stage1: StageConfig = field(default_factory=default_stage1)
    stage2: StageConfig = field(default_factory=default_stage2)
    stage2_start_day: float = 780.0        # start of P27 (26 periods of 30 days)
    period_days: float = 30.0              # one Ref04 period: 29-day campaign + 1-day shutdown
    horizon_days: float = 1500.0           # 50 periods (Ref04)
    campaign_days: float = 29.0            # Ref04
    shutdown_days: float = 1.0             # Ref04
    contingency_segment_days: float = 1.0  # re-check interval while in contingency
    # Ref04 p. 14: surge enough to maintain the regular blend and throughput. No mine-rate
    # ceiling or pad capacity is published. None removes those extra constraints; set both
    # factors to 2.0 for the previous engineering sensitivity. A parcel containing none of
    # the missing ore cannot support the blend at any finite rate: use contingency until
    # the regular blend is feasible again (an explicit reconstruction assumption).
    max_surge_factor: float | None = None
    stockpile_capacity_factor: float | None = None
    # Mine response to the likely stockout (Ore 2 out in A/C, Ore 1 out in B/D). False (Ref04
    # p. 15, used in every result): the plant drops to the single-ore contingency feed. True,
    # outside Ref04's rules and not used: the mine surges to refill the empty pile while the
    # mill keeps its regular blend (and rate, up to max_surge_factor); the contingency feed is
    # used only once the pad is full.
    surge_on_likely_stockout: bool = False
    # NaCN dose charged to the feed (headline nacn_kgpt and cost):
    #   "mode": fixed doses from Tables 4-5; not a verified reconstruction of Arena's
    #           dose calculation (these averages cannot reproduce Table 7 at its throughput)
    #   "block" (default): the SGS NaCN of the blocks actually fed, i.e. the tonnage-weighted
    #           NaCN of the pile contents drawn by the mill. The mode then sets only the mill rate
    #           and the blend. Both are always accumulated; this only picks the headline.
    nacn_dose: str = "block"


# --------------------------------------------------------------------------------------
# Economics and metallurgy
# --------------------------------------------------------------------------------------
@dataclass
class EconomicsConfig:
    nacn_price: float = 2500.0          # USD/t NaCN (Ref04 baseline; xlsx range 1800-3000)
    au_price: float = 2500.0            # USD/oz (assumption, conservative: below 2025-26 market prices)
    ag_price: float = 30.0              # USD/oz (assumption, conservative)
    grams_per_oz: float = 31.1035
    # Recoveries: means of Ref04 Table 1. Oxide-only feed (days 1-6): Au 93.5%, Ag 85.7%.
    # All-sulphide feed (days 7-10): Au 92.7%, Ag 84.0%. A regular blend is assumed to
    # recover like the oxide feed the plant was designed for.
    au_recovery_regular: float = 0.935
    ag_recovery_regular: float = 0.857
    au_recovery_sulphide_contingency: float = 0.927
    ag_recovery_sulphide_contingency: float = 0.840
    au_recovery_oxide_contingency: float = 0.935
    ag_recovery_oxide_contingency: float = 0.857


# --------------------------------------------------------------------------------------
# Experiment
# --------------------------------------------------------------------------------------
@dataclass
class ExperimentConfig:
    """Policy sweep (Ref04: Y/X in {0,10,25,50,75,90,100}%, three X values per stage)."""

    y_over_x: Tuple[float, ...] = (0.0, 0.10, 0.25, 0.50, 0.75, 0.90, 1.0)
    stage1_targets: Tuple[float, ...] = (4000.0, 5000.0, 6000.0)
    stage2_targets: Tuple[float, ...] = (6000.0, 8000.0, 10000.0)
    n_workers: int = 0                  # 0 = use all CPU cores minus one


# --------------------------------------------------------------------------------------
# 3D placement of the vein and the samples (for 3D views only)
# --------------------------------------------------------------------------------------
@dataclass
class Geometry3DConfig:
    """Puts the 2D long section back into 3D for visualisation.

    The SGS works in the vein plane (Ref04's 2D simplification). In 3D the vein is a thin
    sheet dipping 70 deg, with gentle undulations, and the workface samples are points on
    that sheet. None of this changes the simulation.
    """

    vein_dip_deg: float = 70.0              # dip of the vein toward +y
    undulation_amplitude: float = 8.0       # m, waviness of the vein surface
    undulation_wavelength: float = 380.0    # m, longest undulation


@dataclass
class ProjectConfig:
    grid: GridConfig = field(default_factory=GridConfig)
    geology: SyntheticGeologyConfig = field(default_factory=SyntheticGeologyConfig)
    hard_data: HardDataConfig = field(default_factory=HardDataConfig)
    decluster: DeclusterConfig = field(default_factory=DeclusterConfig)
    variogram: VariogramConfig = field(default_factory=VariogramConfig)
    sgs: SGSConfig = field(default_factory=SGSConfig)
    mine: MineConfig = field(default_factory=MineConfig)
    ref04_plan: Ref04PlanConfig = field(default_factory=Ref04PlanConfig)
    drs: DRSConfig = field(default_factory=DRSConfig)
    economics: EconomicsConfig = field(default_factory=EconomicsConfig)
    experiment: ExperimentConfig = field(default_factory=ExperimentConfig)
    geometry3d: Geometry3DConfig = field(default_factory=Geometry3DConfig)
    output_dir: str = "output"
    # Name of the model preset (MODELS below). It labels the output folders and the SGS
    # cache; the settings themselves are in the sub-configs. The defaults above are "contact".
    model: str = "contact"


# --------------------------------------------------------------------------------------
# Model presets
# --------------------------------------------------------------------------------------
# Two models of how the ore type (Ore 1 / Ore 2) arises and how the mine reaches it. Both use
# the same grid, variogram (Ref04 Table 3), NaCN statistics (Table 2), DRS logic, policies
# and economics; they differ only in the settings below.
#
#   A "threshold" (the sgs-drs branch): high- and low-NaCN patches in every geological zone,
#     split by the synthetic paleo water table; preferential sampling without ore-type
#     quotas; one SGS domain with zone means; one staggered top-down mine plan; a block is
#     Ore 1 when its simulated NaCN is >= 2.4 kg/t, so the ore split changes with the
#     realization; mine surge capped at 2x the mill rate and stockpile pad at 2X.
#   B "contact" (the paper-alignment branch, default): the ore type is the location, oxide
#     above the Ref04 Fig. 15 contact (moved up 28 m) and sulphide below it; Table 2 sample
#     split (143 oxide / 195 sulphide); oxide and sulphide simulated as separate SGS domains;
#     two-front mine plan at the Fig. 19a sulphide shares; routing by location, so the ore
#     split is the same in every realization; no surge or pad cap (Ref04 publishes none).
MODELS: dict[str, dict[str, dict[str, object]]] = {
    "threshold": {
        "geology": {"ore_type_model": "patches", "contact": "synthetic", "contact_shift": 0.0},
        "hard_data": {"oxide_sample_fraction": None},
        "sgs": {"domains": "none"},
        "mine": {"plan": "legacy", "ore_routing": "threshold"},
        "drs": {"max_surge_factor": 2.0, "stockpile_capacity_factor": 2.0},
    },
    "contact": {
        "geology": {"ore_type_model": "zone", "contact": "fig15", "contact_shift": -28.0},
        "hard_data": {"oxide_sample_fraction": 143 / 338},
        "sgs": {"domains": "contact"},
        "mine": {"plan": "fronts", "ore_routing": "zone"},
        "drs": {"max_surge_factor": None, "stockpile_capacity_factor": None},
    },
}
DEFAULT_MODEL = "contact"


def model_config(model: str = DEFAULT_MODEL) -> ProjectConfig:
    """A ProjectConfig with the settings of model preset ``model`` ("threshold" or "contact")."""
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}; choose from {tuple(MODELS)}")
    cfg = ProjectConfig(model=model)
    for section, values in MODELS[model].items():
        sub = getattr(cfg, section)
        for name, value in values.items():
            if not hasattr(sub, name):
                raise AttributeError(f"{section} has no setting {name!r}")
            setattr(sub, name, value)
    return cfg
