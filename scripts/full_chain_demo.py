#!/usr/bin/env python3
"""
Full Automation Chain Demo: Auto2 → Auto3 → Auto4 → Auto4-Code → Auto5

Demonstrates the complete fulfillment pipeline:
1. Auto2: Transcript → Structured Brief
2. Auto3: Brief → Copy Package
3. Auto4: Copy → Page Spec
4. Auto4-Code: Spec + Copy → HTML Landing Page
5. Auto5: Copy → Campaign Structure

Usage:
    # Run full chain with sample data
    python scripts/full_chain_demo.py --sample

    # Run full chain with real audio
    python scripts/full_chain_demo.py path/to/recording.mp3

    # Run specific automation only (requires previous output)
    python scripts/full_chain_demo.py --auto3-only --brief output/briefs/client_brief.json

Environment:
    GROQ_API_KEY - Required for Auto2 transcription
    OPENROUTER_API_KEY - Required for all LLM operations
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import GROQ_API_KEY, OPENROUTER_API_KEY

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Sample transcript for testing
SAMPLE_TRANSCRIPT = """
John (Host): Hi Sarah, thanks for joining the onboarding call today. I'm excited to learn more about GreenLeaf Landscaping.

Sarah (Client): Hi John! We've been in business for 15 years, serving the Austin area with 25 employees.

John: What services do you offer?

Sarah: Full-service landscaping - lawn maintenance to complete landscape design. We specialize in xeriscaping and native Texas plants due to water restrictions.

John: Who's your typical customer?

Sarah: Homeowners in Austin suburbs - Cedar Park, Round Rock, Lakeway. 40-60 years old, professionals or retired, homes worth $500K+. They want beautiful yards but no time to maintain them, and they care about water conservation.

John: What problems are they trying to solve?

Sarah: Lawns dying from Texas heat and water restrictions. Tired of mowing every weekend. Some just bought new homes and want to redesign. Many are embarrassed by how their yard looks compared to neighbors.

John: What makes GreenLeaf different?

Sarah: We're one of the only companies in Austin fully certified in xeriscaping. We guarantee our plants for two years - most only do 90 days. We've won Austin Chronicle Best Landscaper three years running. Over 500 completed projects with before/after photos.

John: Design preferences?

Sarah: Forest green #228B22 and warm brown. Simple, earthy logo. I like Yardzen.com and Studio McGee - clean, warm, inviting feel.

John: Tone of voice?

Sarah: Casual but professional. Friendly, approachable, not stuffy. Use "your" and "you" a lot.

John: Must-haves and must-avoids?

Sarah: Must include our two-year guarantee and xeriscaping photos. Please call us "landscape design partners", not "landscaping services". No stock photos.

John: Ad platforms?

Sarah: Focus on Meta - Facebook and Instagram. Our customers spend a lot of time there.
"""


def run_full_chain(
    client_name: str = "GreenLeaf Landscaping",
    transcript: str = None,
    audio_path: str = None,
) -> dict:
    """
    Run the complete Auto2 → Auto5 chain.

    Returns dict with all outputs.
    """
    from src.fulfillment import (
        run_auto2, emit_brief_extracted,
        run_auto3, emit_copy_package_ready,
        run_auto4, emit_page_spec_ready,
        run_auto4_code, emit_page_generated,
        run_auto5, emit_foundation_ready,
    )

    results = {
        "client_name": client_name,
        "auto2": None,
        "auto3": None,
        "auto4": None,
        "auto4_code": None,
        "auto5": None,
    }

    # =========================================================================
    # AUTO2: Transcript → Brief
    # =========================================================================
    print("\n" + "=" * 70)
    print("AUTO2: Transcript → Structured Client Brief")
    print("=" * 70)

    auto2_result = run_auto2(
        client_name=client_name,
        audio_path=audio_path,
        transcript=transcript,
        save_local=True,
    )

    results["auto2"] = {
        "completeness": auto2_result.completeness_score,
        "missing_fields": auto2_result.missing_fields,
    }

    emit_brief_extracted(auto2_result)

    print(f"\nBrief extracted: {auto2_result.completeness_score:.0%} complete")
    if auto2_result.missing_fields:
        print(f"Missing: {auto2_result.missing_fields}")

    # =========================================================================
    # AUTO3: Brief → Copy Package
    # =========================================================================
    print("\n" + "=" * 70)
    print("AUTO3: Brief → Copy & Messaging Package")
    print("=" * 70)

    auto3_result = run_auto3(
        client_name=client_name,
        brief=auto2_result.brief,
        save_local=True,
    )

    results["auto3"] = {
        "has_messaging": bool(auto3_result.copy_package.messaging_foundation),
        "has_landing_page": bool(auto3_result.copy_package.landing_page_copy),
        "has_meta_ads": bool(auto3_result.copy_package.ad_copy_meta),
        "has_google_ads": bool(auto3_result.copy_package.ad_copy_google),
        "tokens": auto3_result.copy_package.total_tokens,
    }

    emit_copy_package_ready(auto3_result)

    print(f"\nCopy package generated:")
    print(f"  Messaging Foundation: {'Yes' if results['auto3']['has_messaging'] else 'No'}")
    print(f"  Landing Page Copy: {'Yes' if results['auto3']['has_landing_page'] else 'No'}")
    print(f"  Meta Ad Copy: {'Yes' if results['auto3']['has_meta_ads'] else 'No'}")
    print(f"  Google Ad Copy: {'Yes' if results['auto3']['has_google_ads'] else 'No'}")
    print(f"  Total tokens: {results['auto3']['tokens']}")

    # =========================================================================
    # AUTO4: Copy → Page Spec
    # =========================================================================
    print("\n" + "=" * 70)
    print("AUTO4: Copy → Page Specification")
    print("=" * 70)

    auto4_result = run_auto4(
        client_name=client_name,
        brief=auto2_result.brief,
        landing_page_copy=auto3_result.copy_package.landing_page_copy,
        save_local=True,
    )

    results["auto4"] = {
        "section_count": len(auto4_result.page_spec.spec.get("sections", [])),
        "has_design_tokens": bool(auto4_result.page_spec.spec.get("design_tokens")),
        "tokens": auto4_result.page_spec.tokens,
    }

    emit_page_spec_ready(auto4_result)

    print(f"\nPage spec generated:")
    print(f"  Sections: {results['auto4']['section_count']}")
    print(f"  Design Tokens: {'Yes' if results['auto4']['has_design_tokens'] else 'No'}")
    print(f"  Tokens: {results['auto4']['tokens']}")

    # =========================================================================
    # AUTO4-CODE: Spec + Copy → HTML Page
    # =========================================================================
    print("\n" + "=" * 70)
    print("AUTO4-CODE: Spec + Copy → HTML Landing Page")
    print("=" * 70)

    design_tokens = auto4_result.page_spec.spec.get("design_tokens", {})

    auto4_code_result = run_auto4_code(
        client_name=client_name,
        design_tokens=design_tokens,
        landing_page_copy=auto3_result.copy_package.landing_page_copy,
        brief=auto2_result.brief,
        save_local=True,
    )

    results["auto4_code"] = {
        "html_size": len(auto4_code_result.page.html_code),
        "local_path": auto4_code_result.local_path,
        "tokens": auto4_code_result.page.tokens,
    }

    emit_page_generated(auto4_code_result)

    print(f"\nLanding page generated:")
    print(f"  HTML Size: {results['auto4_code']['html_size']:,} chars")
    print(f"  Tokens: {results['auto4_code']['tokens']:,}")
    print(f"  Local Path: {results['auto4_code']['local_path']}")

    # =========================================================================
    # AUTO5: Copy → Campaign Structure
    # =========================================================================
    print("\n" + "=" * 70)
    print("AUTO5: Copy → Campaign Structure & Tracking")
    print("=" * 70)

    auto5_result = run_auto5(
        client_name=client_name,
        brief=auto2_result.brief,
        ad_copy_meta=auto3_result.copy_package.ad_copy_meta,
        ad_copy_google=auto3_result.copy_package.ad_copy_google,
        save_local=True,
    )

    results["auto5"] = {
        "has_meta_campaigns": bool(auto5_result.campaign_structure.meta_campaigns),
        "has_google_campaigns": bool(auto5_result.campaign_structure.google_campaigns),
        "has_tracking": bool(auto5_result.campaign_structure.tracking_checklist),
        "tokens": auto5_result.campaign_structure.total_tokens,
    }

    emit_foundation_ready(auto5_result)

    print(f"\nCampaign structure generated:")
    print(f"  Meta Campaigns: {'Yes' if results['auto5']['has_meta_campaigns'] else 'No'}")
    print(f"  Google Campaigns: {'Yes' if results['auto5']['has_google_campaigns'] else 'No'}")
    print(f"  Tracking Checklist: {'Yes' if results['auto5']['has_tracking'] else 'No'}")
    print(f"  Tokens: {results['auto5']['tokens']}")

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 70)
    print("CHAIN COMPLETE - FOUNDATION READY")
    print("=" * 70)

    total_tokens = (
        results["auto3"]["tokens"] +
        results["auto4"]["tokens"] +
        results["auto4_code"]["tokens"] +
        results["auto5"]["tokens"]
    )

    print(f"\nClient: {client_name}")
    print(f"Total LLM tokens: {total_tokens}")
    print(f"\nOutput files saved to:")
    print(f"  output/briefs/{client_name.lower().replace(' ', '_')}_brief.json")
    print(f"  output/copy/{client_name.lower().replace(' ', '_')}_*.json")
    print(f"  output/page_specs/{client_name.lower().replace(' ', '_')}_page_spec.json")
    print(f"  output/pages/{client_name.lower().replace(' ', '_')}/index.html")
    print(f"  output/campaigns/{client_name.lower().replace(' ', '_')}_*.json")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Full Automation Chain: Auto2 → Auto5"
    )
    parser.add_argument("audio_path", nargs="?", help="Path to audio file")
    parser.add_argument("--sample", action="store_true", help="Use sample transcript")
    parser.add_argument("--client", default="GreenLeaf Landscaping", help="Client name")

    args = parser.parse_args()

    if not args.audio_path and not args.sample:
        print("Error: Must provide audio file path or use --sample flag")
        print("Usage: python scripts/full_chain_demo.py --sample")
        sys.exit(1)

    if not OPENROUTER_API_KEY:
        print("Error: OPENROUTER_API_KEY not configured")
        sys.exit(1)

    if args.audio_path and not GROQ_API_KEY:
        print("Error: GROQ_API_KEY not configured (needed for transcription)")
        sys.exit(1)

    try:
        results = run_full_chain(
            client_name=args.client,
            transcript=SAMPLE_TRANSCRIPT.strip() if args.sample else None,
            audio_path=args.audio_path,
        )

        # Save summary
        from src.config import PROJECT_ROOT
        summary_path = PROJECT_ROOT / "output" / "chain_summary.json"
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with open(summary_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nSummary saved to: {summary_path}")

    except Exception as e:
        logger.error(f"Chain failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
