"""
LinkedIn Post Content Generator

Uses OpenRouter LLM to generate LinkedIn post content from context items.
Follows the same pattern as src.linkedin.draft_generator.DraftGenerator.
"""

import json
import logging
import os
from typing import List, Optional

import requests

from src.linkedin.llm_utils import strip_llm_json
from .schemas import ContextItem, GeneratedContent, PostTone

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are an expert LinkedIn content strategist who creates engaging, high-performing posts.

Your posts follow these principles:
- Start with a strong hook (first 2 lines are crucial - they appear before "see more")
- Use short paragraphs (1-3 sentences each) with line breaks between them
- Write in a natural, human voice - avoid corporate jargon
- End with hashtags on a separate line
- Match the requested tone precisely

You MUST respond with valid JSON only, no markdown fences."""

USER_PROMPT_TEMPLATE = """Generate a LinkedIn post based on the following context.

**Context Items** (ordered by priority):
{context_items_text}

**Requirements**:
- Tone: {tone}
- Maximum length: {max_length} characters
- Number of hashtags: {hashtag_count}
- Include call-to-action: {include_cta}
{custom_instructions_text}

Respond with this exact JSON structure:
{{
  "text": "The full post text including line breaks (use \\n). Do NOT include hashtags in the text.",
  "hashtags": ["hashtag1", "hashtag2"],
  "hook": "The opening hook line (first sentence/question)",
  "cta": "The call-to-action text (empty string if not requested)",
  "estimated_read_time_seconds": 15
}}"""


class PostContentGenerator:
    """Generates LinkedIn post content via OpenRouter LLM."""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not set")

        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = model or os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")

    def generate(
        self,
        context_items: List[ContextItem],
        tone: PostTone = PostTone.PROFESSIONAL,
        max_length: int = 1300,
        hashtag_count: int = 3,
        include_cta: bool = False,
        custom_instructions: Optional[str] = None,
    ) -> GeneratedContent:
        """
        Generate a LinkedIn post from context items.

        Args:
            context_items: List of context items (topics, notes, etc.)
            tone: Desired post tone
            max_length: Maximum character length for the post
            hashtag_count: Number of hashtags to generate
            include_cta: Whether to include a call-to-action
            custom_instructions: Additional LLM instructions

        Returns:
            GeneratedContent with post text, hashtags, hook, CTA

        Raises:
            ValueError: If context_items is empty
            requests.HTTPError: If LLM API call fails
        """
        if not context_items:
            raise ValueError("At least one context item is required")

        # Sort by priority and format
        sorted_items = sorted(context_items, key=lambda x: x.priority)
        context_items_text = "\n".join(
            f"- [{item.type.value}] (priority {item.priority}): {item.content}"
            for item in sorted_items
        )

        custom_instructions_text = (
            f"- Additional instructions: {custom_instructions}"
            if custom_instructions
            else ""
        )

        user_prompt = USER_PROMPT_TEMPLATE.format(
            context_items_text=context_items_text,
            tone=tone.value.replace("_", " "),
            max_length=max_length,
            hashtag_count=hashtag_count,
            include_cta="Yes" if include_cta else "No",
            custom_instructions_text=custom_instructions_text,
        )

        response = requests.post(
            self.api_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.7,
                "response_format": {"type": "json_object"},
            },
            timeout=30,
        )
        response.raise_for_status()

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(strip_llm_json(content))

        # Build full text with hashtags appended
        post_text = parsed["text"]
        hashtags = parsed.get("hashtags", [])[:hashtag_count]
        if hashtags:
            hashtag_line = " ".join(f"#{tag.lstrip('#')}" for tag in hashtags)
            post_text = f"{post_text}\n\n{hashtag_line}"

        result = GeneratedContent(
            text=post_text,
            hashtags=hashtags,
            hook=parsed.get("hook", ""),
            cta=parsed.get("cta", ""),
            estimated_read_time_seconds=parsed.get("estimated_read_time_seconds", 0),
        )

        logger.info(
            f"Generated post content: {len(result.text)} chars, "
            f"{len(result.hashtags)} hashtags, tone={tone.value}"
        )

        return result
