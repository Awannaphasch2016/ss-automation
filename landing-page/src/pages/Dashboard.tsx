import { useState } from "react";
import { Loader2, AlertCircle } from "lucide-react";
import { DashboardLayout } from "@/components/dashboard/DashboardLayout";
import { DateRangeSelector } from "@/components/dashboard/DateRangeSelector";
import { KpiGrid } from "@/components/dashboard/KpiGrid";
import { SpendAreaChart } from "@/components/dashboard/SpendAreaChart";
import { TrendLineChart } from "@/components/dashboard/TrendLineChart";
import { CampaignTable } from "@/components/dashboard/CampaignTable";
import { useDashboardData } from "@/hooks/useDashboardData";
import type { DateRange } from "@/types/dashboard";

const DEFAULT_RANGE: DateRange = {
  since: "2025-09-01",
  until: "2025-10-31",
};

export function Dashboard() {
  const [dateRange, setDateRange] = useState<DateRange>(DEFAULT_RANGE);
  const { summary, campaigns, loading, error } = useDashboardData(dateRange);

  return (
    <DashboardLayout>
      {/* Header row with date selector */}
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold tracking-tight">Dashboard</h2>
        <DateRangeSelector value={dateRange} onChange={setDateRange} />
      </div>

      {/* Loading state */}
      {loading && (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      )}

      {/* Error state */}
      {error && !loading && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-6">
          <div className="flex items-center gap-3">
            <AlertCircle className="h-5 w-5 text-red-500" />
            <div>
              <p className="font-medium text-red-500">Failed to load data</p>
              <p className="mt-1 text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Data loaded */}
      {!loading && !error && summary && campaigns && (
        <>
          <KpiGrid kpis={summary.kpis} />

          <div className="grid gap-6 lg:grid-cols-2">
            <SpendAreaChart daily={summary.daily} />
            <TrendLineChart daily={summary.daily} />
          </div>

          <CampaignTable campaigns={campaigns.campaigns} />
        </>
      )}
    </DashboardLayout>
  );
}
