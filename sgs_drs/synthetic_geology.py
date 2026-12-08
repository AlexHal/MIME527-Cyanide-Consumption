"""Fictitious "true" orebody used to create hard data, grades and vein widths.

This module stands in for reality. The SGS never sees these fields, only the samples drawn
from them (hard_data.py). Keeping the truth lets us check the SGS realizations against it.

NaCN zoning (after Ref04 Fig. 3), three zones split by the paleo water table (the oxide/
sulphide contact, from Ref04 Fig. 15 by default):
  * oxide zone above the contact
  * supergene band just below it (chalcocite, covellite)
  * primary sulphide zone deeper (chalcopyrite, with bornite strands and rhodochrosite)
ore_type_model "zone" (default): the ore type is the location, oxide above the contact and
sulphide below it, and the NaCN of each follows Ref04 Table 2 (so low-NaCN sulphide and
high-NaCN oxide both occur). ore_type_model "patches" (earlier model): inside each zone a
correlated latent field picks high-NaCN patches, so each zone keeps strands of the other type.
The NaCN fields have the spatial structure measured at El Penon (Ref04 Table 3: nugget and
two spherical structures, major axis dipping 35 deg), so the samples show a variogram like
Ref04 Fig. 16.

The vein is a ragged lens inside the model rectangle; it tapers toward its edges.

Au sits in plunging ore shoots separated by low-grade vein, with a strong short-scale
(nugget) component typical of narrow-vein gold. The vein width pinches and swells.

Random fields are generated with the spectral (circulant-embedding) method: from the
Table 3 model for NaCN, and from an exponential covariance (rough, realistic textures) for
the grades and the vein width.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import expit, ndtr, ndtri  # logistic, standard normal CDF and its inverse

from .config import SyntheticGeologyConfig, VariogramConfig, VariogramStructure
from .grid import Grid
from .random_utils import make_rng
from .variogram import VariogramModel


def _spectral_field(grid: Grid, rng: np.random.Generator, covariance, pad_m: float) -> np.ndarray:
    """Unconditional stationary field with mean 0 and variance 1 for a covariance C(dx, dz).

    Method: place C on a padded periodic grid, take its FFT (the spectrum), and colour white
    noise with the square root of the spectrum. The padding (``pad_m`` on each side, at least
    the longest range) keeps the periodic wrap-around from affecting the grid. Used only for
    the synthetic truth, not for the SGS.
    """
    c = grid.cfg
    pad = int(np.ceil(pad_m / c.node_spacing))
    ny, nx = c.nz + 2 * pad, c.nx + 2 * pad
    kz = np.fft.fftfreq(ny, 1.0 / ny) * c.node_spacing    # signed periodic offsets
    kx = np.fft.fftfreq(nx, 1.0 / nx) * c.node_spacing
    gx, gz = np.meshgrid(kx, kz)
    spectrum = np.maximum(np.real(np.fft.fft2(covariance(gx, gz))), 0.0)
    noise = rng.standard_normal((ny, nx))
    field = np.real(np.fft.ifft2(np.sqrt(spectrum) * np.fft.fft2(noise)))
    field = field[pad:pad + c.nz, pad:pad + c.nx]
    field = (field - field.mean()) / field.std()
    return field.ravel()


def variogram_random_field(grid: Grid, rng: np.random.Generator, vario: VariogramConfig) -> np.ndarray:
    """Unconditional field whose variogram is ``vario`` (nugget + spherical structures)."""
    model = VariogramModel(vario)
    return _spectral_field(grid, rng, model.covariance_from_offsets, model.max_range)


def gaussian_random_field(grid: Grid, rng: np.random.Generator, correlation_range: float,
                          angle_deg: float = 0.0, anisotropy_ratio: float = 1.0) -> np.ndarray:
    """Unconditional stationary N(0,1) field with an anisotropic exponential covariance.

    C(h) = exp(-3 h' / a), with h' the anisotropic distance and a the practical range.
    """
    a = np.deg2rad(angle_deg)

    def cov(gx, gz):
        h_major = gx * np.cos(a) + gz * np.sin(a)
        h_minor = -gx * np.sin(a) + gz * np.cos(a)
        return np.exp(-3.0 * np.hypot(h_major / correlation_range, h_minor / (correlation_range * anisotropy_ratio)))

    return _spectral_field(grid, rng, cov, 2 * correlation_range)


def _normal_scores_within(values: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Replace values by their normal scores, ranked separately inside each group."""
    out = np.empty(len(values))
    for g in np.unique(groups):
        idx = np.flatnonzero(groups == g)
        ranks = np.argsort(np.argsort(values[idx]))
        out[idx] = ndtri((ranks + 0.5) / len(idx))
    return out


def vein_outline(grid: Grid, cfg: SyntheticGeologyConfig, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Where the vein exists in the long section, and how far each node is from its edge.

    The outline is a superellipse |dx/a|^p + |dz/b|^p = r(theta)^p whose radius r(theta)
    is roughened with a random Fourier series, giving a ragged lens like a real vein's
    long section. Returns (inside mask, relative distance to the edge, 0 at the edge and
    growing inward).
    """
    dx = (grid.x - cfg.vein_center_x) / cfg.vein_half_length
    dz = (grid.z - cfg.vein_center_z) / cfg.vein_half_height
    p = cfg.vein_shape_exponent
    rho = (np.abs(dx) ** p + np.abs(dz) ** p) ** (1.0 / p)
    theta = np.arctan2(dz, dx)
    r = np.ones_like(theta)
    for k in range(2, 13):
        amp = cfg.vein_outline_roughness * rng.uniform(0.3, 1.0) / np.sqrt(k - 1)
        r = r + amp * np.cos(k * theta + rng.uniform(0, 2 * np.pi))
    edge_distance = (r - rho) / r
    return edge_distance > 0, edge_distance


# Ref04 Fig. 15 dashed oxide/sulphide contact (the boundary of the in-situ mineralogical
# classification; not the present-day water table). Centres of the visible dashes, digitized
# from the embedded figure image (axis fit residuals <= 3.2 m North, <= 1.1 m Level; dash
# thickness about 5 m of Level). Gaps where sample dots hide the line (North 233-330,
# 434-533, 638-697, 697-772) are interpolated; inside 697-772 the drawn line steps up steeply
# near North 750-770, so linear interpolation there is uncertain by up to about 40 m.
FIG15_CONTACT = np.array([
    (-8.9, 243.1), (26.5, 243.6), (61.6, 244.9), (95.4, 253.1), (129.8, 262.5), (164.5, 265.7),
    (199.3, 260.1), (233.3, 251.0), (330.5, 214.3), (365.7, 211.1), (400.5, 211.9), (433.8, 223.0),
    (533.2, 237.7), (567.5, 230.3), (602.8, 227.0), (637.8, 232.0), (697.3, 256.1), (772.3, 305.7),
    (807.5, 305.8), (845.3, 302.8), (878.5, 300.5), (913.6, 298.1), (948.5, 295.5), (983.5, 291.5),
    (1018.8, 287.6), (1053.5, 283.8), (1087.5, 279.0), (1123.2, 272.5), (1158.1, 268.0), (1189.4, 260.3)])


def fig15_contact_level(north: np.ndarray) -> np.ndarray:
    """Level (m) of the Fig. 15 contact at each North (m), linear between digitized points."""
    return np.interp(north, FIG15_CONTACT[:, 0], FIG15_CONTACT[:, 1])


def water_table_depth(x: np.ndarray, cfg: SyntheticGeologyConfig) -> np.ndarray:
    """Depth (m below the grid top) of the oxide/sulphide contact at strike position x.

    contact "fig15": the Ref04 Fig. 15 line at depth = contact_level_datum - Level.
    contact "synthetic": see _synthetic_water_table_depth. Both are moved by contact_shift.
    """
    x = np.asarray(x, float)
    if cfg.contact == "fig15":
        depth = cfg.contact_level_datum - fig15_contact_level(x)
    elif cfg.contact == "synthetic":
        depth = _synthetic_water_table_depth(x, cfg)
    else:
        raise ValueError(f"unknown contact {cfg.contact!r}")
    return depth + cfg.contact_shift


def _synthetic_water_table_depth(x: np.ndarray, cfg: SyntheticGeologyConfig) -> np.ndarray:
    """Depth of the synthetic paleo water table at strike position x: irregular undulation plus faults.

    The undulation is a seeded sum of sine waves with wavelengths from
    ``water_table_wave_length`` down to about 1/20 of it, amplitudes falling as 1/k^1.2
    (a rough, natural-looking curve rather than one regular wave), scaled to an RMS of
    ``water_table_wave_amplitude``. Each fault adds its throw over a short drag zone of
    ``fault_drag_width`` instead of a perfectly vertical step.
    """
    x = np.asarray(x, float)
    rng = make_rng(cfg.seed, 4)
    k = np.arange(1, 21)
    amp = k ** -1.2
    amp *= cfg.water_table_wave_amplitude / np.sqrt(np.sum(amp ** 2) / 2)   # RMS = wave amplitude
    phase = rng.uniform(0, 2 * np.pi, k.size)
    wave = np.sum(amp[:, None] * np.sin(2 * np.pi * k[:, None] * x.ravel()[None, :] / cfg.water_table_wave_length
                                        + phase[:, None]), axis=0).reshape(x.shape)
    depth = cfg.water_table_depth + wave
    for fx, throw in cfg.faults:
        depth = depth + throw * 0.5 * (1 + np.tanh((x - fx) / cfg.fault_drag_width))
    return depth


def high_nacn_probability(x: np.ndarray, z: np.ndarray, cfg: SyntheticGeologyConfig) -> np.ndarray:
    """Share of high-NaCN (Ore 1) ground by zone, with sharp (logistic) boundaries between
    zones. ore_type_model "zone": 0 above the contact, 1 below it."""
    wt = water_table_depth(x, cfg)
    w = cfg.boundary_width
    below_wt = expit((z - wt) / w)                                # 0 above, 1 below
    if cfg.ore_type_model == "zone":
        return below_wt
    if cfg.ore_type_model != "patches":
        raise ValueError(f"unknown ore_type_model {cfg.ore_type_model!r}")
    below_sg = expit((z - wt - cfg.supergene_thickness) / w)      # 1 in the primary zone
    in_supergene = below_wt - below_sg
    return (cfg.p_high_oxide_zone * (1 - below_wt) + cfg.p_high_supergene * in_supergene
            + cfg.p_high_primary * below_sg)


@dataclass
class TrueOrebody:
    """All synthetic fields on the grid (flat arrays, one value per node)."""

    is_sulphide: np.ndarray   # bool: Ore 1 ground (below the contact for ore_type_model "zone",
                              # the high-NaCN patches for "patches")
    nacn: np.ndarray          # kg/t
    au: np.ndarray            # g/t, undiluted
    ag: np.ndarray            # g/t, undiluted
    width: np.ndarray         # m, true vein width (0 outside the vein)
    vein: np.ndarray          # bool, node lies inside the vein outline
    zone: np.ndarray          # 0 oxide, 1 supergene, 2 primary
    sulphide_probability: np.ndarray


def _clipped(mean: float, sd: float, lo: float, hi: float, w: np.ndarray) -> np.ndarray:
    return np.clip(mean + sd * w, lo, hi)


def build_true_orebody(grid: Grid, cfg: SyntheticGeologyConfig, vario: VariogramConfig) -> TrueOrebody:
    """Generate the synthetic orebody (same seed gives the same orebody).

    ``vario`` is the NaCN variogram measured at El Penon (Ref04 Table 3); the synthetic NaCN
    follows it, so that the samples show the same spatial structure as the real data.
    """
    # Separate random streams for NaCN, grades and width, so changing one leaves the others
    rng = make_rng(cfg.seed, 1)
    vein, edge = vein_outline(grid, cfg, make_rng(cfg.seed, 3))

    # --- NaCN facies: zone probability, then a latent field picks the high-NaCN patches.
    # The latent field has the continuous part of the Table 3 model (no nugget), so patches
    # stretch about 150 m along the 35 deg axis and 90 m across it.
    p_high = high_nacn_probability(grid.x, grid.z, cfg)
    continuous = VariogramConfig(
        nugget=0.0,
        structures=tuple(VariogramStructure(s.sill / (vario.total_sill - vario.nugget), s.range_major, s.range_minor)
                         for s in vario.structures),
        major_angle_deg=vario.major_angle_deg)
    latent = variogram_random_field(grid, rng, continuous)
    wt = water_table_depth(grid.x, cfg)
    zone = np.where(grid.z < wt, 0, np.where(grid.z < wt + cfg.supergene_thickness, 1, 2))
    # "zone": the ore type is the location (sharp contact); "patches": the latent field
    is_high = zone >= 1 if cfg.ore_type_model == "zone" else ndtr(latent) > 1.0 - p_high

    # --- NaCN within each facies: follows the latent field (correlation rho) plus a Table 3
    # field with its nugget, so values change gradually toward a facies boundary. Ranked
    # within each facies and zone, so the oxide and sulphide values follow Table 2 in every
    # zone (a global ranking would give the few sulphide patches of the oxide zone only the
    # highest values, and the supergene zone only the lowest).
    # The patches model ties the values to its facies field (rho, tuned so the patches plus
    # values give Table 3); the zone model has no patches, so its values are the Table 3 field.
    rho = cfg.nacn_facies_correlation if cfg.ore_type_model == "patches" else 0.0
    other = variogram_random_field(grid, rng, vario)
    w = _normal_scores_within(rho * latent + np.sqrt(1 - rho ** 2) * other, 3 * is_high + zone)
    nacn = np.where(
        is_high,
        _clipped(cfg.sulphide_nacn_mean, cfg.sulphide_nacn_sd, cfg.sulphide_nacn_min, cfg.sulphide_nacn_max, w),
        _clipped(cfg.oxide_nacn_mean, cfg.oxide_nacn_sd, cfg.oxide_nacn_min, cfg.oxide_nacn_max, w),
    )

    # --- Au in plunging ore shoots + short-scale structure + nugget (log scale)
    rng = make_rng(cfg.seed, 5)
    shoots = gaussian_random_field(grid, rng, cfg.shoot_range_major, cfg.shoot_plunge_deg,
                                   cfg.shoot_range_minor / cfg.shoot_range_major)
    local = gaussian_random_field(grid, rng, cfg.local_grade_range)
    nug = rng.standard_normal(grid.n_nodes)
    s_shoot, s_nug = cfg.shoot_variance_share, cfg.grade_nugget_share
    g_au = np.sqrt(s_shoot) * shoots + np.sqrt(1 - s_shoot - s_nug) * local + np.sqrt(s_nug) * nug
    au = np.exp(cfg.au_log_mean + cfg.au_log_sd * g_au)
    ag = cfg.ag_to_au_ratio * au * np.exp(0.3 * rng.standard_normal(grid.n_nodes) - 0.045)

    # --- Vein width: correlated lognormal that pinches and swells
    rng = make_rng(cfg.seed, 6)
    g_w = gaussian_random_field(grid, rng, cfg.width_correlation_range)
    width = np.clip(cfg.width_mean * np.exp(cfg.width_log_sd * g_w - cfg.width_log_sd ** 2 / 2),
                    cfg.width_min, cfg.width_max)
    # The vein thins out toward its tips (narrow veins taper rather than stop abruptly)
    taper = np.clip(edge / cfg.vein_taper_fraction, 0.0, 1.0) ** 0.5
    width = np.where(vein, np.maximum(width * taper, cfg.width_min), 0.0)

    return TrueOrebody(is_sulphide=is_high, nacn=nacn, au=au, ag=ag, width=width, vein=vein, zone=zone,
                       sulphide_probability=p_high)
