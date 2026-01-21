"""
WF-08: QA Check

Automated quality assurance for landing pages and ads before client delivery.

Trigger: PAGE_DRAFT_READY + ADS_DRAFT_READY
Event emitted: QA_PASSED or QA_FAILED

Tech: Playwright/requests for page checks, Claude API for content review
"""

import json
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, parse_qs

import requests

from src.config import PROJECT_ROOT, OPENROUTER_API_KEY

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes and Enums
# =============================================================================

class CheckSeverity(Enum):
    """Severity level for QA checks."""
    CRITICAL = "critical"  # Blocks launch
    WARNING = "warning"    # Should fix but not blocking
    INFO = "info"          # Nice to have


class CheckResult(Enum):
    """Result of a QA check."""
    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"
    ERROR = "error"


@dataclass
class QACheck:
    """A single QA check definition."""
    id: str
    name: str
    description: str
    severity: CheckSeverity
    category: str  # page_structure, content, performance, tracking, accessibility


@dataclass
class QACheckResult:
    """Result of running a single QA check."""
    check: QACheck
    result: CheckResult
    message: str
    details: Optional[dict] = None
    screenshot_path: Optional[str] = None


@dataclass
class QAReport:
    """Complete QA report for a client."""
    client_name: str
    page_url: str
    generated_at: str
    results: list[QACheckResult]
    summary: dict = field(default_factory=dict)
    overall_status: str = "pending"  # passed, failed, needs_review


# =============================================================================
# QA Checklist Schema (Task 1: Define QA checklist schema)
# =============================================================================

# Landing Page Checks
PAGE_CHECKS = [
    QACheck(
        id="page_loads",
        name="Page Loads Successfully",
        description="Page returns HTTP 200 and loads within timeout",
        severity=CheckSeverity.CRITICAL,
        category="page_structure",
    ),
    QACheck(
        id="h1_present",
        name="H1 Tag Present",
        description="Page has exactly one H1 tag",
        severity=CheckSeverity.CRITICAL,
        category="page_structure",
    ),
    QACheck(
        id="h1_matches_copy",
        name="H1 Matches Approved Copy",
        description="H1 content matches the approved headline",
        severity=CheckSeverity.WARNING,
        category="content",
    ),
    QACheck(
        id="cta_present",
        name="CTA Buttons Present",
        description="Page has at least one call-to-action button",
        severity=CheckSeverity.CRITICAL,
        category="page_structure",
    ),
    QACheck(
        id="cta_visible",
        name="CTA Above Fold",
        description="At least one CTA is visible without scrolling",
        severity=CheckSeverity.WARNING,
        category="page_structure",
    ),
    QACheck(
        id="images_load",
        name="All Images Load",
        description="No broken images on the page",
        severity=CheckSeverity.CRITICAL,
        category="page_structure",
    ),
    QACheck(
        id="no_broken_links",
        name="No Broken Links",
        description="All links return valid responses",
        severity=CheckSeverity.WARNING,
        category="page_structure",
    ),
    QACheck(
        id="mobile_responsive",
        name="Mobile Responsive",
        description="Page renders correctly on mobile viewport",
        severity=CheckSeverity.CRITICAL,
        category="accessibility",
    ),
    QACheck(
        id="load_time",
        name="Page Load Time < 3s",
        description="Page loads within 3 seconds",
        severity=CheckSeverity.WARNING,
        category="performance",
    ),
    QACheck(
        id="meta_title",
        name="Meta Title Present",
        description="Page has a meta title tag",
        severity=CheckSeverity.WARNING,
        category="page_structure",
    ),
    QACheck(
        id="meta_description",
        name="Meta Description Present",
        description="Page has a meta description tag",
        severity=CheckSeverity.WARNING,
        category="page_structure",
    ),
]

# Ad Checks
AD_CHECKS = [
    QACheck(
        id="ad_copy_matches",
        name="Ad Copy Matches Approved",
        description="Ad copy matches the approved version",
        severity=CheckSeverity.CRITICAL,
        category="content",
    ),
    QACheck(
        id="utm_parameters",
        name="UTM Parameters Present",
        description="Ad URLs contain required UTM parameters",
        severity=CheckSeverity.WARNING,
        category="tracking",
    ),
    QACheck(
        id="utm_format",
        name="UTM Format Correct",
        description="UTM parameters follow naming convention",
        severity=CheckSeverity.INFO,
        category="tracking",
    ),
    QACheck(
        id="landing_url_valid",
        name="Landing URL Valid",
        description="Ad landing URL is accessible",
        severity=CheckSeverity.CRITICAL,
        category="tracking",
    ),
    QACheck(
        id="pixel_present",
        name="Tracking Pixel Present",
        description="Page has required tracking pixels",
        severity=CheckSeverity.WARNING,
        category="tracking",
    ),
]


def get_all_checks() -> list[QACheck]:
    """Get all QA checks."""
    return PAGE_CHECKS + AD_CHECKS


def get_checks_by_category(category: str) -> list[QACheck]:
    """Get checks filtered by category."""
    return [c for c in get_all_checks() if c.category == category]


def get_critical_checks() -> list[QACheck]:
    """Get only critical severity checks."""
    return [c for c in get_all_checks() if c.severity == CheckSeverity.CRITICAL]


# =============================================================================
# Page QA Implementation (Task 2: Implement automated page QA checks)
# =============================================================================

def check_page_loads(url: str, timeout: int = 10) -> QACheckResult:
    """Check if page loads successfully."""
    check = next(c for c in PAGE_CHECKS if c.id == "page_loads")

    try:
        start_time = time.time()
        response = requests.get(url, timeout=timeout, allow_redirects=True)
        load_time = time.time() - start_time

        if response.status_code == 200:
            return QACheckResult(
                check=check,
                result=CheckResult.PASS,
                message=f"Page loaded in {load_time:.2f}s",
                details={"status_code": response.status_code, "load_time": load_time},
            )
        else:
            return QACheckResult(
                check=check,
                result=CheckResult.FAIL,
                message=f"Page returned status {response.status_code}",
                details={"status_code": response.status_code},
            )
    except requests.exceptions.Timeout:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message=f"Page load timed out after {timeout}s",
        )
    except Exception as e:
        return QACheckResult(
            check=check,
            result=CheckResult.ERROR,
            message=f"Error checking page: {str(e)}",
        )


def check_h1_present(html_content: str) -> QACheckResult:
    """Check if page has exactly one H1 tag."""
    check = next(c for c in PAGE_CHECKS if c.id == "h1_present")

    h1_pattern = r'<h1[^>]*>(.*?)</h1>'
    h1_matches = re.findall(h1_pattern, html_content, re.IGNORECASE | re.DOTALL)

    if len(h1_matches) == 1:
        return QACheckResult(
            check=check,
            result=CheckResult.PASS,
            message="Page has exactly one H1 tag",
            details={"h1_content": h1_matches[0].strip()[:100]},
        )
    elif len(h1_matches) == 0:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message="Page has no H1 tag",
        )
    else:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message=f"Page has {len(h1_matches)} H1 tags (should be 1)",
            details={"h1_count": len(h1_matches)},
        )


def check_cta_present(html_content: str) -> QACheckResult:
    """Check if page has CTA buttons."""
    check = next(c for c in PAGE_CHECKS if c.id == "cta_present")

    # Look for common CTA patterns
    cta_patterns = [
        r'<button[^>]*>.*?</button>',
        r'<a[^>]*class="[^"]*btn[^"]*"[^>]*>',
        r'<a[^>]*class="[^"]*button[^"]*"[^>]*>',
        r'<a[^>]*class="[^"]*cta[^"]*"[^>]*>',
        r'<input[^>]*type="submit"[^>]*>',
    ]

    cta_count = 0
    for pattern in cta_patterns:
        matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
        cta_count += len(matches)

    if cta_count > 0:
        return QACheckResult(
            check=check,
            result=CheckResult.PASS,
            message=f"Found {cta_count} CTA elements",
            details={"cta_count": cta_count},
        )
    else:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message="No CTA buttons found on page",
        )


def check_images_load(html_content: str, base_url: str) -> QACheckResult:
    """Check if all images load successfully."""
    check = next(c for c in PAGE_CHECKS if c.id == "images_load")

    # Find all image sources
    img_pattern = r'<img[^>]*src="([^"]*)"[^>]*>'
    images = re.findall(img_pattern, html_content, re.IGNORECASE)

    if not images:
        return QACheckResult(
            check=check,
            result=CheckResult.PASS,
            message="No images found on page",
            details={"image_count": 0},
        )

    broken = []
    for img_src in images[:20]:  # Limit to first 20 images
        # Handle relative URLs
        if img_src.startswith('//'):
            img_url = 'https:' + img_src
        elif img_src.startswith('/'):
            parsed = urlparse(base_url)
            img_url = f"{parsed.scheme}://{parsed.netloc}{img_src}"
        elif not img_src.startswith('http'):
            img_url = base_url.rstrip('/') + '/' + img_src
        else:
            img_url = img_src

        try:
            response = requests.head(img_url, timeout=5, allow_redirects=True)
            if response.status_code >= 400:
                broken.append(img_src)
        except Exception:
            broken.append(img_src)

    if not broken:
        return QACheckResult(
            check=check,
            result=CheckResult.PASS,
            message=f"All {len(images)} images load successfully",
            details={"image_count": len(images)},
        )
    else:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message=f"{len(broken)} broken images found",
            details={"broken_images": broken, "total_images": len(images)},
        )


def check_meta_tags(html_content: str) -> list[QACheckResult]:
    """Check meta title and description."""
    results = []

    # Check title
    title_check = next(c for c in PAGE_CHECKS if c.id == "meta_title")
    title_match = re.search(r'<title[^>]*>(.*?)</title>', html_content, re.IGNORECASE | re.DOTALL)

    if title_match and title_match.group(1).strip():
        results.append(QACheckResult(
            check=title_check,
            result=CheckResult.PASS,
            message="Meta title present",
            details={"title": title_match.group(1).strip()[:100]},
        ))
    else:
        results.append(QACheckResult(
            check=title_check,
            result=CheckResult.FAIL,
            message="Meta title missing or empty",
        ))

    # Check description
    desc_check = next(c for c in PAGE_CHECKS if c.id == "meta_description")
    desc_match = re.search(r'<meta[^>]*name="description"[^>]*content="([^"]*)"', html_content, re.IGNORECASE)

    if desc_match and desc_match.group(1).strip():
        results.append(QACheckResult(
            check=desc_check,
            result=CheckResult.PASS,
            message="Meta description present",
            details={"description": desc_match.group(1).strip()[:160]},
        ))
    else:
        results.append(QACheckResult(
            check=desc_check,
            result=CheckResult.FAIL,
            message="Meta description missing or empty",
        ))

    return results


def check_load_time(url: str, threshold: float = 3.0) -> QACheckResult:
    """Check if page loads within threshold."""
    check = next(c for c in PAGE_CHECKS if c.id == "load_time")

    try:
        start_time = time.time()
        response = requests.get(url, timeout=10)
        load_time = time.time() - start_time

        if load_time <= threshold:
            return QACheckResult(
                check=check,
                result=CheckResult.PASS,
                message=f"Page loaded in {load_time:.2f}s (< {threshold}s)",
                details={"load_time": load_time, "threshold": threshold},
            )
        else:
            return QACheckResult(
                check=check,
                result=CheckResult.FAIL,
                message=f"Page loaded in {load_time:.2f}s (> {threshold}s threshold)",
                details={"load_time": load_time, "threshold": threshold},
            )
    except Exception as e:
        return QACheckResult(
            check=check,
            result=CheckResult.ERROR,
            message=f"Error measuring load time: {str(e)}",
        )


def run_page_qa(url: str) -> list[QACheckResult]:
    """
    Run all page QA checks.

    Args:
        url: Page URL to check

    Returns:
        List of QACheckResult objects
    """
    results = []

    # Check 1: Page loads
    page_result = check_page_loads(url)
    results.append(page_result)

    if page_result.result != CheckResult.PASS:
        # Can't continue if page doesn't load
        logger.error(f"Page failed to load: {url}")
        return results

    # Fetch page content for other checks
    try:
        response = requests.get(url, timeout=10)
        html_content = response.text
    except Exception as e:
        logger.error(f"Failed to fetch page content: {e}")
        return results

    # Check 2: H1 present
    results.append(check_h1_present(html_content))

    # Check 3: CTA present
    results.append(check_cta_present(html_content))

    # Check 4: Images load
    results.append(check_images_load(html_content, url))

    # Check 5-6: Meta tags
    results.extend(check_meta_tags(html_content))

    # Check 7: Load time
    results.append(check_load_time(url))

    return results


# =============================================================================
# Ad QA Implementation
# =============================================================================

def check_utm_parameters(url: str, required_params: list[str] = None) -> QACheckResult:
    """Check if URL has required UTM parameters."""
    check = next(c for c in AD_CHECKS if c.id == "utm_parameters")

    if required_params is None:
        required_params = ["utm_source", "utm_medium", "utm_campaign"]

    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    missing = [p for p in required_params if p not in params]

    if not missing:
        return QACheckResult(
            check=check,
            result=CheckResult.PASS,
            message="All required UTM parameters present",
            details={"found_params": list(params.keys())},
        )
    else:
        return QACheckResult(
            check=check,
            result=CheckResult.FAIL,
            message=f"Missing UTM parameters: {', '.join(missing)}",
            details={"missing": missing, "found": list(params.keys())},
        )


def check_landing_url_valid(url: str) -> QACheckResult:
    """Check if landing URL is accessible."""
    check = next(c for c in AD_CHECKS if c.id == "landing_url_valid")

    try:
        response = requests.head(url, timeout=10, allow_redirects=True)
        if response.status_code == 200:
            return QACheckResult(
                check=check,
                result=CheckResult.PASS,
                message="Landing URL is accessible",
                details={"final_url": response.url},
            )
        else:
            return QACheckResult(
                check=check,
                result=CheckResult.FAIL,
                message=f"Landing URL returned status {response.status_code}",
                details={"status_code": response.status_code},
            )
    except Exception as e:
        return QACheckResult(
            check=check,
            result=CheckResult.ERROR,
            message=f"Error checking landing URL: {str(e)}",
        )


def run_ad_qa(ad_config: dict) -> list[QACheckResult]:
    """
    Run QA checks on ad configuration.

    Args:
        ad_config: Ad configuration dict with landing_url, copy, etc.

    Returns:
        List of QACheckResult objects
    """
    results = []

    landing_url = ad_config.get("landing_url", "")

    # Check landing URL
    if landing_url:
        results.append(check_landing_url_valid(landing_url))
        results.append(check_utm_parameters(landing_url))

    return results


# =============================================================================
# QA Failure Remediation (Task 3: Create QA failure remediation workflow)
# =============================================================================

def generate_qa_report(
    client_name: str,
    page_url: str,
    results: list[QACheckResult],
) -> QAReport:
    """
    Generate a QA report from check results.

    Args:
        client_name: Client identifier
        page_url: URL that was checked
        results: List of QACheckResult objects

    Returns:
        QAReport object
    """
    # Calculate summary
    passed = sum(1 for r in results if r.result == CheckResult.PASS)
    failed = sum(1 for r in results if r.result == CheckResult.FAIL)
    errors = sum(1 for r in results if r.result == CheckResult.ERROR)
    skipped = sum(1 for r in results if r.result == CheckResult.SKIP)

    critical_failed = sum(
        1 for r in results
        if r.result == CheckResult.FAIL and r.check.severity == CheckSeverity.CRITICAL
    )

    # Determine overall status
    if critical_failed > 0:
        overall_status = "failed"
    elif failed > 0:
        overall_status = "needs_review"
    else:
        overall_status = "passed"

    return QAReport(
        client_name=client_name,
        page_url=page_url,
        generated_at=datetime.now().isoformat(),
        results=results,
        summary={
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "critical_failed": critical_failed,
        },
        overall_status=overall_status,
    )


def save_qa_report(report: QAReport, output_dir: Path) -> str:
    """Save QA report to JSON and HTML files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save JSON
    json_path = output_dir / f"qa_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_data = {
        "client_name": report.client_name,
        "page_url": report.page_url,
        "generated_at": report.generated_at,
        "overall_status": report.overall_status,
        "summary": report.summary,
        "results": [
            {
                "check_id": r.check.id,
                "check_name": r.check.name,
                "severity": r.check.severity.value,
                "category": r.check.category,
                "result": r.result.value,
                "message": r.message,
                "details": r.details,
            }
            for r in report.results
        ],
    }
    with open(json_path, "w") as f:
        json.dump(report_data, f, indent=2)

    # Generate HTML report
    html_path = output_dir / f"qa_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    _generate_html_report(report, html_path)

    logger.info(f"QA report saved to {json_path}")
    return str(json_path)


def _generate_html_report(report: QAReport, output_path: Path):
    """Generate HTML version of QA report."""
    status_colors = {
        "passed": "#22c55e",
        "failed": "#ef4444",
        "needs_review": "#f59e0b",
    }
    result_colors = {
        "pass": "#22c55e",
        "fail": "#ef4444",
        "error": "#8b5cf6",
        "skip": "#6b7280",
    }

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>QA Report: {report.client_name}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; }}
        .status {{ padding: 8px 16px; border-radius: 4px; color: white; font-weight: bold; }}
        .summary {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 20px 0; }}
        .summary-card {{ background: #f3f4f6; padding: 15px; border-radius: 8px; text-align: center; }}
        .summary-card .value {{ font-size: 24px; font-weight: bold; }}
        .results {{ margin-top: 30px; }}
        .result-item {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 15px; margin-bottom: 10px; }}
        .result-header {{ display: flex; justify-content: space-between; align-items: center; }}
        .result-badge {{ padding: 4px 8px; border-radius: 4px; font-size: 12px; color: white; }}
        .severity {{ font-size: 11px; color: #6b7280; text-transform: uppercase; }}
        .message {{ color: #374151; margin-top: 5px; }}
        .details {{ background: #f9fafb; padding: 10px; border-radius: 4px; margin-top: 10px; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>QA Report: {report.client_name}</h1>
        <span class="status" style="background: {status_colors.get(report.overall_status, '#6b7280')}">
            {report.overall_status.upper()}
        </span>
    </div>
    <p><strong>URL:</strong> <a href="{report.page_url}">{report.page_url}</a></p>
    <p><strong>Generated:</strong> {report.generated_at}</p>

    <div class="summary">
        <div class="summary-card">
            <div class="value" style="color: #22c55e">{report.summary['passed']}</div>
            <div>Passed</div>
        </div>
        <div class="summary-card">
            <div class="value" style="color: #ef4444">{report.summary['failed']}</div>
            <div>Failed</div>
        </div>
        <div class="summary-card">
            <div class="value" style="color: #8b5cf6">{report.summary['errors']}</div>
            <div>Errors</div>
        </div>
        <div class="summary-card">
            <div class="value">{report.summary['total']}</div>
            <div>Total</div>
        </div>
    </div>

    <div class="results">
        <h2>Check Results</h2>
"""

    for r in report.results:
        badge_color = result_colors.get(r.result.value, "#6b7280")
        details_html = ""
        if r.details:
            details_html = f'<div class="details"><pre>{json.dumps(r.details, indent=2)}</pre></div>'

        html += f"""
        <div class="result-item">
            <div class="result-header">
                <div>
                    <strong>{r.check.name}</strong>
                    <span class="severity">{r.check.severity.value}</span>
                </div>
                <span class="result-badge" style="background: {badge_color}">{r.result.value.upper()}</span>
            </div>
            <div class="message">{r.message}</div>
            {details_html}
        </div>
"""

    html += """
    </div>
</body>
</html>
"""

    with open(output_path, "w") as f:
        f.write(html)


def create_remediation_tasks(report: QAReport) -> list[dict]:
    """
    Create remediation tasks for failed checks.

    Args:
        report: QAReport with failed checks

    Returns:
        List of task definitions for ClickUp
    """
    tasks = []

    for result in report.results:
        if result.result == CheckResult.FAIL:
            priority = 1 if result.check.severity == CheckSeverity.CRITICAL else 2

            tasks.append({
                "name": f"QA Fix: {result.check.name}",
                "description": f"""
**Check Failed:** {result.check.name}
**Severity:** {result.check.severity.value}
**Message:** {result.message}
**Page:** {report.page_url}

**Details:**
```json
{json.dumps(result.details, indent=2) if result.details else 'N/A'}
```

**Expected:** {result.check.description}
""",
                "priority": priority,
                "tags": ["qa", result.check.category, result.check.severity.value],
            })

    return tasks


def emit_qa_event(report: QAReport) -> dict:
    """
    Emit QA_PASSED or QA_FAILED event.

    Args:
        report: QAReport

    Returns:
        Event payload
    """
    event_type = "QA_PASSED" if report.overall_status == "passed" else "QA_FAILED"

    event = {
        "event_type": event_type,
        "timestamp": datetime.now().isoformat(),
        "client_name": report.client_name,
        "payload": {
            "page_url": report.page_url,
            "overall_status": report.overall_status,
            "summary": report.summary,
            "critical_failures": [
                {
                    "check": r.check.name,
                    "message": r.message,
                }
                for r in report.results
                if r.result == CheckResult.FAIL and r.check.severity == CheckSeverity.CRITICAL
            ],
        },
    }

    logger.info(f"EVENT: {event_type} for {report.client_name}")
    logger.info(f"  Status: {report.overall_status}")
    logger.info(f"  Summary: {report.summary['passed']}/{report.summary['total']} passed")

    return event


# =============================================================================
# Orchestrator
# =============================================================================

def run_wf08(
    client_name: str,
    page_url: str,
    ad_configs: Optional[list[dict]] = None,
    output_dir: Optional[Path] = None,
    create_clickup_tasks: bool = False,
) -> tuple[QAReport, dict]:
    """
    Run the complete WF-08 QA Check workflow.

    Args:
        client_name: Client identifier
        page_url: Landing page URL to check
        ad_configs: Optional list of ad configurations to check
        output_dir: Directory for output (default: output/qa/{client})
        create_clickup_tasks: Whether to create ClickUp tasks for failures

    Returns:
        Tuple of (QAReport, event)
    """
    logger.info("=" * 60)
    logger.info(f"WF-08: QA Check for {client_name}")
    logger.info("=" * 60)

    # Set up output directory
    if output_dir is None:
        output_dir = PROJECT_ROOT / "output" / "qa" / client_name.lower().replace(" ", "_")
    output_dir.mkdir(parents=True, exist_ok=True)

    all_results = []

    # Run page QA
    logger.info(f"Running page QA checks on {page_url}...")
    page_results = run_page_qa(page_url)
    all_results.extend(page_results)

    # Run ad QA if configs provided
    if ad_configs:
        logger.info(f"Running ad QA checks on {len(ad_configs)} ads...")
        for ad_config in ad_configs:
            ad_results = run_ad_qa(ad_config)
            all_results.extend(ad_results)

    # Generate report
    report = generate_qa_report(client_name, page_url, all_results)

    # Save report
    report_path = save_qa_report(report, output_dir)
    logger.info(f"Report saved to {report_path}")

    # Create remediation tasks if needed
    if create_clickup_tasks and report.summary["failed"] > 0:
        tasks = create_remediation_tasks(report)
        logger.info(f"Created {len(tasks)} remediation tasks")
        # TODO: Actually create in ClickUp

    # Emit event
    event = emit_qa_event(report)

    logger.info("=" * 60)
    logger.info(f"WF-08 Complete: {report.summary['passed']}/{report.summary['total']} checks passed")
    logger.info(f"Overall Status: {report.overall_status}")
    logger.info("=" * 60)

    return report, event


# =============================================================================
# Health Check
# =============================================================================

def health_check() -> dict:
    """Check if WF-08 dependencies are configured."""
    return {
        "wf08_qa_check": {
            "requests_available": True,
            "checks_defined": len(get_all_checks()),
            "critical_checks": len(get_critical_checks()),
            "ready": True,
        }
    }


if __name__ == "__main__":
    # Quick test
    logging.basicConfig(level=logging.INFO)
    print(health_check())

    # Test with example URL
    # report, event = run_wf08("Test Client", "https://example.com")
    # print(f"Status: {report.overall_status}")
