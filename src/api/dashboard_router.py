"""
Dashboard API Router

Provides performance insights from Meta Ads account.

Endpoints:
    GET /dashboard/summary    - Account-level KPIs + daily time series
    GET /dashboard/campaigns  - Campaign-level performance table
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.meta.insights_fetcher import MetaInsightsFetcher, VALID_DATE_PRESETS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Action types we care about for "conversions"
ACTION_TYPE_MAP = {
    "offsite_conversion": "conversions",
    "link_click": "link_clicks",
    "landing_page_view": "landing_page_views",
    "lead": "leads",
    "purchase": "purchases",
    "complete_registration": "registrations",
}


# ---------------------------------------------------------------------------
# Pydantic response models
# ---------------------------------------------------------------------------

class KpiMetric(BaseModel):
    label: str
    value: float
    formatted: str
    delta: Optional[float] = None


class DailyMetric(BaseModel):
    date: str
    spend: float
    impressions: int
    clicks: int
    ctr: float
    cpc: float
    conversions: int


class DashboardSummaryResponse(BaseModel):
    date_preset: str
    kpis: list[KpiMetric]
    daily: list[DailyMetric]


class CampaignRow(BaseModel):
    campaign_id: str
    name: str
    status: str
    spend: float
    impressions: int
    clicks: int
    ctr: float
    cpc: float
    reach: int
    conversions: int


class CampaignListResponse(BaseModel):
    date_preset: str
    campaigns: list[CampaignRow]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_conversions(actions: list[dict] | None) -> int:
    """Extract conversion count from Meta actions array."""
    if not actions:
        return 0
    total = 0
    for action in actions:
        action_type = action.get("action_type", "")
        if action_type in ACTION_TYPE_MAP:
            total += int(action.get("value", 0))
    return total


def _extract_cost_per_conversion(
    cost_per_action_type: list[dict] | None,
) -> Optional[float]:
    """Extract CPA from Meta cost_per_action_type array."""
    if not cost_per_action_type:
        return None
    for entry in cost_per_action_type:
        if entry.get("action_type") in ACTION_TYPE_MAP:
            return float(entry.get("value", 0))
    return None


def _safe_float(val, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _safe_int(val, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _fmt_currency(val: float) -> str:
    return f"${val:,.2f}"


def _fmt_pct(val: float) -> str:
    return f"{val:.2f}%"


def _fmt_int(val: int) -> str:
    return f"{val:,}"


def _get_fetcher() -> MetaInsightsFetcher:
    fetcher = MetaInsightsFetcher()
    if not fetcher.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Meta Ads credentials not configured. Ensure Doppler secrets are set.",
        )
    return fetcher


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    date_preset: Optional[str] = Query(
        default=None,
        description="Date range preset (last_7d, last_14d, last_30d, this_month)",
    ),
    since: Optional[str] = Query(
        default=None,
        description="Start date (YYYY-MM-DD). Use with 'until'.",
    ),
    until: Optional[str] = Query(
        default=None,
        description="End date (YYYY-MM-DD). Use with 'since'.",
    ),
):
    """Account-level KPIs and daily time series for charts."""
    if since and until:
        # Custom date range takes priority
        pass
    elif date_preset:
        if date_preset not in VALID_DATE_PRESETS:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid date_preset. Must be one of: {sorted(VALID_DATE_PRESETS)}",
            )
    else:
        date_preset = "last_30d"

    fetcher = _get_fetcher()

    try:
        rows = fetcher.fetch_account_insights(
            date_preset=date_preset if not since else None,
            time_increment=1,
            since=since,
            until=until,
        )
    except Exception as e:
        logger.exception("Failed to fetch account insights")
        raise HTTPException(status_code=500, detail=str(e))

    # Aggregate KPIs across all days
    total_spend = 0.0
    total_impressions = 0
    total_clicks = 0
    total_reach = 0
    total_conversions = 0

    daily: list[DailyMetric] = []

    for row in rows:
        spend = _safe_float(row.get("spend"))
        impressions = _safe_int(row.get("impressions"))
        clicks = _safe_int(row.get("clicks"))
        reach = _safe_int(row.get("reach"))
        conversions = _extract_conversions(row.get("actions"))
        ctr = _safe_float(row.get("ctr"))
        cpc = _safe_float(row.get("cpc"))

        total_spend += spend
        total_impressions += impressions
        total_clicks += clicks
        total_reach += reach
        total_conversions += conversions

        daily.append(
            DailyMetric(
                date=row.get("date_start", ""),
                spend=spend,
                impressions=impressions,
                clicks=clicks,
                ctr=ctr,
                cpc=cpc,
                conversions=conversions,
            )
        )

    # Compute aggregate rates
    agg_ctr = (total_clicks / total_impressions * 100) if total_impressions else 0.0
    agg_cpc = (total_spend / total_clicks) if total_clicks else 0.0
    agg_cpm = (total_spend / total_impressions * 1000) if total_impressions else 0.0
    agg_cpa = (total_spend / total_conversions) if total_conversions else 0.0

    kpis = [
        KpiMetric(label="Spend", value=total_spend, formatted=_fmt_currency(total_spend)),
        KpiMetric(label="Conversions", value=total_conversions, formatted=_fmt_int(total_conversions)),
        KpiMetric(label="CPA", value=agg_cpa, formatted=_fmt_currency(agg_cpa)),
        KpiMetric(label="CTR", value=agg_ctr, formatted=_fmt_pct(agg_ctr)),
        KpiMetric(label="CPC", value=agg_cpc, formatted=_fmt_currency(agg_cpc)),
        KpiMetric(label="CPM", value=agg_cpm, formatted=_fmt_currency(agg_cpm)),
        KpiMetric(label="Impressions", value=total_impressions, formatted=_fmt_int(total_impressions)),
        KpiMetric(label="Reach", value=total_reach, formatted=_fmt_int(total_reach)),
    ]

    label = f"{since} to {until}" if since else date_preset
    return DashboardSummaryResponse(
        date_preset=label,
        kpis=kpis,
        daily=daily,
    )


@router.get("/campaigns", response_model=CampaignListResponse)
async def get_dashboard_campaigns(
    date_preset: Optional[str] = Query(
        default=None,
        description="Date range preset (last_7d, last_14d, last_30d, this_month)",
    ),
    since: Optional[str] = Query(
        default=None,
        description="Start date (YYYY-MM-DD). Use with 'until'.",
    ),
    until: Optional[str] = Query(
        default=None,
        description="End date (YYYY-MM-DD). Use with 'since'.",
    ),
):
    """Campaign-level performance data for table display."""
    if since and until:
        pass
    elif date_preset:
        if date_preset not in VALID_DATE_PRESETS:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid date_preset. Must be one of: {sorted(VALID_DATE_PRESETS)}",
            )
    else:
        date_preset = "last_30d"

    fetcher = _get_fetcher()

    try:
        rows = fetcher.fetch_campaign_insights(
            date_preset=date_preset if not since else None,
            since=since,
            until=until,
        )
    except Exception as e:
        logger.exception("Failed to fetch campaign insights")
        raise HTTPException(status_code=500, detail=str(e))

    campaigns: list[CampaignRow] = []
    for row in rows:
        campaigns.append(
            CampaignRow(
                campaign_id=row.get("campaign_id", ""),
                name=row.get("campaign_name", ""),
                status="ACTIVE",  # Insights API only returns data for active campaigns
                spend=_safe_float(row.get("spend")),
                impressions=_safe_int(row.get("impressions")),
                clicks=_safe_int(row.get("clicks")),
                ctr=_safe_float(row.get("ctr")),
                cpc=_safe_float(row.get("cpc")),
                reach=_safe_int(row.get("reach")),
                conversions=_extract_conversions(row.get("actions")),
            )
        )

    label = f"{since} to {until}" if since else date_preset
    return CampaignListResponse(
        date_preset=label,
        campaigns=campaigns,
    )
