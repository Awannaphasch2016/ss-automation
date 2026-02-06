"""
Page Spec Creator: Strategy Package → Page Specification JSON

Creates detailed page specification from strategy_package:
1. Uses design_direction from strategy (colors, typography, spacing)
2. Uses landing_page_copy from strategy (section content)
3. Generates 14-section layout with components

Does NOT need the raw brief - strategy_package has everything.

Input: strategy_package (from generate_strategy)
Output: page_spec (design_tokens + 14 sections + imagery)
"""

import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Prompt
# =============================================================================

PAGE_SPEC_PROMPT = """You are an expert web designer creating a page specification.

## Input: Design Direction (from strategy)
{design_json}

## Input: Landing Page Copy (from strategy)
{copy_json}

## Your Task
Create a page specification for the 14-section psychological framework.
Use the design direction provided - DO NOT invent new colors or fonts.

## MANDATORY: 14-Section Framework

The sections array MUST contain exactly these 14 sections in this order:

| Index | ID | Purpose |
|-------|-----|---------|
| 0 | hero | Attention + value prop |
| 1 | trust_strip | Logos, stats, credibility |
| 2 | emotional_reframe | "It's not your fault" |
| 3 | problem_mirror | "This is exactly me!" symptoms |
| 4 | consequences | Cost of inaction |
| 5 | false_solutions | What doesn't work |
| 6 | differentiator | Why YOUR approach is different |
| 7 | outcomes | Tangible results with metrics |
| 8 | implementation | Where this applies |
| 9 | process | Simple 3-step process |
| 10 | social_proof | Testimonials |
| 11 | roi_urgency | Cost of waiting |
| 12 | faq | Real objections |
| 13 | final_cta | One clear action |

## Output Format
Return ONLY valid JSON:

{{
  "meta": {{
    "page_title": "string - browser tab title",
    "meta_description": "string - SEO meta description"
  }},
  "design_tokens": {{
    "colors": {{
      "primary": "USE design_direction.color_palette.primary",
      "secondary": "USE design_direction.color_palette.secondary",
      "accent": "USE design_direction.color_palette.accent",
      "background": "USE design_direction.color_palette.background",
      "text": "USE design_direction.color_palette.text",
      "text_muted": "USE design_direction.color_palette.text_muted"
    }},
    "typography": {{
      "font_heading": "USE design_direction.typography.font_heading",
      "font_body": "USE design_direction.typography.font_body",
      "scale": "USE design_direction.typography.scale"
    }},
    "spacing": "USE design_direction.spacing",
    "effects": "USE design_direction.effects"
  }},
  "sections": [
    {{
      "id": "hero",
      "type": "hero",
      "layout": {{
        "container": "full|contained|narrow",
        "columns": "1|2",
        "alignment": "left|center|right",
        "background": "color key or gradient"
      }},
      "components": [
        {{
          "type": "heading|text|button|image|icon|card|testimonial|stat|accordion",
          "content_key": "key from landing_page_copy",
          "props": {{}}
        }}
      ],
      "responsive": {{
        "mobile_columns": "1",
        "mobile_padding": "40px 20px",
        "hide_on_mobile": false
      }},
      "animation": {{
        "type": "none|fade_in|slide_up|stagger",
        "trigger": "load|scroll"
      }}
    }}
  ],
  "global_components": {{
    "navbar": {{
      "style": "transparent|solid|sticky",
      "logo_position": "left|center",
      "cta_button": true
    }},
    "footer": {{
      "columns": "2|3|4",
      "social_links": true
    }},
    "buttons": {{
      "primary": {{
        "background": "accent",
        "text_color": "white",
        "hover_effect": "darken|lighten|scale"
      }}
    }}
  }},
  "imagery": {{
    "hero_image": {{
      "concept": "USE design_direction.visual_tone.photo_direction",
      "style": "USE design_direction.visual_tone.imagery_style"
    }},
    "icon_style": "USE design_direction.visual_tone.icon_style"
  }}
}}

## IMPORTANT
- Copy design_direction values exactly - don't invent new ones
- Map landing_page_copy sections to the 14-section framework
- Each section MUST have: id, type, layout, components, responsive, animation
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class PageSpec:
    """Page specification output."""

    client_name: str
    spec: dict
    model: str = ""
    tokens: int = 0


@dataclass
class PageSpecResult:
    """Result of page spec creation."""

    client_name: str
    page_spec: PageSpec
    drive_folder_url: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if spec was generated with 14 sections."""
        sections = self.page_spec.spec.get("sections", [])
        return len(sections) == 14


# =============================================================================
# Page Spec Generator
# =============================================================================

class PageSpecGenerator:
    """Generate page specification from strategy package using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 6000
    TEMPERATURE = 0.5
    MAX_RETRIES = 3

    # Required section IDs in exact order
    REQUIRED_SECTION_IDS = [
        "hero", "trust_strip", "emotional_reframe", "problem_mirror",
        "consequences", "false_solutions", "differentiator", "outcomes",
        "implementation", "process", "social_proof", "roi_urgency",
        "faq", "final_cta"
    ]

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.model = model or OPENROUTER_MODEL

        if not self.api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY not configured. "
                "Set it in Doppler: `doppler secrets set OPENROUTER_API_KEY`"
            )

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ss-automation",
            "X-Title": "Page Spec Generator",
        }

    def generate(
        self,
        client_name: str,
        design_direction: dict,
        landing_page_copy: dict,
    ) -> PageSpec:
        """Generate page specification from strategy components."""
        logger.info(f"Generating page spec for {client_name}")

        prompt = PAGE_SPEC_PROMPT.format(
            design_json=json.dumps(design_direction, indent=2),
            copy_json=json.dumps(landing_page_copy, indent=2),
        )

        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                return self._attempt_generate(client_name, prompt, design_direction, attempt)
            except json.JSONDecodeError as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1}/{self.MAX_RETRIES} failed: {e}")

        raise ValueError(f"Failed to generate valid JSON after {self.MAX_RETRIES} attempts: {last_error}")

    def _attempt_generate(
        self,
        client_name: str,
        prompt: str,
        design_direction: dict,
        attempt: int,
    ) -> PageSpec:
        """Single generation attempt."""
        response = requests.post(
            self.OPENROUTER_API_URL,
            headers=self._headers,
            json={
                "model": self.model,
                "max_tokens": self.MAX_TOKENS,
                "temperature": self.TEMPERATURE + (attempt * 0.1),
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert web designer. Output ONLY valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
            },
            timeout=180,
        )
        response.raise_for_status()
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)

        spec = self._parse_json(content)

        # Validate and fix sections
        spec = self._validate_and_fix_sections(spec)

        # Ensure design tokens match input
        spec = self._enforce_design_tokens(spec, design_direction)

        logger.info(f"Page spec generated: {len(spec.get('sections', []))} sections")

        return PageSpec(
            client_name=client_name,
            spec=spec,
            model=data.get("model", self.model),
            tokens=tokens,
        )

    def _enforce_design_tokens(self, spec: dict, design_direction: dict) -> dict:
        """Ensure design tokens match the input design_direction."""
        if "design_tokens" not in spec:
            spec["design_tokens"] = {}

        # Copy colors from design_direction
        if "color_palette" in design_direction:
            spec["design_tokens"]["colors"] = design_direction["color_palette"]

        # Copy typography
        if "typography" in design_direction:
            spec["design_tokens"]["typography"] = design_direction["typography"]

        # Copy spacing
        if "spacing" in design_direction:
            spec["design_tokens"]["spacing"] = design_direction["spacing"]

        # Copy effects
        if "effects" in design_direction:
            spec["design_tokens"]["effects"] = design_direction["effects"]

        return spec

    def _validate_and_fix_sections(self, spec: dict) -> dict:
        """Validate and fix sections to ensure all 14 are present."""
        sections = spec.get("sections", [])
        section_ids = [s.get("id") for s in sections if isinstance(s, dict)]

        missing_ids = [sid for sid in self.REQUIRED_SECTION_IDS if sid not in section_ids]

        if missing_ids:
            logger.warning(f"Missing {len(missing_ids)} sections: {missing_ids}")
            for missing_id in missing_ids:
                sections.append(self._create_default_section(missing_id))

        # Reorder sections to match required order
        section_map = {s.get("id"): s for s in sections if isinstance(s, dict)}
        ordered_sections = []
        for required_id in self.REQUIRED_SECTION_IDS:
            if required_id in section_map:
                ordered_sections.append(section_map[required_id])

        spec["sections"] = ordered_sections
        return spec

    def _create_default_section(self, section_id: str) -> dict:
        """Create a default section structure."""
        return {
            "id": section_id,
            "type": "content",
            "layout": {
                "container": "contained",
                "columns": "1",
                "alignment": "center",
                "background": "background"
            },
            "components": [
                {"type": "heading", "content_key": f"{section_id}_headline", "props": {}},
                {"type": "text", "content_key": f"{section_id}_body", "props": {}}
            ],
            "responsive": {
                "mobile_columns": "1",
                "mobile_padding": "40px 20px",
                "hide_on_mobile": False
            },
            "animation": {
                "type": "fade_in",
                "trigger": "scroll"
            },
            "_auto_generated": True
        }

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response with repair."""
        content = content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            content = content[start:end]

        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse error: {e}. Attempting repair...")
            repaired = self._repair_json(content)
            return json.loads(repaired)

    def _repair_json(self, content: str) -> str:
        """Attempt to repair common LLM JSON errors."""
        # Fix trailing commas
        content = re.sub(r',\s*}', '}', content)
        content = re.sub(r',\s*]', ']', content)

        # Fix missing commas
        content = re.sub(r'}\s*{', '}, {', content)
        content = re.sub(r']\s*\[', '], [', content)
        content = re.sub(r'"\s*\n\s*"', '",\n"', content)
        content = re.sub(r'}\s*\n(\s*)"', '},\n\\1"', content)

        # Close unclosed structures
        open_braces = content.count('{') - content.count('}')
        open_brackets = content.count('[') - content.count(']')

        if open_braces > 0 or open_brackets > 0:
            content = content.rstrip().rstrip(',')
            content += ']' * open_brackets
            content += '}' * open_braces

        return content


# =============================================================================
# Main Entry Point
# =============================================================================

def create_page_spec(
    client_name: str,
    strategy_package: dict,
    save_local: bool = True,
) -> PageSpecResult:
    """
    Create page specification from strategy package.

    Args:
        client_name: Client name
        strategy_package: Strategy package from generate_strategy
            (must have design_direction and landing_page_copy)
        save_local: Save spec locally (default True)

    Returns:
        PageSpecResult with page specification
    """
    logger.info(f"Creating page spec for {client_name}")

    # Extract components from strategy
    design_direction = strategy_package.get("design_direction", {})
    landing_page_copy = strategy_package.get("landing_page_copy", {})

    if not design_direction:
        raise ValueError("strategy_package missing design_direction")
    if not landing_page_copy:
        raise ValueError("strategy_package missing landing_page_copy")

    generator = PageSpecGenerator()
    page_spec = generator.generate(client_name, design_direction, landing_page_copy)

    result = PageSpecResult(
        client_name=client_name,
        page_spec=page_spec,
    )

    if save_local:
        _save_spec_local(client_name, page_spec)

    logger.info(f"Page spec creation complete for {client_name}")
    return result


def _save_spec_local(client_name: str, spec: PageSpec):
    """Save page spec to local output directory."""
    from pathlib import Path
    from src.config import PROJECT_ROOT

    output_dir = PROJECT_ROOT / "output" / "page_specs"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    path = output_dir / f"{safe_name}_page_spec.json"
    with open(path, "w") as f:
        json.dump({
            "client_name": client_name,
            "spec": spec.spec,
            "metadata": {
                "model": spec.model,
                "tokens": spec.tokens,
            }
        }, f, indent=2)

    logger.info(f"Saved: {path}")


# =============================================================================
# Backward Compatibility (deprecated)
# =============================================================================

Auto4Result = PageSpecResult


def run_auto4(
    client_name: str,
    brief: dict,
    landing_page_copy: dict,
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
) -> PageSpecResult:
    """Deprecated. Use create_page_spec with strategy_package instead."""
    logger.warning("run_auto4 is deprecated. Use create_page_spec with strategy_package.")

    # Build minimal strategy_package from old-style inputs
    strategy_package = {
        "design_direction": brief,  # Old code passed brief for design
        "landing_page_copy": landing_page_copy,
    }
    return create_page_spec(client_name, strategy_package, save_local)


def emit_page_spec_ready(result: PageSpecResult) -> bool:
    """Emit PAGE_SPEC_READY event."""
    logger.info(f"EVENT: PAGE_SPEC_READY")
    logger.info(f"  Client: {result.client_name}")
    logger.info(f"  Sections: {len(result.page_spec.spec.get('sections', []))}")
    return True
