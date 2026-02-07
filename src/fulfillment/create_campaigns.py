"""
Campaign Creator: Strategy Package → Campaign Structure

Creates campaign structures for Meta and Google from strategy_package:
1. Uses targeting from strategy (demographics, audiences, KPIs)
2. Uses ad_copy_meta and ad_copy_google from strategy
3. Generates campaign/adset/ad hierarchy

Does NOT need the raw brief - strategy_package has everything.

Input: strategy_package (from generate_strategy)
Output: campaign_structure (meta_campaigns, google_campaigns, tracking)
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

META_CAMPAIGN_PROMPT = """You are an expert Meta Ads strategist creating campaign structure.

## Input: Targeting (from strategy)
{targeting_json}

## Input: Ad Copy Package (from strategy)
{ad_copy_json}

## Input: Landing Page URL
{landing_page_url}

## Your Task
Create a Meta Ads campaign structure using the targeting provided.
DO NOT invent new targeting - use the audiences from the input.
Place ads inside their parent ad_set - each ad_set contains its own ads array.
Create exactly {ads_per_adset} ads per ad set.

## Output Format
Return ONLY valid JSON. Ads are nested inside their parent ad_set:

{{
  "meta_ads": {{
    "campaign": {{
      "name": "string - campaign name",
      "objective": "OUTCOME_TRAFFIC|OUTCOME_LEADS|OUTCOME_AWARENESS",
      "daily_budget": "number - from targeting.budget_recommendation.daily_recommended",
      "special_ad_categories": []
    }},
    "ad_sets": [
      {{
        "name": "string - use targeting.audiences.primary.name",
        "billing_event": "IMPRESSIONS",
        "optimization_goal": "LINK_CLICKS|LANDING_PAGE_VIEWS",
        "bid_amount": 2.00,
        "targeting": {{
          "geo_locations": {{"countries": ["US"]}},
          "age_min": "from targeting.audiences.primary.age_min",
          "age_max": "from targeting.audiences.primary.age_max",
          "genders": [1, 2]
        }},
        "ads": [
          {{
            "name": "string - ad name matching this audience",
            "creative": {{
              "headline_id": "h_1",
              "primary_text_id": "pt_1",
              "description_id": "d_1",
              "cta": "LEARN_MORE|GET_QUOTE|SIGN_UP"
            }}
          }}
        ]
      }}
    ]
  }},
  "planning": {{
    "kpis": {{
      "primary": "from targeting.kpis.primary",
      "secondary": "from targeting.kpis.secondary"
    }},
    "testing_plan": {{
      "phase_1": {{"duration": "7-14 days", "focus": "Audience testing"}},
      "phase_2": {{"duration": "30 days", "focus": "Scale winners"}}
    }}
  }}
}}
"""

GOOGLE_CAMPAIGN_PROMPT = """You are an expert Google Ads strategist creating campaign structure.

## Input: Targeting (from strategy)
{targeting_json}

## Input: Ad Copy Package (from strategy)
{ad_copy_json}

## Input: Landing Page URL
{landing_page_url}

## Your Task
Create a Google Ads campaign structure using the keywords from targeting.

## Output Format
Return ONLY valid JSON:

{{
  "campaigns": [
    {{
      "name": "string - campaign name",
      "type": "SEARCH",
      "budget": "from targeting.budget_recommendation",
      "bidding": {{
        "strategy": "maximize_conversions|target_cpa",
        "target": "from targeting.kpis.primary.target"
      }},
      "ad_groups": [
        {{
          "name": "string - ad group name",
          "keywords": [
            {{
              "keyword": "from targeting.google_keywords",
              "match_type": "exact|phrase|broad"
            }}
          ],
          "ads": [
            {{
              "type": "responsive_search",
              "headlines": ["h_1", "h_2", "h_3"],
              "descriptions": ["d_1", "d_2"],
              "final_url": "landing page URL"
            }}
          ]
        }}
      ]
    }}
  ],
  "kpis": "from targeting.kpis"
}}
"""

TRACKING_PROMPT = """You are a marketing analytics expert creating tracking setup.

## Input: Campaigns
{campaigns_json}

## Your Task
Create tracking implementation checklist.

## Output Format
Return ONLY valid JSON:

{{
  "pixel_tracking": {{
    "meta_pixel": {{
      "events": ["PageView", "Lead", "ViewContent"]
    }},
    "google_tag": {{
      "events": ["page_view", "generate_lead"]
    }}
  }},
  "utm_parameters": {{
    "structure": {{
      "source": "facebook|google",
      "medium": "cpc|paid_social",
      "campaign": "campaign_name"
    }}
  }},
  "pre_launch_checklist": [
    {{"item": "Meta Pixel installed", "priority": "critical"}},
    {{"item": "Google Tag installed", "priority": "critical"}},
    {{"item": "Conversion events configured", "priority": "critical"}},
    {{"item": "UTM parameters documented", "priority": "important"}}
  ]
}}
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class CampaignStructure:
    """Campaign structure for ad platforms."""

    client_name: str
    meta_campaigns: dict
    google_campaigns: dict
    tracking_checklist: dict
    model: str = ""
    total_tokens: int = 0


@dataclass
class CampaignResult:
    """Result of campaign creation."""

    client_name: str
    campaigns: CampaignStructure
    drive_folder_url: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if all components generated."""
        return all([
            self.campaigns.meta_campaigns,
            self.campaigns.google_campaigns,
            self.campaigns.tracking_checklist,
        ])


# =============================================================================
# Campaign Generator
# =============================================================================

class CampaignGenerator:
    """Generate campaign structures from strategy package using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 5000
    TEMPERATURE = 0.5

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
        self,
        targeting: dict,
        ad_copy_meta: dict,
        landing_page_url: str = "",
        ads_per_adset: int = 2,
    ) -> tuple[dict, int]:
        """Generate Meta campaign structure."""
        logger.info("Generating Meta campaign structure...")
        prompt = META_CAMPAIGN_PROMPT.format(
            targeting_json=json.dumps(targeting, indent=2),
            ad_copy_json=json.dumps(ad_copy_meta, indent=2),
            landing_page_url=landing_page_url or "TBD",
            ads_per_adset=ads_per_adset,
        )
        return self._call_llm(prompt, "You are an expert Meta Ads strategist. Output ONLY valid JSON.")

    def generate_google_campaigns(
        self,
        targeting: dict,
        ad_copy_google: dict,
        landing_page_url: str = "",
    ) -> tuple[dict, int]:
        """Generate Google campaign structure."""
        logger.info("Generating Google campaign structure...")
        prompt = GOOGLE_CAMPAIGN_PROMPT.format(
            targeting_json=json.dumps(targeting, indent=2),
            ad_copy_json=json.dumps(ad_copy_google, indent=2),
            landing_page_url=landing_page_url or "TBD",
        )
        return self._call_llm(prompt, "You are an expert Google Ads strategist. Output ONLY valid JSON.")

    def generate_tracking(self, campaigns: dict) -> tuple[dict, int]:
        """Generate tracking checklist."""
        logger.info("Generating tracking checklist...")
        prompt = TRACKING_PROMPT.format(campaigns_json=json.dumps(campaigns, indent=2))
        return self._call_llm(prompt, "You are a marketing analytics expert. Output ONLY valid JSON.")

    def generate_full_structure(
        self,
        client_name: str,
        targeting: dict,
        ad_copy_meta: dict,
        ad_copy_google: dict,
        landing_page_url: str = "",
        ads_per_adset: int = 2,
    ) -> CampaignStructure:
        """Generate complete campaign structure."""
        logger.info(f"Generating campaign structure for {client_name}")
        total_tokens = 0

        # Meta campaigns
        meta, tokens = self.generate_meta_campaigns(
            targeting, ad_copy_meta, landing_page_url, ads_per_adset
        )
        total_tokens += tokens

        # Google campaigns
        google, tokens = self.generate_google_campaigns(targeting, ad_copy_google, landing_page_url)
        total_tokens += tokens

        # Tracking checklist
        tracking, tokens = self.generate_tracking({"meta": meta, "google": google})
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
# Main Entry Point
# =============================================================================

def create_campaigns(
    client_name: str,
    strategy_package: dict,
    landing_page_url: str = "",
    save_local: bool = True,
    ads_per_adset: int = 2,
) -> CampaignResult:
    """
    Create campaign structures from strategy package.

    Args:
        client_name: Client name
        strategy_package: Strategy package from generate_strategy
            (must have targeting, ad_copy_meta, ad_copy_google)
        landing_page_url: Landing page URL if available
        save_local: Save campaigns locally (default True)
        ads_per_adset: Number of ads per ad set (from fulfillment.yaml)

    Returns:
        CampaignResult with campaign structures
    """
    logger.info(f"Creating campaigns for {client_name} (ads_per_adset={ads_per_adset})")

    # Extract components from strategy
    targeting = strategy_package.get("targeting", {})
    ad_copy_meta = strategy_package.get("ad_copy_meta", {})
    ad_copy_google = strategy_package.get("ad_copy_google", {})

    if not targeting:
        raise ValueError("strategy_package missing targeting")
    if not ad_copy_meta:
        raise ValueError("strategy_package missing ad_copy_meta")

    generator = CampaignGenerator()
    campaigns = generator.generate_full_structure(
        client_name=client_name,
        targeting=targeting,
        ad_copy_meta=ad_copy_meta,
        ad_copy_google=ad_copy_google,
        landing_page_url=landing_page_url,
        ads_per_adset=ads_per_adset,
    )

    # Sanitize targeting (remove interests that need API lookup)
    campaigns.meta_campaigns = _sanitize_meta_targeting(campaigns.meta_campaigns)

    result = CampaignResult(
        client_name=client_name,
        campaigns=campaigns,
    )

    if save_local:
        _save_campaigns_local(client_name, campaigns)

    logger.info(f"Campaign creation complete for {client_name}")
    return result


def _sanitize_meta_targeting(meta_campaigns: dict) -> dict:
    """Remove fields that require Meta API lookup for IDs."""
    meta_ads = meta_campaigns.get("meta_ads", meta_campaigns)
    ad_sets = meta_ads.get("ad_sets", [])

    for ad_set in ad_sets:
        targeting = ad_set.get("targeting", {})

        if "interests" in targeting:
            interests = targeting.pop("interests")
            targeting["_interests_removed"] = interests
            targeting["_interests_note"] = "Interests require manual setup (API needs numeric IDs)"

        if "behaviors" in targeting:
            behaviors = targeting.pop("behaviors")
            targeting["_behaviors_removed"] = behaviors

    return meta_campaigns


def _save_campaigns_local(client_name: str, campaigns: CampaignStructure):
    """Save campaign structure to local output directory."""
    from pathlib import Path
    from src.config import PROJECT_ROOT

    output_dir = PROJECT_ROOT / "output" / "campaigns"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    files = {
        f"{safe_name}_meta_campaigns.json": campaigns.meta_campaigns,
        f"{safe_name}_google_campaigns.json": campaigns.google_campaigns,
        f"{safe_name}_tracking.json": campaigns.tracking_checklist,
    }

    for filename, content in files.items():
        path = output_dir / filename
        with open(path, "w") as f:
            json.dump(content, f, indent=2)
        logger.info(f"Saved: {path}")


# =============================================================================
# Backward Compatibility (deprecated)
# =============================================================================

Auto5Result = CampaignResult


def run_auto5(
    client_name: str,
    brief: dict,
    ad_copy_meta: dict,
    ad_copy_google: dict,
    landing_page_url: str = "",
    drive_folder_id: Optional[str] = None,
    clickup_list_id: Optional[str] = None,
    save_local: bool = True,
    copy_package: Optional[dict] = None,
    image_urls: Optional[list] = None,
) -> CampaignResult:
    """Deprecated. Use create_campaigns with strategy_package instead."""
    logger.warning("run_auto5 is deprecated. Use create_campaigns with strategy_package.")

    # Build minimal strategy_package from old-style inputs
    strategy_package = {
        "targeting": brief,  # Old code passed brief for targeting
        "ad_copy_meta": ad_copy_meta,
        "ad_copy_google": ad_copy_google,
    }
    return create_campaigns(client_name, strategy_package, landing_page_url, save_local)


def emit_foundation_ready(result: CampaignResult) -> bool:
    """Emit FOUNDATION_READY event."""
    logger.info("=" * 60)
    logger.info("EVENT: CAMPAIGNS_READY")
    logger.info("=" * 60)
    logger.info(f"  Client: {result.client_name}")
    logger.info(f"  Meta: {bool(result.campaigns.meta_campaigns)}")
    logger.info(f"  Google: {bool(result.campaigns.google_campaigns)}")
    logger.info("=" * 60)
    return True
