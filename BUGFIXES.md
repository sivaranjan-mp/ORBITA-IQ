# Bug fixes — high-severity batch (7 items)

All changes are in `backend/`. Test suite: 108 original + 24 new regression tests = **132 passing**.

| # | Bug | Fix | Files |
|---|-----|-----|-------|
| 1 | Fleet TLEs never refreshed from CelesTrak | After every catalog sync, any newer catalog TLE is copied into the fleet's `tle_records` (no extra CelesTrak requests); history pruned to the newest 10 per satellite; catalog sync interval 12 h → 3 h | `services/tle_refresh_service.py` (new), `services/catalog_service.py`, `services/orbit_scheduler.py` |
| 2 | 60 s coarse scan missed real close approaches | Every sampled local minimum is extrapolated to its predicted closest approach (curvature margin 50 km) and refined; all approaches per pair are considered, closest is reported | `services/coarse_scan.py` (new), `services/satguard_service.py`, `core/constants.py` |
| 3 | `lastTleEpoch` showed the propagation time | `orbit_state.epoch` / `lastTleEpoch` / WebSocket `epoch` now carry the TLE's own epoch (`tle_epoch()`) | `services/sgp4_service.py`, `services/orbit_scheduler.py`, `endpoints/satellites.py` |
| 4 | One SGP4 error dropped a whole satellite from screening | Failed samples become NaN; the valid part of the window is still screened; fully unusable objects are logged and counted in the screening metrics | `services/satguard_service.py` |
| 5 | Duplicate Alembic revision `d4e5f6a7b8c9` | RIC/relative-state migration renamed to `e5f6a7b8c9d0`, chained after the maneuver migration; single linear head | `alembic/versions/e5f6a7b8c9d0_...py` |
| 6 | Unauthenticated `GET /satellites/debug/celestrak` | Admin-only, `norad_id` validated, full upstream header dump removed | `endpoints/satellites.py` |
| 7 | Blocking Supabase / JWKS calls on the event loop | `get_current_user`, WebSocket auth, auth endpoints and profile lookups run via `run_in_threadpool`; pure-sync handlers (`users`, `cdm`, `omm`) are plain `def`; JWKS fetch timeout 10 s | `dependencies.py`, `core/security.py`, `endpoints/{auth,alerts,satellites,orbit_ws,users,cdm,omm}.py` |

Also changed (not one of the 7): `tests/test_tle_parser.py::test_parse_tle_valid` depended on the wall clock
(it propagated a March-2024 TLE to "now" and asserted altitude >= 200 km, which flips with time of day). It now freezes the clock.

## Deploy notes

1. **Migration (#5).** Back up first. Run `alembic current`, then check your database for (a) the `maneuver_candidates`
   table and (b) the `relative_position_x` column on `conjunction_alerts`, and pick the matching row:

   | `maneuver_candidates` exists | `relative_position_x` exists | Commands |
   |---|---|---|
   | no  | no  | `alembic upgrade head` |
   | yes | no  | `alembic stamp d4e5f6a7b8c9` then `alembic upgrade head` |
   | yes | yes | `alembic stamp e5f6a7b8c9d0` |
   | no  | yes | `alembic stamp c3d4e5f6a7b8`, `alembic upgrade d4e5f6a7b8c9`, then `alembic stamp e5f6a7b8c9d0` |

   (Fresh databases: just `alembic upgrade head`.)
2. **Get fresh TLEs now (#1).** After deploying, trigger `POST /api/v1/catalog/sync?force=true` once (admin/operator);
   the fleet refresh runs at the end of the sync. Afterwards it runs automatically every 3 h.
3. **`lastTleEpoch` (#3)** values in `orbit_state` self-correct within 5 minutes (next scheduler run). The globe now
   advances mean anomaly from the real TLE epoch, so orbit rings will move to their correct position.
4. **Debug endpoint (#6)** now needs an admin bearer token.
