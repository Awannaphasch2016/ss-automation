"""
WF-10: Weekly Report

Generates AI-powered weekly performance reports with insights and recommendations.

Trigger: Scheduled (weekly on Monday 10am)
Event emitted: WEEKLY_REPORT_READY

Tech: Claude API for insights, PDF/HTML generation
Data: Google Sheets (aggregated from daily)
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

import requests

from src.config import (
    PROJECT_ROOT,
    OPENROUTER_API_KEY,
)
from src.fulfillment.wf09_daily_reporting import (
    AdPlatform,
    DailyMetrics,
    DailyAggregates,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes (Task 1: Design weekly report template)
# =============================================================================

@dataclass
class WeeklyMetrics:
    """Aggregated metrics for a week."""
    week_start: str  # Monday YYYY-MM-DD
    week_end: str    # Sunday YYYY-MM-DD
    client_name: str

    # Totals
    total_spend: float = 0.0
    total_impressions: int = 0
    total_clicks: int = 0
    total_conversions: int = 0
    total_conversion_value: float = 0.0

    # Averages
    avg_ctr: float = 0.0
    avg_cpa: float = 0.0
    avg_roas: float = 0.0

    # Platform breakdown
    platform_metrics: dict = field(default_factory=dict)

    # Campaign breakdown (top performers)
    top_campaigns: list = field(default_factory=list)
    bottom_campaigns: list = field(default_factory=list)

    # Week-over-week changes
    wow_spend_change: Optional[float] = None
    wow_conversions_change: Optional[float] = None
    wow_cpa_change: Optional[float] = None


@dataclass
class WeeklyInsights:
    """AI-generated insights for the week."""
    executive_summary: str
    key_wins: list[str]
    areas_of_concern: list[str]
    recommendations: list[str]
    trend_analysis: str
    generated_at: str


@dataclass
class WeeklyReport:
    """Complete weekly report."""
    client_name: str
    week_start: str
    week_end: str
    generated_at: str
    metrics: WeeklyMetrics
    insights: WeeklyInsights
    budget_status: dict
    report_html_path: Optional[str] = None
    report_pdf_path: Optional[str] = None


# =============================================================================
# Data Aggregation (Task 2: Implement weekly data aggregation)
# =============================================================================

def get_week_bounds(target_date: date = None) -> tuple[date, date]:
    """
    Get Monday-Sunday bounds for the week containing target_date.

    Args:
        target_date: Date within the target week (default: last week)

    Returns:
        Tuple of (week_start, week_end)
    """
    if target_date is None:
        # Default to last week
        target_date = date.today() - timedelta(days=7)

    # Find Monday (weekday 0)
    days_since_monday = target_date.weekday()
    week_start = target_date - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)

    return week_start, week_end


def load_daily_metrics(
    client_name: str,
    week_start: date,
    week_end: date,
    data_dir: Path = None,
) -> list[dict]:
    """
    Load daily metrics files for the week.

    Args:
        client_name: Client identifier
        week_start: Monday of the week
        week_end: Sunday of the week
        data_dir: Directory containing daily metrics

    Returns:
        List of daily metrics data
    """
    if data_dir is None:
        data_dir = PROJECT_ROOT / "output" / "reporting" / client_name.lower().replace(" ", "_")

    daily_data = []
    current_date = week_start

    while current_date <= week_end:
        date_str = current_date.strftime("%Y%m%d")
        filepath = data_dir / f"daily_metrics_{date_str}.json"

        if filepath.exists():
            with open(filepath) as f:
                data = json.load(f)
                daily_data.append(data)
                logger.debug(f"Loaded metrics for {current_date}")
        else:
            logger.warning(f"No metrics file for {current_date}")

        current_date += timedelta(days=1)

    return daily_data


def aggregate_weekly_metrics(
    daily_data: list[dict],
    client_name: str,
    week_start: date,
    week_end: date,
) -> WeeklyMetrics:
    """
    Aggregate daily metrics into weekly totals.

    Args:
        daily_data: List of daily metrics data
        client_name: Client identifier
        week_start: Monday of the week
        week_end: Sunday of the week

    Returns:
        WeeklyMetrics object
    """
    metrics = WeeklyMetrics(
        week_start=week_start.strftime("%Y-%m-%d"),
        week_end=week_end.strftime("%Y-%m-%d"),
        client_name=client_name,
    )

    if not daily_data:
        logger.warning("No daily data to aggregate")
        return metrics

    # Aggregate totals
    all_campaigns = []
    platform_totals = {}

    for day in daily_data:
        aggregates = day.get("aggregates", {})
        metrics.total_spend += aggregates.get("total_spend", 0)
        metrics.total_impressions += aggregates.get("total_impressions", 0)
        metrics.total_clicks += aggregates.get("total_clicks", 0)
        metrics.total_conversions += aggregates.get("total_conversions", 0)

        # Aggregate by platform
        for platform, totals in aggregates.get("platform_totals", {}).items():
            if platform not in platform_totals:
                platform_totals[platform] = {
                    "spend": 0,
                    "impressions": 0,
                    "clicks": 0,
                    "conversions": 0,
                }
            platform_totals[platform]["spend"] += totals.get("spend", 0)
            platform_totals[platform]["impressions"] += totals.get("impressions", 0)
            platform_totals[platform]["clicks"] += totals.get("clicks", 0)
            platform_totals[platform]["conversions"] += totals.get("conversions", 0)

        # Collect campaign data
        all_campaigns.extend(day.get("campaigns", []))

    metrics.platform_metrics = platform_totals

    # Calculate averages
    if metrics.total_impressions > 0:
        metrics.avg_ctr = (metrics.total_clicks / metrics.total_impressions) * 100

    if metrics.total_conversions > 0:
        metrics.avg_cpa = metrics.total_spend / metrics.total_conversions

    if metrics.total_spend > 0 and metrics.total_conversion_value > 0:
        metrics.avg_roas = metrics.total_conversion_value / metrics.total_spend

    # Identify top/bottom performers
    campaign_performance = {}
    for camp in all_campaigns:
        camp_name = camp.get("campaign_name", "Unknown")
        if camp_name not in campaign_performance:
            campaign_performance[camp_name] = {
                "name": camp_name,
                "platform": camp.get("platform"),
                "spend": 0,
                "conversions": 0,
                "cpa": 0,
            }
        campaign_performance[camp_name]["spend"] += camp.get("spend", 0)
        campaign_performance[camp_name]["conversions"] += camp.get("conversions", 0)

    # Calculate CPA per campaign
    for camp in campaign_performance.values():
        if camp["conversions"] > 0:
            camp["cpa"] = camp["spend"] / camp["conversions"]

    # Sort by conversions (top) and CPA (bottom)
    sorted_by_conversions = sorted(
        campaign_performance.values(),
        key=lambda x: x["conversions"],
        reverse=True,
    )
    sorted_by_cpa = sorted(
        [c for c in campaign_performance.values() if c["cpa"] > 0],
        key=lambda x: x["cpa"],
        reverse=True,
    )

    metrics.top_campaigns = sorted_by_conversions[:3]
    metrics.bottom_campaigns = sorted_by_cpa[:3]

    return metrics


def calculate_wow_changes(
    current_week: WeeklyMetrics,
    previous_week: WeeklyMetrics,
) -> WeeklyMetrics:
    """Calculate week-over-week changes."""
    if previous_week.total_spend > 0:
        current_week.wow_spend_change = (
            (current_week.total_spend - previous_week.total_spend)
            / previous_week.total_spend
        ) * 100

    if previous_week.total_conversions > 0:
        current_week.wow_conversions_change = (
            (current_week.total_conversions - previous_week.total_conversions)
            / previous_week.total_conversions
        ) * 100

    if previous_week.avg_cpa > 0:
        current_week.wow_cpa_change = (
            (current_week.avg_cpa - previous_week.avg_cpa)
            / previous_week.avg_cpa
        ) * 100

    return current_week


# =============================================================================
# AI Insights Generation (Task 3: Implement AI insights generation)
# =============================================================================

INSIGHTS_SYSTEM_PROMPT = """You are a performance marketing analyst writing a weekly report for a client.

Your task is to analyze the provided metrics and generate actionable insights.

Guidelines:
- Be specific with numbers and percentages
- Highlight both wins and areas of concern
- Provide clear, actionable recommendations
- Keep the tone professional but accessible
- Focus on business impact, not just metrics

Output JSON with this structure:
{
  "executive_summary": "2-3 sentence high-level summary",
  "key_wins": ["Win 1 with specific metrics", "Win 2 with specific metrics"],
  "areas_of_concern": ["Concern 1 with specific metrics", "Concern 2 with specific metrics"],
  "recommendations": ["Actionable recommendation 1", "Actionable recommendation 2", "Actionable recommendation 3"],
  "trend_analysis": "1-2 paragraph analysis of trends and patterns"
}
"""


def generate_insights(
    metrics: WeeklyMetrics,
    client_config: dict = None,
    model: str = "anthropic/claude-sonnet-4",
) -> WeeklyInsights:
    """
    Generate AI-powered insights from weekly metrics.

    Args:
        metrics: WeeklyMetrics object
        client_config: Client-specific context (goals, industry, etc.)
        model: OpenRouter model to use

    Returns:
        WeeklyInsights object
    """
    if not OPENROUTER_API_KEY:
        logger.warning("OpenRouter not configured - using placeholder insights")
        return WeeklyInsights(
            executive_summary="Weekly report generated. Configure OpenRouter for AI insights.",
            key_wins=["Placeholder win"],
            areas_of_concern=["Configure AI for detailed insights"],
            recommendations=["Configure OPENROUTER_API_KEY for AI-powered analysis"],
            trend_analysis="AI analysis not available.",
            generated_at=datetime.now().isoformat(),
        )

    client_config = client_config or {}

    # Build context for AI
    context = f"""
## Weekly Performance Summary
**Client:** {metrics.client_name}
**Week:** {metrics.week_start} to {metrics.week_end}

### Overall Metrics
- Total Spend: ${metrics.total_spend:,.2f}
- Total Impressions: {metrics.total_impressions:,}
- Total Clicks: {metrics.total_clicks:,}
- Total Conversions: {metrics.total_conversions}
- Average CTR: {metrics.avg_ctr:.2f}%
- Average CPA: ${metrics.avg_cpa:.2f}

### Week-over-Week Changes
- Spend Change: {f"{metrics.wow_spend_change:+.1f}%" if metrics.wow_spend_change else "N/A"}
- Conversions Change: {f"{metrics.wow_conversions_change:+.1f}%" if metrics.wow_conversions_change else "N/A"}
- CPA Change: {f"{metrics.wow_cpa_change:+.1f}%" if metrics.wow_cpa_change else "N/A"}

### Platform Breakdown
{json.dumps(metrics.platform_metrics, indent=2)}

### Top Performing Campaigns (by conversions)
{json.dumps(metrics.top_campaigns, indent=2)}

### Underperforming Campaigns (by CPA)
{json.dumps(metrics.bottom_campaigns, indent=2)}

### Client Goals (if available)
- Target CPA: ${client_config.get('target_cpa', 'Not specified')}
- Monthly Budget: ${client_config.get('monthly_budget', 'Not specified')}
- Primary KPI: {client_config.get('primary_kpi', 'Conversions')}
"""

    logger.info("Generating AI insights...")

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": INSIGHTS_SYSTEM_PROMPT},
                    {"role": "user", "content": context},
                ],
                "temperature": 0.7,
            },
            timeout=60,
        )
        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]

        # Parse JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        insights_data = json.loads(content)

        return WeeklyInsights(
            executive_summary=insights_data.get("executive_summary", ""),
            key_wins=insights_data.get("key_wins", []),
            areas_of_concern=insights_data.get("areas_of_concern", []),
            recommendations=insights_data.get("recommendations", []),
            trend_analysis=insights_data.get("trend_analysis", ""),
            generated_at=datetime.now().isoformat(),
        )

    except Exception as e:
        logger.error(f"Error generating insights: {e}")
        return WeeklyInsights(
            executive_summary=f"Error generating AI insights: {e}",
            key_wins=[],
            areas_of_concern=["AI analysis failed"],
            recommendations=["Check API configuration"],
            trend_analysis="",
            generated_at=datetime.now().isoformat(),
        )


# =============================================================================
# Report Generation and Delivery (Task 4)
# =============================================================================

def generate_report_html(report: WeeklyReport, output_path: Path) -> str:
    """Generate HTML version of weekly report."""

    def format_change(value: Optional[float]) -> str:
        if value is None:
            return "N/A"
        color = "#22c55e" if value >= 0 else "#ef4444"
        arrow = "↑" if value >= 0 else "↓"
        return f'<span style="color: {color}">{arrow} {abs(value):.1f}%</span>'

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Weekly Report: {report.client_name}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 0 auto; padding: 40px; color: #333; }}
        .header {{ text-align: center; margin-bottom: 40px; }}
        .header h1 {{ margin-bottom: 5px; color: #1f2937; }}
        .header .dates {{ color: #6b7280; }}
        .section {{ margin-bottom: 30px; }}
        .section h2 {{ color: #374151; border-bottom: 2px solid #e5e7eb; padding-bottom: 10px; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin: 20px 0; }}
        .metric-card {{ background: #f9fafb; padding: 20px; border-radius: 8px; text-align: center; }}
        .metric-card .value {{ font-size: 28px; font-weight: bold; color: #1f2937; }}
        .metric-card .label {{ font-size: 12px; color: #6b7280; text-transform: uppercase; }}
        .metric-card .change {{ font-size: 14px; margin-top: 5px; }}
        .executive-summary {{ background: #eff6ff; padding: 20px; border-radius: 8px; border-left: 4px solid #3b82f6; }}
        .list-section {{ background: #f9fafb; padding: 20px; border-radius: 8px; }}
        .list-section ul {{ margin: 0; padding-left: 20px; }}
        .list-section li {{ margin-bottom: 10px; }}
        .wins {{ border-left: 4px solid #22c55e; }}
        .concerns {{ border-left: 4px solid #f59e0b; }}
        .recommendations {{ border-left: 4px solid #3b82f6; }}
        .platform-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        .platform-table th, .platform-table td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e5e7eb; }}
        .platform-table th {{ background: #f9fafb; font-weight: 600; }}
        .footer {{ text-align: center; color: #9ca3af; font-size: 12px; margin-top: 40px; padding-top: 20px; border-top: 1px solid #e5e7eb; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Weekly Performance Report</h1>
        <div class="dates">{report.client_name} | {report.week_start} to {report.week_end}</div>
    </div>

    <div class="section">
        <h2>Executive Summary</h2>
        <div class="executive-summary">
            {report.insights.executive_summary}
        </div>
    </div>

    <div class="section">
        <h2>Key Metrics</h2>
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="value">${report.metrics.total_spend:,.0f}</div>
                <div class="label">Total Spend</div>
                <div class="change">{format_change(report.metrics.wow_spend_change)}</div>
            </div>
            <div class="metric-card">
                <div class="value">{report.metrics.total_conversions}</div>
                <div class="label">Conversions</div>
                <div class="change">{format_change(report.metrics.wow_conversions_change)}</div>
            </div>
            <div class="metric-card">
                <div class="value">${report.metrics.avg_cpa:.2f}</div>
                <div class="label">Avg CPA</div>
                <div class="change">{format_change(report.metrics.wow_cpa_change)}</div>
            </div>
            <div class="metric-card">
                <div class="value">{report.metrics.total_impressions:,}</div>
                <div class="label">Impressions</div>
                <div class="change"></div>
            </div>
            <div class="metric-card">
                <div class="value">{report.metrics.total_clicks:,}</div>
                <div class="label">Clicks</div>
                <div class="change"></div>
            </div>
            <div class="metric-card">
                <div class="value">{report.metrics.avg_ctr:.2f}%</div>
                <div class="label">CTR</div>
                <div class="change"></div>
            </div>
        </div>
    </div>

    <div class="section">
        <h2>Platform Breakdown</h2>
        <table class="platform-table">
            <tr>
                <th>Platform</th>
                <th>Spend</th>
                <th>Impressions</th>
                <th>Clicks</th>
                <th>Conversions</th>
            </tr>
"""

    for platform, data in report.metrics.platform_metrics.items():
        html += f"""
            <tr>
                <td><strong>{platform.title()}</strong></td>
                <td>${data.get('spend', 0):,.2f}</td>
                <td>{data.get('impressions', 0):,}</td>
                <td>{data.get('clicks', 0):,}</td>
                <td>{data.get('conversions', 0)}</td>
            </tr>
"""

    html += """
        </table>
    </div>

    <div class="section">
        <h2>Key Wins</h2>
        <div class="list-section wins">
            <ul>
"""
    for win in report.insights.key_wins:
        html += f"                <li>{win}</li>\n"

    html += """
            </ul>
        </div>
    </div>

    <div class="section">
        <h2>Areas of Concern</h2>
        <div class="list-section concerns">
            <ul>
"""
    for concern in report.insights.areas_of_concern:
        html += f"                <li>{concern}</li>\n"

    html += """
            </ul>
        </div>
    </div>

    <div class="section">
        <h2>Recommendations</h2>
        <div class="list-section recommendations">
            <ul>
"""
    for rec in report.insights.recommendations:
        html += f"                <li>{rec}</li>\n"

    html += f"""
            </ul>
        </div>
    </div>

    <div class="section">
        <h2>Trend Analysis</h2>
        <p>{report.insights.trend_analysis}</p>
    </div>

    <div class="footer">
        <p>Report generated on {report.generated_at}</p>
        <p>Powered by AI Analytics</p>
    </div>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(html)

    logger.info(f"Generated HTML report: {output_path}")
    return str(output_path)


def save_report_json(report: WeeklyReport, output_path: Path) -> str:
    """Save report as JSON."""
    report_data = {
        "client_name": report.client_name,
        "week_start": report.week_start,
        "week_end": report.week_end,
        "generated_at": report.generated_at,
        "metrics": {
            "total_spend": report.metrics.total_spend,
            "total_impressions": report.metrics.total_impressions,
            "total_clicks": report.metrics.total_clicks,
            "total_conversions": report.metrics.total_conversions,
            "avg_ctr": report.metrics.avg_ctr,
            "avg_cpa": report.metrics.avg_cpa,
            "wow_spend_change": report.metrics.wow_spend_change,
            "wow_conversions_change": report.metrics.wow_conversions_change,
            "wow_cpa_change": report.metrics.wow_cpa_change,
            "platform_metrics": report.metrics.platform_metrics,
            "top_campaigns": report.metrics.top_campaigns,
            "bottom_campaigns": report.metrics.bottom_campaigns,
        },
        "insights": {
            "executive_summary": report.insights.executive_summary,
            "key_wins": report.insights.key_wins,
            "areas_of_concern": report.insights.areas_of_concern,
            "recommendations": report.insights.recommendations,
            "trend_analysis": report.insights.trend_analysis,
        },
        "budget_status": report.budget_status,
    }

    with open(output_path, "w") as f:
        json.dump(report_data, f, indent=2)

    return str(output_path)


# =============================================================================
# Orchestrator
# =============================================================================

def emit_weekly_report_event(report: WeeklyReport) -> dict:
    """Emit WEEKLY_REPORT_READY event."""
    event = {
        "event_type": "WEEKLY_REPORT_READY",
        "timestamp": datetime.now().isoformat(),
        "client_name": report.client_name,
        "payload": {
            "week_start": report.week_start,
            "week_end": report.week_end,
            "total_spend": report.metrics.total_spend,
            "total_conversions": report.metrics.total_conversions,
            "report_html_path": report.report_html_path,
        },
    }

    logger.info(f"EVENT: WEEKLY_REPORT_READY for {report.client_name}")
    return event


def run_wf10(
    client_name: str,
    target_date: date = None,
    client_config: dict = None,
    output_dir: Path = None,
    send_email: bool = False,
) -> tuple[WeeklyReport, dict]:
    """
    Run the complete WF-10 Weekly Report workflow.

    Args:
        client_name: Client identifier
        target_date: A date within the target week (default: last week)
        client_config: Client-specific configuration
        output_dir: Directory for output
        send_email: Whether to send report via email

    Returns:
        Tuple of (WeeklyReport, event)
    """
    logger.info("=" * 60)
    logger.info(f"WF-10: Weekly Report for {client_name}")
    logger.info("=" * 60)

    # Get week bounds
    week_start, week_end = get_week_bounds(target_date)
    logger.info(f"Report period: {week_start} to {week_end}")

    # Set up output directory
    if output_dir is None:
        output_dir = PROJECT_ROOT / "output" / "reports" / client_name.lower().replace(" ", "_")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Load daily metrics
    logger.info("Step 1: Loading daily metrics...")
    daily_data = load_daily_metrics(client_name, week_start, week_end)
    logger.info(f"  Loaded {len(daily_data)} days of data")

    # Step 2: Aggregate weekly metrics
    logger.info("Step 2: Aggregating weekly metrics...")
    metrics = aggregate_weekly_metrics(daily_data, client_name, week_start, week_end)
    logger.info(f"  Total spend: ${metrics.total_spend:.2f}")
    logger.info(f"  Total conversions: {metrics.total_conversions}")

    # Step 2b: Calculate WoW changes (load previous week)
    prev_week_start, prev_week_end = get_week_bounds(week_start - timedelta(days=1))
    prev_daily_data = load_daily_metrics(client_name, prev_week_start, prev_week_end)
    if prev_daily_data:
        prev_metrics = aggregate_weekly_metrics(prev_daily_data, client_name, prev_week_start, prev_week_end)
        metrics = calculate_wow_changes(metrics, prev_metrics)
        logger.info(f"  WoW spend change: {metrics.wow_spend_change:+.1f}%" if metrics.wow_spend_change else "  WoW: No previous data")

    # Step 3: Generate AI insights
    logger.info("Step 3: Generating AI insights...")
    insights = generate_insights(metrics, client_config)

    # Step 4: Calculate budget status
    client_config = client_config or {}
    monthly_budget = client_config.get("monthly_budget", 0)
    budget_status = {
        "monthly_budget": monthly_budget,
        "spent_this_month": metrics.total_spend,  # Simplified - would need full month data
        "remaining": monthly_budget - metrics.total_spend if monthly_budget else None,
        "pace": "on_track",  # Would need more logic
    }

    # Create report
    report = WeeklyReport(
        client_name=client_name,
        week_start=week_start.strftime("%Y-%m-%d"),
        week_end=week_end.strftime("%Y-%m-%d"),
        generated_at=datetime.now().isoformat(),
        metrics=metrics,
        insights=insights,
        budget_status=budget_status,
    )

    # Step 4: Generate report files
    logger.info("Step 4: Generating report files...")
    week_str = week_start.strftime("%Y%m%d")

    html_path = generate_report_html(report, output_dir / f"weekly_report_{week_str}.html")
    report.report_html_path = html_path

    json_path = save_report_json(report, output_dir / f"weekly_report_{week_str}.json")

    # Step 5: Deliver report
    if send_email:
        logger.info("Step 5: Sending report via email...")
        # TODO: Implement email delivery
        logger.warning("Email delivery not yet implemented")

    # Emit event
    event = emit_weekly_report_event(report)

    logger.info("=" * 60)
    logger.info(f"WF-10 Complete")
    logger.info(f"  HTML report: {html_path}")
    logger.info(f"  JSON report: {json_path}")
    logger.info("=" * 60)

    return report, event


# =============================================================================
# Health Check
# =============================================================================

def health_check() -> dict:
    """Check if WF-10 dependencies are configured."""
    return {
        "wf10_weekly_report": {
            "openrouter_configured": bool(OPENROUTER_API_KEY),
            "ready": True,  # Can run without AI (uses placeholders)
        }
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(health_check(), indent=2))
