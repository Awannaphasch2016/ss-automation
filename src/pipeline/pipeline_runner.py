"""
Full Pipeline Runner

Orchestrates all 8 fulfillment steps in sequence with:
- Google Drive workspace creation
- Google Sheets progress tracking
- Error handling with Log & Stop semantics
- Resume from specific step using saved JSON outputs

Data Flow:
    POST /output/run-pipeline
        |
        +-> Step 0a: Create workspace folder in Google Drive
        +-> Step 0b: Create tracker spreadsheet
        +-> Step 1: Extract Brief (transcript -> brief)
        +-> Step 2: Generate Strategy (brief -> strategy_package)
        +-> Step 3: Create Page Spec (strategy -> page_spec)
        +-> Step 4: Create Campaigns (strategy -> campaigns) [parallel with 3]
        +-> Step 5: Generate Landing HTML (page_spec + strategy -> html)
        +-> Step 6: Deploy to Vercel (html -> deployment_url)
        +-> Step 7: Create Meta Ads (campaigns + url -> ads_manager_url)
        +-> Step 8: Create Google Ads (campaigns + url -> google_ads_url)
        +-> Return PipelineResult

Usage:
    from src.pipeline.pipeline_runner import run_full_pipeline

    # Run full pipeline
    result = await run_full_pipeline(
        transcript="Interview transcript...",
        config_overrides={"skip_meta_ads": True},
    )

    # Resume from step 7 (loads saved outputs for steps 1-6)
    result = await run_full_pipeline(
        client_name="Greenleaf Landscaping",
        start_from_step=7,
    )
"""

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.config import SLACK_WEBHOOK_URL
from src.fulfillment_config import FulfillmentConfig, load_config, get_config_summary

logger = logging.getLogger(__name__)

# Output directories
OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"


# =============================================================================
# Resume Helpers - Load saved step outputs
# =============================================================================


def _safe_client_name(name: str) -> str:
    """Convert client name to safe filename format."""
    return name.lower().replace(" ", "_").replace("-", "_")


def _load_json(path: Path) -> Optional[dict]:
    """Load JSON file, return None if not found."""
    if not path.exists():
        logger.warning(f"File not found: {path}")
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load {path}: {e}")
        return None


def load_saved_brief(client_name: str) -> Optional[dict]:
    """Load saved brief from Step 1."""
    safe_name = _safe_client_name(client_name)
    path = OUTPUT_DIR / "briefs" / f"{safe_name}_brief.json"
    return _load_json(path)


def load_saved_strategy(client_name: str) -> Optional[dict]:
    """
    Load saved strategy package from Step 2.

    Reconstructs strategy_package from individual component files.
    """
    safe_name = _safe_client_name(client_name)
    strategy_dir = OUTPUT_DIR / "strategy"

    # Load all strategy components
    components = {
        "targeting": _load_json(strategy_dir / f"{safe_name}_targeting.json"),
        "messaging": _load_json(strategy_dir / f"{safe_name}_messaging.json"),
        "landing_page_copy": _load_json(strategy_dir / f"{safe_name}_landing_copy.json"),
        "ad_copy_meta": _load_json(strategy_dir / f"{safe_name}_ad_meta.json"),
        "ad_copy_google": _load_json(strategy_dir / f"{safe_name}_ad_google.json"),
        "design_direction": _load_json(strategy_dir / f"{safe_name}_design.json"),
    }

    # Check if we have the essential components
    if not components["targeting"] or not components["messaging"]:
        logger.warning(f"Missing essential strategy components for {client_name}")
        return None

    return components


def load_saved_page_spec(client_name: str) -> Optional[dict]:
    """Load saved page spec from Step 3."""
    safe_name = _safe_client_name(client_name)
    path = OUTPUT_DIR / "page_specs" / f"{safe_name}_page_spec.json"
    return _load_json(path)


def load_saved_campaigns(client_name: str) -> Optional[dict]:
    """Load saved campaigns from Step 4."""
    safe_name = _safe_client_name(client_name)
    campaigns_dir = OUTPUT_DIR / "campaigns"

    meta = _load_json(campaigns_dir / f"{safe_name}_meta_campaigns.json")
    google = _load_json(campaigns_dir / f"{safe_name}_google_campaigns.json")
    tracking = _load_json(campaigns_dir / f"{safe_name}_tracking.json")

    if not meta and not google:
        logger.warning(f"No campaign files found for {client_name}")
        return None

    return {
        "meta_campaigns": meta or {},
        "google_campaigns": google or {},
        "tracking": tracking or {},
    }


def load_saved_landing_page(client_name: str) -> Optional[tuple[str, str]]:
    """
    Load saved landing page HTML from Step 5.

    Returns:
        Tuple of (html_content, local_path) or None if not found.
    """
    safe_name = _safe_client_name(client_name)
    pages_dir = OUTPUT_DIR / "pages" / safe_name
    html_path = pages_dir / "index.html"

    if not html_path.exists():
        logger.warning(f"Landing page not found: {html_path}")
        return None

    try:
        with open(html_path) as f:
            html_content = f.read()
        return html_content, str(html_path)
    except Exception as e:
        logger.error(f"Failed to load landing page: {e}")
        return None


def load_saved_deployment(client_name: str) -> Optional[str]:
    """
    Load saved deployment URL from Step 6.

    Returns:
        Deployment URL or None if not found.
    """
    safe_name = _safe_client_name(client_name)
    metadata_path = OUTPUT_DIR / "pages" / safe_name / "metadata.json"
    metadata = _load_json(metadata_path)

    if not metadata:
        return None

    return metadata.get("deployment_url") or metadata.get("url")


def load_all_saved_outputs(client_name: str, up_to_step: int) -> dict:
    """
    Load all saved outputs for steps before the given step.

    Args:
        client_name: Client name to load outputs for
        up_to_step: Load outputs for steps 1 through (up_to_step - 1)

    Returns:
        Dict with loaded data for each step
    """
    outputs = {
        "client_name": client_name,
        "client_brief": None,
        "strategy_package": None,
        "page_spec": None,
        "campaigns": None,
        "html_content": None,
        "local_path": None,
        "deployment_url": None,
    }

    if up_to_step > 1:
        brief = load_saved_brief(client_name)
        if brief:
            outputs["client_brief"] = brief
            logger.info(f"Loaded saved brief for {client_name}")

    if up_to_step > 2:
        strategy = load_saved_strategy(client_name)
        if strategy:
            outputs["strategy_package"] = strategy
            logger.info(f"Loaded saved strategy for {client_name}")

    if up_to_step > 3:
        page_spec = load_saved_page_spec(client_name)
        if page_spec:
            outputs["page_spec"] = page_spec
            logger.info(f"Loaded saved page spec for {client_name}")

    if up_to_step > 4:
        campaigns = load_saved_campaigns(client_name)
        if campaigns:
            outputs["campaigns"] = campaigns
            logger.info(f"Loaded saved campaigns for {client_name}")

    if up_to_step > 5:
        landing = load_saved_landing_page(client_name)
        if landing:
            outputs["html_content"], outputs["local_path"] = landing
            logger.info(f"Loaded saved landing page for {client_name}")

    if up_to_step > 6:
        deployment_url = load_saved_deployment(client_name)
        if deployment_url:
            outputs["deployment_url"] = deployment_url
            logger.info(f"Loaded saved deployment URL: {deployment_url}")

    return outputs


# =============================================================================
# Result Data Classes
# =============================================================================


@dataclass
class WorkspaceInfo:
    """Google Drive workspace information."""

    folder_id: str
    folder_url: str
    tracker_id: str
    tracker_url: str
    subfolders: dict = field(default_factory=dict)  # name -> folder_id


@dataclass
class ArtifactStatus:
    """Status of a single pipeline artifact."""

    status: str  # "pending", "completed", "failed", "skipped"
    data_link: Optional[str] = None
    error: Optional[str] = None
    duration_ms: int = 0


@dataclass
class PipelineResult:
    """Result of full pipeline execution."""

    success: bool
    client_name: str
    workspace: Optional[WorkspaceInfo] = None
    artifacts: dict = field(default_factory=dict)  # step_name -> ArtifactStatus
    errors: list = field(default_factory=list)
    failed_at_step: Optional[int] = None
    total_duration_ms: int = 0
    run_id: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "success": self.success,
            "client_name": self.client_name,
            "workspace": {
                "folder_id": self.workspace.folder_id if self.workspace else None,
                "folder_url": self.workspace.folder_url if self.workspace else None,
                "tracker_id": self.workspace.tracker_id if self.workspace else None,
                "tracker_url": self.workspace.tracker_url if self.workspace else None,
            } if self.workspace else None,
            "artifacts": {
                name: {
                    "status": status.status,
                    "data_link": status.data_link,
                    "error": status.error,
                }
                for name, status in self.artifacts.items()
            },
            "errors": self.errors,
            "failed_at_step": self.failed_at_step,
            "total_duration_ms": self.total_duration_ms,
            "run_id": self.run_id,
        }


# =============================================================================
# Pipeline Runner
# =============================================================================


def _finish_store_run(store, run_id: str, result: "PipelineResult") -> None:
    """Safely call store.finish_run(), logging any errors."""
    if not store:
        return
    try:
        store.finish_run(
            run_id=run_id,
            success=result.success,
            total_duration_ms=result.total_duration_ms,
            error_message=result.errors[-1] if result.errors else None,
            failed_at_step=result.failed_at_step,
        )
    except Exception as e:
        logger.warning(f"Failed to finish run in store: {e}")


async def run_full_pipeline(
    transcript: Optional[str] = None,
    client_name: Optional[str] = None,
    client_name_hint: Optional[str] = None,
    workspace_folder_id: Optional[str] = None,
    config_overrides: Optional[dict] = None,
    start_from_step: int = 1,
    client_creds=None,
) -> PipelineResult:
    """
    Run all 8 pipeline steps with Google Drive workspace and Sheets tracking.

    Supports resuming from a specific step using previously saved outputs.

    Creates:
    1. Client workspace folder in Drive (template from config)
    2. Progress tracker spreadsheet in Deliverables folder
    3. Runs all fulfillment steps, logging progress to tracker

    Args:
        transcript: Raw interview transcript text (required if start_from_step=1)
        client_name: Client name (required if start_from_step > 1)
        client_name_hint: Optional hint for client name extraction
        workspace_folder_id: Optional existing workspace folder ID (skip creation)
        config_overrides: Optional request-time configuration overrides
        start_from_step: Step to start from (1-8). Steps before this are loaded from saved files.
        client_creds: Per-client credentials (ClientCredentials). When provided,
                      platform clients are built via Composition Root instead of env vars.

    Returns:
        PipelineResult with workspace URLs and artifact statuses

    Usage:
        # Run full pipeline
        result = await run_full_pipeline(transcript="...")

        # Resume from step 7 (Meta Ads only)
        result = await run_full_pipeline(client_name="Greenleaf Landscaping", start_from_step=7)

    Error Handling:
        On any step failure: Log "Failed" to Sheets, stop pipeline, return partial results
    """
    start_time = time.time()

    # Validate inputs
    if start_from_step < 1 or start_from_step > 8:
        raise ValueError("start_from_step must be between 1 and 8")

    if start_from_step == 1 and not transcript:
        raise ValueError("transcript is required when start_from_step=1")

    if start_from_step > 1 and not client_name:
        raise ValueError("client_name is required when start_from_step > 1")

    # Load config with overrides
    config = load_config(overrides=config_overrides)
    logger.info(f"Pipeline config: {get_config_summary(config)}")
    if start_from_step > 1:
        logger.info(f"Resuming from step {start_from_step} for client: {client_name}")

    # Initialize Slack notifier if configured
    slack_notifier = None
    if SLACK_WEBHOOK_URL and config.notifications.slack.enabled:
        from src.pipeline.slack_notifier import PipelineSlackNotifier

        slack_notifier = PipelineSlackNotifier(SLACK_WEBHOOK_URL)
        logger.info("Slack notifications enabled")

    # Initialize pipeline store
    store = None
    run_id = None
    try:
        from src.pipeline.pipeline_store import PipelineStore
        from src.linkedin.models import setup_database

        _, session_factory = setup_database()
        store = PipelineStore(session_factory)
        run_id = store.start_run(
            client_name=client_name or "Unknown",
            config_summary=get_config_summary(config),
            start_from_step=start_from_step,
        )
    except Exception as e:
        logger.warning(f"Failed to initialize pipeline store: {e} (continuing without)")

    # Initialize result with pending artifacts
    result = PipelineResult(
        success=False,
        client_name=client_name or "Unknown",
        artifacts={
            "brief": ArtifactStatus(status="pending"),
            "strategy": ArtifactStatus(status="pending"),
            "page_spec": ArtifactStatus(status="pending"),
            "campaigns": ArtifactStatus(status="pending"),
            "landing_page": ArtifactStatus(status="pending"),
            "vercel_deployment": ArtifactStatus(status="pending"),
            "meta_ads": ArtifactStatus(status="pending" if not config.skip_meta_ads else "skipped"),
            "google_ads": ArtifactStatus(status="pending" if not config.skip_google_ads else "skipped"),
        },
    )

    result.run_id = run_id

    # Track state across steps
    tracker_spreadsheet_id: Optional[str] = None
    client_brief: Optional[dict] = None
    strategy_package: Optional[dict] = None
    page_spec: Optional[dict] = None
    campaigns: Optional[dict] = None
    html_content: Optional[str] = None
    local_path: Optional[str] = None
    deployment_url: Optional[str] = None

    # Load saved outputs if resuming from a later step
    if start_from_step > 1:
        saved = load_all_saved_outputs(client_name, start_from_step)
        client_brief = saved.get("client_brief")
        strategy_package = saved.get("strategy_package")
        page_spec = saved.get("page_spec")
        campaigns = saved.get("campaigns")
        html_content = saved.get("html_content")
        local_path = saved.get("local_path")
        deployment_url = saved.get("deployment_url")

        # Mark skipped steps as "loaded"
        step_artifacts = ["brief", "strategy", "page_spec", "campaigns", "landing_page", "vercel_deployment"]
        for i, artifact in enumerate(step_artifacts, 1):
            if i < start_from_step:
                result.artifacts[artifact] = ArtifactStatus(status="loaded", data_link="(from saved file)")

    def log_to_tracker(step: str, status: str, details: str = "", data_link: str = "-"):
        """Log step progress to tracker spreadsheet and Slack."""
        if not tracker_spreadsheet_id:
            logger.info(f"[{step}] {status}: {details}")
        else:
            try:
                sheets_client.append_tracker_row(
                    spreadsheet_id=tracker_spreadsheet_id,
                    step=step,
                    status=status,
                    details=details,
                    data_link=data_link,
                )
            except Exception as e:
                logger.warning(f"Failed to log to tracker: {e}")

        # Send Slack notification based on config
        if slack_notifier:
            should_notify = False
            if status == "In Progress" and config.notifications.slack.notify_on_start:
                should_notify = True
            elif status == "Completed" and config.notifications.slack.notify_on_complete:
                should_notify = True
            elif status == "Failed" and config.notifications.slack.notify_on_fail:
                should_notify = True

            if should_notify:
                slack_notifier.notify(
                    client_name=result.client_name,
                    step=step,
                    status=status,
                    details=details,
                    data_link=data_link,
                )

    try:
        # Send pipeline start notification
        if slack_notifier and config.notifications.slack.notify_on_start:
            slack_notifier.notify_pipeline_start(
                client_name=client_name or "Unknown",
                start_from_step=start_from_step,
            )

        # =================================================================
        # Step 0a: Create workspace folder in Google Drive
        # =================================================================
        from src.multi_tenant.client_factory import (
            build_drive_client,
            build_sheets_client,
        )

        drive_client = build_drive_client(client_creds)
        sheets_client = build_sheets_client(client_creds)

        workspace = None
        if workspace_folder_id:
            # Use existing workspace
            logger.info(f"Using existing workspace: {workspace_folder_id}")
            workspace = WorkspaceInfo(
                folder_id=workspace_folder_id,
                folder_url=f"https://drive.google.com/drive/folders/{workspace_folder_id}",
                tracker_id="",
                tracker_url="",
            )
        # Note: We'll create workspace after Step 1 when we know the client name

        # =================================================================
        # Step 1: Extract Brief
        # =================================================================
        if start_from_step <= 1:
            step_start = time.time()
            logger.info("Step 1: Extracting brief from transcript...")

            from src.fulfillment.extract_brief import extract_brief_from_transcript

            try:
                brief_result = extract_brief_from_transcript(
                    transcript=transcript,
                    client_name_hint=client_name_hint,
                )
                client_name = brief_result.client_name
                client_brief = brief_result.client_brief
                result.client_name = client_name

                step_duration = int((time.time() - step_start) * 1000)
                result.artifacts["brief"] = ArtifactStatus(
                    status="completed",
                    duration_ms=step_duration,
                )
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=1, step_name="brief",
                            data=client_brief,
                            llm_model=getattr(brief_result, "model", None),
                            llm_tokens=getattr(brief_result, "total_tokens", None),
                            duration_ms=step_duration,
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 1 to store: {store_err}")
                logger.info(f"Step 1 complete: {client_name}")

            except Exception as e:
                logger.error(f"Step 1 failed: {e}")
                result.artifacts["brief"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 1
                result.errors.append(f"Step 1 (Extract Brief) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=1, step_name="brief",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 1 failure to store: {store_err}")
                _mark_remaining_skipped(result.artifacts, "strategy")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 1: Skipped (loaded from saved file)")

        # =================================================================
        # Step 0a (continued): Create workspace with client name
        # =================================================================
        if not workspace:
            logger.info(f"Creating Drive workspace for {client_name}...")
            try:
                folder_structure = drive_client.create_client_folder(
                    client_name=client_name,
                    service_type=config.service_type,
                )
                workspace = WorkspaceInfo(
                    folder_id=folder_structure.root_folder_id,
                    folder_url=folder_structure.url,
                    tracker_id="",
                    tracker_url="",
                    subfolders=folder_structure.subfolders,
                )
                logger.info(f"Workspace created: {workspace.folder_url}")
            except Exception as e:
                logger.warning(f"Failed to create Drive workspace: {e} (continuing without)")
                workspace = WorkspaceInfo(
                    folder_id="",
                    folder_url="",
                    tracker_id="",
                    tracker_url="",
                )

        result.workspace = workspace

        # =================================================================
        # Step 0b: Create tracker spreadsheet
        # =================================================================
        if workspace and workspace.folder_id:
            try:
                # Put tracker in Deliverables folder if available
                deliverables_folder_id = workspace.subfolders.get("04 - Deliverables")
                parent_folder = deliverables_folder_id or workspace.folder_id

                tracker_result = sheets_client.create_tracker(
                    client_name=client_name,
                    parent_folder_id=parent_folder,
                )
                tracker_spreadsheet_id = tracker_result["spreadsheet_id"]
                workspace.tracker_id = tracker_spreadsheet_id
                workspace.tracker_url = tracker_result["spreadsheet_url"]
                logger.info(f"Tracker created: {workspace.tracker_url}")

                # Log Step 1 completion to tracker
                log_to_tracker(
                    step="Step 1: Extract Brief",
                    status="Completed",
                    details=f"Extracted brief for {client_name}",
                )
            except Exception as e:
                logger.warning(f"Failed to create tracker: {e} (continuing without)")

        # =================================================================
        # Step 2: Generate Strategy
        # =================================================================
        if start_from_step <= 2:
            step_start = time.time()
            logger.info("Step 2: Generating strategy package...")
            log_to_tracker("Step 2: Generate Strategy", "In Progress", "Generating copy and strategy...")

            from src.fulfillment.generate_strategy import generate_strategy

            try:
                strategy_result = generate_strategy(
                    client_name=client_name,
                    brief=client_brief,
                    save_local=True,
                )
                strategy_package = strategy_result.strategy.to_dict()

                step_duration = int((time.time() - step_start) * 1000)
                result.artifacts["strategy"] = ArtifactStatus(
                    status="completed",
                    duration_ms=step_duration,
                )
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=2, step_name="strategy",
                            data=strategy_package,
                            llm_model=getattr(strategy_result.strategy, "model", None),
                            llm_tokens=getattr(strategy_result.strategy, "total_tokens", None),
                            duration_ms=step_duration,
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 2 to store: {store_err}")
                log_to_tracker("Step 2: Generate Strategy", "Completed", "Strategy package generated")
                logger.info("Step 2 complete")

            except Exception as e:
                logger.error(f"Step 2 failed: {e}")
                result.artifacts["strategy"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 2
                result.errors.append(f"Step 2 (Generate Strategy) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=2, step_name="strategy",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 2 failure to store: {store_err}")
                log_to_tracker("Step 2: Generate Strategy", "Failed", str(e))
                _mark_remaining_skipped(result.artifacts, "page_spec")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 2: Skipped (loaded from saved file)")

        # =================================================================
        # Step 3: Create Page Spec
        # =================================================================
        if start_from_step <= 3:
            step_start = time.time()
            logger.info("Step 3: Creating page specification...")
            log_to_tracker("Step 3: Create Page Spec", "In Progress", "Generating page specification...")

            from src.fulfillment.create_page_spec import create_page_spec

            try:
                page_spec_result = create_page_spec(
                    client_name=client_name,
                    strategy_package=strategy_package,
                    save_local=True,
                )
                page_spec = page_spec_result.page_spec.spec

                step_duration = int((time.time() - step_start) * 1000)
                sections_count = len(page_spec.get("sections", []))
                result.artifacts["page_spec"] = ArtifactStatus(
                    status="completed",
                    duration_ms=step_duration,
                )
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=3, step_name="page_spec",
                            data=page_spec,
                            llm_model=getattr(page_spec_result.page_spec, "model", None),
                            llm_tokens=getattr(page_spec_result.page_spec, "total_tokens", None),
                            duration_ms=step_duration,
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 3 to store: {store_err}")
                log_to_tracker("Step 3: Create Page Spec", "Completed", f"{sections_count} sections")
                logger.info(f"Step 3 complete: {sections_count} sections")

            except Exception as e:
                logger.error(f"Step 3 failed: {e}")
                result.artifacts["page_spec"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 3
                result.errors.append(f"Step 3 (Create Page Spec) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=3, step_name="page_spec",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 3 failure to store: {store_err}")
                log_to_tracker("Step 3: Create Page Spec", "Failed", str(e))
                _mark_remaining_skipped(result.artifacts, "campaigns")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 3: Skipped (loaded from saved file)")

        # =================================================================
        # Step 4: Create Campaigns
        # =================================================================
        if start_from_step <= 4:
            step_start = time.time()
            logger.info("Step 4: Creating campaign structures...")
            log_to_tracker("Step 4: Create Campaigns", "In Progress", "Generating campaign structures...")

            from src.fulfillment.create_campaigns import create_campaigns

            try:
                campaign_result = create_campaigns(
                    client_name=client_name,
                    strategy_package=strategy_package,
                    save_local=True,
                    ads_per_adset=config.ads.ads_per_adset,
                )
                campaigns = {
                    "meta_campaigns": campaign_result.campaigns.meta_campaigns,
                    "google_campaigns": campaign_result.campaigns.google_campaigns,
                    "tracking": campaign_result.campaigns.tracking_checklist,
                }

                step_duration = int((time.time() - step_start) * 1000)
                result.artifacts["campaigns"] = ArtifactStatus(
                    status="completed",
                    duration_ms=step_duration,
                )
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=4, step_name="campaigns",
                            data=campaigns,
                            llm_model=getattr(campaign_result.campaigns, "model", None),
                            llm_tokens=getattr(campaign_result.campaigns, "total_tokens", None),
                            duration_ms=step_duration,
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 4 to store: {store_err}")
                log_to_tracker("Step 4: Create Campaigns", "Completed", "Meta + Google campaigns")
                logger.info("Step 4 complete")

            except Exception as e:
                logger.error(f"Step 4 failed: {e}")
                result.artifacts["campaigns"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 4
                result.errors.append(f"Step 4 (Create Campaigns) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=4, step_name="campaigns",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 4 failure to store: {store_err}")
                log_to_tracker("Step 4: Create Campaigns", "Failed", str(e))
                _mark_remaining_skipped(result.artifacts, "landing_page")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 4: Skipped (loaded from saved file)")

        # =================================================================
        # Step 5: Generate Landing HTML
        # =================================================================
        if start_from_step <= 5:
            step_start = time.time()
            logger.info("Step 5: Generating landing page HTML...")
            log_to_tracker("Step 5: Generate Landing", "In Progress", "Generating HTML...")

            from src.fulfillment.generate_landing import generate_landing

            try:
                landing_result = generate_landing(
                    client_name=client_name,
                    strategy_package=strategy_package,
                    page_spec=page_spec,
                    save_local=True,
                )
                html_content = landing_result.page.html_code
                local_path = landing_result.local_path

                step_duration = int((time.time() - step_start) * 1000)
                html_size = len(html_content)
                result.artifacts["landing_page"] = ArtifactStatus(
                    status="completed",
                    data_link=local_path,
                    duration_ms=step_duration,
                )
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=5, step_name="landing_page",
                            data=html_content,
                            content_type="text/html",
                            llm_model=getattr(landing_result.page, "model", None),
                            llm_tokens=getattr(landing_result.page, "total_tokens", None),
                            duration_ms=step_duration,
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 5 to store: {store_err}")
                log_to_tracker(
                    "Step 5: Generate Landing",
                    "Completed",
                    f"{html_size} bytes HTML",
                    local_path or "-",
                )
                logger.info(f"Step 5 complete: {html_size} bytes")

            except Exception as e:
                logger.error(f"Step 5 failed: {e}")
                result.artifacts["landing_page"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 5
                result.errors.append(f"Step 5 (Generate Landing) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=5, step_name="landing_page",
                            data=None, status="failed",
                            content_type="text/html",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 5 failure to store: {store_err}")
                log_to_tracker("Step 5: Generate Landing", "Failed", str(e))
                _mark_remaining_skipped(result.artifacts, "vercel_deployment")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 5: Skipped (loaded from saved file)")

        # =================================================================
        # Step 6: Deploy to Vercel
        # =================================================================
        if start_from_step <= 6:
            step_start = time.time()
            logger.info("Step 6: Deploying to Vercel...")
            log_to_tracker("Step 6: Deploy Vercel", "In Progress", "Deploying to Vercel...")

            from src.multi_tenant.client_factory import build_vercel_client

            try:
                vercel_client = build_vercel_client(client_creds)
                project_name = f"{config.landing_page.project_prefix}{client_name.lower().replace(' ', '-')}"

                deploy_result = vercel_client.deploy_html(
                    project_name=project_name,
                    html_content=html_content,
                    production=True,
                )

                if deploy_result.success:
                    deployment_url = deploy_result.url
                    step_duration = int((time.time() - step_start) * 1000)
                    result.artifacts["vercel_deployment"] = ArtifactStatus(
                        status="completed",
                        data_link=deployment_url,
                        duration_ms=step_duration,
                    )
                    if store:
                        try:
                            store.save_step(
                                run_id=run_id, step=6, step_name="deploy",
                                data={"deployment_url": deployment_url},
                                duration_ms=step_duration,
                            )
                        except Exception as store_err:
                            logger.warning(f"Failed to save step 6 to store: {store_err}")
                    log_to_tracker("Step 6: Deploy Vercel", "Completed", "Production", deployment_url)
                    logger.info(f"Step 6 complete: {deployment_url}")

                    # Save deployment URL to metadata.json for resume support
                    safe_name = _safe_client_name(client_name)
                    metadata_path = OUTPUT_DIR / "pages" / safe_name / "metadata.json"
                    if metadata_path.exists():
                        try:
                            with open(metadata_path) as f:
                                metadata = json.load(f)
                            metadata["deployment_url"] = deployment_url
                            with open(metadata_path, "w") as f:
                                json.dump(metadata, f, indent=2)
                            logger.info(f"Saved deployment URL to {metadata_path}")
                        except Exception as e:
                            logger.warning(f"Failed to save deployment URL: {e}")
                else:
                    raise Exception(deploy_result.error or "Deployment failed")

            except Exception as e:
                logger.error(f"Step 6 failed: {e}")
                result.artifacts["vercel_deployment"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 6
                result.errors.append(f"Step 6 (Deploy Vercel) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=6, step_name="deploy",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 6 failure to store: {store_err}")
                log_to_tracker("Step 6: Deploy Vercel", "Failed", str(e))
                _mark_remaining_skipped(result.artifacts, "meta_ads")
                result.total_duration_ms = int((time.time() - start_time) * 1000)
                _finish_store_run(store, run_id, result)
                return result
        else:
            logger.info(f"Step 6: Skipped (loaded from saved file)")

        # =================================================================
        # Step 7: Create Meta Ads (optional)
        # =================================================================
        if config.skip_meta_ads:
            logger.info("Step 7: Skipped (skip_meta_ads=true)")
            log_to_tracker("Step 7: Create Meta Ads", "Skipped", "skip_meta_ads=true")
        else:
            step_start = time.time()
            logger.info("Step 7: Creating Meta Ads...")
            log_to_tracker("Step 7: Create Meta Ads", "In Progress", "Creating ads...")

            from src.multi_tenant.client_factory import build_meta_ads_client

            try:
                meta_client = build_meta_ads_client(client_creds)

                if not meta_client.is_configured():
                    logger.warning("Meta Ads not configured, skipping")
                    result.artifacts["meta_ads"] = ArtifactStatus(
                        status="skipped",
                        error="Meta Ads credentials not configured",
                    )
                    log_to_tracker("Step 7: Create Meta Ads", "Skipped", "Not configured")
                else:
                    # Pass campaign data directly (already has meta_ads wrapper from Step 4)
                    ads_result = meta_client.create_campaign_bundle(
                        client_name=client_name,
                        landing_page_url=deployment_url,
                        campaign_data=campaigns.get("meta_campaigns", {}),
                        copy_package=strategy_package,
                    )

                    if ads_result.get("success"):
                        ads_manager_url = ads_result.get("ads_manager_url", "")
                        ads_summary = ads_result.get("summary", {})
                        step_duration = int((time.time() - step_start) * 1000)
                        result.artifacts["meta_ads"] = ArtifactStatus(
                            status="completed",
                            data_link=ads_manager_url,
                            duration_ms=step_duration,
                        )
                        if store:
                            try:
                                store.save_step(
                                    run_id=run_id, step=7, step_name="meta_ads",
                                    data=ads_result,
                                    duration_ms=step_duration,
                                )
                            except Exception as store_err:
                                logger.warning(f"Failed to save step 7 to store: {store_err}")
                        log_to_tracker(
                            "Step 7: Create Meta Ads",
                            "Completed",
                            f"{ads_summary.get('ads', 0)} ads created",
                            ads_manager_url,
                        )
                        logger.info(f"Step 7 complete: {ads_manager_url}")
                    else:
                        raise Exception(ads_result.get("error", "Unknown error"))

            except Exception as e:
                logger.error(f"Step 7 failed: {e}")
                result.artifacts["meta_ads"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 7
                result.errors.append(f"Step 7 (Create Meta Ads) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=7, step_name="meta_ads",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 7 failure to store: {store_err}")
                log_to_tracker("Step 7: Create Meta Ads", "Failed", str(e))
                # Don't return early - pipeline is complete except for this step

        # =================================================================
        # Step 8: Create Google Ads (optional)
        # =================================================================
        if config.skip_google_ads:
            logger.info("Step 8: Skipped (skip_google_ads=true)")
            log_to_tracker("Step 8: Create Google Ads", "Skipped", "skip_google_ads=true")
        else:
            step_start = time.time()
            logger.info("Step 8: Creating Google Ads...")
            log_to_tracker("Step 8: Create Google Ads", "In Progress", "Creating ads...")

            from src.multi_tenant.client_factory import build_google_ads_client

            try:
                google_ads_client = build_google_ads_client(client_creds)

                if not google_ads_client.is_configured():
                    logger.warning("Google Ads not configured, skipping")
                    result.artifacts["google_ads"] = ArtifactStatus(
                        status="skipped",
                        error="Google Ads credentials not configured",
                    )
                    log_to_tracker("Step 8: Create Google Ads", "Skipped", "Not configured")
                else:
                    # Resolve Google campaign copy IDs to actual text
                    google_campaigns_data = campaigns.get("google_campaigns", {})
                    google_copy = strategy_package.get("ad_copy_google") or strategy_package.get("google_ad_copy")

                    if google_copy and google_campaigns_data:
                        from src.pipeline.copy_resolver import resolve_google_campaign_copy
                        logger.info("Resolving Google campaign copy IDs to text")
                        google_campaigns_data = resolve_google_campaign_copy(
                            google_campaigns_data, strategy_package
                        )

                    google_ads_result = google_ads_client.create_campaign_bundle(
                        client_name=client_name,
                        landing_page_url=deployment_url,
                        google_campaigns=google_campaigns_data,
                        google_copy=google_copy,
                    )

                    if google_ads_result.get("success"):
                        google_ads_url = google_ads_result.get("google_ads_url", "")
                        google_ads_summary = google_ads_result.get("summary", {})
                        step_duration = int((time.time() - step_start) * 1000)
                        result.artifacts["google_ads"] = ArtifactStatus(
                            status="completed",
                            data_link=google_ads_url,
                            duration_ms=step_duration,
                        )
                        if store:
                            try:
                                store.save_step(
                                    run_id=run_id, step=8, step_name="google_ads",
                                    data=google_ads_result,
                                    duration_ms=step_duration,
                                )
                            except Exception as store_err:
                                logger.warning(f"Failed to save step 8 to store: {store_err}")
                        log_to_tracker(
                            "Step 8: Create Google Ads",
                            "Completed",
                            f"{google_ads_summary.get('ads', 0)} RSAs created",
                            google_ads_url,
                        )
                        logger.info(f"Step 8 complete: {google_ads_url}")
                    else:
                        raise Exception(google_ads_result.get("error", "Unknown error"))

            except Exception as e:
                logger.error(f"Step 8 failed: {e}")
                result.artifacts["google_ads"] = ArtifactStatus(status="failed", error=str(e))
                result.failed_at_step = 8
                result.errors.append(f"Step 8 (Create Google Ads) failed: {e}")
                if store:
                    try:
                        store.save_step(
                            run_id=run_id, step=8, step_name="google_ads",
                            data=None, status="failed",
                            error_message=str(e),
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
                    except Exception as store_err:
                        logger.warning(f"Failed to save step 8 failure to store: {store_err}")
                log_to_tracker("Step 8: Create Google Ads", "Failed", str(e))
                # Don't return early - pipeline is complete except for this step

        # =================================================================
        # Pipeline Complete
        # =================================================================
        result.success = True
        result.total_duration_ms = int((time.time() - start_time) * 1000)

        _finish_store_run(store, run_id, result)

        logger.info(
            f"Pipeline complete for {client_name} in {result.total_duration_ms}ms. "
            f"Workspace: {workspace.folder_url if workspace else 'N/A'}"
        )

        # Send completion notification
        if slack_notifier and config.notifications.slack.notify_on_complete:
            meta_ads_url = None
            if result.artifacts.get("meta_ads") and result.artifacts["meta_ads"].data_link:
                meta_ads_url = result.artifacts["meta_ads"].data_link

            google_ads_url = None
            if result.artifacts.get("google_ads") and result.artifacts["google_ads"].data_link:
                google_ads_url = result.artifacts["google_ads"].data_link

            slack_notifier.notify_pipeline_complete(
                client_name=result.client_name,
                success=True,
                duration_ms=result.total_duration_ms,
                workspace_url=workspace.folder_url if workspace else None,
                ads_manager_url=meta_ads_url,
                google_ads_url=google_ads_url,
            )

        return result

    except Exception as e:
        # Unexpected error
        logger.error(f"Pipeline failed unexpectedly: {e}", exc_info=True)
        result.errors.append(f"Unexpected error: {e}")
        result.total_duration_ms = int((time.time() - start_time) * 1000)

        _finish_store_run(store, run_id, result)

        # Send failure notification
        if slack_notifier and config.notifications.slack.notify_on_fail:
            slack_notifier.notify_pipeline_complete(
                client_name=result.client_name,
                success=False,
                duration_ms=result.total_duration_ms,
            )

        return result

    finally:
        if store:
            try:
                store.close()
            except Exception:
                pass


def _mark_remaining_skipped(artifacts: dict, from_step: str):
    """Mark all artifacts from a given step onwards as skipped."""
    steps = ["brief", "strategy", "page_spec", "campaigns", "landing_page", "vercel_deployment", "meta_ads", "google_ads"]
    start_marking = False
    for step in steps:
        if step == from_step:
            start_marking = True
        if start_marking and artifacts.get(step) and artifacts[step].status == "pending":
            artifacts[step].status = "skipped"
