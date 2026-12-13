import { useCallback, useEffect, useState } from "react";
import { apiClient } from "@/lib/apiClient";
import type { RiskLevel } from "@/types/alert";

export interface ConjunctionEventResponse {
  id: string;
  primarySatelliteId: string;
  primarySatelliteName: string;
  primaryNoradId: number;
  secondarySatelliteId: string;
  secondarySatelliteName: string;
  secondaryNoradId: number;
  tca: string;
  missDistanceKm: number;
  relativeVelocityKmS: number;
  probability: number;
  riskLevel: RiskLevel;
  status: string;
  detectedBy: string;
  createdAt: string;
}

let cachedConjunctions: ConjunctionEventResponse[] | null = null;
let inFlightConjunctions: Promise<ConjunctionEventResponse[]> | null = null;
let lastConjunctionErrorAt = 0;
let conjunctionFailureCount = 0;
const conjunctionListeners = new Set<(rows: ConjunctionEventResponse[]) => void>();

function getConjunctionBackoffMs(): number {
  if (conjunctionFailureCount === 0) return 0;
  return Math.min(60000, 10000 * Math.pow(2, conjunctionFailureCount - 1));
}

async function executeFetchConjunctions(force = false): Promise<ConjunctionEventResponse[]> {
  if (inFlightConjunctions) {
    return inFlightConjunctions;
  }

  const cooldown = getConjunctionBackoffMs();
  if (!force && conjunctionFailureCount > 0 && Date.now() - lastConjunctionErrorAt < cooldown) {
    return cachedConjunctions ?? [];
  }

  inFlightConjunctions = (async () => {
    try {
      const { data } = await apiClient.get<ConjunctionEventResponse[]>("/conjunctions");
      conjunctionFailureCount = 0;
      const rows = Array.isArray(data) ? data : [];
      cachedConjunctions = rows;
      conjunctionListeners.forEach((listener) => listener(rows));
      return rows;
    } catch (err) {
      conjunctionFailureCount++;
      lastConjunctionErrorAt = Date.now();
      throw err;
    } finally {
      inFlightConjunctions = null;
    }
  })();

  return inFlightConjunctions;
}

export function useConjunctions() {
  const [conjunctions, setConjunctions] = useState<ConjunctionEventResponse[]>(() => cachedConjunctions ?? []);
  const [isLoading, setIsLoading] = useState<boolean>(() => cachedConjunctions === null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const listener = (rows: ConjunctionEventResponse[]) => {
      setConjunctions(rows);
      setIsLoading(false);
    };
    conjunctionListeners.add(listener);
    return () => {
      conjunctionListeners.delete(listener);
    };
  }, []);

  const fetchConjunctions = useCallback(async (force = false) => {
    if (cachedConjunctions === null) {
      setIsLoading(true);
    }
    try {
      const data = await executeFetchConjunctions(force);
      setConjunctions(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch conjunctions");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const triggerScreening = useCallback(async () => {
    try {
      await apiClient.post("/conjunctions/screen");
      await fetchConjunctions(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to trigger screening");
    }
  }, [fetchConjunctions]);

  useEffect(() => {
    fetchConjunctions(false);
  }, [fetchConjunctions]);

  return { conjunctions, isLoading, error, fetchConjunctions, triggerScreening };
}
