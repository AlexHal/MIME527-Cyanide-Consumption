r"""Simple Kriging (SK) and the sequentially expanding Cholesky factor used by SGS.

Simple Kriging
--------------
With a known mean m (0 for normal scores), the estimate at x0 from data z_1..z_n is

    mu_SK(x0)      = m + lambda^T (z - m)
    sigma^2_SK(x0) = C(0) - lambda^T k
    K lambda = k,   K_ij = C(x_i - x_j),   k_i = C(x_i - x0)

Expanding Cholesky factor
-------------------------
Write K = L L^T (L lower triangular). Then, with y = L^{-1} k and v = L^{-1} (z - m),

    mu_SK      = m + y^T v
    sigma^2_SK = C(0) - y^T y

When the point x0 is *added* to the conditioning set (as SGS does after simulating it),
the factor of the enlarged matrix [[K, k], [k^T, C(0)]] is

    L_new = [[L,   0],
             [y^T, d]],     d = sqrt(C(0) - y^T y) = sigma_SK

so the new Cholesky row is exactly the vector y already computed for kriging. Only one new
row is appended; the existing factor is never recomputed. The whitened data vector grows by
v_new = (z_new - mu_SK) / d. For a simulated value z_new = mu_SK + d * eps this is just eps.

SGS adds every point in a fixed random order, so this class keeps y for every point that is
still waiting (the matrix ``Y``). Adding point m appends one row:

    Y[m, j] = (C(x_m, x_j) - Y[:m, m] . Y[:m, j]) / d      for all waiting j

and updates the running mu_SK and y^T y of the waiting points. The finished upper triangle
of Y is L^T. The total cost is O(P^3 / 6) for P points, the same as one Cholesky
factorisation, rather than O(P^4) for refactorising at every step.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

from .variogram import VariogramModel


# --------------------------------------------------------------------------------------
# Reference (direct) routines, used by the tests and for small checks
# --------------------------------------------------------------------------------------
def forward_substitution(L: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve L x = b for lower-triangular L."""
    n = len(b)
    x = np.zeros(n)
    for i in range(n):
        x[i] = (b[i] - L[i, :i] @ x[:i]) / L[i, i]
    return x


def back_substitution(U: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve U x = b for upper-triangular U."""
    n = len(b)
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - U[i, i + 1:] @ x[i + 1:]) / U[i, i]
    return x


def cholesky_by_row_appending(A: np.ndarray) -> np.ndarray:
    """Cholesky factor built one row at a time, the same way SGS grows it.

    Row i: y = L_{i-1}^{-1} A[:i, i],  L[i, :i] = y,  L[i, i] = sqrt(A[i, i] - y.y)
    """
    n = A.shape[0]
    L = np.zeros_like(A, dtype=float)
    for i in range(n):
        y = forward_substitution(L[:i, :i], A[:i, i]) if i else np.zeros(0)
        d2 = A[i, i] - y @ y
        if d2 <= 0:
            raise np.linalg.LinAlgError("Matrix is not positive definite.")
        L[i, :i] = y
        L[i, i] = np.sqrt(d2)
    return L


def simple_kriging(K: np.ndarray, k: np.ndarray, residuals: np.ndarray, c0: float) -> tuple[float, float]:
    """Direct SK on residuals (data minus mean). Returns (estimate residual, variance)."""
    L = cholesky_by_row_appending(K)
    lam = back_substitution(L.T, forward_substitution(L, k))
    return float(lam @ residuals), float(c0 - lam @ k)


# --------------------------------------------------------------------------------------
# Expanding Cholesky SK, the engine inside each SGS panel
# --------------------------------------------------------------------------------------
class ExpandingCholeskySK:
    """Sequential SK over a fixed ordered list of points with one growing Cholesky factor.

    ``points`` holds every location that will be added, in the order it will be added:
    first the conditioning data (hard data and neighbouring-panel nodes), then the nodes to
    simulate in their random-path order. Values are residuals from the SK mean.
    """

    def __init__(self, points: np.ndarray, variogram: VariogramModel, min_variance: float = 1e-10,
                 dtype: type = np.float32,
                 covariance_row: Callable[[int], np.ndarray] | None = None):
        """``covariance_row(m)``, if given, must return C(point m, points m+1 ...). SGS
        passes a grid lookup table here; by default the variogram model is evaluated."""
        self.points = np.asarray(points, float)
        self.vario = variogram
        self._cov_row = covariance_row or self._model_covariance_row
        self.c0 = variogram.sill
        self.n_points = len(self.points)
        self.min_variance = min_variance
        # Y: row r = L^{-1} applied to covariance columns; upper triangle becomes L^T.
        # Stored in float32 by default: the row update is memory-bound, so this halves its
        # cost. Accuracy is ample because the nugget keeps every pivot d >= sqrt(0.15).
        # The running estimates below stay in float64.
        self.Y = np.zeros((self.n_points, self.n_points), dtype=dtype)
        self.mu = np.zeros(self.n_points)      # running SK residual estimate of each point
        self.yty = np.zeros(self.n_points)     # running y^T y (variance explained so far)
        self.v = np.zeros(self.n_points)       # whitened data, v = L^{-1} z
        self.m = 0                             # number of points added so far

    def _model_covariance_row(self, m: int) -> np.ndarray:
        return self.vario.covariance_to_point(self.points[m], self.points[m + 1:])

    # ---- kriging at the next point --------------------------------------------------
    def next_estimate(self) -> tuple[float, float]:
        """SK residual estimate and variance at the next point to be added."""
        m = self.m
        return float(self.mu[m]), float(max(self.c0 - self.yty[m], self.min_variance))

    # ---- grow the factor --------------------------------------------------------------
    def _append(self, whitened_value: float, d: float) -> None:
        """Append one Cholesky row for point m and update every waiting point."""
        m = self.m
        Y = self.Y
        l = Y[:m, m]                                  # new Cholesky row (= y of point m)
        Y[m, m] = d                                   # diagonal of L
        if m + 1 < self.n_points:
            cov = self._cov_row(m)
            if m:
                cov = cov - (l @ Y[:m, m + 1:])
            row = cov / d
            Y[m, m + 1:] = row
            row = Y[m, m + 1:].astype(np.float64)   # use the stored (rounded) row consistently
            self.mu[m + 1:] += row * whitened_value
            self.yty[m + 1:] += row * row
        self.v[m] = whitened_value
        self.m += 1

    def add_data(self, residual: float) -> None:
        """Add the next point with a known (hard or previously simulated) residual."""
        mu, var = self.next_estimate()
        d = np.sqrt(var)
        self._append((residual - mu) / d, d)

    def add_simulated(self, rng: np.random.Generator) -> float:
        """Simulate the next point from N(mu_SK, sigma^2_SK), add it, return its residual."""
        mu, var = self.next_estimate()
        d = np.sqrt(var)
        eps = rng.standard_normal()
        self._append(eps, d)
        return mu + d * eps

    @property
    def L(self) -> np.ndarray:
        """The current Cholesky factor (m x m), for inspection and tests."""
        return np.triu(self.Y[:self.m, :self.m]).T
