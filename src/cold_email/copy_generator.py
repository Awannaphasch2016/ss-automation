"""
Cold Email Copy Generator

Takes a CampaignBrief, calls LLM via OpenRouter, returns EmailSequencePackage.
Follows src/fulfillment/generate_strategy.py pattern.

Merge tags use {{first_name}}, {{company}} format (ESP-agnostic,
Instantly uses this format natively).
"""

import json
import logging

import requests

from src.cold_email.schemas import CampaignBrief, EmailSequencePackage, EmailStep
from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL

logger = logging.getLogger(__name__)


# =============================================================================
# LLM Prompt
# =============================================================================

SEQUENCE_PROMPT = """You are an expert cold email copywriter. Generate a {sequence_length}-email outbound sequence.

## Input: Campaign Brief
{brief_json}

## Your Task
Write a cold email sequence that feels personal, not templated. Each email should:
- Be concise (under 150 words for body)
- Use merge tags: {{{{first_name}}}}, {{{{company}}}} where natural
- Have a clear, single call-to-action
- Build on previous emails without repeating

## Output Format
Return ONLY valid JSON matching this schema:

{{
  "steps": [
    {{
      "step": 1,
      "delay_days": 0,
      "subject": "string - subject line",
      "body": "string - email body with merge tags",
      "variant_subjects": ["string - A/B variant subject 1", "string - A/B variant subject 2"]
    }},
    {{
      "step": 2,
      "delay_days": 3,
      "subject": "string - subject line",
      "body": "string - email body",
      "variant_subjects": []
    }}
  ],
  "strategy_rationale": "string - explain the sequence strategy and angle progression"
}}

## Guidelines
- Step 1: Lead with curiosity or a relevant observation about their company. Include 2 A/B subject variants.
- Step 2+: Follow up with new angles (social proof, case study, breakup email)
- Delay days: {delays_description}
- Tone: {tone}
- CTA: {cta}
- NEVER use generic openers like "I hope this email finds you well"
- Subject lines: short (3-7 words), lowercase OK, no spam words
- Body: plain text, no HTML, short paragraphs
"""


# =============================================================================
# Generator
# =============================================================================


class ColdEmailCopyGenerator:
    """Generate cold email sequences via LLM."""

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
            "X-Title": "Cold Email Copy Generator",
        }

    def _call_llm(self, prompt: str) -> tuple[dict, int]:
        """Call LLM and return parsed JSON + token count."""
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
                        "content": "You are an expert cold email copywriter. Output ONLY valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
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
        """Parse JSON from LLM response, stripping markdown fences."""
        content = content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            lines = [line for line in lines if not line.strip().startswith("```")]
            content = "\n".join(lines)

        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            content = content[start:end]

        return json.loads(content)

    def generate_sequence(
        self,
        brief: CampaignBrief,
        delays: list[int] | None = None,
    ) -> EmailSequencePackage:
        """
        Generate email sequence from brief.

        Args:
            brief: Campaign brief with business info and targeting
            delays: Override delay days per step (e.g. [0, 3, 5])

        Returns:
            EmailSequencePackage with generated steps
        """
        logger.info(
            "Generating %d-step email sequence for %s",
            brief.sequence_length, brief.business_name,
        )

        default_delays = delays or [0, 3, 5, 4, 3, 5, 7]
        delays_description = ", ".join(
            f"step {i+1}: {d} days"
            for i, d in enumerate(default_delays[: brief.sequence_length])
        )

        prompt = SEQUENCE_PROMPT.format(
            sequence_length=brief.sequence_length,
            brief_json=json.dumps(brief.model_dump(), indent=2),
            delays_description=delays_description,
            tone=brief.tone,
            cta=brief.cta,
        )

        parsed, tokens = self._call_llm(prompt)

        # Build typed steps
        steps = []
        for raw_step in parsed.get("steps", []):
            steps.append(
                EmailStep(
                    step=raw_step["step"],
                    delay_days=raw_step.get("delay_days", 0),
                    subject=raw_step["subject"],
                    body=raw_step["body"],
                    variant_subjects=raw_step.get("variant_subjects", []),
                )
            )

        package = EmailSequencePackage(
            steps=steps,
            strategy_rationale=parsed.get("strategy_rationale", ""),
            model=self.model,
            total_tokens=tokens,
        )

        logger.info(
            "Generated %d email steps (%d tokens)",
            len(steps), tokens,
        )
        return package
