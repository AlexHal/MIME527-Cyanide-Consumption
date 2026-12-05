"""Tests for the threshold rule, KPI helpers, the optimiser and the SGS cache key."""

import copy

import numpy as np
import pytest

from sgs_drs import pipeline
from sgs_drs.config import ProjectConfig
from sgs_drs.drs.threshold_characterization import StateVariable, characterize_next_threshold
from sgs_drs.kpi import safe_div
from sgs_drs.optimize import expected_improvement, gp_posterior_predictive, normal_cdf
from sgs_drs.report import chi_square_histogram


def test_threshold_picks_earliest_crossing_and_direction():
    variables = [
        StateVariable("timer", 3.0, 1.0, upper=10.0),          # 7 days to go
        StateVariable("pile", 500.0, -100.0, lower=0.0),       # 5 days to empty
        StateVariable("idle", 1.0, 0.0, lower=0.0, upper=5.0),  # zero rate: never crosses
    ]
    dt, name, direction = characterize_next_threshold(variables)
    assert (dt, name, direction) == (pytest.approx(5.0), "pile", -1)


def test_threshold_ties_go_to_first_listed():
    variables = [StateVariable("a", 0.0, 1.0, upper=2.0), StateVariable("b", 0.0, 2.0, upper=4.0)]
    assert characterize_next_threshold(variables)[1] == "a"


def test_safe_div():
    assert safe_div(1.0, 0.0) == 0.0
    assert safe_div(6.0, 3.0) == 2.0


def test_gp_interpolates_training_points():
    x = [0.0, 0.3, 0.7, 1.0]
    y = [5.0, 1.0, 2.0, 4.0]
    for xi, yi in zip(x, y):
        mean, std = gp_posterior_predictive(x, y, xi, length_scale=0.2, noise=1e-8)
        assert mean == pytest.approx(yi, abs=1e-3)
        assert std < 1e-2
    _, std_far = gp_posterior_predictive(x, y, 0.5, length_scale=0.05, noise=1e-8)
    assert std_far > 0.5


def test_expected_improvement_is_nonnegative_and_rewards_uncertainty():
    assert expected_improvement(10.0, 0.0, best_y=5.0) == 0.0
    assert expected_improvement(5.0, 2.0, best_y=5.0) > expected_improvement(5.0, 0.5, best_y=5.0) > 0
    assert normal_cdf(0.0) == pytest.approx(0.5)


def test_chi_square_accepts_same_distribution_and_rejects_shifted_one():
    rng = np.random.default_rng(1)
    data = rng.normal(2.5, 1.0, 338).clip(0.05, 5.6)
    same = rng.normal(2.5, 1.0, 20000).clip(0.05, 5.6)
    shifted = rng.normal(3.5, 1.0, 20000).clip(0.05, 5.6)
    w = np.ones(len(data))
    _, dof, p_same = chi_square_histogram(same, data, w)
    _, _, p_shift = chi_square_histogram(shifted, data, w)
    assert dof >= 5 and p_same > 0.05 and p_shift < 1e-6


def test_sgs_cache_key_follows_settings_and_code(monkeypatch):
    cfg = ProjectConfig()
    path = pipeline.realizations_path(cfg)
    assert pipeline.realizations_path(ProjectConfig()) == path          # stable
    other = copy.deepcopy(cfg)
    other.sgs.n_realizations = 3                                        # does not change realizations
    assert pipeline.realizations_path(other) == path
    other.hard_data.measurement_noise_sd = 0.2                          # setting change
    assert pipeline.realizations_path(other) != path
    monkeypatch.setattr(pipeline, "_SGS_SOURCES", pipeline._SGS_SOURCES[:-1])  # code change
    assert pipeline.realizations_path(cfg) != path
