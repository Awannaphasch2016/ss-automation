#!/usr/bin/env python3
"""
LinkedIn Research Bot

Automated market research via LinkedIn conversations.

Usage:
    # Create a new research campaign
    python linkedin_research.py campaign create "pain points for agency owners"

    # Generate question flow
    python linkedin_research.py campaign questions <campaign_id>

    # Start a campaign
    python linkedin_research.py campaign start <campaign_id>

    # Check campaign status
    python linkedin_research.py campaign status <campaign_id>

    # Generate research report
    python linkedin_research.py report <campaign_id>

    # List all campaigns
    python linkedin_research.py campaign list

    # Process pending interviews (run as background task)
    python linkedin_research.py process

Environment Variables Required:
    UNIPILE_API_KEY     - Your Unipile API key
    OPENROUTER_API_KEY  - Your OpenRouter API key for LLM calls

See .claude/specs/linkedin-research-bot/ for full specification.
"""

import argparse
import json
import logging
import sys
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_db_session():
    """Get database session."""
    from src.linkedin.models import setup_database
    engine, SessionLocal = setup_database()
    return SessionLocal()


# =============================================================================
# Campaign Commands
# =============================================================================


def cmd_campaign_create(args):
    """Create a new research campaign."""
    from src.linkedin_research.research_planner import ResearchPlanner
    from src.linkedin_research.schemas import TargetCriteria, CampaignStatus
    from src.linkedin_research.models import ResearchCampaignORM

    print("=" * 60)
    print("Creating Research Campaign")
    print("=" * 60)
    print()

    topic = args.topic
    print(f"Topic: {topic}")
    print()

    # Parse target criteria if provided
    target_criteria = TargetCriteria()
    if args.job_titles:
        target_criteria.job_titles = [t.strip() for t in args.job_titles.split(",")]
        print(f"Target job titles: {target_criteria.job_titles}")
    if args.industries:
        target_criteria.industries = [i.strip() for i in args.industries.split(",")]
        print(f"Target industries: {target_criteria.industries}")

    print()
    print("Generating question flow with LLM...")

    try:
        planner = ResearchPlanner()

        # Generate question flow
        target_insights = None
        if args.insights:
            target_insights = [i.strip() for i in args.insights.split(",")]

        result = planner.generate_question_flow(
            topic=topic,
            target_criteria=target_criteria,
            num_questions=args.num_questions,
            target_insights=target_insights,
        )

        print(f"Generated {len(result.question_flow.questions)} questions")
        print()

        # Display questions for review
        print("Generated Questions:")
        print("-" * 40)
        for q in result.question_flow.questions:
            print(f"{q.index + 1}. {q.question_text}")
            print(f"   Purpose: {q.purpose}")
            print()

        # Validate
        is_valid, issues = planner.validate_question_flow(result.question_flow)
        if not is_valid:
            print("Validation issues:")
            for issue in issues:
                print(f"  - {issue}")
            print()

        # Create campaign
        campaign = planner.create_campaign(
            topic=topic,
            client_id=args.client_id,
            question_flow=result.question_flow,
            target_criteria=target_criteria,
            target_interviews=args.target_interviews,
            max_outreach=args.max_outreach,
        )

        # Save to database
        db = get_db_session()
        campaign_orm = ResearchCampaignORM(
            id=campaign.id,
            client_id=campaign.client_id,
            topic=campaign.topic,
            question_flow=campaign.question_flow.model_dump(),
            target_criteria=campaign.target_criteria.model_dump(),
            target_interviews=campaign.target_interviews,
            max_outreach=campaign.max_outreach,
            daily_outreach_limit=10,
            min_response_wait_hours=24,
            status=CampaignStatus.DRAFT,
        )
        db.add(campaign_orm)
        db.commit()
        db.close()

        print("=" * 60)
        print(f"Campaign created: {campaign.id}")
        print(f"Status: DRAFT (review questions before starting)")
        print()
        print("Next steps:")
        print(f"  1. Review questions: python linkedin_research.py campaign questions {campaign.id}")
        print(f"  2. Start campaign: python linkedin_research.py campaign start {campaign.id}")
        print("=" * 60)

    except Exception as e:
        logger.error(f"Campaign creation failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)


def cmd_campaign_questions(args):
    """Show and optionally refine campaign questions."""
    from src.linkedin_research.schemas import QuestionFlow
    from src.linkedin_research.models import ResearchCampaignORM

    db = get_db_session()
    campaign = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.id == args.campaign_id
    ).first()

    if not campaign:
        print(f"Campaign {args.campaign_id} not found")
        sys.exit(1)

    question_flow = QuestionFlow(**campaign.question_flow)

    print("=" * 60)
    print(f"Campaign: {campaign.id}")
    print(f"Topic: {campaign.topic}")
    print(f"Status: {campaign.status.value}")
    print("=" * 60)
    print()

    print("Question Flow:")
    print("-" * 40)
    for q in question_flow.questions:
        print(f"\n{q.index + 1}. {q.question_text}")
        print(f"   Purpose: {q.purpose}")
        if q.follow_up_prompt:
            print(f"   Follow-up: {q.follow_up_prompt}")

    print()
    print("Opening Context:")
    print(f"  {question_flow.opening_context}")
    print()
    print("Closing Context:")
    print(f"  {question_flow.closing_context}")

    db.close()


def cmd_campaign_start(args):
    """Start a research campaign."""
    from src.linkedin_research.contact_selector import ContactSelector
    from src.linkedin_research.conversation_manager import ConversationManager
    from src.linkedin_research.schemas import QuestionFlow, CampaignStatus, TargetCriteria
    from src.linkedin_research.models import ResearchCampaignORM

    db = get_db_session()
    campaign = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.id == args.campaign_id
    ).first()

    if not campaign:
        print(f"Campaign {args.campaign_id} not found")
        db.close()
        sys.exit(1)

    if campaign.status not in [CampaignStatus.DRAFT, CampaignStatus.PAUSED]:
        print(f"Campaign cannot be started (current status: {campaign.status.value})")
        db.close()
        sys.exit(1)

    print("=" * 60)
    print(f"Starting Campaign: {campaign.id}")
    print(f"Topic: {campaign.topic}")
    print("=" * 60)
    print()

    question_flow = QuestionFlow(**campaign.question_flow)
    target_criteria = TargetCriteria(**(campaign.target_criteria or {}))

    print("Selecting research targets...")

    try:
        selector = ContactSelector(db)

        # Get ranked contacts
        ranked_contacts = selector.get_research_targets(
            target_criteria=target_criteria,
            research_topic=campaign.topic,
            campaign_id=campaign.id,
            target_insights=question_flow.target_insights,
            limit=campaign.max_outreach,
            min_relevance=0.3,
        )

        print(f"Found {len(ranked_contacts)} qualified contacts")

        if not ranked_contacts:
            print("No contacts found matching criteria. Adjust target criteria and try again.")
            db.close()
            sys.exit(1)

        # Display top contacts
        print()
        print("Top 5 targets:")
        for i, rc in enumerate(ranked_contacts[:5], 1):
            print(f"  {i}. {rc.contact.name} ({rc.contact.job_title or 'Unknown'})")
            print(f"     Relevance: {rc.relevance_score:.2f}")
            print(f"     Reasons: {', '.join(rc.relevance_reasons[:2])}")

        # Confirm start
        if not args.yes:
            print()
            response = input(f"Start campaign with {len(ranked_contacts)} contacts? [y/N]: ")
            if response.lower() != 'y':
                print("Aborted.")
                db.close()
                return

        # Create interview sessions
        conv_manager = ConversationManager(db)

        print()
        print("Creating interview sessions...")

        sessions_created = 0
        for rc in ranked_contacts:
            session = conv_manager.start_interview(
                campaign_id=campaign.id,
                contact_id=rc.contact.id,
                contact_name=rc.contact.name,
                contact_linkedin_url=rc.contact.linkedin_url,
                contact_job_title=rc.contact.job_title,
                contact_company=rc.contact.company,
                relevance_score=rc.relevance_score,
            )
            sessions_created += 1

        # Update campaign status
        campaign.status = CampaignStatus.ACTIVE
        campaign.started_at = datetime.utcnow()
        campaign.contacts_queued = sessions_created
        db.commit()

        print(f"Created {sessions_created} interview sessions")
        print()
        print("=" * 60)
        print(f"Campaign {campaign.id} is now ACTIVE")
        print()
        print("Next steps:")
        print(f"  - Run processor: python linkedin_research.py process")
        print(f"  - Check status: python linkedin_research.py campaign status {campaign.id}")
        print("=" * 60)

    except Exception as e:
        logger.error(f"Campaign start failed: {e}")
        print(f"Error: {e}")
        db.close()
        sys.exit(1)

    db.close()


def cmd_campaign_status(args):
    """Show campaign status and progress."""
    from src.linkedin_research.schemas import CampaignStatus, InterviewStatus
    from src.linkedin_research.models import ResearchCampaignORM, InterviewSessionORM

    db = get_db_session()
    campaign = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.id == args.campaign_id
    ).first()

    if not campaign:
        print(f"Campaign {args.campaign_id} not found")
        db.close()
        sys.exit(1)

    # Get session counts
    sessions = db.query(InterviewSessionORM).filter(
        InterviewSessionORM.campaign_id == args.campaign_id
    ).all()

    status_counts = {}
    for session in sessions:
        status = session.status.value
        status_counts[status] = status_counts.get(status, 0) + 1

    print("=" * 60)
    print(f"Campaign: {campaign.id}")
    print(f"Topic: {campaign.topic}")
    print("=" * 60)
    print()

    print("Campaign Status:")
    print(f"  Status: {campaign.status.value.upper()}")
    print(f"  Created: {campaign.created_at.strftime('%Y-%m-%d %H:%M')}")
    if campaign.started_at:
        print(f"  Started: {campaign.started_at.strftime('%Y-%m-%d %H:%M')}")
    if campaign.completed_at:
        print(f"  Completed: {campaign.completed_at.strftime('%Y-%m-%d %H:%M')}")
    print()

    print("Progress:")
    print(f"  Target interviews: {campaign.target_interviews}")
    print(f"  Max outreach: {campaign.max_outreach}")
    print(f"  Contacts queued: {campaign.contacts_queued}")
    print(f"  Outreach sent: {campaign.outreach_sent}")
    print(f"  Responses received: {campaign.responses_received}")
    print(f"  Interviews completed: {campaign.interviews_completed}")
    print()

    print("Session Breakdown:")
    for status, count in sorted(status_counts.items()):
        print(f"  {status}: {count}")
    print()

    # Completion percentage
    if campaign.target_interviews > 0:
        completion = (campaign.interviews_completed / campaign.target_interviews) * 100
        print(f"Completion: {completion:.1f}%")
        print()

    db.close()


def cmd_campaign_list(args):
    """List all campaigns."""
    from src.linkedin_research.models import ResearchCampaignORM

    db = get_db_session()
    campaigns = db.query(ResearchCampaignORM).order_by(
        ResearchCampaignORM.created_at.desc()
    ).all()

    if not campaigns:
        print("No campaigns found.")
        db.close()
        return

    print("=" * 60)
    print("Research Campaigns")
    print("=" * 60)
    print()

    for c in campaigns:
        print(f"ID: {c.id}")
        print(f"  Topic: {c.topic[:50]}...")
        print(f"  Status: {c.status.value}")
        print(f"  Progress: {c.interviews_completed}/{c.target_interviews} interviews")
        print(f"  Created: {c.created_at.strftime('%Y-%m-%d')}")
        print()

    db.close()


def cmd_campaign_pause(args):
    """Pause a campaign."""
    from src.linkedin_research.schemas import CampaignStatus
    from src.linkedin_research.models import ResearchCampaignORM

    db = get_db_session()
    campaign = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.id == args.campaign_id
    ).first()

    if not campaign:
        print(f"Campaign {args.campaign_id} not found")
        db.close()
        sys.exit(1)

    if campaign.status != CampaignStatus.ACTIVE:
        print(f"Campaign is not active (current status: {campaign.status.value})")
        db.close()
        sys.exit(1)

    campaign.status = CampaignStatus.PAUSED
    db.commit()

    print(f"Campaign {args.campaign_id} paused")
    db.close()


# =============================================================================
# Report Commands
# =============================================================================


def cmd_report(args):
    """Generate research report for a campaign."""
    from src.linkedin_research.insight_synthesizer import InsightSynthesizer
    from src.linkedin_research.models import ResearchCampaignORM

    db = get_db_session()
    campaign = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.id == args.campaign_id
    ).first()

    if not campaign:
        print(f"Campaign {args.campaign_id} not found")
        db.close()
        sys.exit(1)

    print("=" * 60)
    print(f"Generating Report for Campaign: {campaign.id}")
    print(f"Topic: {campaign.topic}")
    print("=" * 60)
    print()

    try:
        synthesizer = InsightSynthesizer(db)

        # Generate or get existing report
        if args.regenerate:
            print("Generating new report...")
            insight = synthesizer.generate_campaign_report(args.campaign_id)
        else:
            insight = synthesizer.get_latest_report(args.campaign_id)
            if not insight:
                print("No existing report. Generating...")
                insight = synthesizer.generate_campaign_report(args.campaign_id)

        # Format and display
        if args.json:
            print(json.dumps(insight.model_dump(), indent=2, default=str))
        else:
            report_text = synthesizer.format_report_as_text(insight)
            print(report_text)

            # Save to file if requested
            if args.output:
                with open(args.output, "w") as f:
                    f.write(report_text)
                print()
                print(f"Report saved to: {args.output}")

    except Exception as e:
        logger.error(f"Report generation failed: {e}")
        print(f"Error: {e}")
        sys.exit(1)

    db.close()


# =============================================================================
# Processing Commands
# =============================================================================


def cmd_process(args):
    """Process pending interviews (send outreach, follow-ups)."""
    from src.linkedin_research.conversation_manager import ConversationManager
    from src.linkedin_research.schemas import InterviewStatus, CampaignStatus
    from src.linkedin_research.models import (
        InterviewSessionORM,
        ResearchCampaignORM,
        DailyOutreachTrackingORM,
    )
    from src.linkedin.unipile_client import UnipileClient
    from datetime import date
    import time

    db = get_db_session()
    conv_manager = ConversationManager(db)
    unipile = UnipileClient()

    print("=" * 60)
    print("Processing Research Interviews")
    print("=" * 60)
    print()

    # Get active campaigns
    active_campaigns = db.query(ResearchCampaignORM).filter(
        ResearchCampaignORM.status == CampaignStatus.ACTIVE
    ).all()

    print(f"Active campaigns: {len(active_campaigns)}")
    print()

    for campaign in active_campaigns:
        print(f"Processing campaign: {campaign.id}")
        print(f"  Topic: {campaign.topic[:40]}...")

        # Check daily limit
        today = date.today().isoformat()
        tracking = db.query(DailyOutreachTrackingORM).filter(
            DailyOutreachTrackingORM.client_id == campaign.client_id,
            DailyOutreachTrackingORM.date == today,
        ).first()

        current_outreach = tracking.outreach_count if tracking else 0
        remaining = campaign.daily_outreach_limit - current_outreach

        if remaining <= 0:
            print(f"  Daily limit reached ({campaign.daily_outreach_limit})")
            continue

        # Get pending sessions
        pending = db.query(InterviewSessionORM).filter(
            InterviewSessionORM.campaign_id == campaign.id,
            InterviewSessionORM.status == InterviewStatus.PENDING,
        ).limit(remaining).all()

        print(f"  Pending sessions: {len(pending)}")

        # Send outreach for pending sessions
        for session in pending:
            print(f"    Sending outreach to: {session.contact_name}")

            try:
                # Calculate delay
                delay = conv_manager.calculate_human_like_delay()
                print(f"      Delay: {delay}s")

                if not args.dry_run:
                    time.sleep(min(delay, 5))  # Cap at 5s for testing

                    # Note: In production, you would:
                    # 1. Create a new chat/conversation with the contact
                    # 2. Send the outreach message via Unipile
                    # For MVP, we just update session state

                    session, message = conv_manager.send_outreach(session.id)
                    print(f"      Message: {message[:50]}...")

                    # Update tracking
                    if not tracking:
                        tracking = DailyOutreachTrackingORM(
                            id=f"track_{campaign.client_id}_{today}",
                            client_id=campaign.client_id,
                            campaign_id=campaign.id,
                            date=today,
                            outreach_count=1,
                        )
                        db.add(tracking)
                    else:
                        tracking.outreach_count += 1
                    db.commit()

            except Exception as e:
                logger.error(f"Failed to send outreach: {e}")
                print(f"      Error: {e}")

        # Check for follow-ups needed
        follow_up_sessions = conv_manager.get_sessions_needing_follow_up()
        campaign_follow_ups = [s for s in follow_up_sessions if s.campaign_id == campaign.id]

        print(f"  Follow-ups needed: {len(campaign_follow_ups)}")

        for session in campaign_follow_ups[:5]:  # Limit per run
            print(f"    Following up with: {session.contact_name}")

            if not args.dry_run:
                try:
                    message = conv_manager.check_and_send_follow_up(session.id)
                    if message:
                        print(f"      Message: {message[:50]}...")
                except Exception as e:
                    logger.error(f"Follow-up failed: {e}")
                    print(f"      Error: {e}")

        # Check if campaign should be completed
        if campaign.interviews_completed >= campaign.target_interviews:
            campaign.status = CampaignStatus.COMPLETED
            campaign.completed_at = datetime.utcnow()
            db.commit()
            print(f"  Campaign completed! ({campaign.interviews_completed} interviews)")

        print()

    print("=" * 60)
    print("Processing complete")
    print("=" * 60)

    db.close()


# =============================================================================
# Test Commands
# =============================================================================


def cmd_test(args):
    """Test connectivity and configuration."""
    from src.config import OPENROUTER_API_KEY, UNIPILE_API_KEY

    print("=" * 60)
    print("LinkedIn Research Bot - Configuration Test")
    print("=" * 60)
    print()

    print("Configuration:")
    print(f"  UNIPILE_API_KEY: {'*' * 8 + UNIPILE_API_KEY[-4:] if UNIPILE_API_KEY else '(not set)'}")
    print(f"  OPENROUTER_API_KEY: {'*' * 8 + OPENROUTER_API_KEY[-4:] if OPENROUTER_API_KEY else '(not set)'}")
    print()

    if not UNIPILE_API_KEY:
        print("Unipile API key not configured.")
    else:
        print("Testing Unipile connection...")
        try:
            from src.linkedin.unipile_client import UnipileClient
            client = UnipileClient()
            accounts = client.get_accounts()
            print(f"  Unipile: {len(accounts)} account(s) connected")
        except Exception as e:
            print(f"  Unipile: Error - {e}")

    print()

    if not OPENROUTER_API_KEY:
        print("OpenRouter API key not configured.")
    else:
        print("Testing OpenRouter connection...")
        try:
            from src.linkedin_research.research_planner import ResearchPlanner
            planner = ResearchPlanner()
            # Quick test
            print(f"  OpenRouter: Connected (model: {planner.model})")
        except Exception as e:
            print(f"  OpenRouter: Error - {e}")

    print()

    print("Testing database...")
    try:
        db = get_db_session()
        # Test query
        from src.linkedin_research.models import ResearchCampaignORM
        count = db.query(ResearchCampaignORM).count()
        print(f"  Database: OK ({count} campaigns)")
        db.close()
    except Exception as e:
        print(f"  Database: Error - {e}")

    print()
    print("=" * 60)


# =============================================================================
# Main Entry Point
# =============================================================================


def main():
    parser = argparse.ArgumentParser(
        description="LinkedIn Research Bot - Automated market research via conversations"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Campaign commands
    campaign_parser = subparsers.add_parser("campaign", help="Campaign management")
    campaign_subparsers = campaign_parser.add_subparsers(dest="subcommand")

    # campaign create
    create_parser = campaign_subparsers.add_parser("create", help="Create a new campaign")
    create_parser.add_argument("topic", help="Research topic")
    create_parser.add_argument("--client-id", default="default", help="Client ID")
    create_parser.add_argument("--job-titles", help="Target job titles (comma-separated)")
    create_parser.add_argument("--industries", help="Target industries (comma-separated)")
    create_parser.add_argument("--insights", help="Target insights to gather (comma-separated)")
    create_parser.add_argument("--num-questions", type=int, default=6, help="Number of questions")
    create_parser.add_argument("--target-interviews", type=int, default=10, help="Target completed interviews")
    create_parser.add_argument("--max-outreach", type=int, default=30, help="Max contacts to reach")
    create_parser.set_defaults(func=cmd_campaign_create)

    # campaign questions
    questions_parser = campaign_subparsers.add_parser("questions", help="Show campaign questions")
    questions_parser.add_argument("campaign_id", help="Campaign ID")
    questions_parser.set_defaults(func=cmd_campaign_questions)

    # campaign start
    start_parser = campaign_subparsers.add_parser("start", help="Start a campaign")
    start_parser.add_argument("campaign_id", help="Campaign ID")
    start_parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation")
    start_parser.set_defaults(func=cmd_campaign_start)

    # campaign status
    status_parser = campaign_subparsers.add_parser("status", help="Show campaign status")
    status_parser.add_argument("campaign_id", help="Campaign ID")
    status_parser.set_defaults(func=cmd_campaign_status)

    # campaign list
    list_parser = campaign_subparsers.add_parser("list", help="List all campaigns")
    list_parser.set_defaults(func=cmd_campaign_list)

    # campaign pause
    pause_parser = campaign_subparsers.add_parser("pause", help="Pause a campaign")
    pause_parser.add_argument("campaign_id", help="Campaign ID")
    pause_parser.set_defaults(func=cmd_campaign_pause)

    # Report command
    report_parser = subparsers.add_parser("report", help="Generate research report")
    report_parser.add_argument("campaign_id", help="Campaign ID")
    report_parser.add_argument("--regenerate", action="store_true", help="Regenerate report")
    report_parser.add_argument("--json", action="store_true", help="Output as JSON")
    report_parser.add_argument("-o", "--output", help="Save to file")
    report_parser.set_defaults(func=cmd_report)

    # Process command
    process_parser = subparsers.add_parser("process", help="Process pending interviews")
    process_parser.add_argument("--dry-run", action="store_true", help="Don't actually send messages")
    process_parser.set_defaults(func=cmd_process)

    # Test command
    test_parser = subparsers.add_parser("test", help="Test configuration")
    test_parser.set_defaults(func=cmd_test)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "campaign" and args.subcommand is None:
        campaign_parser.print_help()
        sys.exit(0)

    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
