"""
Stage 2 coarse-scan candidate selection for conjunction screening.

Why this exists
---------------
The coarse scan samples relative position every ``step_s`` seconds (60 s by default). At LEO
relative speeds (up to ~15 km/s) the nearest sample can be several hundred km away from the true
point of closest approach, so testing ``min(sampled distance) <= 50 km`` silently drops real
conjunctions. It also only considered the single global minimum of the 5-day window, so a pair
with several approaches could lose all but one.

Instead, every sampled *local minimum* is extrapolated to its predicted closest approach using the
relative velocity estimated from the neighbouring samples, and kept when that prediction is within
``miss_threshold_km + curvature margin``. Surviving candidates are then refined precisely by the caller.
"""
from __future__ import annotations

import numpy as np

from app.core.constants import COARSE_CURVATURE_MARGIN_KM, MAX_RELATIVE_SPEED_KM_S


def find_close_approach_candidates(
    rel_pos_km: np.ndarray,
    step_s: float,
    miss_threshold_km: float,
    curvature_margin_km: float = COARSE_CURVATURE_MARGIN_KM,
    max_relative_speed_km_s: float = MAX_RELATIVE_SPEED_KM_S,
) -> np.ndarray:
    """
    :param rel_pos_km: (T, 3) relative position (object A minus object B) sampled every ``step_s``.
                       Rows may be NaN where SGP4 failed; such samples are ignored.
    :param step_s: sample spacing in seconds.
    :param miss_threshold_km: miss distance that must be detected (e.g. 50 km).
    :return: integer sample indices (sorted) worth refining.
    """
    rel = np.asarray(rel_pos_km, dtype=np.float64)
    n = rel.shape[0]
    if n == 0:
        return np.empty(0, dtype=np.int64)

    dist = np.linalg.norm(rel, axis=1)
    dist = np.where(np.isfinite(dist), dist, np.inf)

    # Sampled local minima (plateaus resolved toward the earlier sample).
    left_ok = np.ones(n, dtype=bool)
    left_ok[1:] = dist[1:] <= dist[:-1]
    right_ok = np.ones(n, dtype=bool)
    right_ok[:-1] = dist[:-1] < dist[1:]
    idx = np.flatnonzero(left_ok & right_ok & np.isfinite(dist))
    if idx.size == 0:
        return idx

    # Relative velocity from central differences (one-sided at the ends).
    prev_i = np.maximum(idx - 1, 0)
    next_i = np.minimum(idx + 1, n - 1)
    span_s = np.maximum(next_i - prev_i, 1).astype(np.float64) * step_s
    vel = (rel[next_i] - rel[prev_i]) / span_s[:, None]
    pos = rel[idx]

    # Linear extrapolation to the closest approach, limited to the neighbouring samples.
    vv = np.sum(vel * vel, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t_star = -np.sum(pos * vel, axis=1) / vv
    t_star = np.where(np.isfinite(t_star) & (vv > 0.0), np.clip(t_star, -step_s, step_s), 0.0)
    predicted = np.linalg.norm(pos + vel * t_star[:, None], axis=1)

    keep = np.isfinite(predicted) & (predicted <= miss_threshold_km + curvature_margin_km)

    # Where the velocity estimate is unusable (NaN neighbours) fall back to a conservative speed bound.
    unusable = ~np.isfinite(predicted)
    if unusable.any():
        bound = miss_threshold_km + curvature_margin_km + max_relative_speed_km_s * step_s / 2.0
        keep |= unusable & (dist[idx] <= bound)

    return idx[keep]
