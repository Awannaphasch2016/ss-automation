#!/usr/bin/env python3
"""
Quick test of Pollinations.ai integration in WF-05.
"""

import logging
from pathlib import Path

from src.fulfillment.wf05_image_generator import (
    ImagePrompt,
    generate_image_pollinations,
    generate_image,
    health_check,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_pollinations():
    """Test Pollinations.ai image generation."""

    # Check health
    print("\n" + "=" * 60)
    print("WF-05 Health Check")
    print("=" * 60)
    import json
    print(json.dumps(health_check(), indent=2))

    # Create a test prompt
    prompt = ImagePrompt(
        image_type="hero",
        prompt="A professional modern office environment with diverse team collaborating, bright natural lighting, business casual atmosphere",
        size="1024x1024",
        style="vivid",
        quality="hd",
    )

    print("\n" + "=" * 60)
    print("Testing Pollinations.ai Image Generation")
    print("=" * 60)
    print(f"Prompt: {prompt.prompt}")
    print(f"Size: {prompt.size}")

    # Generate image using Pollinations
    result = generate_image_pollinations(prompt)

    print("\n" + "=" * 60)
    print("Result")
    print("=" * 60)
    print(f"Image Type: {result.image_type}")
    print(f"URL: {result.url}")
    print(f"Error: {result.error}")

    if result.url and not result.error:
        print("\n✅ SUCCESS! Image generated via Pollinations.ai")
        print(f"\nView image: {result.url}")
        print("\nYou can paste this URL in your browser to see the generated image.")
        return True
    else:
        print(f"\n❌ FAILED: {result.error}")
        return False


def test_provider_router():
    """Test the provider routing logic."""

    prompt = ImagePrompt(
        image_type="test",
        prompt="A test image",
        size="1024x1024",
        style="vivid",
        quality="standard",
    )

    print("\n" + "=" * 60)
    print("Testing Provider Router")
    print("=" * 60)

    # Test with default provider (should be pollinations)
    result = generate_image(prompt, provider=None)
    print(f"Default provider result: error={result.error}, has_url={bool(result.url)}")

    # Test with explicit pollinations
    result = generate_image(prompt, provider="pollinations")
    print(f"Explicit pollinations result: error={result.error}, has_url={bool(result.url)}")

    if result.url and not result.error:
        print("\n✅ Provider routing works!")
        return True
    else:
        print(f"\n❌ Provider routing failed: {result.error}")
        return False


if __name__ == "__main__":
    success1 = test_pollinations()
    success2 = test_provider_router()

    if success1 and success2:
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 60)
        print("\nPollinations.ai is working perfectly!")
        print("WF-05 is ready to generate images for free.")
    else:
        print("\n" + "=" * 60)
        print("⚠️ SOME TESTS FAILED")
        print("=" * 60)
