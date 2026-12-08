"""Ref04 Table 2 sampling without selecting or rescaling measured NaCN values."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from scipy.spatial.distance import pdist

from sgs_drs.config import ProjectConfig
from sgs_drs.grid import Grid
from sgs_drs.hard_data import generate_hard_data
from sgs_drs.synthetic_geology import build_true_orebody


@pytest.fixture(scope="module")
def geology():
    cfg = ProjectConfig()
    grid = Grid(cfg.grid)
    return cfg, grid, build_true_orebody(grid, cfg.geology, cfg.variogram)


@pytest.mark.parametrize("n", [338, 100])
def test_sample_split_spacing_values_and_repeatability(geology, n):
    cfg, grid, truth = geology
    data = replace(cfg.hard_data, n_samples=n, measurement_noise_sd=0.0)
    a = generate_hard_data(grid, truth, data, cfg.geology.seed, cfg.geology)
    b = generate_hard_data(grid, truth, data, cfg.geology.seed, cfg.geology)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == n
    assert (~a.is_sulphide).sum() == int(np.floor(n * 143 / 338 + 0.5))
    assert pdist(a[["x", "z"]]).min() >= data.min_spacing
    nodes = grid.node_at(a.x.to_numpy(), a.z.to_numpy())
    assert truth.vein[nodes].all()
    np.testing.assert_array_equal(a.is_sulphide, truth.is_sulphide[nodes])
    np.testing.assert_allclose(a.nacn, truth.nacn[nodes])


def test_unstratified_draw_reproduces_previous_sample_split(geology):
    cfg, grid, truth = geology
    data = replace(cfg.hard_data, oxide_sample_fraction=None)
    a = generate_hard_data(grid, truth, data, cfg.geology.seed, cfg.geology)
    assert len(a) == 338
    assert (~a.is_sulphide).sum() == 52


def test_absent_requested_ore_type_is_an_error(geology):
    cfg, grid, truth = geology
    oxide_only = replace(truth, is_sulphide=np.zeros(grid.n_nodes, dtype=bool))
    with pytest.raises(ValueError, match="sulphide.*absent"):
        generate_hard_data(grid, oxide_only, cfg.hard_data, cfg.geology.seed, cfg.geology)


@pytest.mark.parametrize("fraction", [-0.1, 1.1, float("nan")])
def test_invalid_sample_fraction_is_an_error(geology, fraction):
    cfg, grid, truth = geology
    with pytest.raises(ValueError, match="oxide_sample_fraction"):
        generate_hard_data(grid, truth, replace(cfg.hard_data, oxide_sample_fraction=fraction),
                           cfg.geology.seed, cfg.geology)
