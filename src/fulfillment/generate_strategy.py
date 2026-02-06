"""
Strategy Generator: Client Brief → Complete Strategy Package

The SINGLE consumer of client brief. Transforms facts into strategic decisions:
1. Messaging foundation (hooks, value stack, objection handling)
2. Landing page copy (section-based)
3. Ad copy packages (Meta, Google)
4. Design direction (colors, typography, visual tone)
5. Targeting (demographics, audiences, KPIs)

Downstream steps (page_spec, campaigns, landing) use strategy_package only.
They do NOT need the raw brief.

Follows Single Responsibility: WF01 extracts facts, this generates strategy.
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
      "hook_type": "string - question|statement|statistic|story",
      "angle": "PROFIT|TIME|SYSTEM"
    }}
  ],
  "headlines": [
    {{
      "id": "h_1",
      "text": "string - headline (max 40 chars)",
      "headline_type": "A_result|B_mechanism|C_pain",
      "angle": "PROFIT|TIME|SYSTEM"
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
      "rationale": "string - why this combination works",
      "angle": "PROFIT|TIME|SYSTEM"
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
- Create 5-7 headlines testing different types (A, B, C mix) and angles
- Create 3-4 descriptions
- Recommend 3 strong combinations (each with single consistent angle)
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
"""

DESIGN_DIRECTION_PROMPT = """You are an expert brand designer creating visual direction from a client brief.

## Input: Client Brief
{brief_json}

## Input: Messaging Foundation (for tone alignment)
{messaging_json}

## Your Task
Create design direction that aligns with the brand and target audience. This will guide page design and ad creatives.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "color_palette": {{
    "primary": "string - hex color for main brand color",
    "secondary": "string - hex color for accent",
    "accent": "string - hex color for CTAs and highlights",
    "background": "string - hex color for page background",
    "text": "string - hex color for body text",
    "text_muted": "string - hex color for secondary text",
    "success": "string - hex color for positive states",
    "error": "string - hex color for errors"
  }},
  "typography": {{
    "font_heading": "string - Google Font name for headings",
    "font_body": "string - Google Font name for body",
    "scale": {{
      "h1": "string - size like 3.5rem",
      "h2": "string - size like 2.5rem",
      "h3": "string - size like 1.75rem",
      "body": "string - size like 1rem",
      "small": "string - size like 0.875rem"
    }},
    "line_height": "string - like 1.6"
  }},
  "visual_tone": {{
    "mood": "string - professional|friendly|bold|elegant|playful|technical",
    "imagery_style": "string - photography|illustration|abstract|minimal",
    "photo_direction": "string - describe ideal photo style and subjects",
    "icon_style": "string - outline|filled|duotone"
  }},
  "spacing": {{
    "section_padding": "string - like 80px",
    "container_max_width": "string - like 1200px",
    "grid_gap": "string - like 32px"
  }},
  "effects": {{
    "border_radius": "string - like 8px",
    "shadow_style": "string - none|subtle|medium|dramatic",
    "animation_style": "string - none|subtle|playful"
  }},
  "rationale": "string - explain why these choices fit the brand and audience"
}}

## Guidelines
- Colors should reflect industry norms while standing out
- Typography should match voice_guidelines tone
- Consider the target audience demographics when choosing visual style
- Professional services: clean, trustworthy colors
- Consumer products: vibrant, engaging colors
- Tech: modern, minimal aesthetic
"""

TARGETING_PROMPT = """You are an expert digital marketing strategist creating audience targeting from a client brief.

## Input: Client Brief
{brief_json}

## Your Task
Create targeting specifications for Meta and Google ad platforms. Extract and expand on the audience information in the brief.

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "audiences": {{
    "primary": {{
      "name": "string - audience name",
      "description": "string - who they are",
      "age_min": 18,
      "age_max": 65,
      "genders": ["all|male|female"],
      "locations": {{
        "countries": ["US"],
        "regions": ["array of states/regions if applicable"],
        "cities": ["array of cities if applicable"]
      }},
      "interests": ["array of interest keywords for Meta"],
      "behaviors": ["array of behavior keywords for Meta"],
      "income_level": "string - low|medium|high|affluent"
    }},
    "secondary": [
      {{
        "name": "string - audience segment name",
        "description": "string - who they are",
        "age_min": 18,
        "age_max": 65,
        "differentiation": "string - how this differs from primary"
      }}
    ]
  }},
  "google_keywords": {{
    "branded": ["array of brand/company keywords"],
    "non_branded": ["array of service/product keywords"],
    "competitor": ["array of competitor keywords"],
    "long_tail": ["array of specific long-tail keywords"]
  }},
  "kpis": {{
    "primary": {{
      "metric": "string - CPA|ROAS|CPL|CPC",
      "target": "string - target value like $25 or 3.5x",
      "rationale": "string - why this target"
    }},
    "secondary": [
      {{
        "metric": "string - CTR|CVR|Frequency",
        "target": "string - target value",
        "importance": "string - why track this"
      }}
    ]
  }},
  "budget_recommendation": {{
    "daily_minimum": "number - minimum daily budget in dollars",
    "daily_recommended": "number - recommended daily budget",
    "monthly_minimum": "number - minimum monthly budget",
    "rationale": "string - explain budget reasoning"
  }},
  "platform_split": {{
    "meta_percentage": 60,
    "google_percentage": 40,
    "rationale": "string - why this split"
  }}
}}

## Guidelines
- Extract demographics from target_audience in brief
- Suggest interests based on industry and audience
- Set realistic KPIs based on industry benchmarks
- Budget should consider market competitiveness
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class StrategyPackage:
    """Complete strategy package - the ONLY output downstream steps need."""

    client_name: str
    messaging_foundation: dict
    landing_page_copy: dict
    ad_copy_meta: dict
    ad_copy_google: dict
    design_direction: dict
    targeting: dict
    model: str = ""
    total_tokens: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "client_name": self.client_name,
            "messaging_foundation": self.messaging_foundation,
            "landing_page_copy": self.landing_page_copy,
            "ad_copy_meta": self.ad_copy_meta,
            "ad_copy_google": self.ad_copy_google,
            "design_direction": self.design_direction,
            "targeting": self.targeting,
        }


@dataclass
class StrategyResult:
    """Result of strategy generation pipeline."""

    client_name: str
    strategy: StrategyPackage
    drive_folder_url: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        """Check if all components generated."""
        return all([
            self.strategy.messaging_foundation,
            self.strategy.landing_page_copy,
            self.strategy.ad_copy_meta,
            self.strategy.ad_copy_google,
            self.strategy.design_direction,
            self.strategy.targeting,
        ])


# =============================================================================
# Strategy Generator
# =============================================================================

class StrategyGenerator:
    """Generate complete strategy package from client brief using LLM."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 4000
    TEMPERATURE = 0.7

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
            "X-Title": "Strategy Generator",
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

    def generate_design_direction(self, brief: dict, messaging: dict) -> tuple[dict, int]:
        """Generate design direction from brief and messaging."""
        logger.info("Generating design direction...")
        prompt = DESIGN_DIRECTION_PROMPT.format(
            brief_json=json.dumps(brief, indent=2),
            messaging_json=json.dumps(messaging, indent=2),
        )
        return self._call_llm(prompt, "You are an expert brand designer. Output ONLY valid JSON.")

    def generate_targeting(self, brief: dict) -> tuple[dict, int]:
        """Generate targeting specifications from brief."""
        logger.info("Generating targeting...")
        prompt = TARGETING_PROMPT.format(brief_json=json.dumps(brief, indent=2))
        return self._call_llm(prompt, "You are an expert digital marketing strategist. Output ONLY valid JSON.")

    def generate_full_package(self, client_name: str, brief: dict) -> StrategyPackage:
        """Generate complete strategy package from brief."""
        logger.info(f"Generating full strategy package for {client_name}")
        total_tokens = 0

        # Step 1: Messaging foundation (base for everything)
        messaging, tokens = self.generate_messaging_foundation(brief)
        total_tokens += tokens

        # Step 2: Landing page copy (depends on messaging)
        landing_page, tokens = self.generate_landing_page_copy(brief, messaging)
        total_tokens += tokens

        # Step 3: Ad copy (depends on messaging)
        ad_meta, tokens = self.generate_ad_copy_meta(brief, messaging)
        total_tokens += tokens

        ad_google, tokens = self.generate_ad_copy_google(brief, messaging)
        total_tokens += tokens

        # Step 4: Design direction (depends on messaging for tone alignment)
        design, tokens = self.generate_design_direction(brief, messaging)
        total_tokens += tokens

        # Step 5: Targeting (independent, uses brief directly)
        targeting, tokens = self.generate_targeting(brief)
        total_tokens += tokens

        logger.info(f"Strategy package complete: {total_tokens} total tokens")

        return StrategyPackage(
            client_name=client_name,
            messaging_foundation=messaging,
            landing_page_copy=landing_page,
            ad_copy_meta=ad_meta,
            ad_copy_google=ad_google,
            design_direction=design,
            targeting=targeting,
            model=self.model,
            total_tokens=total_tokens,
        )


# =============================================================================
# Main Entry Point
# =============================================================================

def generate_strategy(
    client_name: str,
    brief: dict,
    save_local: bool = True,
) -> StrategyResult:
    """
    Generate complete strategy package from client brief.

    This is the SINGLE consumer of the brief. All downstream steps
    (page_spec, campaigns, landing) use the strategy_package only.

    Args:
        client_name: Client name for file naming
        brief: Structured client brief from extract_brief
        save_local: Save strategy locally (default True)

    Returns:
        StrategyResult with complete strategy package
    """
    logger.info(f"Starting strategy generation for {client_name}")

    generator = StrategyGenerator()
    strategy = generator.generate_full_package(client_name, brief)

    result = StrategyResult(
        client_name=client_name,
        strategy=strategy,
    )

    if save_local:
        _save_strategy_local(client_name, strategy)

    logger.info(f"Strategy generation complete for {client_name}")
    return result


def _save_strategy_local(client_name: str, strategy: StrategyPackage):
    """Save strategy package to local output directory."""
    from pathlib import Path
    from src.config import PROJECT_ROOT

    output_dir = PROJECT_ROOT / "output" / "strategy"
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    # Save each component
    files = {
        f"{safe_name}_messaging.json": strategy.messaging_foundation,
        f"{safe_name}_landing_copy.json": strategy.landing_page_copy,
        f"{safe_name}_ad_meta.json": strategy.ad_copy_meta,
        f"{safe_name}_ad_google.json": strategy.ad_copy_google,
        f"{safe_name}_design.json": strategy.design_direction,
        f"{safe_name}_targeting.json": strategy.targeting,
    }

    for filename, content in files.items():
        path = output_dir / filename
        with open(path, "w") as f:
            json.dump(content, f, indent=2)
        logger.info(f"Saved: {path}")


# =============================================================================
# Backward Compatibility (deprecated, will be removed)
# =============================================================================

# Old names for migration period
CopyPackage = StrategyPackage
Auto3Result = StrategyResult
CopyGenerator = StrategyGenerator
run_auto3 = generate_strategy


def emit_copy_package_ready(result: StrategyResult) -> bool:
    """Deprecated. Emit event when strategy is ready."""
    logger.info(f"EVENT: STRATEGY_READY")
    logger.info(f"  Client: {result.client_name}")
    logger.info(f"  Complete: {result.is_complete}")
    return True
