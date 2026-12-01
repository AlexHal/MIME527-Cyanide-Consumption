"""Random-number helpers: reproducible seeding and the Fisher-Yates shuffle."""

from __future__ import annotations

import numpy as np


def make_rng(*keys: int) -> np.random.Generator:
    """Independent, reproducible generator for a tuple of integer keys.

    ``make_rng(master_seed, realization, panel)`` always returns the same stream, and
    different key tuples give statistically independent streams (numpy SeedSequence).
    """
    return np.random.default_rng(np.random.SeedSequence([int(k) for k in keys]))


def fisher_yates_shuffle(items: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Return a uniformly random permutation of ``items`` (Durstenfeld's Fisher-Yates).

    Walk from the last position down to the second; swap each position j with a uniformly
    chosen position r in [0, j]. Every one of the n! orderings is equally likely and the
    cost is O(n). A copy is shuffled; the input is left unchanged.

    The random integers are drawn in one vectorised call (r_j = floor(u_j * (j + 1))), then
    the swaps are applied in order, which is exactly the textbook algorithm.
    """
    out = np.array(items, copy=True)
    n = out.shape[0]
    if n < 2:
        return out
    j_values = np.arange(n - 1, 0, -1)
    r_values = np.floor(rng.random(n - 1) * (j_values + 1)).astype(np.int64)
    for j, r in zip(j_values.tolist(), r_values.tolist()):
        out[j], out[r] = out[r], out[j]
    return out
