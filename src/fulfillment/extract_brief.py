"""
WF-01: LLM-Based Client Brief Extraction

Step 1 of WF-07 End-to-End Demo Pipeline.
Transforms raw 30-minute interview transcript into structured client brief.

Input: Raw text transcript
Output: Structured brief compatible with:
  - Step 2 FastAPI endpoint (flat fields)
  - Agency-copywriting skill (extended fields)

Follows Principle #1 (Defensive Programming): Fail fast if credentials missing.
No mock mode - configure OPENROUTER_API_KEY in Doppler.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# Prompt Template
# =============================================================================

BRIEF_EXTRACTION_PROMPT = """You are an expert marketing strategist extracting structured client briefs from interview transcripts.

## Input: Interview Transcript
{transcript}

## Your Task
Extract a comprehensive client brief from the interview. Look for:
- Business information (name, industry, size, years in business)
- Target audience details (who they serve, demographics, psychographics)
- Pain points their customers face
- Outcomes/results they deliver
- Proof points (testimonials, case studies, metrics)
- Their unique mechanism/approach
- Their offer structure
- What differentiates them from competitors

## Output Format
Return ONLY valid JSON matching this EXACT schema:

{{
  "client_name": "string - business name",
  "client_brief": {{
    "business_name": "string - same as client_name",
    "industry": "string - primary industry",
    "core_promise": "string - main value proposition in one sentence",
    "primary_persona": "string - who they serve in one sentence",
    "pain_points": ["array of 3-5 customer pain points"],
    "proof_points": ["array of 3-5 credibility/trust elements"],
    "unique_mechanism": "string - what makes their approach different",

    "company": {{
      "name": "string",
      "industry": "string",
      "size": "string - employee count or business size",
      "years_in_business": number or null
    }},
    "target_audience": {{
      "primary_persona": "string - detailed description",
      "demographics": "string - age, income, location",
      "psychographics": "string - values, motivations, fears"
    }},
    "outcomes": {{
      "primary": {{
        "metric": "string - what they measure",
        "value": "string - typical result",
        "timeframe": "string - how long to achieve"
      }},
      "secondary": [
        {{"metric": "string", "value": "string"}}
      ]
    }},
    "proof": {{
      "clients_served": number or null,
      "years_experience": number or null,
      "average_result": "string or null",
      "case_studies": ["array of brief case study descriptions"],
      "testimonials": ["array of customer quotes if mentioned"]
    }},
    "mechanism": {{
      "name": "string - name of their process/system",
      "description": "string - how it works",
      "steps": ["array of process steps"]
    }},
    "offer": {{
      "name": "string - service/product name",
      "price_range": "string or null",
      "delivery": "string - how it's delivered",
      "included": ["array of what's included"]
    }},
    "differentiator": "string - key competitive advantage"
  }},
  "step": 1,
  "step_name": "Client Brief Extracted",
  "extraction_confidence": "high|medium|low",
  "missing_fields": ["array of fields that couldn't be extracted"]
}}

## Extraction Guidelines

1. **If information is not in the transcript**: Use null for numbers, empty arrays for lists, "Not mentioned" for required strings
2. **Pain points**: Look for complaints, frustrations, problems the client's customers have
3. **Proof points**: Look for numbers, testimonials, case studies, years of experience
4. **Core promise**: Distill the main benefit into a single compelling sentence
5. **Mechanism**: Look for how they do things differently (their process, system, approach)
6. **Be specific**: Use exact numbers and quotes when available
7. **extraction_confidence**: "high" if most fields found, "medium" if half, "low" if sparse
8. **missing_fields**: List any fields you couldn't extract from the transcript
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class BriefExtractionResult:
    """Result of brief extraction from transcript."""

    client_name: str
    client_brief: dict
    step: int = 1
    step_name: str = "Client Brief Extracted"
    extraction_confidence: str = "medium"
    missing_fields: list = field(default_factory=list)
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "client_name": self.client_name,
            "client_brief": self.client_brief,
            "step": self.step,
            "step_name": self.step_name,
            "extraction_confidence": self.extraction_confidence,
            "missing_fields": self.missing_fields,
        }


# =============================================================================
# Core Extraction Function
# =============================================================================

def extract_brief_from_transcript(
    transcript: str,
    client_name_hint: Optional[str] = None,
) -> BriefExtractionResult:
    """
    Extract structured client brief from interview transcript using LLM.

    Args:
        transcript: Raw text transcript of client interview
        client_name_hint: Optional hint for client name if known

    Returns:
        BriefExtractionResult with structured brief

    Raises:
        RuntimeError: If OPENROUTER_API_KEY not configured (fail fast)
        ValueError: If LLM returns invalid JSON
        RuntimeError: If LLM API call fails
    """
    # Fail fast: validate credentials at call time (Principle #1)
    if not OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY not configured. "
            "Set it in Doppler: `doppler secrets set OPENROUTER_API_KEY`"
        )

    logger.info(f"Extracting brief from transcript ({len(transcript)} chars)")

    # Build prompt
    prompt = BRIEF_EXTRACTION_PROMPT.format(transcript=transcript)

    # Call LLM
    response = _call_openrouter(prompt)

    # Parse JSON from response
    content = response["choices"][0]["message"]["content"]
    result = _parse_json(content)

    # Validate required fields
    if "client_name" not in result or "client_brief" not in result:
        raise ValueError("Missing required fields in LLM response")

    return BriefExtractionResult(
        client_name=result["client_name"],
        client_brief=result["client_brief"],
        extraction_confidence=result.get("extraction_confidence", "medium"),
        missing_fields=result.get("missing_fields", []),
        model=response.get("model", OPENROUTER_MODEL),
        input_tokens=response.get("usage", {}).get("prompt_tokens", 0),
        output_tokens=response.get("usage", {}).get("completion_tokens", 0),
    )


# =============================================================================
# Helper Functions
# =============================================================================

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"


def _call_openrouter(prompt: str) -> dict:
    """Call OpenRouter API for chat completion."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/ss-automation",
        "X-Title": "WF-01 Brief Extraction",
    }

    try:
        response = requests.post(
            OPENROUTER_API_URL,
            headers=headers,
            json={
                "model": OPENROUTER_MODEL,
                "max_tokens": 4000,
                "temperature": 0.3,  # Low temp for structured extraction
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
        return response.json()
    except requests.RequestException as e:
        logger.error(f"OpenRouter API call failed: {e}")
        raise RuntimeError(f"LLM API call failed: {e}")


def _parse_json(content: str) -> dict:
    """Parse JSON from LLM response, handling common issues."""
    content = content.strip()

    # Strip markdown code blocks if present
    if content.startswith("```"):
        lines = content.split("\n")
        # Remove first line (```json) and last line (```)
        lines = [line for line in lines if not line.strip().startswith("```")]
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
