"""Regression tests for bug #2: the 60 s coarse scan missed real close approaches."""
import numpy as np

from app.services.coarse_scan import find_close_approach_candidates

STEP = 60.0
THRESH = 50.0


def _pass(t, closest_t, speed_km_s, miss_km):
    """Relative position of a straight-line flyby: closest approach `miss_km` at time `closest_t`."""
    return np.stack([-speed_km_s * (t - closest_t), np.full_like(t, miss_km), np.zeros_like(t)], axis=1)


def test_fast_flyby_between_samples_is_not_missed():
    t = np.arange(0, 600, STEP)
    rel = _pass(t, closest_t=330.0, speed_km_s=15.0, miss_km=1.0)  # TCA falls between two samples
    # Premise: the old test `min(sampled distance) <= 50 km` would have dropped this event.
    assert np.linalg.norm(rel, axis=1).min() > THRESH * 5
    idx = find_close_approach_candidates(rel, STEP, THRESH)
    assert idx.size == 1
    assert idx[0] in (5, 6)


def test_fast_flyby_that_really_misses_is_rejected():
    t = np.arange(0, 600, STEP)
    rel = _pass(t, closest_t=330.0, speed_km_s=15.0, miss_km=400.0)
    assert find_close_approach_candidates(rel, STEP, THRESH).size == 0


def test_slow_coorbiting_pair_within_threshold_is_kept():
    t = np.arange(0, 600, STEP)
    rel = _pass(t, closest_t=300.0, speed_km_s=0.1, miss_km=40.0)
    assert find_close_approach_candidates(rel, STEP, THRESH).size >= 1


def test_every_close_approach_is_returned_not_just_the_global_minimum():
    t = np.arange(0, 3000, STEP)
    first = _pass(t, 330.0, 15.0, 3.0)
    second = _pass(t, 1830.0, 15.0, 0.5)
    rel = np.where((t < 1000)[:, None], first, second)
    idx = find_close_approach_candidates(rel, STEP, THRESH)
    times = idx * STEP
    assert any(abs(x - 330.0) <= STEP for x in times)
    assert any(abs(x - 1830.0) <= STEP for x in times)


def test_nan_samples_are_ignored_without_error():
    t = np.arange(0, 600, STEP)
    rel = _pass(t, 330.0, 15.0, 1.0)
    rel[:] = np.nan
    assert find_close_approach_candidates(rel, STEP, THRESH).size == 0


def test_candidate_next_to_nan_gap_uses_conservative_fallback():
    t = np.arange(0, 600, STEP)
    rel = _pass(t, 330.0, 15.0, 1.0)
    rel[7:] = np.nan  # SGP4 failed after sample 6 (e.g. decay)
    idx = find_close_approach_candidates(rel, STEP, THRESH)
    assert idx.size >= 1


def test_empty_input():
    assert find_close_approach_candidates(np.empty((0, 3)), STEP, THRESH).size == 0
