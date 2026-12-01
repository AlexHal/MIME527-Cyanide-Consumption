"""Fictitious "true" orebody used to create hard data and the deterministic Au/Ag grades.

This module stands in for reality. The SGS never sees these fields, only the samples drawn
from them (hard_data.py). Keeping the truth lets us check the SGS realizations against it.

Geological model (after Ref04 Fig. 3 and 15):
  * A paleo water table, made wavy and offset by faults, separates oxide ore above from
    sulphide ore below. The boundary is gradual and patchy: the sulphide probability grows
    linearly with depth below the water table, and a correlated latent field decides which
    patches are sulphide. This gives the oxide/sulphide strands seen at the workface.
  * NaCN consumption within each ore type follows Ref04 Table 2 (mean, sd, min, max), with
    spatial correlation plus a small random part.
  * Au is lognormal and spatially correlated; Ag follows Au with its own noise.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr  # standard normal CDF

from .config import SyntheticGeologyConfig
from .grid import Grid
from .random_utils import make_rng


def gaussian_random_field(grid: Grid, rng: np.random.Generator, correlation_range: float,
                          angle_deg: float = 0.0, anisotropy_ratio: float = 1.0) -> np.ndarray:
    """Unconditional stationary N(0,1) field on the grid, by FFT moving average.

    White noise is convolved with an anisotropic Gaussian kernel, then rescaled to unit
    variance. Fast, and only used for the synthetic truth (not for the SGS itself).
    """
    c = grid.cfg
    pad = int(np.ceil(2 * correlation_range / c.node_spacing))
    ny, nx = c.nz + 2 * pad, c.nx + 2 * pad
    noise = rng.standard_normal((ny, nx))
    kz = (np.arange(ny) - ny // 2) * c.node_spacing
    kx = (np.arange(nx) - nx // 2) * c.node_spacing
    gx, gz = np.meshgrid(kx, kz)
    a = np.deg2rad(angle_deg)
    h_major = gx * np.cos(a) + gz * np.sin(a)
    h_minor = -gx * np.sin(a) + gz * np.cos(a)
    major = correlation_range / 2.0
    minor = major * anisotropy_ratio
    kernel = np.exp(-(h_major / major) ** 2 - (h_minor / minor) ** 2)
    kernel = np.fft.ifftshift(kernel)
    field = np.real(np.fft.ifft2(np.fft.fft2(noise) * np.fft.fft2(kernel)))
    field = field[pad:pad + c.nz, pad:pad + c.nx]
    field = (field - field.mean()) / field.std()
    return field.ravel()


def water_table_offset(x: np.ndarray, cfg: SyntheticGeologyConfig) -> np.ndarray:
    """Vertical shift of the paleo water table at strike position x (m, positive = deeper).

    A sine wave for the undulating surface plus a step at each fault (cumulative throw).
    """
    x = np.asarray(x, float)
    shift = cfg.water_table_wave_amplitude * np.sin(2 * np.pi * x / cfg.water_table_wave_length)
    for fx, throw in cfg.faults:
        shift = shift + np.where(x >= fx, throw, 0.0)
    return shift


@dataclass
class TrueOrebody:
    """All synthetic fields on the grid (flat arrays, one value per node)."""

    is_sulphide: np.ndarray   # bool
    nacn: np.ndarray          # kg/t
    au: np.ndarray            # g/t
    ag: np.ndarray            # g/t
    sulphide_probability: np.ndarray


def _clipped(mean: float, sd: float, lo: float, hi: float, w: np.ndarray) -> np.ndarray:
    return np.clip(mean + sd * w, lo, hi)


def build_true_orebody(grid: Grid, cfg: SyntheticGeologyConfig) -> TrueOrebody:
    """Generate the synthetic orebody (same seed gives the same orebody)."""
    rng = make_rng(cfg.seed, 1)
    depth = grid.cfg.depth

    # Facies: sulphide where Phi(latent) < p(depth below the shifted water table)
    latent = gaussian_random_field(grid, rng, cfg.facies_correlation_range,
                                   cfg.facies_anisotropy_angle, cfg.facies_anisotropy_ratio)
    z_eff = np.clip(grid.z - water_table_offset(grid.x, cfg), 0.0, depth)
    p_sulph = cfg.sulphide_fraction_top + (cfg.sulphide_fraction_bottom - cfg.sulphide_fraction_top) * z_eff / depth
    is_sulph = ndtr(latent) < p_sulph

    # NaCN within each facies: spatially correlated part plus independent part
    spatial = gaussian_random_field(grid, rng, cfg.nacn_correlation_range, cfg.facies_anisotropy_angle, 0.8)
    w = np.sqrt(cfg.nacn_spatial_fraction) * spatial + np.sqrt(1 - cfg.nacn_spatial_fraction) * rng.standard_normal(grid.n_nodes)
    nacn = np.where(
        is_sulph,
        _clipped(cfg.sulphide_nacn_mean, cfg.sulphide_nacn_sd, cfg.sulphide_nacn_min, cfg.sulphide_nacn_max, w),
        _clipped(cfg.oxide_nacn_mean, cfg.oxide_nacn_sd, cfg.oxide_nacn_min, cfg.oxide_nacn_max, w),
    )

    # Grades (deterministic for all realizations)
    g_au = gaussian_random_field(grid, rng, cfg.grade_correlation_range)
    g_ag = gaussian_random_field(grid, rng, cfg.grade_correlation_range)
    au = np.exp(cfg.au_log_mean + cfg.au_log_sd * g_au)
    ag = cfg.ag_to_au_ratio * au * np.exp(0.3 * g_ag - 0.045)

    return TrueOrebody(is_sulphide=is_sulph, nacn=nacn, au=au, ag=ag, sulphide_probability=p_sulph)
