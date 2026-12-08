"""SGS with a hard boundary at the oxide/sulphide contact (SGSConfig.domains = "contact")."""

import numpy as np

from sgs_drs.config import GridConfig, ProjectConfig, SGSConfig
from sgs_drs.grid import Grid
from sgs_drs.normal_score import NormalScoreTransform
from sgs_drs.pipeline import build_setup
from sgs_drs.sgs import prepare_inputs, simulate_domains, simulate_realization
from sgs_drs.variogram import VariogramModel


def test_domains_use_only_their_own_data_and_ranges():
    """A flat contact at 32 m: the oxide domain above draws only from oxide data and stays in
    the oxide range, the sulphide domain below only from sulphide data and its range."""
    cfg = ProjectConfig()
    cfg.grid = GridConfig(nx=20, nz=16, panel_nx=10, panel_nz=8)
    grid = Grid(cfg.grid)
    rng = np.random.default_rng(3)
    x, z = rng.uniform(0, 80, 30), rng.uniform(0, 64, 30)
    below = grid.z >= 32.0
    data_below = below[grid.node_at(x, z)]
    v = np.where(data_below, rng.uniform(4.0, 5.0, 30), rng.uniform(0.5, 1.5, 30))
    vario = VariogramModel(cfg.variogram)
    inputs = []
    for k, (dom, d) in enumerate(((~below, ~data_below), (below, data_below))):
        t = NormalScoreTransform(v[d], tail_min=v[d].min() - 0.1, tail_max=v[d].max() + 0.1)
        inp = prepare_inputs(grid, x[d], z[d], v[d], t, vario, SGSConfig(), active=dom)
        inp.stream = k + 1
        inputs.append(inp)
    r = simulate_domains(inputs, 0)
    assert not np.isnan(r).any()
    assert r[~below].max() <= 1.6 and r[below].min() >= 3.9
    for inp in inputs:
        assert np.allclose(r[inp.hard_nodes], inp.transform.back(inp.hard_scores))
    assert np.array_equal(r, simulate_domains(inputs, 0))
    assert not np.array_equal(r, simulate_domains(inputs, 1))


def test_stream_zero_keeps_the_single_domain_streams():
    cfg = ProjectConfig()
    cfg.grid = GridConfig(nx=20, nz=16, panel_nx=10, panel_nz=8)
    grid = Grid(cfg.grid)
    rng = np.random.default_rng(10)
    x, z, v = rng.uniform(0, 80, 15), rng.uniform(0, 64, 15), rng.lognormal(0.8, 0.4, 15)
    inp = prepare_inputs(grid, x, z, v, NormalScoreTransform(v), VariogramModel(cfg.variogram), SGSConfig())
    a = simulate_realization(inp, 0)
    inp.stream = 2
    assert not np.array_equal(a, simulate_realization(inp, 0))


def test_setup_splits_the_hard_data_at_the_contact():
    s = build_setup(ProjectConfig())
    doms = s.sgs_domains
    assert [d.name for d in doms] == ["oxide", "sulphide"]
    zone = s.truth.zone[s.grid.node_at(s.hard.x.to_numpy(), s.hard.z.to_numpy())]
    assert np.array_equal(doms[0].data, zone == 0) and np.array_equal(doms[1].data, zone >= 1)
    assert not (doms[0].inputs.active & doms[1].inputs.active).any()
    assert ((doms[0].inputs.active | doms[1].inputs.active) >= s.truth.vein).all()
    g = s.cfg.geology
    assert doms[0].transform.table_z[0] <= g.oxide_nacn_min and doms[0].transform.table_z[-1] >= g.oxide_nacn_max - 1e-6
    assert doms[1].transform.table_z[0] <= g.sulphide_nacn_min
    for d in doms:
        assert d.decl.weights.size == int(d.data.sum())
