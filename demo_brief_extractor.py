#!/usr/bin/env python3
"""
Demo: Client Brief Extractor

Test the BriefExtractor with sample or custom transcripts.

Usage:
    # Run with built-in sample transcript
    doppler run -p ss-automation -c dev -- python demo_brief_extractor.py

    # Run with custom transcript file
    doppler run -p ss-automation -c dev -- python demo_brief_extractor.py transcript.txt

    # Run interactively (paste transcript, then Ctrl+D)
    doppler run -p ss-automation -c dev -- python demo_brief_extractor.py --interactive
"""

import json
import sys

from src.fulfillment import BriefExtractor, generate_followup_questions

# Sample transcript for testing
SAMPLE_TRANSCRIPT = """
Interviewer: Thanks for joining the call. Can you tell me about your company?

Client: Sure! We're TechStart, a B2B SaaS company based in Singapore. We've been around for about 3 years now, team of 15 people.

Interviewer: What's your main product?

Client: We built InvoiceBot - it's an automated invoicing solution for small businesses. Basically, it connects to their accounting software and automatically generates and sends invoices. The pricing is $99 per month for the basic plan, goes up to $299 for enterprise.

Interviewer: Who's your ideal customer?

Client: Small business owners, typically running service businesses - consultants, agencies, freelancers. They're usually doing 10-50 invoices a month. The main pain point is they spend hours every week on manual invoicing, chasing payments, and reconciling. They want to focus on their actual work, not admin stuff.

Interviewer: What concerns do potential customers typically have?

Client: The biggest one is integration - will it work with QuickBooks or Xero? Also, some worry about the learning curve, especially the less tech-savvy ones. And of course, price sensitivity - they want to know the ROI.

Interviewer: What makes you different from competitors like FreshBooks or Wave?

Client: We're laser-focused on automation. Other tools still require manual work. With us, once you set it up, it just runs. We also have smart payment reminders that actually get people to pay faster - our users see 40% reduction in late payments.

Interviewer: Any design preferences for the landing page?

Client: We like clean, modern look. Blues and whites - professional but not boring. I really like how Stripe's website looks - simple, trustworthy. We want to feel premium but accessible.

Interviewer: How about the tone of voice?

Client: Professional but friendly. Not too corporate. We want to sound like a helpful friend who happens to be really good at business stuff. Avoid jargon - our customers aren't accountants.

Interviewer: Any must-haves or things to avoid?

Client: Must show the 40% late payment reduction stat - that's our killer proof point. Avoid anything that makes us look like just another invoicing tool. We're the automation solution.

Interviewer: Which advertising platforms are you planning to use?

Client: Definitely Meta - Facebook and Instagram. Also Google Search for people actively looking for invoicing solutions. Maybe LinkedIn later for the enterprise push.
"""


def print_header(text: str):
    """Print a formatted header."""
    print()
    print("=" * 60)
    print(f"  {text}")
    print("=" * 60)
    print()


def print_section(title: str):
    """Print a section title."""
    print(f"\n--- {title} ---\n")


def main():
    # Determine input source
    transcript = None

    if len(sys.argv) > 1:
        if sys.argv[1] == "--interactive":
            print("Paste your transcript below, then press Ctrl+D (or Ctrl+Z on Windows):")
            print("-" * 40)
            transcript = sys.stdin.read()
        elif sys.argv[1] == "--help" or sys.argv[1] == "-h":
            print(__doc__)
            sys.exit(0)
        else:
            # Read from file
            try:
                with open(sys.argv[1], "r") as f:
                    transcript = f.read()
                print(f"Loaded transcript from: {sys.argv[1]}")
            except FileNotFoundError:
                print(f"Error: File not found: {sys.argv[1]}")
                sys.exit(1)
    else:
        transcript = SAMPLE_TRANSCRIPT
        print("Using built-in sample transcript (TechStart/InvoiceBot)")

    print_header("CLIENT BRIEF EXTRACTOR DEMO")

    # Initialize extractor
    print("Initializing BriefExtractor...")
    try:
        extractor = BriefExtractor()
    except ValueError as e:
        print(f"Error: {e}")
        print("\nMake sure OPENROUTER_API_KEY is set in Doppler.")
        sys.exit(1)

    # Health check
    print_section("1. Health Check")
    healthy = extractor.health_check()
    print(f"API Connection: {'PASS' if healthy else 'FAIL'}")

    if not healthy:
        print("\nCannot proceed - API not accessible.")
        sys.exit(1)

    # Extract brief
    print_section("2. Extracting Brief")
    print(f"Transcript length: {len(transcript)} characters")
    print("Processing... (this may take 10-30 seconds)")

    try:
        result = extractor.extract(transcript)
    except Exception as e:
        print(f"Error during extraction: {e}")
        sys.exit(1)

    # Display results
    print_section("3. Extraction Results")
    print(f"Model used:      {result.model}")
    print(f"Input tokens:    {result.input_tokens}")
    print(f"Output tokens:   {result.output_tokens}")
    print(f"Completeness:    {result.completeness_score:.0%}")
    print(f"Missing fields:  {len(result.missing_fields)}")
    print(f"Inferred fields: {len(result.inferred_fields)}")

    if result.missing_fields:
        print("\nMissing fields:")
        for field in result.missing_fields:
            print(f"  - {field}")

    if result.inferred_fields:
        print("\nInferred fields (marked with [inferred]):")
        for field in result.inferred_fields:
            print(f"  - {field}")

    # Display brief
    print_section("4. Extracted Brief (JSON)")
    print(json.dumps(result.brief, indent=2))

    # Display follow-up questions if incomplete
    if result.missing_fields:
        print_section("5. Follow-up Questions")
        print("To complete the brief, ask the client:\n")
        questions = generate_followup_questions(result.missing_fields)
        for i, q in enumerate(questions, 1):
            print(f"  {i}. {q}")

    # Summary
    print_header("SUMMARY")
    if result.is_complete:
        print("Brief is COMPLETE - ready for downstream automation (Auto3)")
    else:
        print(f"Brief is INCOMPLETE - {len(result.missing_fields)} required fields missing")
        print("Send follow-up questions to client before proceeding.")

    print()


if __name__ == "__main__":
    main()
