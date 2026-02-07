import { useState, useEffect, useCallback } from "react";
import type {
  DashboardSummaryResponse,
  CampaignListResponse,
  DateRange,
} from "@/types/dashboard";

interface DashboardState {
  summary: DashboardSummaryResponse | null;
  campaigns: CampaignListResponse | null;
  loading: boolean;
  error: string | null;
}

export function useDashboardData(range: DateRange) {
  const [state, setState] = useState<DashboardState>({
    summary: null,
    campaigns: null,
    loading: true,
    error: null,
  });

  const fetchData = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    const qs = `since=${range.since}&until=${range.until}`;

    try {
      const [summaryRes, campaignsRes] = await Promise.all([
        fetch(`/api/dashboard/summary?${qs}`),
        fetch(`/api/dashboard/campaigns?${qs}`),
      ]);

      if (!summaryRes.ok) {
        const err = await summaryRes.json().catch(() => ({}));
        throw new Error(err.detail || `Summary request failed (${summaryRes.status})`);
      }
      if (!campaignsRes.ok) {
        const err = await campaignsRes.json().catch(() => ({}));
        throw new Error(err.detail || `Campaigns request failed (${campaignsRes.status})`);
      }

      const [summary, campaigns] = await Promise.all([
        summaryRes.json() as Promise<DashboardSummaryResponse>,
        campaignsRes.json() as Promise<CampaignListResponse>,
      ]);

      setState({ summary, campaigns, loading: false, error: null });
    } catch (e) {
      setState((prev) => ({
        ...prev,
        loading: false,
        error: e instanceof Error ? e.message : "Failed to fetch dashboard data",
      }));
    }
  }, [range.since, range.until]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { ...state, refetch: fetchData };
}
