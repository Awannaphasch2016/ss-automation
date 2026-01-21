# WF-05: AI Image Generation Setup

## Overview

WF-05 generates brand-aligned imagery for landing pages and ads using AI image generation. You can choose between two providers:

1. **Pollinations.ai** (FREE) - Recommended for testing and development
2. **OpenAI DALL-E 3** (Paid) - Higher quality, production-ready

## Quick Start

### Option 1: Pollinations.ai (FREE - No Setup Required!)

**No configuration needed!** Pollinations.ai works out of the box without any API keys or tokens.

```bash
# Nothing to configure - it just works!
python -c "from src.fulfillment.wf05_image_generator import health_check; import json; print(json.dumps(health_check(), indent=2))"
```

You should see:
```json
{
  "pollinations_configured": true,
  "active_provider": "pollinations"
}
```

**Test it:**
```bash
python test_pollinations.py
```

### Option 2: OpenAI DALL-E 3 (Paid)

1. Get API key from: https://platform.openai.com/api-keys
2. Add to `.env`:
   ```bash
   OPENAI_API_KEY=sk-your-key-here
   IMAGE_GENERATION_PROVIDER=openai
   ```
3. Test:
   ```bash
   python -c "from src.fulfillment.wf05_image_generator import health_check; import json; print(json.dumps(health_check(), indent=2))"
   ```

## Provider Comparison

| Feature | Pollinations.ai | OpenAI DALL-E 3 |
|---------|-----------------|-----------------|
| **Cost** | FREE, unlimited | ~$0.04-0.08/image |
| **Setup** | None required | API key required |
| **Quality** | Good (FLUX models) | Excellent |
| **Speed** | Fast | Fast |
| **Best For** | Testing, development | Production, client work |

## Configuration Options

### Environment Variables

```bash
# Optional: Set explicit provider (auto-detected by default)
IMAGE_GENERATION_PROVIDER=pollinations  # or 'openai'

# Optional: Pollinations token (not required!)
POLLINATION_API_TOKEN=your-token-here

# Required for OpenAI:
OPENAI_API_KEY=sk-your-key-here
```

### Provider Selection Logic

The system automatically selects the best available provider:

1. If `IMAGE_GENERATION_PROVIDER` is set → use that
2. If `OPENAI_API_KEY` is set → use OpenAI
3. Otherwise → use Pollinations.ai (always available)

## Usage in Code

### Basic Usage
```python
from src.fulfillment.wf05_image_generator import run_wf05

# Generate images (uses configured provider automatically)
package, event = run_wf05(
    client_name="Acme Corp",
    client_brief=brief_data,
    copy_package=copy_data,
)
```

### Override Provider
```python
from src.fulfillment.wf05_image_generator import ImagePrompt, generate_image

prompt = ImagePrompt(
    image_type="hero",
    prompt="A professional office environment...",
    size="1024x1024",
    style="vivid",
    quality="hd",
)

# Force specific provider
image = generate_image(prompt, provider="pollinations")
```

## Generated Image URLs

### Pollinations.ai URL Format
```
https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&enhance=true
```

These URLs are permanent and can be:
- Embedded directly in HTML
- Downloaded and saved locally
- Used in the review gallery

### DALL-E 3 URL Format
```
https://oaidalleapiprodscus.blob.core.windows.net/private/...
```

These URLs are temporary (expire after ~1 hour), so images are automatically downloaded to:
```
output/images/{client_name}/
```

## Testing

Run the test suite:
```bash
python test_pollinations.py
```

Expected output:
```
🎉 ALL TESTS PASSED!

Pollinations.ai is working perfectly!
WF-05 is ready to generate images for free.
```

## Troubleshooting

### "Image generation not configured"
**Solution:** Pollinations.ai should always be available. Check:
```python
from src.config import POLLINATIONS_CONFIGURED, IMAGE_GENERATION_CONFIGURED
print(f"Pollinations: {POLLINATIONS_CONFIGURED}")  # Should be True
print(f"Image Gen: {IMAGE_GENERATION_CONFIGURED}")  # Should be True
```

### "OpenAI API key invalid"
**Solution:**
1. Verify key at: https://platform.openai.com/api-keys
2. Check `.env` file has correct key
3. Restart Python session to reload config

### "Pollinations timeout"
**Solution:** The URL is still valid even if verification times out. Images are generated on-demand when you access the URL, so initial requests may be slow.

## Cost Optimization

### Development/Testing
- Use Pollinations.ai (FREE)
- No cost, unlimited generations

### Production
- Use Pollinations.ai for prototypes and internal review
- Switch to DALL-E 3 for final client deliverables
- Set `IMAGE_GENERATION_PROVIDER=openai` only when needed

### Hybrid Approach
```python
# Use Pollinations for draft, OpenAI for final
draft_images = run_wf05(..., provider="pollinations")
# Review with client
final_images = run_wf05(..., provider="openai")
```

## Image Sizes

Both providers support:
- `1024x1024` - Square (social posts, profile images)
- `1792x1024` - Landscape (hero images, banners)
- `1024x1792` - Portrait (stories, vertical ads)

## Next Steps

1. **Test the integration**: Run `python test_pollinations.py`
2. **Generate your first images**: Use WF-05 with real client data
3. **Review the gallery**: Open the generated HTML review gallery
4. **Upgrade if needed**: Add OpenAI key when ready for production

## References

- [Pollinations.ai Documentation](https://pollinations.ai/)
- [OpenAI DALL-E 3 API Docs](https://platform.openai.com/docs/guides/images)
- [WF-05 Implementation](../src/fulfillment/wf05_image_generator.py)
- [Test Suite](../test_pollinations.py)
