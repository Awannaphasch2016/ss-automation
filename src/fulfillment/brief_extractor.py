"""
Client Brief Extractor

Extracts structured client briefs from onboarding call transcripts using LLM.
Part of Auto2: Onboarding Call → Structured Client Brief
"""

import json
import logging
from dataclasses import dataclass, field

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL
from src.fulfillment.prompts import BRIEF_EXTRACTION_PROMPT
from src.fulfillment.schemas import FOLLOWUP_QUESTION_TEMPLATES, REQUIRED_BRIEF_FIELDS

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of brief extraction from transcript."""

    brief: dict
    model: str
    input_tokens: int
    output_tokens: int
    missing_fields: list[str] = field(default_factory=list)
    inferred_fields: list[str] = field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        """Check if all required fields are present."""
        return len(self.missing_fields) == 0

    @property
    def completeness_score(self) -> float:
        """Calculate completeness as percentage of required fields present."""
        total = len(REQUIRED_BRIEF_FIELDS)
        missing = len(self.missing_fields)
        return (total - missing) / total if total > 0 else 1.0


class BriefExtractor:
    """
    Extract structured client brief from call transcript using LLM.

    Usage:
        extractor = BriefExtractor()

        # Extract from transcript
        result = extractor.extract(transcript_text)

        # Check completeness
        if not result.is_complete:
            questions = generate_followup_questions(result.missing_fields)
            # Send follow-up email with questions

        # Use brief for downstream automation
        brief = result.brief
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 4000  # Brief can be detailed
    TEMPERATURE = 0.1  # Low temperature for consistent extraction

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.model = model or OPENROUTER_MODEL

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required. "
                "Set it in environment or pass to constructor."
            )

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ss-automation",
            "X-Title": "Client Brief Extractor",
        }

    def extract(self, transcript: str) -> ExtractionResult:
        """
        Extract structured brief from transcript.

        Args:
            transcript: Raw call transcript text

        Returns:
            ExtractionResult with parsed brief and metadata
        """
        logger.info(f"Extracting brief from transcript ({len(transcript)} chars)")

        # Build prompt
        prompt = BRIEF_EXTRACTION_PROMPT.format(transcript=transcript)

        # Call LLM
        response = requests.post(
            self.OPENROUTER_API_URL,
            headers=self._headers,
            json={
                "model": self.model,
                "max_tokens": self.MAX_TOKENS,
                "temperature": self.TEMPERATURE,
                "messages": [
                    {
                        "role": "system",
                        "content": "You extract structured data from transcripts. Output ONLY valid JSON, no markdown.",
                    },
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()

        # Parse response
        content = data["choices"][0]["message"]["content"]
        brief = self._parse_json(content)

        # Validate and identify gaps
        missing = self._find_missing_fields(brief)
        inferred = self._find_inferred_fields(brief)

        logger.info(f"Brief extracted: {len(missing)} missing, {len(inferred)} inferred")

        return ExtractionResult(
            brief=brief,
            model=data.get("model", self.model),
            input_tokens=data.get("usage", {}).get("prompt_tokens", 0),
            output_tokens=data.get("usage", {}).get("completion_tokens", 0),
            missing_fields=missing,
            inferred_fields=inferred,
        )

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response, handling common issues."""
        content = content.strip()

        # Strip markdown code blocks if present
        if content.startswith("```"):
            lines = content.split("\n")
            # Remove first line (```json) and last line (```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        # Try to find JSON object bounds
        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            content = content[start:end]

        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            logger.error(f"Content (first 500 chars): {content[:500]}")
            raise ValueError(f"LLM returned invalid JSON: {e}")

    def _find_missing_fields(self, brief: dict) -> list[str]:
        """Find required fields that are null or empty."""
        missing = []

        for path in REQUIRED_BRIEF_FIELDS:
            value = self._get_nested(brief, path)
            if value is None or value == "" or value == []:
                missing.append(path)

        return missing

    def _find_inferred_fields(self, brief: dict) -> list[str]:
        """Find fields marked as [inferred]."""
        inferred = []
        self._scan_for_inferred(brief, "", inferred)
        return inferred

    def _scan_for_inferred(self, obj, path: str, inferred: list):
        """Recursively scan for [inferred] markers."""
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_path = f"{path}.{key}" if path else key
                self._scan_for_inferred(value, new_path, inferred)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                self._scan_for_inferred(item, f"{path}[{i}]", inferred)
        elif isinstance(obj, str) and "[inferred]" in obj.lower():
            inferred.append(path)

    def _get_nested(self, obj: dict, path: str):
        """Get nested value by dot-notation path."""
        for key in path.split("."):
            if isinstance(obj, dict):
                obj = obj.get(key)
            else:
                return None
        return obj

    def health_check(self) -> bool:
        """
        Verify API connectivity.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.model,
                    "max_tokens": 10,
                    "messages": [{"role": "user", "content": "Hi"}],
                },
                timeout=30,
            )
            response.raise_for_status()
            logger.info("BriefExtractor health check passed")
            return True
        except Exception as e:
            logger.error(f"BriefExtractor health check failed: {e}")
            return False


def generate_followup_questions(missing_fields: list[str]) -> list[str]:
    """
    Generate specific questions to fill gaps in brief.

    Args:
        missing_fields: List of field paths that are missing

    Returns:
        List of targeted questions to ask the client
    """
    questions = []

    for field in missing_fields:
        if field in FOLLOWUP_QUESTION_TEMPLATES:
            questions.append(FOLLOWUP_QUESTION_TEMPLATES[field])
        else:
            # Generic question for unmapped fields
            field_name = field.split(".")[-1].replace("_", " ")
            questions.append(f"Could you tell me more about your {field_name}?")

    return questions
