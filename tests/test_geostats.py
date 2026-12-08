"""Tests for the shuffle, Cholesky expansion, Simple Kriging, declustering and normal scores."""

import itertools

import numpy as np
import pytest

from sgs_drs.config import GridConfig, ProjectConfig, SGSConfig, VariogramConfig
from sgs_drs.declustering import cell_weights
from sgs_drs.grid import Grid
from sgs_drs.kriging import (ExpandingCholeskySK, cholesky_by_row_appending, forward_substitution,
                             simple_kriging)
from sgs_drs.normal_score import NormalScoreTransform
from sgs_drs.random_utils import fisher_yates_shuffle
from sgs_drs.sgs import prepare_inputs, simulate_realization
from sgs_drs.variogram import NodeCovarianceTable, VariogramModel


@pytest.fixture
def vario():
    return VariogramModel(VariogramConfig())


# ------------------------------------------------------------------ Fisher-Yates
def test_shuffle_is_permutation():
    rng = np.random.default_rng(1)
    a = np.arange(100)
    s = fisher_yates_shuffle(a, rng)
    assert sorted(s.tolist()) == a.tolist()
    assert not np.array_equal(s, a)
    assert np.array_equal(a, np.arange(100))  # input untouched


def test_shuffle_is_uniform():
    """All 24 orderings of 4 items should be about equally frequent."""
    rng = np.random.default_rng(2)
    counts = {p: 0 for p in itertools.permutations(range(4))}
    n = 24_000
    for _ in range(n):
        counts[tuple(fisher_yates_shuffle(np.arange(4), rng).tolist())] += 1
    expected = n / 24
    chi2 = sum((c - expected) ** 2 / expected for c in counts.values())
    assert chi2 < 50  # 23 dof: the 99.9th percentile is about 49.7


# ------------------------------------------------------------------ Cholesky / kriging
def _cov_matrix(vario, pts):
    return vario.covariance(pts, pts)


def test_row_appending_cholesky_matches_numpy(vario):
    pts = np.random.default_rng(3).uniform(0, 100, (40, 2))
    K = _cov_matrix(vario, pts)
    assert np.allclose(cholesky_by_row_appending(K), np.linalg.cholesky(K), atol=1e-10)


def test_forward_substitution():
    L = np.tril(np.random.default_rng(4).uniform(1, 2, (6, 6)))
    b = np.arange(6.0)
    assert np.allclose(L @ forward_substitution(L, b), b)


@pytest.mark.parametrize("dtype", [np.float64, np.float32])
def test_expanding_factor_equals_full_cholesky(vario, dtype):
    pts = np.random.default_rng(5).uniform(0, 150, (60, 2))
    sk = ExpandingCholeskySK(pts, vario, dtype=dtype)
    rng = np.random.default_rng(6)
    for _ in range(30):
        sk.add_data(rng.standard_normal())
    for _ in range(30):
        sk.add_simulated(rng)
    K = _cov_matrix(vario, pts)
    tol = 1e-10 if dtype == np.float64 else 1e-4
    assert np.allclose(sk.L @ sk.L.T, K, atol=tol)


def test_expanding_sk_matches_direct_sk(vario):
    """The running estimate and variance equal a fresh SK solve at every step."""
    rng = np.random.default_rng(7)
    pts = rng.uniform(0, 150, (35, 2))
    sk = ExpandingCholeskySK(pts, vario, dtype=np.float64)
    values = []
    for m in range(len(pts)):
        mu, var = sk.next_estimate()
        if m > 0:
            K = _cov_matrix(vario, pts[:m])
            k = vario.covariance(pts[:m], pts[m:m + 1])[:, 0]
            mu_d, var_d = simple_kriging(K, k, np.array(values), vario.sill)
            assert mu == pytest.approx(mu_d, abs=1e-9)
            assert var == pytest.approx(var_d, abs=1e-9)
        else:
            assert (mu, var) == (0.0, pytest.approx(vario.sill))
        values.append(sk.add_simulated(rng))


def test_nugget_only_on_diagonal(vario):
    c = VariogramConfig()
    assert vario.covariance_from_offsets(np.array(0.0), np.array(0.0)) == pytest.approx(c.total_sill)
    just_off = vario.covariance_from_offsets(np.array(1e-6), np.array(0.0))
    assert just_off == pytest.approx(c.total_sill - c.nugget, abs=1e-6)
    assert vario.covariance_from_offsets(np.array(500.0), np.array(0.0)) == pytest.approx(0.0)


def test_covariance_table_matches_model(vario):
    tab = NodeCovarianceTable(vario, 30, 20, 4.0)
    i, k = np.array([0, 7, 29]), np.array([19, 3, 0])
    direct = vario.covariance_from_offsets((i - 12) * 4.0, (k - 5) * 4.0)
    assert np.allclose(tab.row(12, 5, i, k), direct)


# ------------------------------------------------------------------ declustering / normal scores
def test_declustering_regular_grid_gives_equal_weights():
    g = np.stack(np.meshgrid(np.arange(10) * 10.0, np.arange(10) * 10.0), -1).reshape(-1, 2) + 5
    w = cell_weights(g, 10.0, 1)
    assert np.allclose(w, 1 / 100)


def test_declustering_downweights_clusters():
    sparse = np.stack(np.meshgrid(np.arange(5) * 50.0, np.arange(5) * 50.0), -1).reshape(-1, 2)
    cluster = np.random.default_rng(8).uniform(0, 10, (25, 2)) + 100
    w = cell_weights(np.vstack([sparse, cluster]), 40.0, 5)
    assert w[25:].mean() < w[:25].mean() / 5
    assert w.sum() == pytest.approx(1.0)


def test_normal_score_round_trip_and_moments():
    rng = np.random.default_rng(9)
    z = rng.lognormal(0.5, 0.6, 500)
    w = rng.uniform(0.5, 1.5, 500)
    t = NormalScoreTransform(z, w)
    y = t.forward(z)
    assert np.allclose(t.back(y), z, atol=1e-6)
    wn = w / w.sum()
    assert np.sum(wn * y) == pytest.approx(0.0, abs=0.02)
    assert np.sum(wn * y ** 2) == pytest.approx(1.0, abs=0.05)


# ------------------------------------------------------------------ SGS on a small grid
def test_small_sgs_honours_data_and_is_reproducible():
    cfg = ProjectConfig()
    cfg.grid = GridConfig(nx=20, nz=16, panel_nx=10, panel_nz=8)
    grid = Grid(cfg.grid)
    rng = np.random.default_rng(10)
    x, z = rng.uniform(0, 80, 15), rng.uniform(0, 64, 15)
    v = rng.lognormal(0.8, 0.4, 15)
    t = NormalScoreTransform(v)
    inp = prepare_inputs(grid, x, z, v, t, VariogramModel(cfg.variogram), SGSConfig())
    r1 = simulate_realization(inp, 0)
    r2 = simulate_realization(inp, 0)
    r3 = simulate_realization(inp, 1)
    assert np.array_equal(r1, r2)
    assert not np.array_equal(r1, r3)
    assert not np.isnan(r1).any()
    assert np.allclose(r1[inp.hard_nodes], t.back(inp.hard_scores))


def test_expanding_cholesky_matches_refactorising():
    """Appending one Cholesky row per node gives the same SGS values as refactorising."""
    from sgs_drs.benchmark import covariance_matrix, panel_points, simulate_expanding, simulate_refactorising

    cfg = ProjectConfig()
    vario = VariogramModel(cfg.variogram)
    C = covariance_matrix(panel_points(150, cfg.grid.node_spacing, 1), vario)
    np.testing.assert_allclose(simulate_expanding(C, vario, 7), simulate_refactorising(C, 7), atol=1e-10)


# ------------------------------------------------------------------ synthetic truth
def patches_config() -> ProjectConfig:
    """The earlier geology: high/low-NaCN patches in every zone, synthetic contact."""
    c = ProjectConfig()
    c.geology.ore_type_model, c.geology.contact, c.geology.contact_shift = "patches", "synthetic", 0.0
    return c


@pytest.fixture(scope="module", params=["zone", "patches"])
def truth(request):
    from sgs_drs.synthetic_geology import build_true_orebody
    c = ProjectConfig() if request.param == "zone" else patches_config()
    grid = Grid(c.grid)
    return c, grid, build_true_orebody(grid, c.geology, c.variogram)


def test_synthetic_nacn_follows_table2_in_every_zone(truth):
    c, _, t = truth
    g = c.geology
    if g.ore_type_model == "zone":
        # The ore type is the location: oxide above the contact, sulphide below it, each
        # with its Table 2 statistics, so low-NaCN sulphide and high-NaCN oxide both occur.
        assert np.array_equal(t.is_sulphide, t.zone >= 1)
        ox, sul = t.vein & (t.zone == 0), t.vein & (t.zone >= 1)
        assert t.nacn[ox].mean() == pytest.approx(g.oxide_nacn_mean, abs=0.05)
        assert t.nacn[ox].std() == pytest.approx(g.oxide_nacn_sd, abs=0.1)
        for z in (1, 2):
            assert t.nacn[t.vein & (t.zone == z)].mean() == pytest.approx(g.sulphide_nacn_mean, abs=0.1)
        assert t.nacn[sul].std() == pytest.approx(g.sulphide_nacn_sd, abs=0.1)
        assert t.nacn[ox].min() >= g.oxide_nacn_min and t.nacn[ox].max() <= g.oxide_nacn_max
        assert t.nacn[sul].min() >= g.sulphide_nacn_min and t.nacn[sul].max() <= g.sulphide_nacn_max
        assert (t.nacn[sul] < 2.4).mean() > 0.1 and (t.nacn[ox] >= 2.4).mean() > 0.1
        return
    means = []
    for z in range(3):                                    # oxide, supergene, primary
        m = t.vein & (t.zone == z)
        assert t.nacn[m & ~t.is_sulphide].mean() == pytest.approx(g.oxide_nacn_mean, abs=0.1)
        assert t.nacn[m & t.is_sulphide].mean() == pytest.approx(g.sulphide_nacn_mean, abs=0.1)
        means.append(t.nacn[m].mean())
    assert means[0] < means[2] < means[1]                 # oxide < primary < supergene


def test_synthetic_nacn_has_the_table3_variogram(truth):
    """Normal scores of the true NaCN follow the Ref04 Table 3 model up to about 100 m: over the
    whole vein for the patches model; inside each ore-type domain for the zone model, whose
    sharp step at the contact sits in the SGS zone means, not in the variogram."""
    from sgs_drs.normal_score import NormalScoreTransform
    from sgs_drs.variogram import experimental_variogram
    c, grid, t = truth
    domains = [t.vein] if c.geology.ore_type_model == "patches" else [t.vein & (t.zone == 0), t.vein & (t.zone >= 1)]
    model = VariogramModel(c.variogram)
    for dom in domains:
        idx = np.flatnonzero(dom)
        sub = np.random.default_rng(0).choice(idx, min(4000, len(idx)), replace=False)
        scores = NormalScoreTransform(t.nacn[sub], np.ones(len(sub))).forward(t.nacn[sub])
        for angle in (c.variogram.major_angle_deg, c.variogram.major_angle_deg + 90):
            lags, gam, _ = experimental_variogram(grid.xy[sub], scores, angle, lag=25, n_lags=4, bandwidth=1e9)
            r = np.deg2rad(angle)
            expected = model.gamma_from_offsets(lags * np.cos(r), lags * np.sin(r))
            assert np.all(np.abs(gam - expected) < 0.2), (angle, gam, expected)
