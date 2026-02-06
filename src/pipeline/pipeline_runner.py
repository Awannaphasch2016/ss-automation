"""
Full Pipeline Runner

Orchestrates all 7 fulfillment steps in sequence with:
- Google Drive workspace creation
- Google Sheets progress tracking
- Error handling with Log & Stop semantics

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
        +-> Return PipelineResult

Usage:
    from src.pipeline.pipeline_runner import run_full_pipeline

    result = await run_full_pipeline(
        transcript="Interview transcript...",
        config_overrides={"skip_meta_ads": True},
    )
    print(result.workspace.folder_url)
    print(result.workspace.tracker_url)
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from src.fulfillment_config import FulfillmentConfig, load_config, get_config_summary

logger = logging.getLogger(__name__)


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
        }


# =============================================================================
# Pipeline Runner
# =============================================================================


async def run_full_pipeline(
    transcript: str,
    client_name_hint: Optional[str] = None,
    workspace_folder_id: Optional[str] = None,
    config_overrides: Optional[dict] = None,
) -> PipelineResult:
    """
    Run all 7 pipeline steps with Google Drive workspace and Sheets tracking.

    Creates:
    1. Client workspace folder in Drive (template from config)
    2. Progress tracker spreadsheet in Reports folder
    3. Runs all fulfillment steps, logging progress to tracker

    Args:
        transcript: Raw interview transcript text
        client_name_hint: Optional hint for client name
        workspace_folder_id: Optional existing workspace folder ID (skip creation)
        config_overrides: Optional request-time configuration overrides

    Returns:
        PipelineResult with workspace URLs and artifact statuses

    Error Handling:
        On any step failure: Log "Failed" to Sheets, stop pipeline, return partial results
    """
    start_time = time.time()

    # Load config with overrides
    config = load_config(overrides=config_overrides)
    logger.info(f"Pipeline config: {get_config_summary(config)}")

    # Initialize result with pending artifacts
    result = PipelineResult(
        success=False,
        client_name="Unknown",
        artifacts={
            "brief": ArtifactStatus(status="pending"),
            "strategy": ArtifactStatus(status="pending"),
            "page_spec": ArtifactStatus(status="pending"),
            "campaigns": ArtifactStatus(status="pending"),
            "landing_page": ArtifactStatus(status="pending"),
            "vercel_deployment": ArtifactStatus(status="pending"),
            "meta_ads": ArtifactStatus(status="pending" if not config.skip_meta_ads else "skipped"),
        },
    )

    # Track state across steps
    tracker_spreadsheet_id: Optional[str] = None
    client_name: Optional[str] = None
    client_brief: Optional[dict] = None
    strategy_package: Optional[dict] = None
    page_spec: Optional[dict] = None
    campaigns: Optional[dict] = None
    html_content: Optional[str] = None
    local_path: Optional[str] = None
    deployment_url: Optional[str] = None

    def log_to_tracker(step: str, status: str, details: str = "", data_link: str = "-"):
        """Log step progress to tracker spreadsheet."""
        if not tracker_spreadsheet_id:
            logger.info(f"[{step}] {status}: {details}")
            return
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

    try:
        # =================================================================
        # Step 0a: Create workspace folder in Google Drive
        # =================================================================
        from src.drive.drive_client import create_drive_client
        from src.drive.sheets_client import create_sheets_client

        drive_client = create_drive_client()
        sheets_client = create_sheets_client()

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

            result.artifacts["brief"] = ArtifactStatus(
                status="completed",
                duration_ms=int((time.time() - step_start) * 1000),
            )
            logger.info(f"Step 1 complete: {client_name}")

        except Exception as e:
            logger.error(f"Step 1 failed: {e}")
            result.artifacts["brief"] = ArtifactStatus(status="failed", error=str(e))
            result.failed_at_step = 1
            result.errors.append(f"Step 1 (Extract Brief) failed: {e}")
            _mark_remaining_skipped(result.artifacts, "strategy")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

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

            result.artifacts["strategy"] = ArtifactStatus(
                status="completed",
                duration_ms=int((time.time() - step_start) * 1000),
            )
            log_to_tracker("Step 2: Generate Strategy", "Completed", "Strategy package generated")
            logger.info("Step 2 complete")

        except Exception as e:
            logger.error(f"Step 2 failed: {e}")
            result.artifacts["strategy"] = ArtifactStatus(status="failed", error=str(e))
            result.failed_at_step = 2
            result.errors.append(f"Step 2 (Generate Strategy) failed: {e}")
            log_to_tracker("Step 2: Generate Strategy", "Failed", str(e))
            _mark_remaining_skipped(result.artifacts, "page_spec")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

        # =================================================================
        # Step 3: Create Page Spec
        # =================================================================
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

            sections_count = len(page_spec.get("sections", []))
            result.artifacts["page_spec"] = ArtifactStatus(
                status="completed",
                duration_ms=int((time.time() - step_start) * 1000),
            )
            log_to_tracker("Step 3: Create Page Spec", "Completed", f"{sections_count} sections")
            logger.info(f"Step 3 complete: {sections_count} sections")

        except Exception as e:
            logger.error(f"Step 3 failed: {e}")
            result.artifacts["page_spec"] = ArtifactStatus(status="failed", error=str(e))
            result.failed_at_step = 3
            result.errors.append(f"Step 3 (Create Page Spec) failed: {e}")
            log_to_tracker("Step 3: Create Page Spec", "Failed", str(e))
            _mark_remaining_skipped(result.artifacts, "campaigns")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

        # =================================================================
        # Step 4: Create Campaigns
        # =================================================================
        step_start = time.time()
        logger.info("Step 4: Creating campaign structures...")
        log_to_tracker("Step 4: Create Campaigns", "In Progress", "Generating campaign structures...")

        from src.fulfillment.create_campaigns import create_campaigns

        try:
            campaign_result = create_campaigns(
                client_name=client_name,
                strategy_package=strategy_package,
                save_local=True,
            )
            campaigns = {
                "meta_campaigns": campaign_result.campaigns.meta_campaigns,
                "google_campaigns": campaign_result.campaigns.google_campaigns,
                "tracking": campaign_result.campaigns.tracking_checklist,
            }

            result.artifacts["campaigns"] = ArtifactStatus(
                status="completed",
                duration_ms=int((time.time() - step_start) * 1000),
            )
            log_to_tracker("Step 4: Create Campaigns", "Completed", "Meta + Google campaigns")
            logger.info("Step 4 complete")

        except Exception as e:
            logger.error(f"Step 4 failed: {e}")
            result.artifacts["campaigns"] = ArtifactStatus(status="failed", error=str(e))
            result.failed_at_step = 4
            result.errors.append(f"Step 4 (Create Campaigns) failed: {e}")
            log_to_tracker("Step 4: Create Campaigns", "Failed", str(e))
            _mark_remaining_skipped(result.artifacts, "landing_page")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

        # =================================================================
        # Step 5: Generate Landing HTML
        # =================================================================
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

            html_size = len(html_content)
            result.artifacts["landing_page"] = ArtifactStatus(
                status="completed",
                data_link=local_path,
                duration_ms=int((time.time() - step_start) * 1000),
            )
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
            log_to_tracker("Step 5: Generate Landing", "Failed", str(e))
            _mark_remaining_skipped(result.artifacts, "vercel_deployment")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

        # =================================================================
        # Step 6: Deploy to Vercel
        # =================================================================
        step_start = time.time()
        logger.info("Step 6: Deploying to Vercel...")
        log_to_tracker("Step 6: Deploy Vercel", "In Progress", "Deploying to Vercel...")

        from src.platforms.vercel_client import VercelClient

        try:
            vercel_client = VercelClient()
            project_name = f"{config.landing_page.project_prefix}{client_name.lower().replace(' ', '-')}"

            deploy_result = vercel_client.deploy_html(
                project_name=project_name,
                html_content=html_content,
                production=True,
            )

            if deploy_result.success:
                deployment_url = deploy_result.url
                result.artifacts["vercel_deployment"] = ArtifactStatus(
                    status="completed",
                    data_link=deployment_url,
                    duration_ms=int((time.time() - step_start) * 1000),
                )
                log_to_tracker("Step 6: Deploy Vercel", "Completed", "Production", deployment_url)
                logger.info(f"Step 6 complete: {deployment_url}")
            else:
                raise Exception(deploy_result.error or "Deployment failed")

        except Exception as e:
            logger.error(f"Step 6 failed: {e}")
            result.artifacts["vercel_deployment"] = ArtifactStatus(status="failed", error=str(e))
            result.failed_at_step = 6
            result.errors.append(f"Step 6 (Deploy Vercel) failed: {e}")
            log_to_tracker("Step 6: Deploy Vercel", "Failed", str(e))
            _mark_remaining_skipped(result.artifacts, "meta_ads")
            result.total_duration_ms = int((time.time() - start_time) * 1000)
            return result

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

            from src.meta.ads_client import MetaAdsClient

            try:
                meta_client = MetaAdsClient()

                if not meta_client.is_configured():
                    logger.warning("Meta Ads not configured, skipping")
                    result.artifacts["meta_ads"] = ArtifactStatus(
                        status="skipped",
                        error="Meta Ads credentials not configured",
                    )
                    log_to_tracker("Step 7: Create Meta Ads", "Skipped", "Not configured")
                else:
                    # Build campaign data structure for Meta API
                    meta_campaign_data = {
                        "meta_ads": campaigns.get("meta_campaigns", {}),
                    }

                    ads_result = meta_client.create_campaign_bundle(
                        client_name=client_name,
                        landing_page_url=deployment_url,
                        campaign_data=meta_campaign_data,
                        copy_package=strategy_package,
                    )

                    if ads_result.get("success"):
                        ads_manager_url = ads_result.get("ads_manager_url", "")
                        ads_summary = ads_result.get("summary", {})
                        result.artifacts["meta_ads"] = ArtifactStatus(
                            status="completed",
                            data_link=ads_manager_url,
                            duration_ms=int((time.time() - step_start) * 1000),
                        )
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
                log_to_tracker("Step 7: Create Meta Ads", "Failed", str(e))
                # Don't return early - pipeline is complete except for this step

        # =================================================================
        # Pipeline Complete
        # =================================================================
        result.success = True
        result.total_duration_ms = int((time.time() - start_time) * 1000)

        logger.info(
            f"Pipeline complete for {client_name} in {result.total_duration_ms}ms. "
            f"Workspace: {workspace.folder_url if workspace else 'N/A'}"
        )

        return result

    except Exception as e:
        # Unexpected error
        logger.error(f"Pipeline failed unexpectedly: {e}", exc_info=True)
        result.errors.append(f"Unexpected error: {e}")
        result.total_duration_ms = int((time.time() - start_time) * 1000)
        return result


def _mark_remaining_skipped(artifacts: dict, from_step: str):
    """Mark all artifacts from a given step onwards as skipped."""
    steps = ["brief", "strategy", "page_spec", "campaigns", "landing_page", "vercel_deployment", "meta_ads"]
    start_marking = False
    for step in steps:
        if step == from_step:
            start_marking = True
        if start_marking and artifacts.get(step) and artifacts[step].status == "pending":
            artifacts[step].status = "skipped"
