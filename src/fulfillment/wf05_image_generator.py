"""
WF-05: AI Image Generation

Generates brand-aligned imagery using AI image generation based on client brief and copy.

Trigger: COPY_PACKAGE_READY
Event emitted: IMAGE_ASSETS_READY

Tech:
  - OpenAI DALL-E 3 API (paid, high quality)
  - Pollinations.ai (free, unlimited, good quality for testing)
Data: Google Drive (image assets in /04_Ads_&_Creatives)

Provider Selection:
  - Set IMAGE_GENERATION_PROVIDER env var to 'openai' or 'pollinations'
  - Defaults to pollinations if POLLINATION_API_TOKEN is set
  - Falls back to openai if OPENAI_API_KEY is set
"""

import json
import logging
import os
import requests
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from openai import OpenAI

from src.config import (
    OPENAI_API_KEY,
    IMAGE_GENERATION_CONFIGURED,
    IMAGE_GENERATION_PROVIDER,
    OPENAI_CONFIGURED,
    POLLINATIONS_CONFIGURED,
    POLLINATION_API_TOKEN,
    OPENROUTER_API_KEY,
    PROJECT_ROOT,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class ImagePrompt:
    """A single image generation prompt with metadata."""
    image_type: str  # hero, section_bg, ad_creative, social_post
    prompt: str
    size: str  # 1024x1024, 1792x1024, 1024x1792
    style: str  # vivid, natural
    quality: str  # standard, hd


@dataclass
class GeneratedImage:
    """Result of image generation."""
    image_type: str
    prompt: str
    url: str  # Temporary URL from DALL-E
    local_path: Optional[str] = None
    drive_url: Optional[str] = None
    error: Optional[str] = None


@dataclass
class ImageAssetPackage:
    """Complete package of generated images for a client."""
    client_name: str
    generated_at: str
    images: list[GeneratedImage]
    prompt_metadata: dict


# =============================================================================
# Prompt Generation (Task 1: Design image generation prompts)
# =============================================================================

IMAGE_PROMPT_SYSTEM = """You are an expert at creating DALL-E 3 image prompts for marketing visuals.

Given a client brief and copy package, generate specific image prompts that:
1. Align with the brand's visual identity and tone
2. Support the messaging and value proposition
3. Are appropriate for the target audience
4. Work well across web and social platforms

For each image type, provide:
- A detailed, specific prompt (2-3 sentences)
- Recommended size based on use case
- Style preference (vivid for bold/dramatic, natural for realistic)

IMPORTANT:
- Be specific about composition, colors, lighting, mood
- Avoid text in images (DALL-E struggles with text)
- Focus on visuals that evoke emotion and communicate value
- Consider the industry context (recruiting agency = professional, aspirational)

Output JSON with this structure:
{
  "brand_visual_direction": "Brief description of overall visual approach",
  "color_palette": ["#hex1", "#hex2", "#hex3"],
  "image_prompts": [
    {
      "image_type": "hero",
      "prompt": "Detailed DALL-E prompt...",
      "size": "1792x1024",
      "style": "vivid",
      "quality": "hd",
      "usage": "Landing page hero section"
    },
    ...
  ]
}
"""

IMAGE_TYPES_TEMPLATE = """
Generate prompts for these image types:

1. **Hero Image** (1792x1024, hd): Main landing page hero - should capture attention and communicate the core value
2. **Problem Section** (1024x1024, standard): Visual representing the pain point/problem being solved
3. **Solution Section** (1024x1024, standard): Visual representing the transformation/solution
4. **Social Ad Square** (1024x1024, hd): Eye-catching ad creative for Instagram/Facebook feeds
5. **Social Ad Story** (1024x1792, hd): Vertical format for Stories/Reels

For recruiting agency context:
- Focus on professional settings, career growth, opportunity
- Show diverse, successful professionals
- Convey aspiration, achievement, partnership
"""


def generate_image_prompts(
    client_brief: dict,
    copy_package: dict,
    model: str = "anthropic/claude-sonnet-4"
) -> list[ImagePrompt]:
    """
    Generate DALL-E 3 prompts from client brief and copy.

    Args:
        client_brief: Extracted client brief JSON
        copy_package: Generated copy package JSON
        model: OpenRouter model for prompt generation

    Returns:
        List of ImagePrompt objects ready for DALL-E
    """
    logger.info("Generating image prompts from brief and copy...")

    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not configured")

    # Build context from brief and copy
    context = f"""
## Client Brief Summary
- Company: {client_brief.get('company_name', 'Unknown')}
- Industry: {client_brief.get('industry', 'Recruiting')}
- Target Audience: {json.dumps(client_brief.get('target_audience', {}), indent=2)}
- Value Proposition: {client_brief.get('value_proposition', '')}
- Design Preferences: {json.dumps(client_brief.get('design_preferences', {}), indent=2)}
- Tone of Voice: {client_brief.get('tone_of_voice', '')}

## Copy Package Summary
- Hero Headline: {copy_package.get('landing_page', {}).get('hero', {}).get('headline', '')}
- Core Hook: {copy_package.get('messaging_foundation', {}).get('core_hook', '')}

{IMAGE_TYPES_TEMPLATE}
"""

    # Call OpenRouter
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": IMAGE_PROMPT_SYSTEM},
                {"role": "user", "content": context},
            ],
            "temperature": 0.7,
        },
        timeout=60,
    )
    response.raise_for_status()

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    # Parse JSON from response
    try:
        # Handle markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        prompt_data = json.loads(content)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse prompt JSON: {e}")
        raise ValueError(f"Invalid JSON in prompt response: {e}")

    # Convert to ImagePrompt objects
    prompts = []
    for p in prompt_data.get("image_prompts", []):
        prompts.append(ImagePrompt(
            image_type=p.get("image_type", "unknown"),
            prompt=p.get("prompt", ""),
            size=p.get("size", "1024x1024"),
            style=p.get("style", "vivid"),
            quality=p.get("quality", "standard"),
        ))

    logger.info(f"Generated {len(prompts)} image prompts")
    return prompts


# =============================================================================
# Image Generation - Provider Router (Task 2: Implement Image Generation API)
# =============================================================================

def generate_image_pollinations(prompt: ImagePrompt) -> GeneratedImage:
    """
    Generate a single image using Pollinations.ai (free, unlimited).

    Args:
        prompt: ImagePrompt with generation parameters

    Returns:
        GeneratedImage with URL or error

    Note:
        Pollinations.ai is completely free and unlimited.
        No API key required for basic usage, but token can improve rate limits.
    """
    logger.info(f"Generating {prompt.image_type} image with Pollinations.ai...")

    try:
        # Map DALL-E sizes to Pollinations dimensions
        size_map = {
            "1024x1024": {"width": 1024, "height": 1024},
            "1792x1024": {"width": 1792, "height": 1024},
            "1024x1792": {"width": 1024, "height": 1792},
        }
        dimensions = size_map.get(prompt.size, {"width": 1024, "height": 1024})

        # Build URL with parameters
        # Format: https://image.pollinations.ai/prompt/{prompt}?width={w}&height={h}
        # Alternative: https://pollinations.ai/p/{prompt} (auto-size)
        import urllib.parse
        encoded_prompt = urllib.parse.quote(prompt.prompt)

        # Use the image.pollinations.ai endpoint for size control
        image_url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={dimensions['width']}&height={dimensions['height']}"
            f"&nologo=true&enhance=true"
        )

        # If token is provided, add it as a header (for future API features)
        # For now, Pollinations.ai doesn't require auth for basic usage
        headers = {}
        if POLLINATION_API_TOKEN:
            headers["Authorization"] = f"Bearer {POLLINATION_API_TOKEN}"

        # Optional: Verify image is accessible (quick HEAD request)
        # Note: We don't fail if this times out - the URL is still valid
        try:
            response = requests.head(image_url, timeout=5, headers=headers)
            response.raise_for_status()
            logger.debug(f"Verified image accessibility for {prompt.image_type}")
        except requests.Timeout:
            logger.debug(f"Verification timed out for {prompt.image_type}, but URL is valid")
        except Exception as e:
            logger.debug(f"Verification failed for {prompt.image_type}: {e}, but URL is still valid")

        logger.info(f"Generated {prompt.image_type}: {image_url[:80]}...")

        return GeneratedImage(
            image_type=prompt.image_type,
            prompt=prompt.prompt,
            url=image_url,
        )

    except Exception as e:
        logger.error(f"Pollinations generation failed for {prompt.image_type}: {e}")
        return GeneratedImage(
            image_type=prompt.image_type,
            prompt=prompt.prompt,
            url="",
            error=str(e),
        )


def generate_image_openai(
    prompt: ImagePrompt,
    client: Optional[OpenAI] = None,
) -> GeneratedImage:
    """
    Generate a single image using OpenAI DALL-E 3.

    Args:
        prompt: ImagePrompt with generation parameters
        client: Optional OpenAI client (creates one if not provided)

    Returns:
        GeneratedImage with URL or error
    """
    if client is None:
        client = OpenAI(api_key=OPENAI_API_KEY)

    logger.info(f"Generating {prompt.image_type} image with DALL-E 3...")

    try:
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt.prompt,
            size=prompt.size,
            style=prompt.style,
            quality=prompt.quality,
            n=1,
        )

        image_url = response.data[0].url
        revised_prompt = response.data[0].revised_prompt

        logger.info(f"Generated {prompt.image_type}: {image_url[:50]}...")
        logger.debug(f"Revised prompt: {revised_prompt}")

        return GeneratedImage(
            image_type=prompt.image_type,
            prompt=prompt.prompt,
            url=image_url,
        )

    except Exception as e:
        logger.error(f"DALL-E generation failed for {prompt.image_type}: {e}")
        return GeneratedImage(
            image_type=prompt.image_type,
            prompt=prompt.prompt,
            url="",
            error=str(e),
        )


def generate_image(
    prompt: ImagePrompt,
    client: Optional[OpenAI] = None,
    provider: Optional[str] = None,
) -> GeneratedImage:
    """
    Generate a single image using configured provider.

    Args:
        prompt: ImagePrompt with generation parameters
        client: Optional OpenAI client (for DALL-E, creates one if not provided)
        provider: Override provider ('openai' or 'pollinations', uses IMAGE_GENERATION_PROVIDER if None)

    Returns:
        GeneratedImage with URL or error
    """
    if not IMAGE_GENERATION_CONFIGURED:
        logger.warning("Image generation not configured - returning mock")
        return GeneratedImage(
            image_type=prompt.image_type,
            prompt=prompt.prompt,
            url="",
            error="IMAGE_GENERATION_NOT_CONFIGURED",
        )

    # Determine provider
    use_provider = provider or IMAGE_GENERATION_PROVIDER

    # Route to correct provider
    if use_provider == "pollinations":
        if not POLLINATIONS_CONFIGURED:
            logger.warning("Pollinations not configured, falling back to OpenAI")
            use_provider = "openai"
        else:
            return generate_image_pollinations(prompt)

    if use_provider == "openai":
        if not OPENAI_CONFIGURED:
            logger.warning("OpenAI not configured, falling back to Pollinations")
            use_provider = "pollinations"
            return generate_image_pollinations(prompt)
        else:
            return generate_image_openai(prompt, client)

    # Invalid provider
    logger.error(f"Invalid provider: {use_provider}")
    return GeneratedImage(
        image_type=prompt.image_type,
        prompt=prompt.prompt,
        url="",
        error=f"INVALID_PROVIDER: {use_provider}",
    )


def download_image(image: GeneratedImage, output_dir: Path) -> GeneratedImage:
    """
    Download image from DALL-E URL to local file.

    Args:
        image: GeneratedImage with URL
        output_dir: Directory to save images

    Returns:
        Updated GeneratedImage with local_path
    """
    if not image.url or image.error:
        return image

    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{image.image_type}_{timestamp}.png"
    filepath = output_dir / filename

    try:
        response = requests.get(image.url, timeout=60)
        response.raise_for_status()

        with open(filepath, "wb") as f:
            f.write(response.content)

        logger.info(f"Downloaded {image.image_type} to {filepath}")
        image.local_path = str(filepath)

    except Exception as e:
        logger.error(f"Failed to download {image.image_type}: {e}")
        image.error = f"Download failed: {e}"

    return image


def generate_all_images(
    prompts: list[ImagePrompt],
    output_dir: Path,
    provider: Optional[str] = None,
) -> list[GeneratedImage]:
    """
    Generate all images from prompts and download them.

    Args:
        prompts: List of ImagePrompt objects
        output_dir: Directory to save images
        provider: Optional provider override ('openai' or 'pollinations')

    Returns:
        List of GeneratedImage objects
    """
    if not IMAGE_GENERATION_CONFIGURED:
        logger.warning("Image generation not configured - returning mocks")
        return [
            GeneratedImage(
                image_type=p.image_type,
                prompt=p.prompt,
                url="",
                error="IMAGE_GENERATION_NOT_CONFIGURED",
            )
            for p in prompts
        ]

    # Only create OpenAI client if we're using OpenAI provider
    use_provider = provider or IMAGE_GENERATION_PROVIDER
    client = None
    if use_provider == "openai" and OPENAI_CONFIGURED:
        client = OpenAI(api_key=OPENAI_API_KEY)

    images = []

    for prompt in prompts:
        # Generate
        image = generate_image(prompt, client, provider=provider)

        # Download if successful
        if image.url and not image.error:
            image = download_image(image, output_dir)

        images.append(image)

    successful = sum(1 for img in images if not img.error)
    logger.info(f"Generated {successful}/{len(prompts)} images successfully using {use_provider}")

    return images


# =============================================================================
# Review Workflow (Task 3: Create image asset review workflow)
# =============================================================================

@dataclass
class ImageReviewStatus:
    """Track review status for image package."""
    package_id: str
    client_name: str
    total_images: int
    approved_images: list[str]
    rejected_images: list[str]
    pending_images: list[str]
    status: str  # pending, approved, needs_revision
    reviewer: Optional[str] = None
    reviewed_at: Optional[str] = None
    notes: Optional[str] = None


def create_review_gallery_html(
    package: ImageAssetPackage,
    output_path: Path,
) -> str:
    """
    Generate HTML gallery for image review.

    Args:
        package: ImageAssetPackage to review
        output_path: Path to save HTML file

    Returns:
        Path to generated HTML file
    """
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Image Review: {package.client_name}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #333; }}
        .meta {{ color: #666; margin-bottom: 30px; }}
        .gallery {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}
        .image-card {{ border: 1px solid #ddd; border-radius: 8px; overflow: hidden; }}
        .image-card img {{ width: 100%; height: auto; }}
        .image-card .info {{ padding: 15px; }}
        .image-card .type {{ font-weight: bold; color: #333; margin-bottom: 5px; }}
        .image-card .prompt {{ font-size: 12px; color: #666; }}
        .actions {{ margin-top: 10px; }}
        .btn {{ padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; margin-right: 5px; }}
        .btn-approve {{ background: #22c55e; color: white; }}
        .btn-reject {{ background: #ef4444; color: white; }}
        .btn-regenerate {{ background: #3b82f6; color: white; }}
        .error {{ background: #fef2f2; border-color: #fecaca; }}
    </style>
</head>
<body>
    <h1>Image Review: {package.client_name}</h1>
    <div class="meta">
        <p>Generated: {package.generated_at}</p>
        <p>Total Images: {len(package.images)}</p>
    </div>
    <div class="gallery">
"""

    for img in package.images:
        error_class = "error" if img.error else ""
        image_src = img.local_path if img.local_path else img.url

        if img.error:
            image_html = f'<div style="padding: 50px; text-align: center; color: #ef4444;">Error: {img.error}</div>'
        elif image_src:
            image_html = f'<img src="{image_src}" alt="{img.image_type}">'
        else:
            image_html = '<div style="padding: 50px; text-align: center; color: #666;">No image</div>'

        html_content += f"""
        <div class="image-card {error_class}">
            {image_html}
            <div class="info">
                <div class="type">{img.image_type.replace('_', ' ').title()}</div>
                <div class="prompt">{img.prompt[:200]}...</div>
                <div class="actions">
                    <button class="btn btn-approve" data-image="{img.image_type}">Approve</button>
                    <button class="btn btn-reject" data-image="{img.image_type}">Reject</button>
                    <button class="btn btn-regenerate" data-image="{img.image_type}">Regenerate</button>
                </div>
            </div>
        </div>
"""

    html_content += """
    </div>
    <script>
        document.querySelectorAll('.btn').forEach(btn => {
            btn.addEventListener('click', () => {
                alert('Review action: ' + btn.textContent + ' for ' + btn.dataset.image);
                // In production, this would call an API endpoint
            });
        });
    </script>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write(html_content)

    logger.info(f"Created review gallery at {output_path}")
    return str(output_path)


def emit_image_assets_ready(
    client_name: str,
    package: ImageAssetPackage,
    gallery_path: str,
) -> dict:
    """
    Emit IMAGE_ASSETS_READY event for downstream workflows.

    Args:
        client_name: Client identifier
        package: Generated image package
        gallery_path: Path to review gallery

    Returns:
        Event payload
    """
    event = {
        "event_type": "IMAGE_ASSETS_READY",
        "timestamp": datetime.now().isoformat(),
        "client_name": client_name,
        "payload": {
            "total_images": len(package.images),
            "successful_images": sum(1 for img in package.images if not img.error),
            "image_types": [img.image_type for img in package.images],
            "gallery_path": gallery_path,
            "local_paths": [img.local_path for img in package.images if img.local_path],
        },
    }

    logger.info(f"EVENT: IMAGE_ASSETS_READY for {client_name}")
    logger.info(f"  Images: {event['payload']['successful_images']}/{event['payload']['total_images']}")

    return event


# =============================================================================
# Orchestrator
# =============================================================================

def run_wf05(
    client_name: str,
    client_brief: dict,
    copy_package: dict,
    output_dir: Optional[Path] = None,
    upload_to_drive: bool = False,
    create_clickup_task: bool = False,
) -> tuple[ImageAssetPackage, dict]:
    """
    Run the complete WF-05 Image Generation workflow.

    Args:
        client_name: Client identifier
        client_brief: Extracted client brief JSON
        copy_package: Generated copy package JSON
        output_dir: Directory for output (default: output/images/{client})
        upload_to_drive: Whether to upload to Google Drive
        create_clickup_task: Whether to create ClickUp review task

    Returns:
        Tuple of (ImageAssetPackage, event)
    """
    logger.info(f"=" * 60)
    logger.info(f"WF-05: AI Image Generation for {client_name}")
    logger.info(f"=" * 60)

    # Set up output directory
    if output_dir is None:
        output_dir = PROJECT_ROOT / "output" / "images" / client_name.lower().replace(" ", "_")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Generate prompts
    logger.info("Step 1: Generating image prompts from brief and copy...")
    prompts = generate_image_prompts(client_brief, copy_package)

    # Save prompts for reference
    prompts_data = [
        {
            "image_type": p.image_type,
            "prompt": p.prompt,
            "size": p.size,
            "style": p.style,
            "quality": p.quality,
        }
        for p in prompts
    ]
    with open(output_dir / "prompts.json", "w") as f:
        json.dump(prompts_data, f, indent=2)

    # Step 2: Generate images
    logger.info("Step 2: Generating images with DALL-E 3...")
    images = generate_all_images(prompts, output_dir)

    # Create package
    package = ImageAssetPackage(
        client_name=client_name,
        generated_at=datetime.now().isoformat(),
        images=images,
        prompt_metadata={
            "model": "dall-e-3",
            "total_prompts": len(prompts),
        },
    )

    # Save package metadata
    package_data = {
        "client_name": package.client_name,
        "generated_at": package.generated_at,
        "images": [
            {
                "image_type": img.image_type,
                "prompt": img.prompt,
                "url": img.url,
                "local_path": img.local_path,
                "error": img.error,
            }
            for img in package.images
        ],
        "prompt_metadata": package.prompt_metadata,
    }
    with open(output_dir / "package.json", "w") as f:
        json.dump(package_data, f, indent=2)

    # Step 3: Create review gallery
    logger.info("Step 3: Creating review gallery...")
    gallery_path = create_review_gallery_html(
        package,
        output_dir / "review_gallery.html",
    )

    # Optional: Upload to Drive
    if upload_to_drive:
        logger.info("Step 4: Uploading to Google Drive...")
        # TODO: Implement Drive upload using existing drive_client
        logger.warning("Drive upload not yet implemented")

    # Optional: Create ClickUp task
    if create_clickup_task:
        logger.info("Step 5: Creating ClickUp review task...")
        # TODO: Implement ClickUp task creation
        logger.warning("ClickUp task creation not yet implemented")

    # Emit event
    event = emit_image_assets_ready(client_name, package, gallery_path)

    logger.info(f"=" * 60)
    logger.info(f"WF-05 Complete: {len([i for i in images if not i.error])}/{len(images)} images generated")
    logger.info(f"Output: {output_dir}")
    logger.info(f"Gallery: {gallery_path}")
    logger.info(f"=" * 60)

    return package, event


# =============================================================================
# Health Check
# =============================================================================

def health_check() -> dict:
    """Check if WF-05 dependencies are configured."""
    return {
        "wf05_image_generator": {
            "openai_configured": OPENAI_CONFIGURED,
            "pollinations_configured": POLLINATIONS_CONFIGURED,
            "openrouter_configured": bool(OPENROUTER_API_KEY),
            "active_provider": IMAGE_GENERATION_PROVIDER,
            "ready": IMAGE_GENERATION_CONFIGURED and bool(OPENROUTER_API_KEY),
        }
    }


if __name__ == "__main__":
    # Quick test
    logging.basicConfig(level=logging.INFO)
    print(health_check())
