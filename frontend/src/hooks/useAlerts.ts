import { useCallback, useEffect, useState } from "react";

import { apiClient } from "@/lib/apiClient";
import { supabase } from "@/lib/supabaseClient";
import type { AlertStatus, ConjunctionAlert } from "@/types/alert";

// Global cache, in-flight request deduplication, shared polling/realtime, and backoff state
let cachedAlerts: ConjunctionAlert[] | null = null;
let inFlightRequest: Promise<ConjunctionAlert[]> | null = null;
let lastErrorTimestamp = 0;
let failureCount = 0;
let subscriberCount = 0;
let sharedPollInterval: ReturnType<typeof setInterval> | null = null;
let sharedRealtimeChannel: ReturnType<typeof supabase.channel> | null = null;

// Set of listeners for multi-hook instances across components
const alertListeners = new Set<(alerts: ConjunctionAlert[]) => void>();

function notifyListeners(alerts: ConjunctionAlert[]) {
  cachedAlerts = alerts;
  alertListeners.forEach((listener) => listener(alerts));
}

// Compute exponential backoff cooldown in milliseconds (10s -> 20s -> 40s -> 60s max)
function getBackoffCooldownMs(): number {
  if (failureCount === 0) return 0;
  return Math.min(60000, 10000 * Math.pow(2, failureCount - 1));
}

async function executeFetchAlerts(force = false): Promise<ConjunctionAlert[]> {
  const now = Date.now();

  // Deduplicate concurrent requests across all mounting components
  if (inFlightRequest) {
    return inFlightRequest;
  }

  // Backoff check: if within cooldown from previous failure and not a manual force, skip request
  const cooldown = getBackoffCooldownMs();
  if (!force && failureCount > 0 && now - lastErrorTimestamp < cooldown) {
    if (cachedAlerts && cachedAlerts.length > 0) {
      return cachedAlerts;
    }
    notifyListeners([]);
    return [];
  }

  inFlightRequest = (async () => {
    try {
      const { data } = await apiClient.get<ConjunctionAlert[]>("/alerts", { timeout: 10000 });
      failureCount = 0; // Reset error count on successful response

      const resultAlerts = Array.isArray(data) ? data : [];
      notifyListeners(resultAlerts);
      return resultAlerts;
    } catch (err) {
      failureCount++;
      lastErrorTimestamp = Date.now();
      const currentCooldownSec = Math.round(getBackoffCooldownMs() / 1000);
      console.warn(
        `[useAlerts] Fetch /alerts failed (attempt ${failureCount}). Backing off for ${currentCooldownSec}s:`,
        err instanceof Error ? err.message : err
      );

      if (cachedAlerts && cachedAlerts.length > 0) {
        notifyListeners(cachedAlerts);
        return cachedAlerts;
      }
      notifyListeners([]);
      throw err;
    } finally {
      inFlightRequest = null;
    }
  })();

  return inFlightRequest;
}

export function useAlerts() {
  const [alerts, setAlerts] = useState<ConjunctionAlert[]>(() => cachedAlerts || []);
  const [isLoading, setIsLoading] = useState(false);
  const [isScreening, setIsScreening] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const handleUpdate = (updatedAlerts: ConjunctionAlert[]) => {
      setAlerts(updatedAlerts);
    };
    alertListeners.add(handleUpdate);
    return () => {
      alertListeners.delete(handleUpdate);
    };
  }, []);

  const fetchAlerts = useCallback(async (showLoading = false, force = false) => {
    if (showLoading && (!cachedAlerts || cachedAlerts.length === 0)) {
      setIsLoading(true);
    }
    try {
      const data = await executeFetchAlerts(force);
      setAlerts(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch alerts");
    } finally {
      setIsLoading(false);
    }
  }, []);

  const triggerScreening = useCallback(async (lookaheadHours: number = 120.0) => {
    setIsScreening(true);
    try {
      await apiClient.post(`/alerts/screen?lookahead_hours=${lookaheadHours}`);
      await fetchAlerts(false, true); // Force immediate refresh on user trigger
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to trigger screening");
    } finally {
      setIsScreening(false);
    }
  }, [fetchAlerts]);

  const updateAlertStatus = useCallback(async (alertId: string, status: AlertStatus) => {
    const { data } = await apiClient.put<ConjunctionAlert>(`/alerts/${alertId}/status`, { status });
    const updated = alerts.map((a) => (a.id === alertId ? data : a));
    notifyListeners(updated);
    return data;
  }, [alerts]);

  useEffect(() => {
    const firstMount = subscriberCount === 0;
    subscriberCount++;

    // Only initiate fetch/polling/realtime once across all mounted useAlerts() consumers
    if (firstMount) {
      if (!cachedAlerts) {
        fetchAlerts(true, false);
      }

      sharedPollInterval = setInterval(() => {
        fetchAlerts(false, false);
      }, 60000);

      try {
        sharedRealtimeChannel = supabase
          .channel("conjunction_alerts_realtime")
          .on(
            "postgres_changes",
            { event: "*", schema: "public", table: "conjunction_alerts" },
            () => {
              fetchAlerts(false, true);
            }
          )
          .subscribe();
      } catch {
        // If realtime not enabled or offline, fallback to polling
      }
    }

    return () => {
      subscriberCount = Math.max(0, subscriberCount - 1);
      if (subscriberCount === 0) {
        if (sharedPollInterval) {
          clearInterval(sharedPollInterval);
          sharedPollInterval = null;
        }
        if (sharedRealtimeChannel) {
          supabase.removeChannel(sharedRealtimeChannel);
          sharedRealtimeChannel = null;
        }
      }
    };
  }, [fetchAlerts]);

  return {
    alerts,
    isLoading,
    isScreening,
    error,
    refetch: (showLoading: boolean = true) => fetchAlerts(showLoading, true),
    triggerScreening,
    updateAlertStatus,
  };
}
