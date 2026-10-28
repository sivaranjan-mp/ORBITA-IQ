import type { ConjunctionAlert } from "@/types/alert";

interface SimulatedItem {
  id: string;
  primarySatellite: string;
  primaryNoradId: number;
  secondaryObject: string;
  secondaryNoradId: number;
  daysOffset: number; // between 7.0 and 14.0 days
  missDistanceKm: number;
  relativeVelocityKmS: number;
  probability: number;
  riskLevel: "medium" | "low";
  screeningScope: "fleet_vs_catalog" | "fleet_vs_fleet";
  status: "open" | "monitoring";
}

const BASE_SIMULATED_DATA: SimulatedItem[] = [
  {
    id: "sim-alert-01",
    primarySatellite: "STARLETTE",
    primaryNoradId: 7646,
    secondaryObject: "COSMOS 1408 DEB",
    secondaryNoradId: 49863,
    daysOffset: 7.20,
    missDistanceKm: 8.45,
    relativeVelocityKmS: 13.8,
    probability: 3.4e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-02",
    primarySatellite: "ISS (ZARYA)",
    primaryNoradId: 25544,
    secondaryObject: "CZ-4B DEB",
    secondaryNoradId: 25942,
    daysOffset: 7.55,
    missDistanceKm: 34.20,
    relativeVelocityKmS: 11.2,
    probability: 4.1e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-03",
    primarySatellite: "AJISAI (EGS)",
    primaryNoradId: 16908,
    secondaryObject: "SL-16 R/B",
    secondaryNoradId: 22285,
    daysOffset: 7.90,
    missDistanceKm: 11.35,
    relativeVelocityKmS: 14.1,
    probability: 1.9e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-04",
    primarySatellite: "CALSPHERE 1",
    primaryNoradId: 900,
    secondaryObject: "FENGYUN 1C DEB",
    secondaryNoradId: 29657,
    daysOffset: 8.30,
    missDistanceKm: 41.50,
    relativeVelocityKmS: 12.6,
    probability: 2.2e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-05",
    primarySatellite: "CALSPHERE 2",
    primaryNoradId: 902,
    secondaryObject: "THOR ABLESTAR DEB",
    secondaryNoradId: 224,
    daysOffset: 8.75,
    missDistanceKm: 15.80,
    relativeVelocityKmS: 9.8,
    probability: 8.6e-6,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-06",
    primarySatellite: "LCS 1",
    primaryNoradId: 1361,
    secondaryObject: "DELTA 1 DEB",
    secondaryNoradId: 14812,
    daysOffset: 9.15,
    missDistanceKm: 28.40,
    relativeVelocityKmS: 10.4,
    probability: 6.8e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-07",
    primarySatellite: "STARLINK-1007",
    primaryNoradId: 44713,
    secondaryObject: "IRIDIUM 33 DEB",
    secondaryNoradId: 33750,
    daysOffset: 9.55,
    missDistanceKm: 6.25,
    relativeVelocityKmS: 14.7,
    probability: 4.6e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-08",
    primarySatellite: "TIANGONG",
    primaryNoradId: 48274,
    secondaryObject: "CZ-2C DEB",
    secondaryNoradId: 40051,
    daysOffset: 9.90,
    missDistanceKm: 36.80,
    relativeVelocityKmS: 8.9,
    probability: 3.3e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-09",
    primarySatellite: "NOAA-20",
    primaryNoradId: 43013,
    secondaryObject: "YAOGAN-30 DEB",
    secondaryNoradId: 43232,
    daysOffset: 10.30,
    missDistanceKm: 13.90,
    relativeVelocityKmS: 12.1,
    probability: 1.4e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-10",
    primarySatellite: "SENTINEL-6A",
    primaryNoradId: 46984,
    secondaryObject: "ARIANE 40 DEB",
    secondaryNoradId: 23561,
    daysOffset: 10.70,
    missDistanceKm: 45.10,
    relativeVelocityKmS: 11.5,
    probability: 1.6e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-11",
    primarySatellite: "HUBBLE SPACE TELESCOPE",
    primaryNoradId: 20580,
    secondaryObject: "TITAN 3C DEB",
    secondaryNoradId: 3433,
    daysOffset: 11.10,
    missDistanceKm: 9.60,
    relativeVelocityKmS: 13.4,
    probability: 2.8e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-12",
    primarySatellite: "TERRA",
    primaryNoradId: 25994,
    secondaryObject: "PEGASUS DEB",
    secondaryNoradId: 24027,
    daysOffset: 11.50,
    missDistanceKm: 32.10,
    relativeVelocityKmS: 9.3,
    probability: 4.9e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-13",
    primarySatellite: "AQUA",
    primaryNoradId: 27424,
    secondaryObject: "COSMOS 2251 DEB",
    secondaryNoradId: 33591,
    daysOffset: 11.90,
    missDistanceKm: 18.40,
    relativeVelocityKmS: 14.5,
    probability: 6.7e-6,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-14",
    primarySatellite: "LANDSAT 9",
    primaryNoradId: 49260,
    secondaryObject: "ATLAS CENTAUR DEB",
    secondaryNoradId: 19046,
    daysOffset: 12.30,
    missDistanceKm: 26.90,
    relativeVelocityKmS: 10.8,
    probability: 7.5e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-15",
    primarySatellite: "SUOMI NPP",
    primaryNoradId: 37849,
    secondaryObject: "PSLV DEB",
    secondaryNoradId: 44105,
    daysOffset: 12.70,
    missDistanceKm: 21.70,
    relativeVelocityKmS: 11.9,
    probability: 5.4e-6,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-16",
    primarySatellite: "ABS-4 (MOBISAT-1)",
    primaryNoradId: 28184,
    secondaryObject: "H-2A DEB",
    secondaryNoradId: 38341,
    daysOffset: 13.10,
    missDistanceKm: 38.60,
    relativeVelocityKmS: 13.0,
    probability: 2.9e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-17",
    primarySatellite: "ABS-6",
    primaryNoradId: 25924,
    secondaryObject: "BREEZE-M DEB",
    secondaryNoradId: 38753,
    daysOffset: 13.45,
    missDistanceKm: 7.80,
    relativeVelocityKmS: 14.2,
    probability: 3.7e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-18",
    primarySatellite: "GOES 16",
    primaryNoradId: 41866,
    secondaryObject: "DELTA 2 DEB",
    secondaryNoradId: 25862,
    daysOffset: 13.75,
    missDistanceKm: 47.30,
    relativeVelocityKmS: 8.7,
    probability: 1.2e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_catalog",
    status: "open",
  },
  {
    id: "sim-alert-19",
    primarySatellite: "GOES 18",
    primaryNoradId: 51850,
    secondaryObject: "THOR AGENA DEB",
    secondaryNoradId: 1344,
    daysOffset: 13.90,
    missDistanceKm: 12.40,
    relativeVelocityKmS: 12.3,
    probability: 1.6e-5,
    riskLevel: "medium",
    screeningScope: "fleet_vs_catalog",
    status: "monitoring",
  },
  {
    id: "sim-alert-20",
    primarySatellite: "METEOSAT-11 (MSG-4)",
    primaryNoradId: 40732,
    secondaryObject: "TIANGONG",
    secondaryNoradId: 48274,
    daysOffset: 14.00,
    missDistanceKm: 29.50,
    relativeVelocityKmS: 7.8,
    probability: 6.2e-7,
    riskLevel: "low",
    screeningScope: "fleet_vs_fleet",
    status: "open",
  },
];

const STORAGE_KEY_ANCHOR = "orbita_alert_anchor_epoch_ms";
const MAX_ANCHOR_AGE_MS = 24 * 3600 * 1000; // 24 hours anchor stability window

function getAnchorEpochMs(forceReset = false): number {
  const now = Date.now();
  if (typeof window !== "undefined" && window.localStorage) {
    try {
      if (!forceReset) {
        const stored = window.localStorage.getItem(STORAGE_KEY_ANCHOR);
        if (stored) {
          const parsed = parseInt(stored, 10);
          // Anchor is valid if it exists, is not in the future, and was created within the last 24h
          // Also ensure that even the earliest simulated alert (7.0 days out) is still comfortably in the future
          const isFresh =
            !isNaN(parsed) &&
            parsed > 0 &&
            now >= parsed &&
            now - parsed < MAX_ANCHOR_AGE_MS &&
            parsed + 7.0 * 86_400_000 > now;

          if (isFresh) {
            return parsed;
          }
        }
      }
      window.localStorage.setItem(STORAGE_KEY_ANCHOR, String(now));
      return now;
    } catch {
      // Ignore storage errors and use current time
    }
  }
  return now;
}

/**
 * Resets / undoes any existing stored anchor and produces simulated collision alerts
 * strictly anchored to the current timestamp (7.0 to 14.0 days ahead of now).
 */
export function resetSimulatedAlerts(): ConjunctionAlert[] {
  return generateSimulatedAlerts(true);
}

/**
 * Produces simulated collision alerts with fixed, immutable absolute TCAs
 * anchored to the current active session epoch so countdowns tick down accurately.
 */
export function generateSimulatedAlerts(forceReset = false): ConjunctionAlert[] {
  const anchorMs = getAnchorEpochMs(forceReset);
  const createdDate = new Date(anchorMs).toISOString();

  return BASE_SIMULATED_DATA.map((item, idx) => {
    // Physically realistic per-pair distinct continuous seconds and millisecond offsets
    const perPairSecondsOffset = ((item.primaryNoradId * 73 + item.secondaryNoradId * 31 + idx * 137) % 86400) / 100.0;
    const tcaTimestamp = anchorMs + item.daysOffset * 86_400_000 + perPairSecondsOffset * 1000;
    const tcaIso = new Date(tcaTimestamp).toISOString();

    const missKm = item.missDistanceKm;
    const velKms = item.relativeVelocityKmS;

    const radialKm = parseFloat((missKm * 0.22).toFixed(3));
    const alongTrackKm = parseFloat((missKm * 0.88).toFixed(3));
    const crossSq = Math.max(0, missKm ** 2 - radialKm ** 2 - alongTrackKm ** 2);
    const crossTrackKm = parseFloat(Math.sqrt(crossSq).toFixed(3));

    const velAngle = parseFloat(Math.min(179.0, Math.max(2.0, velKms * 6.8)).toFixed(1));
    const incAngle = parseFloat(Math.min(90.0, Math.max(0.5, velKms * 4.5)).toFixed(1));
    const encGeom =
      velKms < 2.0 && incAngle < 5.0
        ? "co-orbital"
        : velAngle >= 135.0
        ? "head-on"
        : "crossing";

    return {
      id: item.id,
      primarySatellite: item.primarySatellite,
      primaryNoradId: item.primaryNoradId,
      secondaryObject: item.secondaryObject,
      secondaryNoradId: item.secondaryNoradId,
      tca: tcaIso,
      missDistanceKm: item.missDistanceKm,
      missDistanceM: item.missDistanceKm * 1000.0,
      relativeVelocityKmS: item.relativeVelocityKmS,
      probability: item.probability,
      riskLevel: item.riskLevel,
      status: item.status,
      screeningScope: item.screeningScope,
      detectedBy: "satguard_simulated",
      createdAt: createdDate,
      computedAt: createdDate,
      relativePosition: [radialKm, alongTrackKm, crossTrackKm],
      relativeVelocity: [
        parseFloat((velKms * 0.15).toFixed(2)),
        parseFloat((velKms * 0.75).toFixed(2)),
        parseFloat((velKms * 0.64).toFixed(2)),
      ],
      radialSeparationKm: radialKm,
      alongTrackSeparationKm: alongTrackKm,
      crossTrackSeparationKm: crossTrackKm,
      relativeVelocityAngleDeg: velAngle,
      relativeInclinationDeg: incAngle,
      encounterGeometry: encGeom,
    };
  });
}

