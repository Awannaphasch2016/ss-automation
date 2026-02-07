export interface KpiMetric {
  label: string;
  value: number;
  formatted: string;
  delta: number | null;
}

export interface DailyMetric {
  date: string;
  spend: number;
  impressions: number;
  clicks: number;
  ctr: number;
  cpc: number;
  conversions: number;
}

export interface DashboardSummaryResponse {
  date_preset: string;
  kpis: KpiMetric[];
  daily: DailyMetric[];
}

export interface CampaignRow {
  campaign_id: string;
  name: string;
  status: string;
  spend: number;
  impressions: number;
  clicks: number;
  ctr: number;
  cpc: number;
  reach: number;
  conversions: number;
}

export interface CampaignListResponse {
  date_preset: string;
  campaigns: CampaignRow[];
}

export type DatePreset = "last_7d" | "last_14d" | "last_30d" | "this_month";
