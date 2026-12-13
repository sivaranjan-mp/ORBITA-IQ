"""Regression tests for bug #1: fleet TLEs were never refreshed from the CelesTrak catalog."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services.tle_refresh_service import (
    KEEP_TLE_RECORDS_PER_SATELLITE,
    plan_tle_updates,
    prune_old_tles,
)

L1 = "1 25544U 98067A   24080.52843444  .00015525  00000-0  27827-3 0  9993"
L2 = "2 25544  51.6416 261.2435 0005436 127.3562 334.8519 15.49887756444585"
T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


def _sat(norad=25544, epochs=()):
    return SimpleNamespace(norad_id=norad, tle_records=[SimpleNamespace(epoch=e) for e in epochs])


def _cat(norad=25544, epoch=T0, l1=L1, l2=L2):
    return SimpleNamespace(norad_id=norad, line1=l1, line2=l2, epoch=epoch)


def test_newer_catalog_tle_is_planned():
    sat = _sat(epochs=[T0 - timedelta(days=30)])
    plan = plan_tle_updates([sat], [_cat(epoch=T0)])
    assert len(plan) == 1 and plan[0][0] is sat and plan[0][3] == T0


def test_same_or_older_catalog_tle_is_not_applied():
    sat = _sat(epochs=[T0])
    assert plan_tle_updates([sat], [_cat(epoch=T0)]) == []
    assert plan_tle_updates([sat], [_cat(epoch=T0 - timedelta(days=1))]) == []


def test_satellite_without_any_tle_gets_one():
    assert len(plan_tle_updates([_sat(epochs=[])], [_cat()])) == 1


def test_naive_and_aware_datetimes_can_be_mixed():
    sat = _sat(epochs=[datetime(2026, 10, 1)])  # naive, treated as UTC
    assert len(plan_tle_updates([sat], [_cat(epoch=T0)])) == 1


def test_satellite_not_in_catalog_is_left_alone():
    assert plan_tle_updates([_sat(norad=99999)], [_cat()]) == []


def test_corrupt_or_mismatched_catalog_lines_are_rejected():
    sat = _sat(epochs=[T0 - timedelta(days=5)])
    assert plan_tle_updates([sat], [_cat(l1="garbage", l2=L2)]) == []
    assert plan_tle_updates([sat], [_cat(l1=L1.replace("25544", "11111"))]) == []
    assert plan_tle_updates([sat], [_cat(l1=None, l2=None)]) == []


def test_prune_keeps_only_newest_records():
    records = [SimpleNamespace(epoch=T0 + timedelta(hours=i)) for i in range(15)]
    to_remove = prune_old_tles(records)
    assert len(to_remove) == 15 - KEEP_TLE_RECORDS_PER_SATELLITE
    newest_removed = max(r.epoch for r in to_remove)
    oldest_kept = min(r.epoch for r in records if r not in to_remove)
    assert newest_removed < oldest_kept
