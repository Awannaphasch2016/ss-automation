#!/usr/bin/env python3
"""
Auto2 Pipeline Demo: Onboarding Call → Structured Client Brief

This script demonstrates the full Auto2 pipeline:
1. Transcribe audio file using Groq Whisper
2. Extract structured brief using OpenRouter LLM
3. Validate completeness and generate follow-up questions

Usage:
    # With audio file:
    python scripts/auto2_pipeline_demo.py path/to/recording.mp3

    # With sample transcript (for testing without audio):
    python scripts/auto2_pipeline_demo.py --sample

    # Test transcription only:
    python scripts/auto2_pipeline_demo.py path/to/recording.mp3 --transcribe-only

Environment:
    GROQ_API_KEY - Required for transcription
    OPENROUTER_API_KEY - Required for brief extraction
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import GROQ_API_KEY, OPENROUTER_API_KEY
from src.transcription.groq_whisper import transcribe_meeting_recording, health_check as groq_health
from src.fulfillment.brief_extractor import BriefExtractor, generate_followup_questions

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


SAMPLE_TRANSCRIPT = """
John (Host): Hi Sarah, thanks for joining the onboarding call today. I'm excited to learn more about GreenLeaf Landscaping and how we can help with your marketing.

Sarah (Client): Hi John! Yes, I'm really looking forward to this. We've been in business for 15 years now, serving the Austin area, and we're ready to grow.

John: That's great to hear. Tell me a bit about your company - what services do you offer?

Sarah: We're a full-service landscaping company. We do everything from lawn maintenance to complete landscape design and installation. We specialize in xeriscaping and native Texas plants, which is a big deal here because of water restrictions. We have about 25 employees now.

John: Xeriscaping is definitely in demand. Who's your typical customer?

Sarah: Mostly homeowners in the Austin suburbs - places like Cedar Park, Round Rock, and Lakeway. They're usually 40 to 60 years old, professionals or retired, with homes worth $500K and up. They want beautiful yards but don't have time to maintain them themselves, and they care about water conservation.

John: What problems are they trying to solve when they come to you?

Sarah: Oh, a few things. Their lawns are dying because of the Texas heat and water restrictions. They're tired of mowing every weekend. Some have just bought a new home and want to completely redesign the yard. And many are embarrassed by how their yard looks compared to neighbors.

John: And what do they want as the end result?

Sarah: They want a beautiful, low-maintenance yard that survives Texas summers. They want to impress guests and feel proud when they pull into the driveway. And they want to know they're being responsible with water.

John: Perfect. What makes GreenLeaf different from other landscapers?

Sarah: We're one of the only companies in Austin that's fully certified in xeriscaping. We guarantee our plants for two years - most only do 90 days. We've won the Austin Chronicle Best Landscaper award three years running. And we have before/after photos from over 500 projects we've completed.

John: Those are strong differentiators. Now let's talk about design. Do you have brand colors?

Sarah: Yes, we use forest green - like #228B22 - and a warm brown. Our logo is simple and earthy.

John: Any websites whose look you admire?

Sarah: I really like how clean Yardzen.com looks. Also Studio McGee - they have this warm, inviting feel that I'd love to capture.

John: For the tone of voice - should we be formal or casual?

Sarah: Casual but professional. We're friendly, approachable. Not stuffy. Our customers aren't looking for corporate speak. Use "your" and "you" a lot.

John: Anything we absolutely MUST include or avoid?

Sarah: Must include our two-year guarantee - it's our biggest selling point. And photos of our xeriscaping projects. Please avoid calling it "landscaping services" - we call ourselves "landscape design partners." And definitely no stock photos.

John: Which advertising platforms are you interested in?

Sarah: We want to focus on Meta - Facebook and Instagram. Our customers spend a lot of time there. Maybe Google later, but let's start with Meta.

John: Perfect. I think we have everything we need. Thanks Sarah!

Sarah: Thank you, John! Looking forward to seeing what you come up with.
"""


def run_pipeline(audio_path: str = None, use_sample: bool = False, transcribe_only: bool = False) -> dict:
    """
    Run the full Auto2 pipeline.

    Args:
        audio_path: Path to audio file for transcription
        use_sample: Use sample transcript instead of real audio
        transcribe_only: Only run transcription, skip brief extraction

    Returns:
        Dict with pipeline results
    """
    result = {
        "transcript": None,
        "brief": None,
        "completeness_score": None,
        "missing_fields": [],
        "followup_questions": [],
    }

    # Step 1: Get transcript
    if use_sample:
        logger.info("Using sample transcript (skipping transcription)")
        result["transcript"] = SAMPLE_TRANSCRIPT.strip()
    else:
        if not audio_path:
            raise ValueError("Must provide audio_path or use --sample flag")

        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not configured. Add it to Doppler.")

        logger.info(f"Transcribing: {audio_path}")
        transcription = transcribe_meeting_recording(audio_path)
        result["transcript"] = transcription.text
        logger.info(f"Transcription complete: {transcription.duration_seconds:.1f}s audio, {len(transcription.text)} chars")

    if transcribe_only:
        logger.info("Transcribe-only mode, stopping here")
        return result

    # Step 2: Extract brief
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not configured. Add it to Doppler.")

    logger.info("Extracting structured brief...")
    extractor = BriefExtractor()
    extraction = extractor.extract(result["transcript"])

    result["brief"] = extraction.brief
    result["completeness_score"] = extraction.completeness_score
    result["missing_fields"] = extraction.missing_fields
    result["inferred_fields"] = extraction.inferred_fields

    # Step 3: Generate follow-up questions if needed
    if extraction.missing_fields:
        result["followup_questions"] = generate_followup_questions(extraction.missing_fields)

    logger.info(f"Brief extracted: {extraction.completeness_score:.0%} complete")
    if extraction.missing_fields:
        logger.warning(f"Missing fields: {extraction.missing_fields}")

    return result


def print_results(result: dict):
    """Pretty print pipeline results."""
    print("\n" + "=" * 60)
    print("AUTO2 PIPELINE RESULTS")
    print("=" * 60)

    if result.get("transcript"):
        print("\n[TRANSCRIPT]")
        print("-" * 40)
        # Show first 500 chars
        transcript = result["transcript"]
        if len(transcript) > 500:
            print(transcript[:500] + "...\n(truncated)")
        else:
            print(transcript)

    if result.get("brief"):
        print("\n[EXTRACTED BRIEF]")
        print("-" * 40)
        print(json.dumps(result["brief"], indent=2))

        print(f"\n[COMPLETENESS: {result['completeness_score']:.0%}]")

        if result.get("missing_fields"):
            print("\n[MISSING FIELDS]")
            for field in result["missing_fields"]:
                print(f"  - {field}")

        if result.get("inferred_fields"):
            print("\n[INFERRED FIELDS] (marked with [inferred])")
            for field in result["inferred_fields"]:
                print(f"  - {field}")

        if result.get("followup_questions"):
            print("\n[FOLLOW-UP QUESTIONS]")
            for q in result["followup_questions"]:
                print(f"  - {q}")

    print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Auto2 Pipeline: Audio → Transcript → Brief")
    parser.add_argument("audio_path", nargs="?", help="Path to audio file")
    parser.add_argument("--sample", action="store_true", help="Use sample transcript instead of audio")
    parser.add_argument("--transcribe-only", action="store_true", help="Only transcribe, skip brief extraction")
    parser.add_argument("--health-check", action="store_true", help="Check API connectivity")
    parser.add_argument("--output", "-o", help="Save results to JSON file")

    args = parser.parse_args()

    if args.health_check:
        print("Checking API connectivity...")
        groq_ok = groq_health()
        print(f"  Groq Whisper: {'OK' if groq_ok else 'FAILED'}")

        if OPENROUTER_API_KEY:
            extractor = BriefExtractor()
            openrouter_ok = extractor.health_check()
            print(f"  OpenRouter: {'OK' if openrouter_ok else 'FAILED'}")
        else:
            print("  OpenRouter: NOT CONFIGURED")
        return

    if not args.audio_path and not args.sample:
        print("Error: Must provide audio file path or use --sample flag")
        print("Usage: python scripts/auto2_pipeline_demo.py path/to/audio.mp3")
        print("       python scripts/auto2_pipeline_demo.py --sample")
        sys.exit(1)

    try:
        result = run_pipeline(
            audio_path=args.audio_path,
            use_sample=args.sample,
            transcribe_only=args.transcribe_only,
        )

        print_results(result)

        if args.output:
            with open(args.output, "w") as f:
                json.dump(result, f, indent=2)
            print(f"\nResults saved to: {args.output}")

    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
