"""
Landing Page Generator: Strategy Package + Page Spec → HTML

Generates production-ready landing pages from strategy_package:
1. Uses page_spec.design_tokens for colors, typography, spacing
2. Uses page_spec.sections for 14-section layout
3. Uses strategy_package.landing_page_copy for content

Does NOT need the raw brief - strategy_package has everything.

Input: strategy_package (from generate_strategy) + page_spec (from create_page_spec)
Output: index.html (self-contained with inline CSS/JS)
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL, PROJECT_ROOT

logger = logging.getLogger(__name__)


# =============================================================================
# Code Generation Prompt
# =============================================================================

LANDING_PAGE_CODE_PROMPT = """You are an expert frontend developer creating a high-converting landing page.

## Skills Applied
- **sales-landing-page**: Follow the psychological section sequence for conversion
- **frontend-design**: Create distinctive, polished aesthetics - avoid generic AI patterns

## Input: Design Tokens
{design_tokens}

## Input: Landing Page Copy
{copy_json}

## Input: Client Brief (Context)
{brief_summary}

## Input: Page Structure (from Step 3 Specification)
{sections_spec}

## Your Task
Generate a COMPLETE, PRODUCTION-READY landing page as a single HTML file with:
- All CSS inline in a <style> tag
- All JS inline in a <script> tag
- Mobile-responsive design
- Smooth scroll behavior
- Subtle animations on scroll

## Requirements

### 1. Page Structure
Build the page using the sections specified above. If sections were provided from the page spec, use those.
Otherwise, use the default 14-Section Framework for maximum conversion psychology:
1. **Hero** - Attention + value prop (capture in 3 seconds)
2. **Trust Strip** - Logos, stats, credibility (before they invest attention)
3. **Emotional Reframe** - "It's not your fault" (remove self-blame, create safety)
4. **Problem Mirror** - "This is exactly me!" symptoms (use THEIR language)
5. **Consequences** - Cost of inaction (make NOT buying painful)
6. **False Solutions** - What doesn't work (disqualify what they've tried)
7. **Core Differentiator** - Why YOUR approach is different (unique insight)
8. **Outcomes** - Tangible results with specific metrics
9. **Implementation Areas** - Where this applies (scope clarity)
10. **Process** - Simple 3-step process (reduce uncertainty)
11. **Social Proof** - Testimonials with before/after/metrics
12. **ROI/Urgency** - Cost of waiting quantified
13. **FAQ** - Real objections (not softballs)
14. **Final CTA** - One clear action to take

### 2. Design Requirements
- Use the exact colors from design tokens
- Use Google Fonts (include in <head>)
- Generous whitespace (80-120px section padding)
- Strong visual hierarchy
- CTA buttons prominent and repeated
- Mobile-first responsive (use CSS Grid/Flexbox)

### 3. Code Requirements
- Valid HTML5
- CSS custom properties for design tokens
- Intersection Observer for scroll animations
- Smooth scroll for anchor links
- No external dependencies (except Google Fonts)

### 4. Aesthetic Direction
Create something DISTINCTIVE, not generic:
- Bold typography choices
- Creative section transitions
- Subtle but memorable animations
- Professional but not boring

## Output Format
Return ONLY the complete HTML code. No markdown code blocks, no explanations.
Start with <!DOCTYPE html> and end with </html>.
"""


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class GeneratedPage:
    """Generated landing page code."""

    client_name: str
    html_code: str
    model: str = ""
    tokens: int = 0


@dataclass
class LandingResult:
    """Result of landing page generation."""

    client_name: str
    page: GeneratedPage
    local_path: Optional[str] = None
    preview_url: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        return bool(self.page.html_code)


# Backward compatibility alias for result class
Auto4CodeResult = LandingResult


# =============================================================================
# Landing Page Generator
# =============================================================================

class LandingPageGenerator:
    """Generate actual HTML/CSS/JS landing pages."""

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 16000  # Landing pages can be large
    TEMPERATURE = 0.7   # Creative but consistent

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
            "X-Title": "Landing Page Code Generator",
        }

    def generate(
        self,
        client_name: str,
        design_tokens: dict,
        landing_page_copy: dict,
        brief_summary: str = "",
        sections: list = None,
    ) -> GeneratedPage:
        """
        Generate complete HTML landing page.

        Args:
            client_name: Client name
            design_tokens: Design tokens from page spec
            landing_page_copy: Copy JSON from Auto3
            brief_summary: Optional brief summary for context
            sections: Optional list of sections from page spec (Step 3)

        Returns:
            GeneratedPage with HTML code
        """
        logger.info(f"Generating landing page code for {client_name}")

        # Build sections spec from page_spec.sections if provided
        if sections:
            sections_spec = f"Use these sections in order:\n{json.dumps(sections, indent=2)}"
        else:
            sections_spec = "No specific sections provided - use the default 14-Section Framework below."

        # Build prompt
        prompt = LANDING_PAGE_CODE_PROMPT.format(
            design_tokens=json.dumps(design_tokens, indent=2),
            copy_json=json.dumps(landing_page_copy, indent=2),
            brief_summary=brief_summary or "Not provided",
            sections_spec=sections_spec,
        )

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
                        "content": (
                            "You are an expert frontend developer. "
                            "Generate complete, production-ready HTML code. "
                            "Output ONLY valid HTML, no markdown or explanations."
                        )
                    },
                    {"role": "user", "content": prompt}
                ],
            },
            timeout=300,  # 5 min for large pages
        )
        response.raise_for_status()
        data = response.json()

        html_code = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)

        # Clean up response (remove any markdown artifacts)
        html_code = self._clean_html(html_code)

        logger.info(f"Landing page generated: {len(html_code)} chars, {tokens} tokens")

        return GeneratedPage(
            client_name=client_name,
            html_code=html_code,
            model=data.get("model", self.model),
            tokens=tokens,
        )

    def _clean_html(self, code: str) -> str:
        """Remove markdown artifacts from HTML code."""
        code = code.strip()

        # Remove markdown code blocks if present
        if code.startswith("```"):
            lines = code.split("\n")
            # Remove first line (```html or ```)
            if lines[0].startswith("```"):
                lines = lines[1:]
            # Remove last line if it's closing ```
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\n".join(lines)

        # Ensure it starts with DOCTYPE
        if not code.strip().lower().startswith("<!doctype"):
            # Try to find DOCTYPE
            doctype_idx = code.lower().find("<!doctype")
            if doctype_idx > 0:
                code = code[doctype_idx:]

        return code.strip()


# Backward compatibility alias
LandingPageCodeGenerator = LandingPageGenerator


# =============================================================================
# Main Entry Point
# =============================================================================

def generate_landing(
    client_name: str,
    strategy_package: dict,
    page_spec: dict,
    save_local: bool = True,
) -> LandingResult:
    """
    Generate landing page from strategy package and page spec.

    Args:
        client_name: Client name
        strategy_package: Strategy package from generate_strategy
            (must have landing_page_copy)
        page_spec: Page spec from create_page_spec
            (must have design_tokens and sections)
        save_local: Save HTML locally (default True)

    Returns:
        LandingResult with generated page and paths
    """
    logger.info(f"Generating landing page for {client_name}")

    # Extract from strategy_package
    landing_page_copy = strategy_package.get("landing_page_copy", {})
    if not landing_page_copy:
        raise ValueError("strategy_package missing landing_page_copy")

    # Extract from page_spec
    design_tokens = page_spec.get("design_tokens", {})
    sections = page_spec.get("sections", [])

    if not design_tokens:
        raise ValueError("page_spec missing design_tokens")

    # Build brief summary from strategy for context
    brief_summary = _build_strategy_summary(strategy_package)

    # Generate code
    generator = LandingPageGenerator()
    page = generator.generate(
        client_name=client_name,
        design_tokens=design_tokens,
        landing_page_copy=landing_page_copy,
        brief_summary=brief_summary,
        sections=sections,
    )

    result = LandingResult(
        client_name=client_name,
        page=page,
    )

    if save_local:
        local_path = _save_page_local(client_name, page)
        result.local_path = str(local_path)
        logger.info(f"Page saved: {local_path}")

    logger.info(f"Landing page generation complete for {client_name}")
    return result


def _build_strategy_summary(strategy_package: dict) -> str:
    """Build context summary from strategy package."""
    parts = []

    # Extract from messaging_foundation if available
    messaging = strategy_package.get("messaging_foundation", {})
    if positioning := messaging.get("positioning", {}).get("statement"):
        parts.append(f"Positioning: {positioning}")
    if audience := messaging.get("audience", {}).get("primary_persona"):
        parts.append(f"Target: {audience}")

    # Extract from targeting if available
    targeting = strategy_package.get("targeting", {})
    if kpis := targeting.get("kpis", {}).get("primary", {}).get("metric"):
        parts.append(f"Primary KPI: {kpis}")

    return "\n".join(parts) if parts else "Context from strategy package"


# =============================================================================
# Backward Compatibility (deprecated)
# =============================================================================

def run_auto4_code(
    client_name: str,
    design_tokens: dict,
    landing_page_copy: dict,
    brief: Optional[dict] = None,
    save_local: bool = True,
    sections: Optional[list] = None,
) -> Auto4CodeResult:
    """
    Execute Auto4 code generation: Spec + Copy → HTML Page.

    Args:
        client_name: Client name for file naming
        design_tokens: Design tokens from page spec
        landing_page_copy: Landing page copy from Auto3
        brief: Optional client brief for context
        save_local: Save HTML locally (default True)
        sections: Optional list of sections from page spec (Step 3)

    Returns:
        Auto4CodeResult with generated page and paths
    """
    logger.info(f"Starting Auto4 code generation for {client_name}")

    # Build brief summary for context
    brief_summary = ""
    if brief:
        brief_summary = _build_brief_summary(brief)

    # Generate code
    generator = LandingPageCodeGenerator()
    page = generator.generate(
        client_name=client_name,
        design_tokens=design_tokens,
        landing_page_copy=landing_page_copy,
        brief_summary=brief_summary,
        sections=sections,
    )

    result = Auto4CodeResult(
        client_name=client_name,
        page=page,
    )

    # Save locally
    if save_local:
        local_path = _save_page_local(client_name, page)
        result.local_path = str(local_path)
        logger.info(f"Page saved: {local_path}")

    logger.info(f"Auto4 code generation complete for {client_name}")
    return result


def _build_brief_summary(brief: dict) -> str:
    """Build concise brief summary for context."""
    parts = []

    if company := brief.get("company", {}):
        if name := company.get("name"):
            parts.append(f"Company: {name}")
        if industry := company.get("industry"):
            parts.append(f"Industry: {industry}")

    if offer := brief.get("offer", {}):
        if product := offer.get("product_service"):
            parts.append(f"Offer: {product}")

    if audience := brief.get("audience", {}):
        if persona := audience.get("primary_persona"):
            parts.append(f"Target: {persona}")

    if vp := brief.get("value_proposition", {}):
        if promise := vp.get("core_promise"):
            parts.append(f"Promise: {promise}")

    return "\n".join(parts)


def _save_page_local(client_name: str, page: GeneratedPage) -> Path:
    """Save landing page to local output directory."""
    # Create output directory
    safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
    safe_name = safe_name.replace(" ", "_").lower()

    output_dir = PROJECT_ROOT / "output" / "pages" / safe_name
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save HTML file
    html_path = output_dir / "index.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page.html_code)

    # Save metadata
    meta_path = output_dir / "metadata.json"
    with open(meta_path, "w") as f:
        json.dump({
            "client_name": client_name,
            "model": page.model,
            "tokens": page.tokens,
            "html_chars": len(page.html_code),
        }, f, indent=2)

    return html_path


# =============================================================================
# Full Auto4 Pipeline (Spec + Code)
# =============================================================================

def run_auto4_full(
    client_name: str,
    brief: dict,
    landing_page_copy: dict,
    save_local: bool = True,
) -> Auto4CodeResult:
    """
    Run full Auto4: Generate page spec THEN generate code.

    This is the recommended entry point - generates both spec and code.

    Args:
        client_name: Client name
        brief: Client brief from Auto2
        landing_page_copy: Landing page copy from Auto3
        save_local: Save outputs locally

    Returns:
        Auto4CodeResult with generated page
    """
    from src.fulfillment.create_page_spec import PageSpecGenerator

    logger.info(f"Running full Auto4 pipeline for {client_name}")

    # Step 1: Generate page spec (for design tokens)
    logger.info("Step 1: Generating page spec...")
    spec_generator = PageSpecGenerator()
    page_spec = spec_generator.generate(client_name, brief, landing_page_copy)

    # Extract design tokens
    design_tokens = page_spec.spec.get("design_tokens", {})

    # Step 2: Generate actual code
    logger.info("Step 2: Generating HTML/CSS/JS code...")
    result = run_auto4_code(
        client_name=client_name,
        design_tokens=design_tokens,
        landing_page_copy=landing_page_copy,
        brief=brief,
        save_local=save_local,
    )

    # Also save page spec
    if save_local:
        safe_name = "".join(c if c.isalnum() or c in "- " else "_" for c in client_name)
        safe_name = safe_name.replace(" ", "_").lower()
        output_dir = PROJECT_ROOT / "output" / "pages" / safe_name

        spec_path = output_dir / "page_spec.json"
        with open(spec_path, "w") as f:
            json.dump(page_spec.spec, f, indent=2)
        logger.info(f"Page spec saved: {spec_path}")

    return result


# =============================================================================
# Event Emission
# =============================================================================

@dataclass
class PageGeneratedEvent:
    """Event emitted when Auto4 code generation completes."""

    event_type: str = "PAGE_GENERATED"
    client_name: str = ""
    local_path: str = ""
    preview_url: str = ""
    html_size: int = 0


def emit_page_generated(result: Auto4CodeResult) -> bool:
    """Emit PAGE_GENERATED event."""
    event = PageGeneratedEvent(
        client_name=result.client_name,
        local_path=result.local_path or "",
        preview_url=result.preview_url or "",
        html_size=len(result.page.html_code),
    )

    logger.info(f"EVENT: {event.event_type}")
    logger.info(f"  Client: {event.client_name}")
    logger.info(f"  Local: {event.local_path}")
    logger.info(f"  Size: {event.html_size} chars")

    return True
