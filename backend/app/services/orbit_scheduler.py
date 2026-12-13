import asyncio
import logging
import time
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import text
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.api.v1.endpoints.orbit_ws import orbit_manager
from app.core.constants import DEFAULT_LOOKAHEAD_HOURS, COARSE_STEP_SECONDS, MAX_SCREEN_MISS_DISTANCE_KM
from app.db.session import async_session_maker
from app.models.catalog import CatalogSatellite
from app.models.enums import SatelliteStatus
from app.models.satellites import OrbitState, Satellite
from app.services.celestrak_service import fetch_tle_by_norad_id
from app.services.sgp4_service import propagate_tle, tle_epoch

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def update_orbit_states():
    """
    Core fleet orbit state propagation logic.
    Can be called by APScheduler background job or by on-demand API endpoints.
    Propagates all active fleet satellites using SGP4, updates database, and broadcasts WebSockets.
    Returns a summary dict with updated_count, duration_seconds, and timestamp.
    """
    start_time = time.perf_counter()
    logger.info("Starting fleet orbit state propagation.")

    async with async_session_maker() as db:
        try:
            # 1. Fetch active satellites with their stored TLE records
            try:
                stmt = select(Satellite).where(Satellite.status == SatelliteStatus.ACTIVE).options(
                    selectinload(Satellite.tle_records)
                )
                result = await db.execute(stmt)
                satellites = result.scalars().all()
            except Exception as query_err:
                logger.warning(
                    f"Direct ENUM query on Satellite.status failed ({query_err}), falling back to text cast query."
                )
                raw_stmt = select(Satellite).where(text("satellites.status::text = 'active'")).options(
                    selectinload(Satellite.tle_records)
                )
                result = await db.execute(raw_stmt)
                satellites = result.scalars().all()

            # Pre-load catalog satellites mapping as fallback
            cat_tle_map = {}
            try:
                cat_stmt = select(CatalogSatellite.norad_id, CatalogSatellite.line1, CatalogSatellite.line2)
                cat_res = await db.execute(cat_stmt)
                cat_tle_map = {row[0]: (row[1], row[2]) for row in cat_res.all()}
            except Exception:
                pass

            now = datetime.now(timezone.utc)
            computed_states = {}

            for sat in satellites:
                try:
                    line1, line2 = None, None

                    # Primary: latest stored TLE in tle_records
                    if sat.tle_records:
                        latest_tle = max(sat.tle_records, key=lambda t: t.epoch)
                        line1, line2 = latest_tle.line1, latest_tle.line2

                    # Fallback 1: catalog_satellites
                    if (not line1 or not line2) and sat.norad_id in cat_tle_map:
                        line1, line2 = cat_tle_map[sat.norad_id]

                    # Fallback 2: fetch_tle_by_norad_id
                    if not line1 or not line2:
                        try:
                            tle_text = await fetch_tle_by_norad_id(sat.norad_id)
                            lines = [l.strip() for l in tle_text.strip().split("\n") if l.strip()]
                            if len(lines) >= 3:
                                line1, line2 = lines[1], lines[2]
                            elif len(lines) == 2:
                                line1, line2 = lines[0], lines[1]
                        except Exception as exc:
                            logger.debug(f"TLE fetch unavailable for NORAD {sat.norad_id}: {exc}")

                    if not line1 or not line2:
                        continue

                    state = propagate_tle(line1, line2, now)
                    if state:
                        # propagate_tle reports the time it propagated TO. orbit_state.epoch (surfaced as
                        # lastTleEpoch and used by the globe to advance mean anomaly) must be the TLE's own
                        # epoch, otherwise a months-old TLE looks minutes old.
                        state["epoch"] = tle_epoch(line1)
                        computed_states[sat.id] = state

                except Exception as e:
                    logger.debug(f"Error propagating satellite {sat.norad_id}: {e}")
                    continue

            # 2. Bulk Database Update
            updates_to_broadcast = []
            if computed_states:
                try:
                    sat_results = await db.execute(
                        select(Satellite)
                        .where(Satellite.id.in_(computed_states.keys()))
                        .with_for_update()
                        .options(selectinload(Satellite.orbit_state))
                    )
                    sats_to_update = sat_results.scalars().all()

                    for sat in sats_to_update:
                        state = computed_states[sat.id]
                        if not sat.orbit_state:
                            sat.orbit_state = OrbitState(satellite_id=sat.id, updated_at=now, **state)
                            db.add(sat.orbit_state)
                        else:
                            for key, value in state.items():
                                setattr(sat.orbit_state, key, value)
                            sat.orbit_state.updated_at = now

                        updates_to_broadcast.append({
                            "satelliteId": str(sat.id),
                            "noradId": sat.norad_id,
                            "altitudeKm": state["altitude_km"],
                            "latitudeDeg": state["latitude_deg"],
                            "longitudeDeg": state["longitude_deg"],
                            "velocityKmS": state["velocity_km_s"],
                            "epoch": state["epoch"].isoformat(),
                            "inclinationDeg": state["inclination_deg"],
                            "periodMinutes": state["period_minutes"]
                        })

                    await db.commit()
                except Exception as e:
                    logger.exception(f"Error during DB update in update_orbit_states: {e}")
                    await db.rollback()
                    raise

            if updates_to_broadcast:
                await orbit_manager.broadcast_orbit_updates(updates_to_broadcast)

            duration = round(time.perf_counter() - start_time, 3)
            logger.info(f"Finished orbit state update for {len(updates_to_broadcast)} satellites in {duration}s.")
            return {
                "updated_count": len(updates_to_broadcast),
                "duration_seconds": duration,
                "timestamp": now.isoformat()
            }

        except Exception as e:
            logger.exception(f"Critical error in fleet orbit update: {e}")
            await db.rollback()
            raise


propagate_fleet_job = update_orbit_states


async def run_screening_job():
    """
    Scheduled 5-day (120-hour) conjunction assessment run.
    """
    logger.info("Starting scheduled 5-day conjunction screening job.")
    from app.services.satguard_service import SatguardService
    async with async_session_maker() as db:
        try:
            service = SatguardService(db)
            metrics = await service.screen_all(
                lookahead_hours=DEFAULT_LOOKAHEAD_HOURS,
                step_size_s=COARSE_STEP_SECONDS,
                miss_dist_threshold_km=MAX_SCREEN_MISS_DISTANCE_KM
            )
            logger.info(
                f"Finished conjunction screening in {metrics.get('duration_seconds')}s. "
                f"Events created: {metrics.get('events_created')}, Stage 1 survivors: {metrics.get('stage1_survivors')}"
            )
        except Exception as e:
            logger.exception(f"Critical error in scheduled screening: {e}")
            await db.rollback()
            raise


async def run_catalog_sync_job():
    logger.info("Starting scheduled periodic catalog synchronization with CelesTrak.")
    from app.services.catalog_service import CatalogService
    try:
        await CatalogService.run_sync_background_job()
    except Exception as e:
        logger.exception(f"Critical error in scheduled catalog sync: {e}")


def init_scheduler():
    now_utc = datetime.now(timezone.utc)
    scheduler.add_job(
        update_orbit_states, 'interval', minutes=5,
        id='update_orbit_states_job', replace_existing=True,
        next_run_time=now_utc
    )
    scheduler.add_job(
        run_screening_job, 'interval', minutes=20,
        id='run_screening_job', replace_existing=True
    )
    scheduler.add_job(
        run_catalog_sync_job, 'interval', hours=3,  # CelesTrak GP data refreshes ~every 2 h; do not poll faster
        id='catalog_sync_job', replace_existing=True
    )
    scheduler.start()


def shutdown_scheduler():
    scheduler.shutdown()

