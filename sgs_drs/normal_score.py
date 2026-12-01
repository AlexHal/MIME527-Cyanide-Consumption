"""Normal-score transform with declustering weights, and its back transform.

Forward: sort the data, build the weighted CDF F(z_i) using the midpoint of each sample's
weight step, then y_i = Phi^-1(F(z_i)). Ties share the same score. Because the CDF uses
declustering weights, the scores of the *declustered* distribution are N(0, 1). That is
what makes 0 the correct Simple Kriging mean.

Back: piecewise-linear interpolation of the (y, z) table, with linear tails out to the
supplied minimum and maximum values at y = -/+ ``tail_y``.
"""

from __future__ import annotations

import numpy as np
from scipy.special import ndtri  # inverse standard normal CDF


class NormalScoreTransform:
    def __init__(self, values: np.ndarray, weights: np.ndarray | None = None,
                 tail_min: float | None = None, tail_max: float | None = None, tail_y: float = 4.0):
        z = np.asarray(values, float)
        w = np.ones_like(z) if weights is None else np.asarray(weights, float)
        order = np.argsort(z, kind="mergesort")
        zs, ws = z[order], w[order] / w.sum()
        cdf_mid = np.cumsum(ws) - ws / 2.0
        # Ties get the average CDF of their group
        uniq, start = np.unique(zs, return_index=True)
        cdf_u = np.array([cdf_mid[s:e].mean() for s, e in zip(start, list(start[1:]) + [len(zs)])])
        y_u = ndtri(np.clip(cdf_u, 1e-6, 1 - 1e-6))
        # Keep the table strictly increasing even if the tail equals the data extreme
        lo = min(uniq[0] - 1e-6, tail_min if tail_min is not None else uniq[0])
        hi = max(uniq[-1] + 1e-6, tail_max if tail_max is not None else uniq[-1])
        self.table_z = np.concatenate([[lo], uniq, [hi]])
        self.table_y = np.concatenate([[-tail_y], y_u, [tail_y]])

    def forward(self, values: np.ndarray) -> np.ndarray:
        """Data units to normal scores."""
        return np.interp(values, self.table_z, self.table_y)

    def back(self, scores: np.ndarray) -> np.ndarray:
        """Normal scores to data units (clipped at the tails)."""
        return np.interp(scores, self.table_y, self.table_z)
