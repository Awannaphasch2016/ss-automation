"""
Auto2 Orchestrator: Onboarding Call → Structured Client Brief

Coordinates the full Auto2 pipeline:
1. Transcribe recording (Groq Whisper)
2. Extract structured brief (OpenRouter LLM)
3. Validate completeness
4. Store brief to Google Drive (client folder)
5. Create follow-up task if brief is incomplete

Triggers:
    - Onboarding call completed (manual or calendar event)
    - Audio file uploaded to processing folder

Outputs:
    - client_brief.json saved to client's Drive folder
    - Follow-up task in ClickUp (if incomplete)
    - Event: BRIEF_EXTRACTED (for downstream Auto3)
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.config import TRANSCRIPTION_CONFIGURED
from src.fulfillment.brief_extractor import BriefExtractor, ExtractionResult, generate_followup_questions

logger = logging.getLogger(__name__)


@dataclass
class Auto2Result:
    """Result of Auto2 pipeline execution."""

    client_name: str
    transcript: str
    brief: dict
    completeness_score: float
    missing_fields: list[str]
    followup_questions: list[str]
    brief_file_url: Optional[str] = None
    followup_task_id: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if brief has all required information."""
        return len(self.missing_fields) == 0


def run_auto2(
    client_name: str,
    audio_path: Optional[str] = None,
    transcript: Optional[str] = None,
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
) -> Auto2Result:
    """
    Execute the Auto2 pipeline: Recording → Brief.

    Args:
        client_name: Name of the client (for context and file naming)
        audio_path: Path to audio recording (if transcription needed)
        transcript: Pre-transcribed text (skip transcription if provided)
        drive_folder_id: Google Drive folder ID to save brief (optional)
        clickup_list_id: ClickUp list ID for follow-up task (optional)
        save_local: Save brief to local file (default True)

    Returns:
        Auto2Result with all pipeline outputs

    Raises:
        ValueError: If neither audio_path nor transcript provided
    """
    logger.info(f"Starting Auto2 pipeline for {client_name}")

    # Step 1: Get transcript
    if transcript:
        logger.info("Using provided transcript")
    elif audio_path:
        if not TRANSCRIPTION_CONFIGURED:
            raise ValueError(
                "Transcription not configured. "
                "Set GROQ_API_KEY in Doppler to enable transcription."
            )
        logger.info(f"Transcribing: {audio_path}")
        transcript = _transcribe(audio_path, client_name)
    else:
        raise ValueError("Must provide either audio_path or transcript")

    logger.info(f"Transcript: {len(transcript)} characters")

    # Step 2: Extract brief
    logger.info("Extracting structured brief...")
    extractor = BriefExtractor()
    extraction = extractor.extract(transcript)

    # Step 3: Validate and generate follow-ups
    followup_questions = []
    if extraction.missing_fields:
        followup_questions = generate_followup_questions(extraction.missing_fields)
        logger.warning(
            f"Brief incomplete ({extraction.completeness_score:.0%}). "
            f"Missing: {extraction.missing_fields}"
        )
    else:
        logger.info("Brief is 100% complete")

    # Build result
    result = Auto2Result(
        client_name=client_name,
        transcript=transcript,
        brief=extraction.brief,
        completeness_score=extraction.completeness_score,
        missing_fields=extraction.missing_fields,
        followup_questions=followup_questions,
    )

    # Step 4: Save brief locally
    if save_local:
        local_path = _save_brief_local(client_name, extraction)
        logger.info(f"Brief saved locally: {local_path}")

    # Step 5: Save to Google Drive (optional)
    if drive_folder_id:
        try:
            file_url = _save_brief_to_drive(drive_folder_id, client_name, extraction)
            result.brief_file_url = file_url
            logger.info(f"Brief saved to Drive: {file_url}")
        except Exception as e:
            logger.error(f"Failed to save to Drive: {e}")

    # Step 6: Create follow-up task if incomplete (optional)
    if clickup_list_id and extraction.missing_fields:
        try:
            task_id = _create_followup_task(clickup_list_id, client_name, followup_questions)
            result.followup_task_id = task_id
            logger.info(f"Follow-up task created: {task_id}")
        except Exception as e:
            logger.error(f"Failed to create follow-up task: {e}")

    logger.info(f"Auto2 complete for {client_name}: {extraction.completeness_score:.0%} complete")
    return result


def _transcribe(audio_path: str, client_name: str) -> str:
    """Transcribe audio file."""
    from src.transcription.groq_whisper import transcribe_meeting_recording

    result = transcribe_meeting_recording(audio_path, client_name=client_name)
    return result.text


def _save_brief_local(client_name: str, extraction: ExtractionResult) -> Path:
    """Save brief to local output directory."""
    from src.config import PROJECT_ROOT

    # Create output directory
    output_dir = PROJECT_ROOT / "output" / "briefs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Sanitize client name for filename
    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    # Save brief JSON
    brief_path = output_dir / f"{safe_name}_brief.json"
    with open(brief_path, "w") as f:
        json.dump({
            "client_name": client_name,
            "brief": extraction.brief,
            "metadata": {
                "completeness_score": extraction.completeness_score,
                "missing_fields": extraction.missing_fields,
                "inferred_fields": extraction.inferred_fields,
                "model": extraction.model,
                "tokens": {
                    "input": extraction.input_tokens,
                    "output": extraction.output_tokens,
                },
            },
        }, f, indent=2)

    return brief_path


def _save_brief_to_drive(folder_id: str, client_name: str, extraction: ExtractionResult) -> str:
    """Save brief JSON to Google Drive folder."""
    from src.drive.drive_client import GoogleDriveClient

    client = GoogleDriveClient()

    # Create brief JSON content
    content = json.dumps({
        "client_name": client_name,
        "brief": extraction.brief,
        "metadata": {
            "completeness_score": extraction.completeness_score,
            "missing_fields": extraction.missing_fields,
            "inferred_fields": extraction.inferred_fields,
        },
    }, indent=2)

    # Find or create Brief folder in client folder
    # Look for "04. Brief" subfolder (per standard structure)
    subfolders = client.list_folder_contents(folder_id, file_type="folder")
    brief_folder_id = None
    for folder in subfolders:
        if "brief" in folder["name"].lower():
            brief_folder_id = folder["id"]
            break

    # If no brief folder, save to root client folder
    target_folder = brief_folder_id or folder_id

    # Upload file
    file_id = client.create_file(
        name=f"{client_name}_brief.json",
        content=content,
        mime_type="application/json",
        parent_folder_id=target_folder,
    )

    return f"https://drive.google.com/file/d/{file_id}/view"


def _create_followup_task(list_id: str, client_name: str, questions: list[str]) -> str:
    """Create ClickUp task for follow-up questions."""
    from src.pm.clickup_client import ClickUpClient

    client = ClickUpClient()

    description = f"""**Missing Information from Onboarding Call**

The following information was not captured during the onboarding call with {client_name}.
Please follow up with the client to gather this information.

**Questions to Ask:**
"""
    for q in questions:
        description += f"\n- [ ] {q}"

    description += """

**Instructions:**
1. Send follow-up email or schedule quick call
2. Update the client brief with answers
3. Mark this task complete when done
"""

    task = client.create_task(
        list_id=list_id,
        name=f"Follow-up Questions - {client_name}",
        description=description,
    )

    return task.task_id


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class BriefExtractedEvent:
    """
    Event emitted when Auto2 completes brief extraction.

    Downstream automations listen for this event:
    - Auto3: Brief → Copy & Messaging Package
    """
    event_type: str = "BRIEF_EXTRACTED"
    client_name: str = ""
    brief_file_url: str = ""
    completeness_score: float = 0.0
    is_complete: bool = False
    drive_folder_id: str = ""


def emit_brief_extracted(result: Auto2Result, drive_folder_id: str = "") -> bool:
    """
    Emit BRIEF_EXTRACTED event.

    In production, this would send to a webhook or message queue.
    For now, logs the event for manual verification.
    """
    event = BriefExtractedEvent(
        client_name=result.client_name,
        brief_file_url=result.brief_file_url or "",
        completeness_score=result.completeness_score,
        is_complete=result.is_complete,
        drive_folder_id=drive_folder_id,
    )

    logger.info(f"EVENT: {event.event_type}")
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Complete: {event.is_complete} ({event.completeness_score:.0%})")
    logger.info(f"  Brief URL: {event.brief_file_url}")

    # TODO: In production, publish to webhook/queue
    return True
