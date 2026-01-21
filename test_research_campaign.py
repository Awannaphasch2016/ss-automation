#!/usr/bin/env python3
"""
Test Research Campaign Simulation

Simulates a full research campaign flow with mocked contacts
similar to the Slack approval workflow test users.

This demonstrates the full flow:
1. Create campaign with LLM-generated question flow
2. Mock contacts (similar to Slack test users)
3. Simulate interview conversations
4. Generate research report

Usage:
    python test_research_campaign.py
"""

import logging
import uuid
from datetime import datetime, timedelta
from typing import List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# Mock Contacts (based on Slack approval workflow test users)
# ═══════════════════════════════════════════════════════════════════════════════

MOCK_CONTACTS = [
    {
        "id": "contact_sarah_001",
        "name": "Sarah Johnson",
        "job_title": "VP of Marketing",
        "company": "TechCorp Inc",
        "linkedin_url": "https://linkedin.com/in/sarah-johnson-techcorp",
        "headline": "VP of Marketing | B2B Growth | Agency Partnership Expert",
    },
    {
        "id": "contact_mike_002",
        "name": "Mike Brown",
        "job_title": "Agency Owner",
        "company": "Brown Digital Agency",
        "linkedin_url": "https://linkedin.com/in/mike-brown-agency",
        "headline": "Founder & CEO | Digital Marketing Agency | 10+ Years Experience",
    },
    {
        "id": "contact_jennifer_003",
        "name": "Jennifer Martinez",
        "job_title": "Founder & CEO",
        "company": "Martinez Creative Studio",
        "linkedin_url": "https://linkedin.com/in/jennifer-martinez-creative",
        "headline": "Creative Agency Founder | Brand Strategy | Team of 15",
    },
    {
        "id": "contact_david_004",
        "name": "David Chen",
        "job_title": "Managing Director",
        "company": "Chen Media Group",
        "linkedin_url": "https://linkedin.com/in/david-chen-media",
        "headline": "Running a full-service agency | Focus on SMB clients",
    },
    {
        "id": "contact_lisa_005",
        "name": "Lisa Thompson",
        "job_title": "Agency Director",
        "company": "Thompson & Partners",
        "linkedin_url": "https://linkedin.com/in/lisa-thompson-partners",
        "headline": "Agency Director | Digital Transformation | Client Success",
    },
]

# Mock responses for simulating interviews
MOCK_RESPONSES = {
    "q0": [  # First question about biggest challenge
        "Honestly, it's time management. I spend about 60% of my day on admin work - invoicing, proposals, client reports. The actual creative work gets squeezed into whatever time is left.",
        "Finding and keeping good talent is my #1 challenge. The market is so competitive, and smaller agencies can't always match big company salaries and benefits.",
        "Cash flow. We do great work, but clients take 60-90 days to pay. Meanwhile, I've got payroll every two weeks. It's a constant juggling act.",
        "Scope creep is killing us. Clients always want 'just one more thing' and it's hard to say no without damaging the relationship.",
        "Standing out in a crowded market. Every agency says they're 'full service' and 'data-driven'. How do you differentiate when everyone sounds the same?",
    ],
    "q1": [  # Follow-up about specific example
        "Last week I spent an entire day just chasing down approvals from three different clients. By the time I got sign-off, the deadline had slipped and my team had to work overtime.",
        "We lost two senior developers last quarter to bigger companies offering remote work and higher pay. It took 3 months to backfill and we had to turn down projects.",
        "Just last month, we had a $50K project complete but the client's AP department 'lost' the invoice. We didn't get paid for 120 days. That almost broke us.",
        "A client asked for 'minor tweaks' to a campaign we'd already delivered. Those 'minor tweaks' turned into a complete redesign - unpaid, of course.",
        "We tried repositioning as a 'specialized AI marketing agency' but three competitors in our city made the exact same pivot within months.",
    ],
    "q2": [  # Question about tools/processes
        "We use Monday.com for project management, but honestly everyone still falls back to spreadsheets. There's no single source of truth.",
        "We've tried Asana, Trello, ClickUp - you name it. Nothing sticks because clients don't want to log into our systems.",
        "Our tech stack is a mess. HubSpot for some clients, Salesforce for others, plus 5 different social media tools. Integration is a nightmare.",
        "I've spent thousands on automation tools that nobody on my team actually uses. The learning curve is too steep when you're already stretched thin.",
        "We built custom dashboards but maintaining them takes more time than they save. Now they're all outdated.",
    ],
    "q3": [  # Question about impact on business
        "I've definitely hit a ceiling. Can't take on more clients because I'm already working 70-hour weeks. But can't afford to hire because margins are thin.",
        "Burnout is real. I've lost three team members this year who said they just couldn't sustain the pace anymore.",
        "We're leaving money on the table. There's so much demand but we literally can't serve it. Every 'no' to a prospect feels like failure.",
        "Client retention is suffering. When we're spread too thin, quality drops. Then clients leave and we have to spend more on new business.",
        "My health has taken a hit. I haven't taken a real vacation in two years. Something has to change.",
    ],
    "q4": [  # Question about ideal solution
        "Honestly? I'd pay good money for an AI assistant that could handle client communication - meeting scheduling, status updates, the endless back-and-forth.",
        "I want a dashboard that shows me everything in one place - project status, team workload, client health scores, financial metrics. Without having to log into 10 different tools.",
        "Automated invoicing and collections would be huge. I hate being the 'bad guy' chasing payments. Let a system do it.",
        "I dream of a 'clone' who could handle the stuff I do but shouldn't be doing. Proposal writing, reporting, admin. So I can focus on strategy and client relationships.",
        "Better templates and playbooks. Every project feels like we're starting from scratch. We should be able to move faster by now.",
    ],
    "closing": [
        "This was really helpful to think through. Happy to chat more if useful!",
        "Thanks for reaching out - always good to connect with folks researching this space.",
        "Appreciate you listening. If you build something to help with any of this, let me know!",
        "Great questions. Made me realize I need to prioritize fixing some of these issues.",
        "Interesting conversation. Feel free to reach out if you have follow-up questions.",
    ],
}


def run_mock_campaign():
    """Run a full mock research campaign simulation."""
    from src.linkedin.models import setup_database, Base

    # Import research components
    from src.linkedin_research.models import (
        ResearchCampaignORM,
        InterviewSessionORM,
        ResearchInsightORM,
        ContactExclusionORM,
        DailyOutreachTrackingORM,
    )
    from src.linkedin_research.schemas import (
        CampaignStatus,
        InterviewStatus,
        QuestionFlow,
        QuestionItem,
        TargetCriteria,
        ConversationTurn,
    )
    from src.linkedin_research.insight_synthesizer import InsightSynthesizer

    print("=" * 70)
    print("LINKEDIN RESEARCH BOT - MOCK CAMPAIGN SIMULATION")
    print("=" * 70)
    print()
    print("This simulation demonstrates the full research campaign flow")
    print("using mocked contacts similar to the Slack approval test users.")
    print()

    # Setup database
    print("Setting up database...")
    engine, SessionLocal = setup_database()

    # Ensure research tables exist
    from src.linkedin_research.models import (
        ResearchCampaignORM,
        InterviewSessionORM,
    )
    Base.metadata.create_all(engine)

    db = SessionLocal()

    # ═══════════════════════════════════════════════════════════════════════
    # Step 1: Create Campaign with Mock Question Flow
    # ═══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 70)
    print("STEP 1: Creating Research Campaign")
    print("=" * 70)

    campaign_id = f"campaign_mock_{uuid.uuid4().hex[:8]}"
    topic = "pain points for agency owners"

    # Create a realistic question flow (normally generated by LLM)
    question_flow = QuestionFlow(
        questions=[
            QuestionItem(
                index=0,
                question_text="What's the biggest challenge you face running your agency day-to-day?",
                purpose="Identify primary pain point",
                follow_up_prompt="If they mention a specific challenge, ask for a concrete example",
            ),
            QuestionItem(
                index=1,
                question_text="Can you give me a specific recent example of when that challenge really impacted you?",
                purpose="Get concrete, story-based evidence",
                follow_up_prompt="Probe for emotional impact and consequences",
            ),
            QuestionItem(
                index=2,
                question_text="What tools or processes have you tried to address this? What worked and what didn't?",
                purpose="Understand current solutions and gaps",
                follow_up_prompt="Dig into why certain solutions failed",
            ),
            QuestionItem(
                index=3,
                question_text="How does this challenge affect your ability to grow the business?",
                purpose="Connect pain to business impact",
                follow_up_prompt="Quantify impact if possible",
            ),
            QuestionItem(
                index=4,
                question_text="If you could wave a magic wand and solve one thing, what would it be?",
                purpose="Identify ideal solution and willingness to pay",
                follow_up_prompt="Probe on budget and urgency",
            ),
        ],
        opening_context="We're researching challenges faced by agency owners to understand how to better support the agency community.",
        closing_context="Thank them genuinely for sharing their experiences and insights.",
        research_topic=topic,
        target_insights=[
            "Common operational pain points",
            "Failed solutions they've tried",
            "Ideal solution characteristics",
            "Willingness to pay for solutions",
        ],
    )

    print(f"Topic: {topic}")
    print(f"Questions: {len(question_flow.questions)}")
    for q in question_flow.questions:
        print(f"  {q.index + 1}. {q.question_text[:60]}...")
    print()

    # Save campaign to database
    campaign = ResearchCampaignORM(
        id=campaign_id,
        client_id="mock_client",
        topic=topic,
        question_flow=question_flow.model_dump(),
        target_criteria=TargetCriteria(
            job_titles=["Agency Owner", "Founder", "CEO", "Managing Director"],
            industries=["Marketing", "Advertising", "Digital"],
        ).model_dump(),
        target_interviews=5,
        max_outreach=10,
        daily_outreach_limit=10,
        min_response_wait_hours=24,
        status=CampaignStatus.ACTIVE,
        started_at=datetime.utcnow(),
    )
    db.add(campaign)
    db.commit()

    print(f"✅ Campaign created: {campaign_id}")

    # ═══════════════════════════════════════════════════════════════════════
    # Step 2: Create Mock Interview Sessions
    # ═══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 70)
    print("STEP 2: Creating Interview Sessions with Mock Contacts")
    print("=" * 70)

    sessions = []
    for i, contact in enumerate(MOCK_CONTACTS):
        session_id = f"session_mock_{uuid.uuid4().hex[:8]}"

        session = InterviewSessionORM(
            id=session_id,
            campaign_id=campaign_id,
            contact_id=contact["id"],
            thread_id=f"thread_mock_{uuid.uuid4().hex[:8]}",
            contact_name=contact["name"],
            contact_linkedin_url=contact["linkedin_url"],
            contact_job_title=contact["job_title"],
            contact_company=contact["company"],
            relevance_score=0.85 - (i * 0.05),  # Decreasing relevance
            status=InterviewStatus.PENDING,
            current_question_index=-1,
            conversation_history=[],
        )
        db.add(session)
        sessions.append(session)

        print(f"  {i+1}. {contact['name']} ({contact['job_title']} at {contact['company']})")
        print(f"     Relevance: {session.relevance_score:.2f}")

    db.commit()
    print()
    print(f"✅ Created {len(sessions)} interview sessions")

    # ═══════════════════════════════════════════════════════════════════════
    # Step 3: Simulate Interview Conversations
    # ═══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 70)
    print("STEP 3: Simulating Interview Conversations")
    print("=" * 70)

    import random

    for i, session in enumerate(sessions):
        print()
        print(f"--- Interview with {session.contact_name} ---")

        history = []

        # Generate opening message
        opening = (
            f"Hi {session.contact_name.split()[0]}, I hope this message finds you well! "
            f"I'm reaching out because I'm researching the challenges agency owners face "
            f"in their day-to-day operations. Given your experience at {session.contact_company}, "
            f"I'd love to hear your perspective. What's the biggest challenge you face "
            f"running your agency day-to-day?"
        )

        history.append({
            "role": "interviewer",
            "content": opening,
            "timestamp": datetime.utcnow().isoformat(),
            "question_index": 0,
        })
        print(f"  → Sent opening: {opening[:60]}...")

        # Simulate responses for each question
        for q_idx in range(len(question_flow.questions)):
            # Get mock response
            response_key = f"q{q_idx}"
            if response_key in MOCK_RESPONSES:
                response = random.choice(MOCK_RESPONSES[response_key])
            else:
                response = f"That's a great question. Let me think about it..."

            history.append({
                "role": "interviewee",
                "content": response,
                "timestamp": datetime.utcnow().isoformat(),
                "question_index": q_idx,
            })
            print(f"  ← Response to Q{q_idx + 1}: {response[:50]}...")

            # Generate follow-up (next question)
            if q_idx + 1 < len(question_flow.questions):
                next_q = question_flow.questions[q_idx + 1]
                follow_up = (
                    f"That's really insightful, thank you for sharing. "
                    f"{next_q.question_text}"
                )
                history.append({
                    "role": "interviewer",
                    "content": follow_up,
                    "timestamp": datetime.utcnow().isoformat(),
                    "question_index": q_idx + 1,
                })

        # Closing message
        closing_response = random.choice(MOCK_RESPONSES["closing"])
        history.append({
            "role": "interviewee",
            "content": closing_response,
            "timestamp": datetime.utcnow().isoformat(),
            "question_index": None,
        })

        closing_msg = (
            f"Thank you so much for taking the time to share your experiences, "
            f"{session.contact_name.split()[0]}! Your insights are incredibly valuable. "
            f"Best of luck with {session.contact_company}!"
        )
        history.append({
            "role": "interviewer",
            "content": closing_msg,
            "timestamp": datetime.utcnow().isoformat(),
            "question_index": None,
        })

        # Update session
        session.conversation_history = history
        session.status = InterviewStatus.COMPLETED
        session.completed_at = datetime.utcnow()
        session.current_question_index = len(question_flow.questions) - 1

        # Extract insights
        insights = {}
        quotes = []
        for h in history:
            if h["role"] == "interviewee" and h.get("question_index") is not None:
                q_idx = h["question_index"]
                insights[f"q{q_idx}"] = h["content"][:200]
                if len(h["content"]) > 30:
                    quotes.append(h["content"][:100])

        session.extracted_insights = insights
        session.key_quotes = quotes[:3]

        print(f"  ✅ Interview completed ({len(history)} messages)")

    # Update campaign progress
    campaign.interviews_completed = len(sessions)
    campaign.outreach_sent = len(sessions)
    campaign.responses_received = len(sessions)
    db.commit()

    print()
    print(f"✅ Completed {len(sessions)} interviews")

    # ═══════════════════════════════════════════════════════════════════════
    # Step 4: Generate Research Report
    # ═══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 70)
    print("STEP 4: Generating Research Report")
    print("=" * 70)
    print()

    # Check if we have API key for LLM synthesis
    from src.config import OPENROUTER_API_KEY

    if OPENROUTER_API_KEY:
        print("Using LLM for insight synthesis...")
        try:
            synthesizer = InsightSynthesizer(db)
            report = synthesizer.generate_campaign_report(campaign_id)

            print()
            print(synthesizer.format_report_as_text(report))

        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            print(f"Error generating LLM report: {e}")
            print("Falling back to mock report...")
            _print_mock_report(sessions)
    else:
        print("No OPENROUTER_API_KEY configured - generating mock report...")
        _print_mock_report(sessions)

    # ═══════════════════════════════════════════════════════════════════════
    # Summary
    # ═══════════════════════════════════════════════════════════════════════
    print()
    print("=" * 70)
    print("SIMULATION COMPLETE")
    print("=" * 70)
    print()
    print(f"Campaign ID: {campaign_id}")
    print(f"Topic: {topic}")
    print(f"Interviews Completed: {len(sessions)}")
    print()
    print("Mock contacts used (same as Slack approval workflow test users):")
    for contact in MOCK_CONTACTS:
        print(f"  - {contact['name']} ({contact['job_title']})")
    print()
    print("To view campaign in CLI:")
    print(f"  python linkedin_research.py campaign status {campaign_id}")
    print()

    db.close()


def _print_mock_report(sessions):
    """Print a mock report when LLM is not available."""
    print()
    print("=" * 60)
    print("RESEARCH REPORT (Mock)")
    print("=" * 60)
    print()
    print("EXECUTIVE SUMMARY")
    print("-" * 40)
    print("""Based on interviews with 5 agency owners, the top challenges
identified are: time management (60% of time on admin), talent
retention, cash flow management, and scope creep. Agency owners
are actively seeking automation solutions, particularly for
client communication, invoicing, and reporting.""")
    print()
    print("TOP PAIN POINTS")
    print("-" * 40)
    print("1. Time Management (5/5 mentions)")
    print("   60% of time spent on admin work, not creative/strategic work")
    print()
    print("2. Talent Retention (4/5 mentions)")
    print("   Competing with larger companies for skilled workers")
    print()
    print("3. Cash Flow (4/5 mentions)")
    print("   60-90 day payment cycles causing constant stress")
    print()
    print("4. Scope Creep (3/5 mentions)")
    print("   Clients expecting unlimited revisions without additional pay")
    print()
    print("NOTABLE QUOTES")
    print("-" * 40)
    for session in sessions[:3]:
        if session.key_quotes:
            print(f'  "{session.key_quotes[0][:80]}..."')
            print(f"    - {session.contact_name}, {session.contact_job_title}")
            print()
    print()
    print("RECOMMENDATIONS")
    print("-" * 40)
    print("1. Develop automation tools for client communication workflows")
    print("2. Create unified dashboard for project/financial visibility")
    print("3. Build automated invoicing and collections system")
    print()
    print("=" * 60)


if __name__ == "__main__":
    run_mock_campaign()
