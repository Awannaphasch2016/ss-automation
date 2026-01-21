"""
Auto3 Copy Generator: Client Brief → Copy & Messaging Package

Generates marketing copy from structured client brief:
1. Messaging foundation (hooks, value stack, objection handling)
2. Landing page copy (section-based)
3. Ad copy packages (Meta, Google)

Triggers:
    - BRIEF_EXTRACTED event from Auto2

Outputs:
    - messaging_foundation.json
    - landing_page_copy.json
    - ad_copy_meta.json
    - ad_copy_google.json
    - Event: COPY_PACKAGE_READY (for Auto4)
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Prompts
# =============================================================================

MESSAGING_FOUNDATION_PROMPT = """You are an expert direct response copywriter creating a messaging foundation from a client brief.

## Input: Client Brief
{brief_json}

## Your Task
Create a messaging foundation that will drive all marketing copy. This is the strategic layer that ensures consistency.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "core_hook": {{
    "headline": "string - the main attention-grabbing statement",
    "subheadline": "string - supporting statement that adds context",
    "unique_mechanism": "string - what makes this offer different"
  }},
  "value_stack": [
    {{
      "benefit": "string - what they get",
      "proof": "string - why they should believe it",
      "emotion": "string - how it makes them feel"
    }}
  ],
  "objection_handling": [
    {{
      "objection": "string - common concern",
      "response": "string - how to address it",
      "proof_point": "string - evidence that overcomes it"
    }}
  ],
  "proof_angles": [
    {{
      "type": "string - testimonial|statistic|case_study|credential|guarantee",
      "content": "string - the specific proof",
      "usage_context": "string - where/when to use this"
    }}
  ],
  "voice_guidelines": {{
    "tone": "string - overall tone description",
    "power_words": ["array of words to use frequently"],
    "forbidden_words": ["array of words to avoid"],
    "sentence_style": "string - short/long/mixed, active/passive"
  }}
}}

## Guidelines
- Make the hook specific and benefit-driven, not generic
- Value stack should have 3-5 items, ordered by impact
- Address the top 3 objections from the brief
- Include at least 3 proof angles from different types
- Voice guidelines should match the tone section from the brief
"""

LANDING_PAGE_COPY_PROMPT = """You are an expert landing page copywriter creating conversion-optimized copy.

## Input: Client Brief
{brief_json}

## Input: Messaging Foundation
{messaging_json}

## Your Task
Create landing page copy following a proven psychological structure. Each section should flow naturally into the next.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "hero": {{
    "headline": "string - main headline (max 10 words)",
    "subheadline": "string - supporting text (max 25 words)",
    "cta_text": "string - button text",
    "cta_subtext": "string - text below button (optional)"
  }},
  "problem": {{
    "headline": "string - section headline",
    "pain_points": [
      {{
        "title": "string - pain point title",
        "description": "string - elaboration on the pain"
      }}
    ],
    "agitation": "string - paragraph that amplifies the problem"
  }},
  "solution": {{
    "headline": "string - section headline",
    "intro": "string - transition from problem to solution",
    "benefits": [
      {{
        "title": "string - benefit headline",
        "description": "string - benefit explanation",
        "icon_suggestion": "string - icon name like 'clock', 'shield', 'chart'"
      }}
    ]
  }},
  "proof": {{
    "headline": "string - section headline",
    "testimonials": [
      {{
        "quote": "string - testimonial text",
        "name": "string - person name",
        "title": "string - job title or company",
        "result": "string - specific result achieved (optional)"
      }}
    ],
    "stats": [
      {{
        "number": "string - the statistic",
        "label": "string - what the stat represents"
      }}
    ],
    "logos_text": "string - text above logo bar (e.g., 'Trusted by')"
  }},
  "how_it_works": {{
    "headline": "string - section headline",
    "steps": [
      {{
        "number": "string - step number",
        "title": "string - step title",
        "description": "string - step description"
      }}
    ]
  }},
  "offer": {{
    "headline": "string - section headline",
    "description": "string - what they get",
    "inclusions": ["array of what's included"],
    "guarantee": "string - risk reversal statement",
    "cta_text": "string - button text",
    "urgency": "string - urgency/scarcity element (optional)"
  }},
  "faq": {{
    "headline": "string - section headline",
    "questions": [
      {{
        "question": "string - the question",
        "answer": "string - the answer"
      }}
    ]
  }},
  "final_cta": {{
    "headline": "string - closing headline",
    "subheadline": "string - final push",
    "cta_text": "string - button text"
  }}
}}

## Guidelines
- Hero headline must be benefit-driven and specific
- Problem section should create emotional resonance
- Solution should directly address each pain point
- Include 2-3 testimonials if proof points available
- FAQ should handle remaining objections
- All CTAs should be action-oriented
"""

AD_COPY_META_PROMPT = """You are an expert Meta (Facebook/Instagram) ad copywriter.

## Input: Client Brief
{brief_json}

## Input: Messaging Foundation
{messaging_json}

## Your Task
Create a Meta ad copy package with multiple variations for testing.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "primary_text_variations": [
    {{
      "id": "pt_1",
      "style": "string - story|problem_solution|social_proof|direct",
      "text": "string - primary text (125 chars visible, max 500)",
      "hook_type": "string - question|statement|statistic|story"
    }}
  ],
  "headlines": [
    {{
      "id": "h_1",
      "text": "string - headline (max 40 chars)",
      "angle": "string - benefit|curiosity|urgency|social_proof"
    }}
  ],
  "descriptions": [
    {{
      "id": "d_1",
      "text": "string - description (max 30 chars)"
    }}
  ],
  "recommended_combinations": [
    {{
      "name": "string - combination name",
      "primary_text": "pt_X",
      "headline": "h_X",
      "description": "d_X",
      "rationale": "string - why this combination works"
    }}
  ],
  "creative_directions": [
    {{
      "type": "string - static_image|carousel|video",
      "concept": "string - creative concept description",
      "copy_overlay": "string - text to overlay on creative (optional)"
    }}
  ]
}}

## Guidelines
- Create 3-5 primary text variations with different hooks
- Create 5-7 headlines testing different angles
- Create 3-4 descriptions
- Recommend 3 strong combinations
- Primary text first line is crucial (hook)
- Use emojis sparingly if appropriate for brand
"""

AD_COPY_GOOGLE_PROMPT = """You are an expert Google Search ad copywriter.

## Input: Client Brief
{brief_json}

## Input: Messaging Foundation
{messaging_json}

## Your Task
Create a Google Search ad copy package optimized for the responsive search ad format.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "headlines": [
    {{
      "id": "h_1",
      "text": "string - headline (max 30 chars)",
      "type": "string - brand|benefit|feature|cta|keyword"
    }}
  ],
  "descriptions": [
    {{
      "id": "d_1",
      "text": "string - description (max 90 chars)",
      "focus": "string - benefit|feature|proof|cta"
    }}
  ],
  "pinning_recommendations": {{
    "headline_1": ["h_X", "h_Y"],
    "headline_2": ["h_X", "h_Y"],
    "description_1": ["d_X", "d_Y"]
  }},
  "keyword_themes": [
    {{
      "theme": "string - keyword theme name",
      "sample_keywords": ["array of sample keywords"],
      "recommended_headlines": ["h_X", "h_Y"]
    }}
  ],
  "ad_extensions": {{
    "sitelinks": [
      {{
        "title": "string - sitelink title (max 25 chars)",
        "description": "string - sitelink description (max 35 chars)"
      }}
    ],
    "callouts": ["array of callout texts (max 25 chars each)"],
    "structured_snippets": {{
      "header": "string - snippet header",
      "values": ["array of values"]
    }}
  }}
}}

## Guidelines
- Create 15 headlines (Google allows up to 15)
- Create 4 descriptions (Google allows up to 4)
- Headlines should include: brand, benefits, features, CTAs, keywords
- At least 3 headlines should include likely search keywords
- Descriptions should be benefit-focused with clear CTAs
- Include relevant ad extensions
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class CopyPackage:
    """Complete copy package from Auto3."""

    client_name: str
    messaging_foundation: dict
    landing_page_copy: dict
    ad_copy_meta: dict
    ad_copy_google: dict
    model: str = ""
    total_tokens: int = 0


@dataclass
class Auto3Result:
    """Result of Auto3 pipeline execution."""

    client_name: str
    copy_package: CopyPackage
    drive_folder_url: Optional[str] = None
    review_task_id: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if all copy components generated."""
        return all([
            self.copy_package.messaging_foundation,
            self.copy_package.landing_page_copy,
            self.copy_package.ad_copy_meta,
            self.copy_package.ad_copy_google,
        ])


# =============================================================================
# Copy Generator
# =============================================================================

class CopyGenerator:
    """Generate marketing copy from client brief using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 4000
    TEMPERATURE = 0.7  # Slightly creative for copy

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.model = model or OPENROUTER_MODEL

        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY required")

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ss-automation",
            "X-Title": "Copy Generator",
        }

    def _call_llm(self, prompt: str, system: str = None) -> tuple[dict, int]:
        """Call LLM and return parsed JSON + token count."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = requests.post(
            self.OPENROUTER_API_URL,
            headers=self._headers,
            json={
                "model": self.model,
                "max_tokens": self.MAX_TOKENS,
                "temperature": self.TEMPERATURE,
                "messages": messages,
            },
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)

        # Parse JSON
        parsed = self._parse_json(content)
        return parsed, tokens

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response."""
        content = content.strip()

        # Strip markdown code blocks
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        # Find JSON bounds
        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            content = content[start:end]

        return json.loads(content)

    def generate_messaging_foundation(self, brief: dict) -> tuple[dict, int]:
        """Generate messaging foundation from brief."""
        logger.info("Generating messaging foundation...")
        prompt = MESSAGING_FOUNDATION_PROMPT.format(brief_json=json.dumps(brief, indent=2))
        return self._call_llm(prompt, "You are an expert copywriter. Output ONLY valid JSON.")

    def generate_landing_page_copy(self, brief: dict, messaging: dict) -> tuple[dict, int]:
        """Generate landing page copy."""
        logger.info("Generating landing page copy...")
        prompt = LANDING_PAGE_COPY_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            messaging_json=json.dumps(messaging, indent=2),
        )
        return self._call_llm(prompt, "You are an expert landing page copywriter. Output ONLY valid JSON.")

    def generate_ad_copy_meta(self, brief: dict, messaging: dict) -> tuple[dict, int]:
        """Generate Meta ad copy package."""
        logger.info("Generating Meta ad copy...")
        prompt = AD_COPY_META_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            messaging_json=json.dumps(messaging, indent=2),
        )
        return self._call_llm(prompt, "You are an expert Meta ads copywriter. Output ONLY valid JSON.")

    def generate_ad_copy_google(self, brief: dict, messaging: dict) -> tuple[dict, int]:
        """Generate Google ad copy package."""
        logger.info("Generating Google ad copy...")
        prompt = AD_COPY_GOOGLE_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            messaging_json=json.dumps(messaging, indent=2),
        )
        return self._call_llm(prompt, "You are an expert Google Ads copywriter. Output ONLY valid JSON.")

    def generate_full_package(self, client_name: str, brief: dict) -> CopyPackage:
        """Generate complete copy package from brief."""
        logger.info(f"Generating full copy package for {client_name}")
        total_tokens = 0

        # Step 1: Messaging foundation
        messaging, tokens = self.generate_messaging_foundation(brief)
        total_tokens += tokens

        # Step 2: Landing page copy (depends on messaging)
        landing_page, tokens = self.generate_landing_page_copy(brief, messaging)
        total_tokens += tokens

        # Step 3: Ad copy (can run in parallel conceptually, but sequential for simplicity)
        ad_meta, tokens = self.generate_ad_copy_meta(brief, messaging)
        total_tokens += tokens

        ad_google, tokens = self.generate_ad_copy_google(brief, messaging)
        total_tokens += tokens

        logger.info(f"Copy package complete: {total_tokens} total tokens")

        return CopyPackage(
            client_name=client_name,
            messaging_foundation=messaging,
            landing_page_copy=landing_page,
            ad_copy_meta=ad_meta,
            ad_copy_google=ad_google,
            model=self.model,
            total_tokens=total_tokens,
        )


# =============================================================================
# Auto3 Orchestrator
# =============================================================================

def run_auto3(
    client_name: str,
    brief: dict,
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
) -> Auto3Result:
    """
    Execute Auto3 pipeline: Brief → Copy Package.

    Args:
        client_name: Client name for file naming
        brief: Structured client brief from Auto2
        drive_folder_id: Optional Drive folder to save copy
        clickup_list_id: Optional ClickUp list for review task
        save_local: Save copy locally (default True)

    Returns:
        Auto3Result with copy package and metadata
    """
    logger.info(f"Starting Auto3 pipeline for {client_name}")

    # Generate copy package
    generator = CopyGenerator()
    copy_package = generator.generate_full_package(client_name, brief)

    result = Auto3Result(
        client_name=client_name,
        copy_package=copy_package,
    )

    # Save locally
    if save_local:
        _save_copy_local(client_name, copy_package)

    # Save to Drive
    if drive_folder_id:
        try:
            folder_url = _save_copy_to_drive(drive_folder_id, client_name, copy_package)
            result.drive_folder_url = folder_url
        except Exception as e:
            logger.error(f"Failed to save to Drive: {e}")

    # Create review task
    if clickup_list_id:
        try:
            task_id = _create_review_task(clickup_list_id, client_name)
            result.review_task_id = task_id
        except Exception as e:
            logger.error(f"Failed to create review task: {e}")

    logger.info(f"Auto3 complete for {client_name}")
    return result


def _save_copy_local(client_name: str, package: CopyPackage):
    """Save copy package to local output directory."""
    from pathlib import Path
    from src.config import PROJECT_ROOT

    output_dir = PROJECT_ROOT / "output" / "copy"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    # Save each component
    files = {
        f"{safe_name}_messaging.json": package.messaging_foundation,
        f"{safe_name}_landing_page.json": package.landing_page_copy,
        f"{safe_name}_ad_meta.json": package.ad_copy_meta,
        f"{safe_name}_ad_google.json": package.ad_copy_google,
    }

    for filename, content in files.items():
        path = output_dir / filename
        with open(path, "w") as f:
            json.dump(content, f, indent=2)
        logger.info(f"Saved: {path}")


def _save_copy_to_drive(folder_id: str, client_name: str, package: CopyPackage) -> str:
    """Save copy package to Google Drive."""
    from src.drive.drive_client import GoogleDriveClient

    client = GoogleDriveClient()

    # Find or create copy subfolder (02. Copy & Concepts)
    subfolders = client.list_folder_contents(folder_id, file_type="folder")
    copy_folder_id = None
    for folder in subfolders:
        if "copy" in folder["name"].lower():
            copy_folder_id = folder["id"]
            break

    target_folder = copy_folder_id or folder_id

    # Upload files
    files = {
        "messaging_foundation.json": package.messaging_foundation,
        "landing_page_copy.json": package.landing_page_copy,
        "ad_copy_meta.json": package.ad_copy_meta,
        "ad_copy_google.json": package.ad_copy_google,
    }

    for filename, content in files.items():
        client.create_file(
            name=filename,
            content=json.dumps(content, indent=2),
            mime_type="application/json",
            parent_folder_id=target_folder,
        )

    return f"https://drive.google.com/drive/folders/{target_folder}"


def _create_review_task(list_id: str, client_name: str) -> str:
    """Create copy review task in ClickUp."""
    from src.pm.clickup_client import ClickUpClient

    client = ClickUpClient()

    description = f"""**Copy Package Ready for Review**

The following copy has been generated for {client_name}:

- [ ] Messaging Foundation - review hooks, value stack, objection handling
- [ ] Landing Page Copy - review all sections for accuracy and tone
- [ ] Meta Ad Copy - review primary text, headlines, descriptions
- [ ] Google Ad Copy - review headlines, descriptions, extensions

**Review Checklist:**
1. Does the copy match the client brief?
2. Is the tone consistent with brand guidelines?
3. Are all claims accurate and provable?
4. Are CTAs clear and compelling?

Mark complete when copy is approved for design phase.
"""

    task = client.create_task(
        list_id=list_id,
        name=f"Copy Review - {client_name}",
        description=description,
    )

    return task.task_id


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class CopyPackageReadyEvent:
    """Event emitted when Auto3 completes."""

    event_type: str = "COPY_PACKAGE_READY"
    client_name: str = ""
    drive_folder_url: str = ""
    has_landing_page: bool = False
    has_ad_copy: bool = False


def emit_copy_package_ready(result: Auto3Result) -> bool:
    """Emit COPY_PACKAGE_READY event."""
    event = CopyPackageReadyEvent(
        client_name=result.client_name,
        drive_folder_url=result.drive_folder_url or "",
        has_landing_page=bool(result.copy_package.landing_page_copy),
        has_ad_copy=bool(result.copy_package.ad_copy_meta),
    )

    logger.info(f"EVENT: {event.event_type}")
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Landing Page: {event.has_landing_page}")
    logger.info(f"  Ad Copy: {event.has_ad_copy}")

    return True
