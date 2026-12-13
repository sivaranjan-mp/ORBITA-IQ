"""Regression tests for bug #3: lastTleEpoch reported the propagation time instead of the TLE epoch."""
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.satellites import Satellite, TLERecord
from app.services.orbit_scheduler import update_orbit_states
from app.services.sgp4_service import propagate_tle, tle_epoch
from app.services.tle_parser import parse_tle

L1 = "1 25544U 98067A   24080.52843444  .00015525  00000-0  27827-3 0  9993"
L2 = "2 25544  51.6416 261.2435 0005436 127.3562 334.8519 15.49887756444585"


def test_tle_epoch_matches_sgp4_parsed_epoch():
    expected = parse_tle(f"ISS\n{L1}\n{L2}")["epoch"]
    assert abs((tle_epoch(L1) - expected).total_seconds()) < 0.01
    assert tle_epoch(L1).year == 2024 and tle_epoch(L1).tzinfo is not None


def test_two_digit_year_pivot():
    assert tle_epoch(L1.replace("24080.52843444", "99001.00000000")).year == 1999
    assert tle_epoch(L1.replace("24080.52843444", "56001.00000000")).year == 2056


def test_propagate_tle_epoch_is_propagation_time_not_tle_epoch():
    """Documents why the callers must override it."""
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    state = propagate_tle(L1, L2, datetime(2024, 3, 21, tzinfo=timezone.utc))
    assert state["epoch"] != tle_epoch(L1)
    assert now > tle_epoch(L1)


@pytest.mark.asyncio
async def test_scheduler_stores_tle_epoch_not_current_time():
    sat = Satellite(
        id="uuid-1", norad_id=25544, status="active", orbit_state=None,
        tle_records=[TLERecord(line1=L1, line2=L2, epoch=tle_epoch(L1))],
    )
    mock_db = AsyncMock()
    mock_db.add = MagicMock()

    def mock_execute(*args, **kwargs):
        res = MagicMock()
        scalars = MagicMock()
        scalars.all.return_value = [sat]
        res.scalars.return_value = scalars
        return res

    mock_db.execute.side_effect = mock_execute

    # Use a TLE epoch that SGP4 can still propagate to "now" (a few days old)
    with patch("app.services.orbit_scheduler.async_session_maker") as maker, \
         patch("app.services.orbit_scheduler.propagate_tle") as prop:
        maker.return_value.__aenter__.return_value = mock_db
        real_state = propagate_tle(L1, L2, datetime(2024, 3, 21, tzinfo=timezone.utc))
        prop.return_value = dict(real_state)
        await update_orbit_states()

    assert sat.orbit_state is not None
    assert sat.orbit_state.epoch == tle_epoch(L1)
    assert sat.orbit_state.epoch != real_state["epoch"]
