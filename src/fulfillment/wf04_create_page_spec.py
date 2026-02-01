"""
Auto4 Page Spec Generator: Copy Package → Page Specification JSON

Generates detailed page specification from copy and brief:
1. Section layout and order
2. Component types per section
3. Design tokens (colors, fonts, spacing)
4. Responsive rules
5. Imagery concepts

Triggers:
    - COPY_PACKAGE_READY event from Auto3

Outputs:
    - page_spec.json (detailed specification)
    - Event: PAGE_SPEC_READY (for website builder)
"""

import json
import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Prompt
# =============================================================================

PAGE_SPEC_PROMPT = """You are an expert web designer and front-end architect creating a detailed page specification.

## Input: Client Brief (Design Preferences)
{brief_json}

## Input: Landing Page Copy
{copy_json}

## Your Task
Create a detailed page specification that a developer or website builder can implement. This bridges copy → design → code.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "meta": {{
    "page_title": "string - browser tab title",
    "meta_description": "string - SEO meta description",
    "favicon_concept": "string - favicon design concept"
  }},
  "design_tokens": {{
    "colors": {{
      "primary": "string - hex color",
      "secondary": "string - hex color",
      "accent": "string - hex color",
      "background": "string - hex color",
      "text": "string - hex color",
      "text_muted": "string - hex color",
      "success": "string - hex color",
      "error": "string - hex color"
    }},
    "typography": {{
      "font_heading": "string - Google Font name",
      "font_body": "string - Google Font name",
      "scale": {{
        "h1": "string - size like 3.5rem",
        "h2": "string - size like 2.5rem",
        "h3": "string - size like 1.75rem",
        "body": "string - size like 1rem",
        "small": "string - size like 0.875rem"
      }},
      "line_height": "string - like 1.6"
    }},
    "spacing": {{
      "section_padding": "string - like 80px",
      "container_max_width": "string - like 1200px",
      "grid_gap": "string - like 32px"
    }},
    "borders": {{
      "radius_small": "string - like 4px",
      "radius_medium": "string - like 8px",
      "radius_large": "string - like 16px"
    }},
    "shadows": {{
      "card": "string - CSS box-shadow value",
      "button": "string - CSS box-shadow value"
    }}
  }},
  "sections": [
    {{
      "id": "string - unique section ID like hero, problem, solution",
      "type": "string - hero|content|features|testimonials|pricing|faq|cta",
      "layout": {{
        "container": "string - full|contained|narrow",
        "columns": "string - 1|2|3|4",
        "alignment": "string - left|center|right",
        "background": "string - color key or gradient"
      }},
      "components": [
        {{
          "type": "string - heading|text|button|image|icon|card|testimonial|stat|accordion",
          "content_key": "string - key from copy JSON to pull content",
          "props": {{}}
        }}
      ],
      "responsive": {{
        "mobile_columns": "string - 1|2",
        "mobile_padding": "string - padding adjustment",
        "hide_on_mobile": false
      }},
      "animation": {{
        "type": "string - none|fade_in|slide_up|stagger",
        "trigger": "string - load|scroll"
      }}
    }}
  ],
  "global_components": {{
    "navbar": {{
      "style": "string - transparent|solid|sticky",
      "logo_position": "string - left|center",
      "cta_button": true,
      "mobile_menu": "string - hamburger|slide"
    }},
    "footer": {{
      "columns": "string - 2|3|4",
      "include_newsletter": false,
      "social_links": true
    }},
    "buttons": {{
      "primary": {{
        "background": "string - color key",
        "text_color": "string - color key",
        "hover_effect": "string - darken|lighten|scale",
        "padding": "string - like 16px 32px",
        "border_radius": "string - token key"
      }},
      "secondary": {{
        "background": "string - transparent or color",
        "border": "string - border style",
        "text_color": "string - color key",
        "hover_effect": "string - description"
      }}
    }}
  }},
  "imagery": {{
    "hero_image": {{
      "concept": "string - image concept description",
      "style": "string - photo|illustration|abstract",
      "placement": "string - background|side|overlay"
    }},
    "section_images": [
      {{
        "section_id": "string - section this belongs to",
        "concept": "string - image concept",
        "style": "string - photo|illustration|icon"
      }}
    ],
    "icon_style": "string - outline|filled|duotone",
    "icon_set": "string - suggested icon set like Heroicons, Phosphor"
  }},
  "interactions": {{
    "scroll_behavior": "string - smooth|instant",
    "hover_effects": true,
    "micro_animations": true,
    "loading_states": true
  }}
}}

## Guidelines
- Design tokens should reflect the brand colors from the brief
- Section order should follow the copy structure
- Each section needs a unique ID matching the copy keys
- Include responsive rules for mobile
- Be specific about component types and layout
- Imagery concepts should match the brand mood
- Keep animations subtle and professional
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class PageSpec:
    """Complete page specification."""

    client_name: str
    spec: dict
    model: str = ""
    tokens: int = 0


@dataclass
class Auto4Result:
    """Result of Auto4 pipeline execution."""

    client_name: str
    page_spec: PageSpec
    drive_folder_url: Optional[str] = None
    review_task_id: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if spec was generated."""
        return bool(self.page_spec.spec)


# =============================================================================
# Page Spec Generator
# =============================================================================

class PageSpecGenerator:
    """Generate page specification from copy and brief using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 6000  # Page spec can be large
    TEMPERATURE = 0.5  # Balanced creativity and consistency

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
            "X-Title": "Page Spec Generator",
        }

    def generate(self, client_name: str, brief: dict, landing_page_copy: dict) -> PageSpec:
        """Generate page specification."""
        logger.info(f"Generating page spec for {client_name}")

        prompt = PAGE_SPEC_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            copy_json=json.dumps(landing_page_copy, indent=2),
        )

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

        # Parse JSON
        spec = self._parse_json(content)

        logger.info(f"Page spec generated: {len(spec.get('sections', []))} sections")

        return PageSpec(
            client_name=client_name,
            spec=spec,
            model=data.get("model", self.model),
            tokens=tokens,
        )

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response."""
        content = content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            content = content[start:end]

        return json.loads(content)


# =============================================================================
# Auto4 Orchestrator
# =============================================================================

def run_auto4(
    client_name: str,
    brief: dict,
    landing_page_copy: dict,
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
) -> Auto4Result:
    """
    Execute Auto4 pipeline: Copy → Page Spec.

    Args:
        client_name: Client name for file naming
        brief: Client brief (for design preferences)
        landing_page_copy: Landing page copy from Auto3
        drive_folder_id: Optional Drive folder to save spec
        clickup_list_id: Optional ClickUp list for review task
        save_local: Save spec locally (default True)

    Returns:
        Auto4Result with page spec and metadata
    """
    logger.info(f"Starting Auto4 pipeline for {client_name}")

    generator = PageSpecGenerator()
    page_spec = generator.generate(client_name, brief, landing_page_copy)

    result = Auto4Result(
        client_name=client_name,
        page_spec=page_spec,
    )

    if save_local:
        _save_spec_local(client_name, page_spec)

    if drive_folder_id:
        try:
            folder_url = _save_spec_to_drive(drive_folder_id, client_name, page_spec)
            result.drive_folder_url = folder_url
        except Exception as e:
            logger.error(f"Failed to save to Drive: {e}")

    if clickup_list_id:
        try:
            task_id = _create_design_review_task(clickup_list_id, client_name)
            result.review_task_id = task_id
        except Exception as e:
            logger.error(f"Failed to create review task: {e}")

    logger.info(f"Auto4 complete for {client_name}")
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


def _save_spec_to_drive(folder_id: str, client_name: str, spec: PageSpec) -> str:
    """Save page spec to Google Drive."""
    from src.drive.drive_client import GoogleDriveClient

    client = GoogleDriveClient()

    # Find design subfolder (03. Design & Pages)
    subfolders = client.list_folder_contents(folder_id, file_type="folder")
    design_folder_id = None
    for folder in subfolders:
        if "design" in folder["name"].lower():
            design_folder_id = folder["id"]
            break

    target_folder = design_folder_id or folder_id

    client.create_file(
        name="page_spec.json",
        content=json.dumps(spec.spec, indent=2),
        mime_type="application/json",
        parent_folder_id=target_folder,
    )

    return f"https://drive.google.com/drive/folders/{target_folder}"


def _create_design_review_task(list_id: str, client_name: str) -> str:
    """Create design review task in ClickUp."""
    from src.pm.clickup_client import ClickUpClient

    client = ClickUpClient()

    description = f"""**Page Specification Ready for Review**

The page specification for {client_name} has been generated.

**Review Checklist:**
- [ ] Design tokens match brand guidelines
- [ ] Section order makes logical sense
- [ ] Component types are appropriate
- [ ] Responsive rules are defined
- [ ] Imagery concepts align with brand

**Next Step:**
Once approved, this spec can be used to build the landing page.
"""

    task = client.create_task(
        list_id=list_id,
        name=f"Page Spec Review - {client_name}",
        description=description,
    )

    return task.task_id


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class PageSpecReadyEvent:
    """Event emitted when Auto4 completes."""

    event_type: str = "PAGE_SPEC_READY"
    client_name: str = ""
    spec_url: str = ""
    section_count: int = 0


def emit_page_spec_ready(result: Auto4Result) -> bool:
    """Emit PAGE_SPEC_READY event."""
    event = PageSpecReadyEvent(
        client_name=result.client_name,
        spec_url=result.drive_folder_url or "",
        section_count=len(result.page_spec.spec.get("sections", [])),
    )

    logger.info(f"EVENT: {event.event_type}")
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Sections: {event.section_count}")

    return True
