"""
Auto5 Ads Bootstrap: Brief + Copy + Page → Campaign Structure

Generates campaign structure for ad platforms:
1. Campaign hierarchy (campaigns, ad sets, ads)
2. Budget recommendations
3. Targeting suggestions
4. Creative requirements
5. Tracking setup checklist

Triggers:
    - COPY_PACKAGE_READY or PAGE_SPEC_READY events

Outputs:
    - campaign_structure_meta.json
    - campaign_structure_google.json
    - tracking_checklist.json
    - Event: FOUNDATION_READY (handoff to human)
"""

import json
import logging
from dataclasses import dataclass
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Prompts
# =============================================================================

META_CAMPAIGN_PROMPT = """You are an expert Meta (Facebook/Instagram) ads strategist creating a campaign structure.

## Input: Client Brief
{brief_json}

## Input: Ad Copy Package
{ad_copy_json}

## Input: Landing Page URL (if available)
{landing_page_url}

## Your Task
Create a complete Meta Ads campaign structure that can be implemented in Ads Manager.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "account_setup": {{
    "pixel_events": ["array of pixel events to configure"],
    "custom_conversions": [
      {{
        "name": "string - conversion name",
        "event": "string - base event",
        "rules": "string - URL contains or parameter"
      }}
    ],
    "audiences": {{
      "custom": [
        {{
          "name": "string - audience name",
          "source": "string - website|customer_list|engagement",
          "retention_days": 180,
          "description": "string - who is in this audience"
        }}
      ],
      "lookalike": [
        {{
          "name": "string - LAL name",
          "source_audience": "string - which custom audience",
          "percentage": "string - 1-10%",
          "country": "string - country code"
        }}
      ]
    }}
  }},
  "campaigns": [
    {{
      "name": "string - campaign name",
      "objective": "string - CONVERSIONS|TRAFFIC|LEAD_GENERATION|AWARENESS",
      "budget_type": "string - daily|lifetime",
      "budget": "string - recommended budget",
      "optimization_goal": "string - what to optimize for",
      "ad_sets": [
        {{
          "name": "string - ad set name",
          "audience": {{
            "type": "string - interest|lookalike|custom|broad",
            "targeting": {{
              "age_min": 25,
              "age_max": 55,
              "genders": ["all"],
              "locations": ["string - country or region"],
              "interests": ["array of interest targets"],
              "behaviors": ["array of behavior targets"],
              "custom_audiences": ["array of custom audience names to include"],
              "excluded_audiences": ["array of audiences to exclude"]
            }}
          }},
          "placements": {{
            "type": "string - automatic|manual",
            "platforms": ["Facebook", "Instagram"],
            "positions": ["feed", "stories", "reels"]
          }},
          "budget_allocation": "string - percentage or absolute",
          "ads": [
            {{
              "name": "string - ad name",
              "format": "string - single_image|carousel|video",
              "primary_text_id": "string - ID from ad copy",
              "headline_id": "string - ID from ad copy",
              "description_id": "string - ID from ad copy",
              "creative_spec": {{
                "type": "string - image|video|carousel",
                "aspect_ratio": "string - 1:1|4:5|9:16",
                "concept": "string - creative concept to produce"
              }},
              "cta": "string - LEARN_MORE|SIGN_UP|GET_QUOTE|SHOP_NOW"
            }}
          ]
        }}
      ]
    }}
  ],
  "testing_plan": {{
    "phase_1": {{
      "duration": "string - 7-14 days",
      "budget": "string - test budget",
      "focus": "string - what to test",
      "success_metrics": ["array of metrics to evaluate"]
    }},
    "phase_2": {{
      "duration": "string - duration",
      "budget": "string - scaling budget",
      "focus": "string - what to optimize"
    }}
  }},
  "kpis": {{
    "primary": {{
      "metric": "string - primary KPI",
      "target": "string - target value"
    }},
    "secondary": [
      {{
        "metric": "string - metric name",
        "target": "string - target value"
      }}
    ]
  }}
}}

## Guidelines
- Create 2-3 campaigns with different objectives/funnels
- Each campaign should have 2-4 ad sets testing different audiences
- Each ad set should have 2-3 ads testing creative angles
- Budget recommendations should be realistic for testing
- Include both prospecting and retargeting campaigns
- Reference the ad copy IDs from the input
"""

GOOGLE_CAMPAIGN_PROMPT = """You are an expert Google Ads strategist creating a campaign structure.

## Input: Client Brief
{brief_json}

## Input: Ad Copy Package
{ad_copy_json}

## Input: Landing Page URL (if available)
{landing_page_url}

## Your Task
Create a complete Google Ads campaign structure for Search and optionally Display/Performance Max.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "account_setup": {{
    "conversion_actions": [
      {{
        "name": "string - conversion name",
        "category": "string - purchase|lead|signup|page_view",
        "value": "string - value or dynamic",
        "count": "string - one|every"
      }}
    ],
    "audiences": [
      {{
        "name": "string - audience name",
        "type": "string - remarketing|customer_match|similar",
        "description": "string - audience definition"
      }}
    ]
  }},
  "campaigns": [
    {{
      "name": "string - campaign name",
      "type": "string - SEARCH|DISPLAY|PERFORMANCE_MAX",
      "budget_type": "string - daily",
      "budget": "string - recommended daily budget",
      "bidding": {{
        "strategy": "string - maximize_conversions|target_cpa|manual_cpc",
        "target": "string - target CPA if applicable"
      }},
      "ad_groups": [
        {{
          "name": "string - ad group name",
          "keywords": [
            {{
              "keyword": "string - keyword",
              "match_type": "string - exact|phrase|broad",
              "bid_adjustment": "string - optional bid modifier"
            }}
          ],
          "negative_keywords": ["array of negative keywords"],
          "ads": [
            {{
              "type": "string - responsive_search",
              "headlines": ["array of headline IDs from ad copy"],
              "descriptions": ["array of description IDs from ad copy"],
              "final_url": "string - landing page URL",
              "path1": "string - display path 1",
              "path2": "string - display path 2"
            }}
          ]
        }}
      ],
      "extensions": {{
        "sitelinks": true,
        "callouts": true,
        "structured_snippets": true,
        "call": false,
        "location": false
      }}
    }}
  ],
  "keyword_research": {{
    "core_themes": [
      {{
        "theme": "string - keyword theme",
        "volume_estimate": "string - search volume range",
        "competition": "string - low|medium|high",
        "recommended_bid": "string - CPC estimate"
      }}
    ],
    "long_tail_opportunities": ["array of long-tail keywords"],
    "negative_keyword_list": ["array of negatives to add"]
  }},
  "kpis": {{
    "primary": {{
      "metric": "string - primary KPI",
      "target": "string - target value"
    }},
    "secondary": [
      {{
        "metric": "string - metric name",
        "target": "string - target value"
      }}
    ]
  }}
}}

## Guidelines
- Create Search campaigns organized by keyword themes
- Include negative keywords to prevent wasted spend
- Set realistic bidding targets based on industry
- Reference the ad copy IDs from the input
- Include extension recommendations
"""

TRACKING_CHECKLIST_PROMPT = """You are a marketing analytics expert creating a tracking implementation checklist.

## Input: Client Brief
{brief_json}

## Input: Campaign Structure
{campaigns_json}

## Your Task
Create a comprehensive tracking checklist to ensure proper measurement.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "pixel_tracking": {{
    "meta_pixel": {{
      "required": true,
      "events": [
        {{
          "event": "string - event name",
          "trigger": "string - when to fire",
          "parameters": ["array of parameters to pass"]
        }}
      ],
      "implementation_notes": "string - GTM or direct"
    }},
    "google_tag": {{
      "required": true,
      "events": [
        {{
          "event": "string - event name",
          "trigger": "string - when to fire"
        }}
      ]
    }}
  }},
  "utm_parameters": {{
    "structure": {{
      "source": "string - utm_source convention",
      "medium": "string - utm_medium convention",
      "campaign": "string - utm_campaign convention",
      "content": "string - utm_content convention"
    }},
    "examples": [
      {{
        "platform": "string - Meta|Google",
        "example_url": "string - full URL with UTMs"
      }}
    ]
  }},
  "conversion_tracking": [
    {{
      "conversion": "string - conversion name",
      "platform": "string - which platform",
      "implementation": "string - how to implement",
      "verification_method": "string - how to verify working"
    }}
  ],
  "reporting_setup": {{
    "dashboards": [
      {{
        "name": "string - dashboard name",
        "tool": "string - Google Data Studio|Sheets|etc",
        "metrics": ["array of metrics to include"],
        "dimensions": ["array of dimensions"]
      }}
    ],
    "reporting_cadence": "string - daily|weekly|monthly"
  }},
  "pre_launch_checklist": [
    {{
      "item": "string - checklist item",
      "category": "string - tracking|creative|targeting|budget",
      "priority": "string - critical|important|nice_to_have"
    }}
  ]
}}

## Guidelines
- Cover all necessary tracking pixels
- Include UTM parameter conventions
- Provide verification methods
- Create a pre-launch checklist
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class CampaignStructure:
    """Complete campaign structure for ad platforms."""

    client_name: str
    meta_campaigns: dict
    google_campaigns: dict
    tracking_checklist: dict
    model: str = ""
    total_tokens: int = 0


@dataclass
class Auto5Result:
    """Result of Auto5 pipeline execution."""

    client_name: str
    campaign_structure: CampaignStructure
    drive_folder_url: Optional[str] = None
    review_task_ids: list = None

    def __post_init__(self):
        if self.review_task_ids is None:
            self.review_task_ids = []

    @property
    def is_complete(self) -> bool:
        """Check if all components generated."""
        return all([
            self.campaign_structure.meta_campaigns,
            self.campaign_structure.google_campaigns,
            self.campaign_structure.tracking_checklist,
        ])


# =============================================================================
# Campaign Generator
# =============================================================================

class CampaignGenerator:
    """Generate campaign structures using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 5000
    TEMPERATURE = 0.5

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
            "X-Title": "Campaign Generator",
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
            timeout=180,
        )
        response.raise_for_status()
        data = response.json()

        content = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)

        parsed = self._parse_json(content)
        return parsed, tokens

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

    def generate_meta_campaigns(
        self, brief: dict, ad_copy: dict, landing_page_url: str = ""
    ) -> tuple[dict, int]:
        """Generate Meta campaign structure."""
        logger.info("Generating Meta campaign structure...")
        prompt = META_CAMPAIGN_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            ad_copy_json=json.dumps(ad_copy, indent=2),
            landing_page_url=landing_page_url or "Not yet available",
        )
        return self._call_llm(prompt, "You are an expert Meta Ads strategist. Output ONLY valid JSON.")

    def generate_google_campaigns(
        self, brief: dict, ad_copy: dict, landing_page_url: str = ""
    ) -> tuple[dict, int]:
        """Generate Google campaign structure."""
        logger.info("Generating Google campaign structure...")
        prompt = GOOGLE_CAMPAIGN_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            ad_copy_json=json.dumps(ad_copy, indent=2),
            landing_page_url=landing_page_url or "Not yet available",
        )
        return self._call_llm(prompt, "You are an expert Google Ads strategist. Output ONLY valid JSON.")

    def generate_tracking_checklist(
        self, brief: dict, campaigns: dict
    ) -> tuple[dict, int]:
        """Generate tracking implementation checklist."""
        logger.info("Generating tracking checklist...")
        prompt = TRACKING_CHECKLIST_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            campaigns_json=json.dumps(campaigns, indent=2),
        )
        return self._call_llm(prompt, "You are a marketing analytics expert. Output ONLY valid JSON.")

    def generate_full_structure(
        self,
        client_name: str,
        brief: dict,
        ad_copy_meta: dict,
        ad_copy_google: dict,
        landing_page_url: str = "",
    ) -> CampaignStructure:
        """Generate complete campaign structure."""
        logger.info(f"Generating full campaign structure for {client_name}")
        total_tokens = 0

        # Meta campaigns
        meta, tokens = self.generate_meta_campaigns(brief, ad_copy_meta, landing_page_url)
        total_tokens += tokens

        # Google campaigns
        google, tokens = self.generate_google_campaigns(brief, ad_copy_google, landing_page_url)
        total_tokens += tokens

        # Tracking checklist
        tracking, tokens = self.generate_tracking_checklist(brief, {"meta": meta, "google": google})
        total_tokens += tokens

        logger.info(f"Campaign structure complete: {total_tokens} total tokens")

        return CampaignStructure(
            client_name=client_name,
            meta_campaigns=meta,
            google_campaigns=google,
            tracking_checklist=tracking,
            model=self.model,
            total_tokens=total_tokens,
        )


# =============================================================================
# Auto5 Orchestrator
# =============================================================================

def run_auto5(
    client_name: str,
    brief: dict,
    ad_copy_meta: dict,
    ad_copy_google: dict,
    landing_page_url: str = "",
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
) -> Auto5Result:
    """
    Execute Auto5 pipeline: Copy → Campaign Structure.

    Args:
        client_name: Client name for file naming
        brief: Client brief
        ad_copy_meta: Meta ad copy from Auto3
        ad_copy_google: Google ad copy from Auto3
        landing_page_url: Landing page URL if available
        drive_folder_id: Optional Drive folder to save structure
        clickup_list_id: Optional ClickUp list for review tasks
        save_local: Save structure locally (default True)

    Returns:
        Auto5Result with campaign structure and metadata
    """
    logger.info(f"Starting Auto5 pipeline for {client_name}")

    generator = CampaignGenerator()
    campaign_structure = generator.generate_full_structure(
        client_name=client_name,
        brief=brief,
        ad_copy_meta=ad_copy_meta,
        ad_copy_google=ad_copy_google,
        landing_page_url=landing_page_url,
    )

    result = Auto5Result(
        client_name=client_name,
        campaign_structure=campaign_structure,
    )

    if save_local:
        _save_structure_local(client_name, campaign_structure)

    if drive_folder_id:
        try:
            folder_url = _save_structure_to_drive(drive_folder_id, client_name, campaign_structure)
            result.drive_folder_url = folder_url
        except Exception as e:
            logger.error(f"Failed to save to Drive: {e}")

    if clickup_list_id:
        try:
            task_ids = _create_review_tasks(clickup_list_id, client_name)
            result.review_task_ids = task_ids
        except Exception as e:
            logger.error(f"Failed to create review tasks: {e}")

    logger.info(f"Auto5 complete for {client_name}")
    return result


def _save_structure_local(client_name: str, structure: CampaignStructure):
    """Save campaign structure to local output directory."""
    from pathlib import Path
    from src.config import PROJECT_ROOT

    output_dir = PROJECT_ROOT / "output" / "campaigns"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    files = {
        f"{safe_name}_meta_campaigns.json": structure.meta_campaigns,
        f"{safe_name}_google_campaigns.json": structure.google_campaigns,
        f"{safe_name}_tracking_checklist.json": structure.tracking_checklist,
    }

    for filename, content in files.items():
        path = output_dir / filename
        with open(path, "w") as f:
            json.dump(content, f, indent=2)
        logger.info(f"Saved: {path}")


def _save_structure_to_drive(folder_id: str, client_name: str, structure: CampaignStructure) -> str:
    """Save campaign structure to Google Drive."""
    from src.drive.drive_client import GoogleDriveClient

    client = GoogleDriveClient()

    # Find ads subfolder (04. Ads & Creatives)
    subfolders = client.list_folder_contents(folder_id, file_type="folder")
    ads_folder_id = None
    for folder in subfolders:
        if "ads" in folder["name"].lower():
            ads_folder_id = folder["id"]
            break

    target_folder = ads_folder_id or folder_id

    files = {
        "meta_campaigns.json": structure.meta_campaigns,
        "google_campaigns.json": structure.google_campaigns,
        "tracking_checklist.json": structure.tracking_checklist,
    }

    for filename, content in files.items():
        client.create_file(
            name=filename,
            content=json.dumps(content, indent=2),
            mime_type="application/json",
            parent_folder_id=target_folder,
        )

    return f"https://drive.google.com/drive/folders/{target_folder}"


def _create_review_tasks(list_id: str, client_name: str) -> list:
    """Create review tasks in ClickUp."""
    from src.pm.clickup_client import ClickUpClient

    client = ClickUpClient()
    task_ids = []

    # Campaign review task
    task1 = client.create_task(
        list_id=list_id,
        name=f"Campaign Review - {client_name}",
        description=f"""**Campaign Structure Ready for Review**

Review the campaign structure for {client_name}:

**Meta Campaigns:**
- [ ] Campaign objectives appropriate
- [ ] Budget allocations realistic
- [ ] Audience targeting correct
- [ ] Ad creative specs clear

**Google Campaigns:**
- [ ] Keyword themes covered
- [ ] Negative keywords complete
- [ ] Ad copy mapped correctly
- [ ] Extensions configured

Mark complete when approved for implementation.
""",
    )
    task_ids.append(task1.task_id)

    # Tracking task
    task2 = client.create_task(
        list_id=list_id,
        name=f"Tracking Setup - {client_name}",
        description=f"""**Tracking Implementation Required**

Complete tracking setup for {client_name}:

- [ ] Meta Pixel installed and verified
- [ ] Google Tag installed and verified
- [ ] Conversion events configured
- [ ] UTM parameters documented
- [ ] Test conversions firing

See tracking_checklist.json for detailed requirements.
""",
    )
    task_ids.append(task2.task_id)

    # Creative production task
    task3 = client.create_task(
        list_id=list_id,
        name=f"Creative Production - {client_name}",
        description=f"""**Ad Creatives Required**

Produce creatives for {client_name} campaigns:

**Meta Creatives:**
- [ ] Static images (1:1, 4:5)
- [ ] Stories/Reels (9:16)
- [ ] Carousel cards

**Google Creatives:**
- [ ] Responsive display images
- [ ] Performance Max assets

See campaign structure JSON for creative specs.
""",
    )
    task_ids.append(task3.task_id)

    return task_ids


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class FoundationReadyEvent:
    """Event emitted when Auto5 completes - FOUNDATION_READY."""

    event_type: str = "FOUNDATION_READY"
    client_name: str = ""
    has_meta_campaigns: bool = False
    has_google_campaigns: bool = False
    has_tracking_checklist: bool = False
    drive_folder_url: str = ""


def emit_foundation_ready(result: Auto5Result) -> bool:
    """Emit FOUNDATION_READY event - handoff to human."""
    event = FoundationReadyEvent(
        client_name=result.client_name,
        has_meta_campaigns=bool(result.campaign_structure.meta_campaigns),
        has_google_campaigns=bool(result.campaign_structure.google_campaigns),
        has_tracking_checklist=bool(result.campaign_structure.tracking_checklist),
        drive_folder_url=result.drive_folder_url or "",
    )

    logger.info("=" * 60)
    logger.info(f"EVENT: {event.event_type}")
    logger.info("=" * 60)
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Meta Campaigns: {event.has_meta_campaigns}")
    logger.info(f"  Google Campaigns: {event.has_google_campaigns}")
    logger.info(f"  Tracking Checklist: {event.has_tracking_checklist}")
    logger.info(f"  Drive: {event.drive_folder_url}")
    logger.info("=" * 60)
    logger.info("FOUNDATION COMPLETE - Ready for human review and execution")
    logger.info("=" * 60)

    return True
