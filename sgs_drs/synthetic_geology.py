"""Fictitious "true" orebody used to create hard data, grades and vein widths.

This module stands in for reality. The SGS never sees these fields, only the samples drawn
from them (hard_data.py). Keeping the truth lets us check the SGS realizations against it.

NaCN zoning (after Ref04 Fig. 3), three zones split by a wavy, fault-offset paleo water table:
  * oxide zone above the water table: mostly low NaCN (Ore 2)
  * supergene band just below it: strongly cyanicidal Cu sulphides, mostly Ore 1
  * primary sulphide zone deeper: mixed, chalcopyrite (not cyanicidal) interleaved with
    bornite strands and rhodochrosite (cyanicidal)
Zone boundaries are sharp and step across faults. Inside each zone a correlated latent
field decides which patches are high-NaCN, so each zone keeps strands of the other type.

The vein is a ragged lens inside the model rectangle; it tapers toward its edges.

Au sits in plunging ore shoots separated by low-grade vein, with a strong short-scale
(nugget) component typical of narrow-vein gold. The vein width pinches and swells.

Random fields are generated with the spectral (circulant-embedding) method from an
exponential covariance. Unlike a Gaussian covariance, this gives rough, realistic textures.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import expit, ndtr  # logistic, standard normal CDF

from .config import SyntheticGeologyConfig
from .grid import Grid
from .random_utils import make_rng


def gaussian_random_field(grid: Grid, rng: np.random.Generator, correlation_range: float,
                          angle_deg: float = 0.0, anisotropy_ratio: float = 1.0) -> np.ndarray:
    """Unconditional stationary N(0,1) field with an anisotropic exponential covariance.

    C(h) = exp(-3 h' / a), with h' the anisotropic distance and a the practical range.
    Method: place C on a padded periodic grid, take its FFT (the spectrum), and colour white
    noise with the square root of the spectrum. The padding (2 ranges) keeps the periodic
    wrap-around from affecting the grid. Used only for the synthetic truth, not for the SGS.
    """
    c = grid.cfg
    pad = int(np.ceil(2 * correlation_range / c.node_spacing))
    ny, nx = c.nz + 2 * pad, c.nx + 2 * pad
    kz = np.fft.fftfreq(ny, 1.0 / ny) * c.node_spacing    # signed periodic offsets
    kx = np.fft.fftfreq(nx, 1.0 / nx) * c.node_spacing
    gx, gz = np.meshgrid(kx, kz)
    a = np.deg2rad(angle_deg)
    h_major = gx * np.cos(a) + gz * np.sin(a)
    h_minor = -gx * np.sin(a) + gz * np.cos(a)
    h = np.hypot(h_major / correlation_range, h_minor / (correlation_range * anisotropy_ratio))
    cov = np.exp(-3.0 * h)
    spectrum = np.maximum(np.real(np.fft.fft2(cov)), 0.0)
    noise = rng.standard_normal((ny, nx))
    field = np.real(np.fft.ifft2(np.sqrt(spectrum) * np.fft.fft2(noise)))
    field = field[pad:pad + c.nz, pad:pad + c.nx]
    field = (field - field.mean()) / field.std()
    return field.ravel()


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


def water_table_depth(x: np.ndarray, cfg: SyntheticGeologyConfig) -> np.ndarray:
    """Depth of the paleo water table at strike position x: irregular undulation plus faults.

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
    """Share of high-NaCN ground by zone, with sharp (logistic) boundaries between zones."""
    wt = water_table_depth(x, cfg)
    w = cfg.boundary_width
    below_wt = expit((z - wt) / w)                                # 0 above, 1 below
    below_sg = expit((z - wt - cfg.supergene_thickness) / w)      # 1 in the primary zone
    in_supergene = below_wt - below_sg
    return (cfg.p_high_oxide_zone * (1 - below_wt) + cfg.p_high_supergene * in_supergene
            + cfg.p_high_primary * below_sg)


@dataclass
class TrueOrebody:
    """All synthetic fields on the grid (flat arrays, one value per node)."""

    is_sulphide: np.ndarray   # bool: high-NaCN (Ore 1) ground
    nacn: np.ndarray          # kg/t
    au: np.ndarray            # g/t, undiluted
    ag: np.ndarray            # g/t, undiluted
    width: np.ndarray         # m, true vein width (0 outside the vein)
    vein: np.ndarray          # bool, node lies inside the vein outline
    zone: np.ndarray          # 0 oxide, 1 supergene, 2 primary
    sulphide_probability: np.ndarray


def _clipped(mean: float, sd: float, lo: float, hi: float, w: np.ndarray) -> np.ndarray:
    return np.clip(mean + sd * w, lo, hi)


def build_true_orebody(grid: Grid, cfg: SyntheticGeologyConfig) -> TrueOrebody:
    """Generate the synthetic orebody (same seed gives the same orebody)."""
    rng = make_rng(cfg.seed, 1)
    vein, edge = vein_outline(grid, cfg, make_rng(cfg.seed, 3))

    # --- NaCN facies: zone probability, then a latent field picks the high-NaCN patches
    p_high = high_nacn_probability(grid.x, grid.z, cfg)
    latent = gaussian_random_field(grid, rng, cfg.facies_correlation_range,
                                   cfg.facies_anisotropy_angle, cfg.facies_anisotropy_ratio)
    is_high = ndtr(latent) < p_high
    wt = water_table_depth(grid.x, cfg)
    zone = np.where(grid.z < wt, 0, np.where(grid.z < wt + cfg.supergene_thickness, 1, 2))

    # --- NaCN within each facies: spatially correlated part plus an independent part
    spatial = gaussian_random_field(grid, rng, cfg.nacn_correlation_range, cfg.facies_anisotropy_angle, 0.7)
    w = np.sqrt(cfg.nacn_spatial_fraction) * spatial + np.sqrt(1 - cfg.nacn_spatial_fraction) * rng.standard_normal(grid.n_nodes)
    nacn = np.where(
        is_high,
        _clipped(cfg.sulphide_nacn_mean, cfg.sulphide_nacn_sd, cfg.sulphide_nacn_min, cfg.sulphide_nacn_max, w),
        _clipped(cfg.oxide_nacn_mean, cfg.oxide_nacn_sd, cfg.oxide_nacn_min, cfg.oxide_nacn_max, w),
    )

    # --- Au in plunging ore shoots + short-scale structure + nugget (log scale)
    shoots = gaussian_random_field(grid, rng, cfg.shoot_range_major, cfg.shoot_plunge_deg,
                                   cfg.shoot_range_minor / cfg.shoot_range_major)
    local = gaussian_random_field(grid, rng, cfg.local_grade_range)
    nug = rng.standard_normal(grid.n_nodes)
    s_shoot, s_nug = cfg.shoot_variance_share, cfg.grade_nugget_share
    g_au = np.sqrt(s_shoot) * shoots + np.sqrt(1 - s_shoot - s_nug) * local + np.sqrt(s_nug) * nug
    au = np.exp(cfg.au_log_mean + cfg.au_log_sd * g_au)
    ag = cfg.ag_to_au_ratio * au * np.exp(0.3 * rng.standard_normal(grid.n_nodes) - 0.045)

    # --- Vein width: correlated lognormal that pinches and swells
    g_w = gaussian_random_field(grid, rng, cfg.width_correlation_range)
    width = np.clip(cfg.width_mean * np.exp(cfg.width_log_sd * g_w - cfg.width_log_sd ** 2 / 2),
                    cfg.width_min, cfg.width_max)
    # The vein thins out toward its tips (narrow veins taper rather than stop abruptly)
    taper = np.clip(edge / cfg.vein_taper_fraction, 0.0, 1.0) ** 0.5
    width = np.where(vein, np.maximum(width * taper, cfg.width_min), 0.0)

    return TrueOrebody(is_sulphide=is_high, nacn=nacn, au=au, ag=ag, width=width, vein=vein, zone=zone,
                       sulphide_probability=p_high)
