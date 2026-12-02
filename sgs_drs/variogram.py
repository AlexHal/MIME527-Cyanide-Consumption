"""Spherical variogram model with nugget effect and 2D geometric anisotropy.

    gamma(h) = c0 * [h > 0] + sum_s c_s * Sph(h'_s)
    Sph(r)   = 1.5 r - 0.5 r^3  for r < 1, else 1
    h'_s     = sqrt((h_major / a_major,s)^2 + (h_minor / a_minor,s)^2)

The covariance used by kriging is C(h) = total_sill - gamma(h), so C(0) = total_sill and
C(h) jumps from total_sill at h = 0 to total_sill - c0 just past zero: the nugget only
appears on the diagonal of a kriging matrix.

Also includes an experimental (directional) variogram for checking the model against data.
"""

from __future__ import annotations

import numpy as np

from .config import VariogramConfig, VariogramStructure


def _rotate(dx: np.ndarray, dz: np.ndarray, angle_deg: float) -> tuple[np.ndarray, np.ndarray]:
    """Project separation vectors onto the major and minor axes.

    The major axis points along strike, rotated ``angle_deg`` downward (z is depth).
    """
    a = np.deg2rad(angle_deg)
    ca, sa = np.cos(a), np.sin(a)
    h_major = dx * ca + dz * sa
    h_minor = -dx * sa + dz * ca
    return h_major, h_minor


def _spherical(r: np.ndarray) -> np.ndarray:
    r = np.minimum(r, 1.0)
    return 1.5 * r - 0.5 * r ** 3


def scaled_variogram(cfg: VariogramConfig, factor: float) -> VariogramConfig:
    """Same shape and ranges, with the nugget and every sill multiplied by ``factor``
    (used for the residual variogram when SK has zone means)."""
    return VariogramConfig(
        nugget=cfg.nugget * factor,
        structures=tuple(VariogramStructure(st.sill * factor, st.range_major, st.range_minor) for st in cfg.structures),
        major_angle_deg=cfg.major_angle_deg,
    )


class VariogramModel:
    """Evaluate gamma(h) and C(h) between sets of 2D points."""

    def __init__(self, cfg: VariogramConfig):
        self.cfg = cfg
        self.sill = cfg.total_sill
        self.max_range = max(max(s.range_major, s.range_minor) for s in cfg.structures)

    def gamma_from_offsets(self, dx: np.ndarray, dz: np.ndarray) -> np.ndarray:
        """Variogram for separation components dx (strike) and dz (depth)."""
        h_major, h_minor = _rotate(np.asarray(dx, float), np.asarray(dz, float), self.cfg.major_angle_deg)
        dist = np.hypot(dx, dz)
        g = np.where(dist > 1e-9, self.cfg.nugget, 0.0)
        for s in self.cfg.structures:
            r = np.sqrt((h_major / s.range_major) ** 2 + (h_minor / s.range_minor) ** 2)
            g = g + s.sill * _spherical(r)
        return g

    def covariance_from_offsets(self, dx: np.ndarray, dz: np.ndarray) -> np.ndarray:
        return self.sill - self.gamma_from_offsets(dx, dz)

    def covariance(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Covariance matrix between point sets a (n x 2) and b (m x 2)."""
        a = np.atleast_2d(a)
        b = np.atleast_2d(b)
        dx = a[:, 0][:, None] - b[:, 0][None, :]
        dz = a[:, 1][:, None] - b[:, 1][None, :]
        return self.covariance_from_offsets(dx, dz)

    def covariance_to_point(self, point: np.ndarray, others: np.ndarray) -> np.ndarray:
        """Covariance between a single point and each row of ``others`` (fast path)."""
        dx = others[:, 0] - point[0]
        dz = others[:, 1] - point[1]
        return self.covariance_from_offsets(dx, dz)


class NodeCovarianceTable:
    """Covariance between grid nodes, looked up by integer node offset (di, dk).

    On a regular grid C depends only on the offset, so it is tabulated once for every
    possible offset. A row of covariances then costs one array gather instead of
    re-evaluating the anisotropic spherical model. This is exact, not an approximation.
    """

    def __init__(self, model: VariogramModel, nx: int, nz: int, spacing: float):
        di = np.arange(-(nx - 1), nx) * spacing
        dk = np.arange(-(nz - 1), nz) * spacing
        gx, gz = np.meshgrid(di, dk)
        self.table = model.covariance_from_offsets(gx, gz)
        self.nx, self.nz = nx, nz

    def row(self, i0: int, k0: int, i: np.ndarray, k: np.ndarray) -> np.ndarray:
        """Covariance between node (i0, k0) and the nodes (i, k)."""
        return self.table[k - k0 + self.nz - 1, i - i0 + self.nx - 1]


def experimental_variogram(xy: np.ndarray, values: np.ndarray, angle_deg: float,
                           tolerance_deg: float = 22.5, lag: float = 15.0, n_lags: int = 14,
                           bandwidth: float = 40.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Directional semivariogram: gamma(h) = 1/(2 N(h)) * sum (v_i - v_j)^2.

    Pairs are kept if their direction is within ``tolerance_deg`` of ``angle_deg``
    (measured downward from horizontal, as in the model) and their perpendicular offset
    is within ``bandwidth``. Returns (lag centres, gamma, pair counts).
    """
    xy = np.asarray(xy, float)
    v = np.asarray(values, float)
    i, j = np.triu_indices(len(v), k=1)
    dx = xy[j, 0] - xy[i, 0]
    dz = xy[j, 1] - xy[i, 1]
    h_major, h_minor = _rotate(dx, dz, angle_deg)
    dist = np.hypot(dx, dz)
    # Direction is sign-free: fold so that h_major >= 0
    ang = np.degrees(np.arctan2(np.abs(h_minor), np.abs(h_major)))
    keep = (ang <= tolerance_deg) & (np.abs(h_minor) <= bandwidth) & (dist > 0)
    sq = (v[j] - v[i]) ** 2
    lags = np.zeros(n_lags)
    gam = np.full(n_lags, np.nan)
    counts = np.zeros(n_lags, int)
    for b in range(n_lags):
        sel = keep & (dist >= b * lag) & (dist < (b + 1) * lag)
        counts[b] = sel.sum()
        lags[b] = dist[sel].mean() if counts[b] else (b + 0.5) * lag
        if counts[b]:
            gam[b] = 0.5 * sq[sel].mean()
    return lags, gam, counts
