"""Model presets (config.MODELS), per-model SGS cache and run-folder names."""

from __future__ import annotations

import copy

import numpy as np
import pytest

from sgs_drs import pipeline
from sgs_drs.__main__ import run_folder
from sgs_drs.config import DEFAULT_MODEL, MODELS, ProjectConfig, model_config


def test_default_config_is_the_contact_model():
    assert DEFAULT_MODEL == "contact"
    assert model_config("contact") == ProjectConfig()


def test_threshold_model_has_the_sgs_drs_branch_settings():
    c = model_config("threshold")
    assert c.model == "threshold"
    assert (c.geology.ore_type_model, c.geology.contact, c.geology.contact_shift) == ("patches", "synthetic", 0.0)
    assert c.hard_data.oxide_sample_fraction is None
    assert c.sgs.domains == "none" and c.sgs.zone_means
    assert (c.mine.plan, c.mine.ore_routing, c.mine.ore_type_threshold) == ("legacy", "threshold", 2.4)
    assert (c.drs.max_surge_factor, c.drs.stockpile_capacity_factor) == (2.0, 2.0)
    # everything outside the preset is shared with the contact model
    b = model_config("contact")
    for section in ("grid", "variogram", "decluster", "economics", "experiment", "ref04_plan"):
        assert getattr(c, section) == getattr(b, section)


def test_unknown_model_is_rejected():
    with pytest.raises(ValueError):
        model_config("patches")


def test_each_model_has_its_own_cache_folder():
    a, b = model_config("threshold"), model_config("contact")
    pa, pb = pipeline.realizations_path(a), pipeline.realizations_path(b)
    assert pa.parent.name == "threshold" and pb.parent.name == "contact"
    assert pa.parent.parent == pb.parent.parent and pa.parent.parent.name == "sgs_realizations"
    assert pa.name != pb.name                          # the settings differ too
    relabelled = copy.deepcopy(b)
    relabelled.model = "threshold"                      # same settings, other label: still separate
    assert pipeline.realizations_path(relabelled).parent.name == "threshold"


def test_cache_rejects_a_file_of_another_model(tmp_path):
    cfg = model_config("contact")
    cfg.output_dir = str(tmp_path)
    path = pipeline.realizations_path(cfg)
    n_nodes = cfg.grid.nx * cfg.grid.nz
    path.parent.mkdir(parents=True)
    np.savez_compressed(path, nacn=np.zeros((2, n_nodes), np.float32), model=np.array("threshold"),
                        digest=np.array(path.stem.removeprefix("sgs_")))
    with pytest.raises(RuntimeError):
        pipeline.load_realizations(path, cfg)
    np.savez_compressed(path, nacn=np.zeros((2, n_nodes), np.float32))     # old file without metadata
    with pytest.raises(RuntimeError):
        pipeline.load_realizations(path, cfg)


def test_cache_save_is_atomic_and_keeps_the_larger_file(tmp_path):
    cfg = model_config("threshold")
    cfg.output_dir = str(tmp_path)
    path = pipeline.realizations_path(cfg)
    n_nodes = cfg.grid.nx * cfg.grid.nz
    three = np.arange(3 * n_nodes, dtype=np.float32).reshape(3, n_nodes)
    pipeline._save_realizations(path, cfg, three)
    pipeline._save_realizations(path, cfg, three[:2])   # a slower process with fewer realizations
    np.testing.assert_array_equal(pipeline.load_realizations(path, cfg), three)
    assert path.with_suffix(".json").exists()
    assert sorted(p.name for p in path.parent.iterdir()) == sorted([path.name, path.with_suffix(".json").name])


@pytest.mark.parametrize("model", list(MODELS))
@pytest.mark.parametrize("dose", ["mode", "block"])
def test_run_folder_names(model, dose):
    c = model_config(model)
    c.drs.nacn_dose = dose
    assert run_folder("plan-compare", c) == f"plan-compare-{model}-{dose}"
    assert run_folder("benchmark", c) == "benchmark"
