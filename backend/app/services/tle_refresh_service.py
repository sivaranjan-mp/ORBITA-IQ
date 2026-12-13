"""
Keeps fleet TLEs (``tle_records``) in step with the CelesTrak catalog.

``CatalogService.run_sync_background_job`` downloads CelesTrak's GP data into ``catalog_satellites``
but nothing used to copy it into ``tle_records``, which is what orbit propagation and conjunction
screening read. This service copies any *newer* catalog TLE into the fleet and prunes old history.
It needs no extra CelesTrak requests: it reuses the data the catalog sync just downloaded.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Iterable, List, Optional, Tuple

from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.db.session import async_session_maker
from app.models.catalog import CatalogSatellite
from app.models.satellites import Satellite, TLERecord

logger = logging.getLogger(__name__)

KEEP_TLE_RECORDS_PER_SATELLITE = 10


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _valid_tle_pair(line1: Optional[str], line2: Optional[str], norad_id: int) -> bool:
    if not line1 or not line2:
        return False
    if not (line1.startswith("1 ") and line2.startswith("2 ")):
        return False
    try:
        return int(line1[2:7]) == norad_id and int(line2[2:7]) == norad_id
    except ValueError:
        return False


def plan_tle_updates(satellites: Iterable, catalog_rows: Iterable) -> List[Tuple[object, str, str, datetime]]:
    """
    Pure helper (no I/O). Returns ``(satellite, line1, line2, epoch)`` for every fleet satellite whose
    catalog TLE is strictly newer than its latest stored TLE.

    ``satellites`` need ``.norad_id`` and ``.tle_records`` (each with ``.epoch``).
    ``catalog_rows`` need ``.norad_id``, ``.line1``, ``.line2``, ``.epoch``.
    """
    catalog = {row.norad_id: row for row in catalog_rows}
    updates = []
    for sat in satellites:
        row = catalog.get(sat.norad_id)
        if row is None or row.epoch is None:
            continue
        if not _valid_tle_pair(row.line1, row.line2, sat.norad_id):
            continue
        cat_epoch = _aware(row.epoch)
        stored = [_aware(t.epoch) for t in (sat.tle_records or []) if t.epoch is not None]
        latest = max(stored) if stored else None
        if latest is None or cat_epoch > latest:
            updates.append((sat, row.line1, row.line2, cat_epoch))
    return updates


def prune_old_tles(tle_records: list, keep: int = KEEP_TLE_RECORDS_PER_SATELLITE) -> list:
    """Returns the records beyond the newest ``keep`` (to be removed)."""
    ordered = sorted(tle_records, key=lambda t: _aware(t.epoch) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return ordered[keep:]


async def refresh_fleet_tles() -> dict:
    """Copies newer catalog TLEs into the fleet's ``tle_records`` and prunes history."""
    async with async_session_maker() as db:
        satellites = (
            await db.execute(select(Satellite).options(selectinload(Satellite.tle_records)))
        ).scalars().all()
        catalog_rows = (
            await db.execute(
                select(
                    CatalogSatellite.norad_id,
                    CatalogSatellite.line1,
                    CatalogSatellite.line2,
                    CatalogSatellite.epoch,
                )
            )
        ).all()

        updates = plan_tle_updates(satellites, catalog_rows)
        for sat, line1, line2, epoch in updates:
            sat.tle_records.append(
                TLERecord(line1=line1, line2=line2, epoch=epoch, source="celestrak")
            )

        pruned = 0
        for sat in satellites:
            for old in prune_old_tles(sat.tle_records):
                sat.tle_records.remove(old)  # delete-orphan cascade removes the row
                pruned += 1

        await db.commit()

    logger.info(
        f"Fleet TLE refresh: {len(updates)}/{len(satellites)} satellites updated, {pruned} old TLE records pruned."
    )
    return {"updated": len(updates), "total": len(satellites), "pruned": pruned}
