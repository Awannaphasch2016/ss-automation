#!/usr/bin/env python3
"""
Test Auto4 Code Generator with sample data.

Usage:
    doppler run -p ss-automation -c dev -- python scripts/test_auto4_code.py
"""

import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import PROJECT_ROOT


def main():
    """Test Auto4 code generation with existing sample data."""
    from src.fulfillment.wf06_generate_landing import run_auto4_code, emit_page_generated

    print("=" * 70)
    print("AUTO4 CODE GENERATOR TEST")
    print("=" * 70)

    # Load existing page spec
    spec_path = PROJECT_ROOT / "output" / "page_specs" / "greenleaf_landscaping_page_spec.json"
    if not spec_path.exists():
        print(f"Error: Page spec not found at {spec_path}")
        print("Run full_chain_demo.py first to generate sample data.")
        sys.exit(1)

    with open(spec_path) as f:
        page_spec_data = json.load(f)

    # Load existing landing page copy
    copy_path = PROJECT_ROOT / "output" / "copy" / "greenleaf_landscaping_landing_page.json"
    if not copy_path.exists():
        print(f"Error: Landing page copy not found at {copy_path}")
        print("Run full_chain_demo.py first to generate sample data.")
        sys.exit(1)

    with open(copy_path) as f:
        landing_page_copy = json.load(f)

    # Extract design tokens from page spec
    design_tokens = page_spec_data.get("spec", {}).get("design_tokens", {})
    client_name = page_spec_data.get("client_name", "GreenLeaf Landscaping")

    print(f"\nClient: {client_name}")
    print(f"Design tokens: {len(design_tokens)} categories")
    print(f"Copy sections: {len(landing_page_copy)} sections")

    # Generate the landing page
    print("\nGenerating HTML landing page...")
    print("-" * 40)

    result = run_auto4_code(
        client_name=client_name,
        design_tokens=design_tokens,
        landing_page_copy=landing_page_copy,
        brief=None,  # Optional context
        save_local=True,
    )

    # Emit event
    emit_page_generated(result)

    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)

    print(f"\nGenerated: {result.is_complete}")
    print(f"HTML size: {len(result.page.html_code):,} characters")
    print(f"Model: {result.page.model}")
    print(f"Tokens: {result.page.tokens:,}")
    print(f"Local path: {result.local_path}")

    # Validate HTML structure
    html = result.page.html_code
    checks = {
        "Starts with DOCTYPE": html.strip().lower().startswith("<!doctype"),
        "Has <html> tag": "<html" in html.lower(),
        "Has <head> tag": "<head" in html.lower(),
        "Has <body> tag": "<body" in html.lower(),
        "Has </html> tag": "</html>" in html.lower(),
        "Has <style> tag": "<style" in html.lower(),
        "Contains hero section": "hero" in html.lower(),
        "Contains CTA button": "cta" in html.lower() or "consultation" in html.lower(),
    }

    print("\nHTML Validation:")
    all_passed = True
    for check, passed in checks.items():
        status = "✓" if passed else "✗"
        print(f"  {status} {check}")
        if not passed:
            all_passed = False

    if all_passed:
        print("\n✅ All validations passed!")
        print(f"\nOpen in browser: file://{result.local_path}")
    else:
        print("\n⚠️  Some validations failed - check generated HTML")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
