"""Cell declustering (Deutsch 1989; GSLIB declus).

Overlay a grid of square cells of size s. A sample in a cell holding n_c samples gets
weight 1 / (n_c * L), where L is the number of occupied cells. Densely sampled areas share
their weight, sparse ones keep it. The result is averaged over several grid-origin offsets
so it does not depend on where the cell grid starts.

The cell size is picked by scanning many sizes. With sampling biased toward high values
(our infill and drift samples target sulphide), the right size gives the minimum
declustered mean.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import DeclusterConfig


def cell_weights(xy: np.ndarray, cell_size: float, n_offsets: int) -> np.ndarray:
    """Declustering weights for one cell size (they sum to 1)."""
    xy = np.asarray(xy, float)
    n = len(xy)
    w = np.zeros(n)
    origin = xy.min(axis=0)
    for o in range(n_offsets):
        # Offsets on a diagonal stagger through one cell width
        shift = (o / n_offsets) * cell_size
        ix = np.floor((xy[:, 0] - origin[0] + shift) / cell_size).astype(np.int64)
        iz = np.floor((xy[:, 1] - origin[1] + shift) / cell_size).astype(np.int64)
        key = ix * 1_000_003 + iz
        _, inverse, counts = np.unique(key, return_inverse=True, return_counts=True)
        n_occupied = len(counts)
        w += 1.0 / (counts[inverse] * n_occupied)
    return w / w.sum()


@dataclass
class DeclusterResult:
    cell_sizes: np.ndarray
    weighted_means: np.ndarray
    best_cell_size: float
    weights: np.ndarray          # sum to 1
    naive_mean: float
    declustered_mean: float


def decluster(xy: np.ndarray, values: np.ndarray, cfg: DeclusterConfig) -> DeclusterResult:
    """Scan cell sizes and return the weights for the chosen size."""
    values = np.asarray(values, float)
    sizes = np.linspace(cfg.min_cell, cfg.max_cell, cfg.n_cells)
    means = np.array([np.sum(cell_weights(xy, s, cfg.n_offsets) * values) for s in sizes])
    idx = int(np.argmin(means) if cfg.choose == "min" else np.argmax(means))
    best = float(sizes[idx])
    w = cell_weights(xy, best, cfg.n_offsets)
    return DeclusterResult(sizes, means, best, w, float(values.mean()), float(np.sum(w * values)))
