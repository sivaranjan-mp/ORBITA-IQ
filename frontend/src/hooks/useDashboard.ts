import { useCallback, useEffect, useState } from "react";

import { apiClient } from "@/lib/apiClient";
import { supabase } from "@/lib/supabaseClient";

export interface DashboardSummary {
  tracked_satellites: number;
  active_alerts: number;
  high_risk_alerts: number;
  next_conjunction: {
    id?: string;
    primarySatellite: string;
    primaryNoradId?: number;
    secondaryObject: string;
    secondaryNoradId?: number;
    tca: string;
    riskLevel: string;
    missDistanceM: number;
    missDistanceKm?: number;
    relativeVelocityKmS?: number;
    probability?: number;
    screeningScope?: string;
  } | null;
  altitude_trend?: Array<{ day: string; altitudeKm: number }>;
}

let inFlightDashboard: Promise<DashboardSummary> | null = null;
let lastDashboardErrorAt = 0;
let dashboardFailureCount = 0;

function getDashboardBackoffMs(): number {
  if (dashboardFailureCount === 0) return 0;
  return Math.min(60000, 10000 * Math.pow(2, dashboardFailureCount - 1));
}

export function useDashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = useCallback(async (showLoading = true, force = false) => {
    const cooldown = getDashboardBackoffMs();
    if (!force && dashboardFailureCount > 0 && Date.now() - lastDashboardErrorAt < cooldown) {
      if (showLoading) setIsLoading(false);
      return;
    }

    if (showLoading) setIsLoading(true);
    try {
      if (!inFlightDashboard) {
        inFlightDashboard = apiClient
          .get<DashboardSummary>("/dashboard")
          .then((res) => {
            dashboardFailureCount = 0;
            return res.data;
          })
          .catch((err) => {
            dashboardFailureCount++;
            lastDashboardErrorAt = Date.now();
            throw err;
          })
          .finally(() => {
            inFlightDashboard = null;
          });
      }
      const data = await inFlightDashboard;
      setSummary(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch dashboard summary");
    } finally {
      if (showLoading) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard(true, true);

    // Auto-refresh polling every 60 seconds (respecting backoff on errors/429)
    const interval = setInterval(() => {
      fetchDashboard(false, false);
    }, 60000);

    // Supabase Realtime Subscription
    let channel: ReturnType<typeof supabase.channel> | null = null;
    try {
      channel = supabase
        .channel("dashboard_conjunctions_realtime")
        .on(
          "postgres_changes",
          { event: "*", schema: "public", table: "conjunction_alerts" },
          () => {
            fetchDashboard(false, false);
          }
        )
        .subscribe();
    } catch {
      // Fallback to polling
    }

    return () => {
      clearInterval(interval);
      if (channel) {
        supabase.removeChannel(channel);
      }
    };
  }, [fetchDashboard]);

  return { summary, isLoading, error, refetch: (showLoading = true) => fetchDashboard(showLoading, true) };
}
