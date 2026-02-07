"""
Insight Synthesizer - Aggregates and analyzes research interview responses

Per spec at .claude/specs/linkedin-research-bot/spec.yaml:
- Extracts key points from each conversation
- Identifies common themes across interviews
- Generates actionable summary report

Per spec acceptance criteria:
- Top pain points identified
- Notable quotes
- Recommended target segments
- Raw data access if needed
"""

import json
import logging
import uuid
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass

import requests
from sqlalchemy.orm import Session

from src.linkedin.llm_utils import strip_llm_json

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL
from .schemas import (
    ResearchInsight,
    ThemeInsight,
    InterviewStatus,
)
from .models import (
    ResearchCampaignORM,
    InterviewSessionORM,
    ResearchInsightORM,
)

logger = logging.getLogger(__name__)


# System prompt for insight synthesis
SYNTHESIS_SYSTEM_PROMPT = """You are a market research analyst synthesizing insights from qualitative interview data.

Your task is to identify patterns, themes, and actionable insights from interview transcripts.

Guidelines:
1. Look for recurring themes across multiple interviews
2. Distinguish between pain points, needs, and opportunities
3. Preserve notable verbatim quotes that illustrate key points
4. Be objective - report what interviewees actually said, not assumptions
5. Quantify findings where possible (e.g., "6 of 8 mentioned...")
6. Identify outliers and unique perspectives worth noting
7. Recommend actionable next steps based on findings"""


@dataclass
class InterviewSummary:
    """Summary of a single interview."""
    session_id: str
    contact_name: str
    contact_title: str
    main_insights: List[str]
    pain_points: List[str]
    quotes: List[str]
    relevance_score: float


class InsightSynthesizer:
    """
    Synthesize insights from completed research interviews.

    Usage:
        synthesizer = InsightSynthesizer(db_session)

        # Generate report for a campaign
        report = synthesizer.generate_campaign_report(campaign_id)

        print(report.executive_summary)
        for theme in report.themes:
            print(f"- {theme.theme}: mentioned by {theme.frequency} interviewees")
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(
        self,
        db_session: Session,
        llm_api_key: str = None,
        llm_model: str = None,
    ):
        self.db = db_session
        self.llm_api_key = llm_api_key or OPENROUTER_API_KEY
        self.llm_model = llm_model or OPENROUTER_MODEL

        if not self.llm_api_key:
            raise ValueError("OPENROUTER_API_KEY is required")

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.llm_api_key}",
            "Content-Type": "application/json",
        }

    # =========================================================================
    # Interview Summarization
    # =========================================================================

    def summarize_interview(self, session: InterviewSessionORM) -> InterviewSummary:
        """
        Generate a summary of a single interview.

        Args:
            session: Completed interview session

        Returns:
            InterviewSummary with extracted insights
        """
        # Format conversation for analysis
        conversation_text = self._format_conversation(session.conversation_history)

        prompt = f"""Summarize this research interview and extract key insights.

INTERVIEWEE: {session.contact_name}
TITLE: {session.contact_job_title or "Unknown"}
COMPANY: {session.contact_company or "Unknown"}

CONVERSATION:
{conversation_text}

Analyze and output JSON:
{{
  "main_insights": ["Key insight 1", "Key insight 2", ...],
  "pain_points": ["Pain point mentioned", ...],
  "notable_quotes": ["Verbatim quote worth preserving", ...],
  "overall_sentiment": "positive|neutral|negative",
  "value_rating": 1-5  // How valuable was this interview for research
}}"""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 1000,
                    "messages": [
                        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            summary_text = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            summary_data = json.loads(strip_llm_json(summary_text))

            return InterviewSummary(
                session_id=session.id,
                contact_name=session.contact_name,
                contact_title=session.contact_job_title or "Unknown",
                main_insights=summary_data.get("main_insights", []),
                pain_points=summary_data.get("pain_points", []),
                quotes=summary_data.get("notable_quotes", []),
                relevance_score=session.relevance_score,
            )

        except Exception as e:
            logger.error(f"Interview summarization failed: {e}")
            # Return basic summary from stored insights
            return InterviewSummary(
                session_id=session.id,
                contact_name=session.contact_name,
                contact_title=session.contact_job_title or "Unknown",
                main_insights=list((session.extracted_insights or {}).values()),
                pain_points=[],
                quotes=session.key_quotes or [],
                relevance_score=session.relevance_score,
            )

    def _format_conversation(self, history: List[dict]) -> str:
        """Format conversation history for LLM analysis."""
        if not history:
            return "(No conversation recorded)"

        lines = []
        for turn in history:
            role = "INTERVIEWER" if turn.get("role") == "interviewer" else "INTERVIEWEE"
            content = turn.get("content", "")
            lines.append(f"{role}: {content}")

        return "\n\n".join(lines)

    # =========================================================================
    # Theme Extraction
    # =========================================================================

    def extract_themes(
        self,
        summaries: List[InterviewSummary],
        research_topic: str,
    ) -> List[ThemeInsight]:
        """
        Extract common themes across multiple interview summaries.

        Args:
            summaries: List of interview summaries
            research_topic: Original research topic

        Returns:
            List of identified themes with frequency
        """
        if not summaries:
            return []

        # Compile all insights and pain points
        all_insights = []
        for s in summaries:
            all_insights.extend(s.main_insights)
            all_insights.extend(s.pain_points)

        all_quotes = []
        for s in summaries:
            all_quotes.extend(s.quotes)

        prompt = f"""Analyze these interview insights and identify common themes.

RESEARCH TOPIC: {research_topic}
NUMBER OF INTERVIEWS: {len(summaries)}

ALL EXTRACTED INSIGHTS:
{json.dumps(all_insights, indent=2)}

ALL NOTABLE QUOTES:
{json.dumps(all_quotes, indent=2)}

Identify recurring themes and output JSON:
{{
  "themes": [
    {{
      "theme": "Theme name/label",
      "description": "What this theme represents",
      "frequency": 5,  // How many interviews mentioned this
      "supporting_quotes": ["Quote 1", "Quote 2"],
      "related_questions": [0, 2]  // Which interview questions surfaced this
    }}
  ]
}}

Guidelines:
- Group similar insights into themes
- Only include themes mentioned by 2+ interviewees
- Rank by frequency (most common first)
- Preserve actual quotes, don't paraphrase"""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 2000,
                    "messages": [
                        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=90,
            )
            response.raise_for_status()
            data = response.json()

            themes_text = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            themes_data = json.loads(strip_llm_json(themes_text))

            themes = []
            for t in themes_data.get("themes", []):
                themes.append(ThemeInsight(
                    theme=t.get("theme", ""),
                    description=t.get("description", ""),
                    frequency=t.get("frequency", 0),
                    supporting_quotes=t.get("supporting_quotes", []),
                    related_questions=t.get("related_questions", []),
                ))

            return themes

        except Exception as e:
            logger.error(f"Theme extraction failed: {e}")
            return []

    # =========================================================================
    # Report Generation
    # =========================================================================

    def generate_campaign_report(
        self,
        campaign_id: str,
        include_raw_data: bool = False,
    ) -> ResearchInsight:
        """
        Generate a comprehensive report for a research campaign.

        Per spec acceptance criteria:
        - Top pain points identified
        - Notable quotes
        - Recommended target segments
        - Raw data access if needed

        Args:
            campaign_id: Campaign to generate report for
            include_raw_data: Whether to include full conversation transcripts

        Returns:
            ResearchInsight with full report
        """
        # Get campaign
        campaign = self.db.query(ResearchCampaignORM).filter(
            ResearchCampaignORM.id == campaign_id
        ).first()

        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")

        # Get completed interviews
        sessions = self.db.query(InterviewSessionORM).filter(
            InterviewSessionORM.campaign_id == campaign_id,
            InterviewSessionORM.status == InterviewStatus.COMPLETED,
        ).all()

        if not sessions:
            logger.warning(f"No completed interviews for campaign {campaign_id}")
            return self._create_empty_report(campaign_id, campaign.topic)

        logger.info(f"Generating report from {len(sessions)} completed interviews")

        # Summarize each interview
        summaries = []
        for session in sessions:
            summary = self.summarize_interview(session)
            summaries.append(summary)

        # Extract themes
        themes = self.extract_themes(summaries, campaign.topic)

        # Separate pain points from general themes
        pain_points = [t for t in themes if self._is_pain_point(t)]
        opportunities = [t for t in themes if self._is_opportunity(t)]
        general_themes = [t for t in themes if t not in pain_points and t not in opportunities]

        # Get top quotes
        top_quotes = self._select_top_quotes(summaries, max_quotes=10)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            summaries, themes, campaign.topic
        )

        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            campaign.topic,
            len(sessions),
            themes,
            pain_points,
            recommendations,
        )

        # Create insight record
        insight_id = f"insight_{uuid.uuid4().hex[:12]}"

        insight = ResearchInsight(
            id=insight_id,
            campaign_id=campaign_id,
            interviews_analyzed=len(sessions),
            themes=[t.model_dump() for t in general_themes],
            pain_points=[t.model_dump() for t in pain_points],
            opportunities=[t.model_dump() for t in opportunities],
            top_quotes=top_quotes,
            target_segments=self._identify_target_segments(summaries),
            recommendations=recommendations,
            executive_summary=executive_summary,
        )

        # Save to database
        insight_orm = ResearchInsightORM(
            id=insight_id,
            campaign_id=campaign_id,
            interviews_analyzed=len(sessions),
            themes=[t.model_dump() for t in general_themes],
            pain_points=[t.model_dump() for t in pain_points],
            opportunities=[t.model_dump() for t in opportunities],
            top_quotes=top_quotes,
            target_segments=self._identify_target_segments(summaries),
            recommendations=recommendations,
            executive_summary=executive_summary,
        )
        self.db.add(insight_orm)
        self.db.commit()

        logger.info(f"Generated report {insight_id} for campaign {campaign_id}")
        return insight

    def _create_empty_report(self, campaign_id: str, topic: str) -> ResearchInsight:
        """Create an empty report when no interviews are completed."""
        insight_id = f"insight_{uuid.uuid4().hex[:12]}"

        return ResearchInsight(
            id=insight_id,
            campaign_id=campaign_id,
            interviews_analyzed=0,
            themes=[],
            pain_points=[],
            opportunities=[],
            top_quotes=[],
            target_segments=[],
            recommendations=["Complete more interviews to generate insights"],
            executive_summary=f"No completed interviews yet for research on '{topic}'. "
                             f"Continue outreach to gather data.",
        )

    def _is_pain_point(self, theme: ThemeInsight) -> bool:
        """Determine if a theme represents a pain point."""
        pain_indicators = [
            "challenge", "problem", "struggle", "difficult", "frustrat",
            "pain", "issue", "obstacle", "barrier", "hard", "annoying"
        ]
        text = (theme.theme + " " + theme.description).lower()
        return any(ind in text for ind in pain_indicators)

    def _is_opportunity(self, theme: ThemeInsight) -> bool:
        """Determine if a theme represents an opportunity."""
        opportunity_indicators = [
            "opportunit", "potential", "could", "would like", "wish",
            "want", "need", "looking for", "interested in", "hoping"
        ]
        text = (theme.theme + " " + theme.description).lower()
        return any(ind in text for ind in opportunity_indicators)

    def _select_top_quotes(
        self,
        summaries: List[InterviewSummary],
        max_quotes: int = 10,
    ) -> List[str]:
        """Select the most impactful quotes from interviews."""
        all_quotes = []
        for s in summaries:
            for quote in s.quotes:
                all_quotes.append((quote, s.contact_title, s.relevance_score))

        # Sort by relevance score, take top N
        all_quotes.sort(key=lambda x: x[2], reverse=True)

        # Format with attribution
        top_quotes = []
        for quote, title, _ in all_quotes[:max_quotes]:
            # Add attribution if title is meaningful
            if title and title != "Unknown":
                top_quotes.append(f'"{quote}" - {title}')
            else:
                top_quotes.append(f'"{quote}"')

        return top_quotes

    def _generate_recommendations(
        self,
        summaries: List[InterviewSummary],
        themes: List[ThemeInsight],
        research_topic: str,
    ) -> List[str]:
        """Generate actionable recommendations based on findings."""
        if not themes:
            return ["Gather more interview data to identify patterns"]

        prompt = f"""Based on these research findings, generate actionable recommendations.

RESEARCH TOPIC: {research_topic}
INTERVIEWS ANALYZED: {len(summaries)}

TOP THEMES (by frequency):
{json.dumps([t.model_dump() for t in themes[:5]], indent=2)}

Generate 3-5 specific, actionable recommendations. Output JSON:
{{
  "recommendations": [
    "Specific actionable recommendation 1",
    "Specific actionable recommendation 2"
  ]
}}

Guidelines:
- Be specific and actionable (not vague like "improve customer service")
- Base recommendations on actual interview findings
- Include target segment suggestions where relevant
- Prioritize by potential impact"""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 500,
                    "messages": [
                        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            rec_text = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            rec_data = json.loads(strip_llm_json(rec_text))

            return rec_data.get("recommendations", [])

        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return [
                f"Address the most common pain point: {themes[0].theme}" if themes else
                "Gather more data to identify patterns"
            ]

    def _identify_target_segments(self, summaries: List[InterviewSummary]) -> List[str]:
        """Identify recommended target segments from interview data."""
        # Group by job title patterns
        title_counts = {}
        for s in summaries:
            title = s.contact_title
            if title and title != "Unknown":
                # Normalize title
                normalized = title.lower().strip()
                title_counts[normalized] = title_counts.get(normalized, 0) + 1

        # Return titles with highest engagement
        segments = []
        for title, count in sorted(title_counts.items(), key=lambda x: -x[1])[:3]:
            if count >= 2:
                segments.append(f"{title.title()} (engaged in {count} interviews)")

        if not segments:
            segments = ["More data needed to identify optimal segments"]

        return segments

    def _generate_executive_summary(
        self,
        topic: str,
        interview_count: int,
        themes: List[ThemeInsight],
        pain_points: List[ThemeInsight],
        recommendations: List[str],
    ) -> str:
        """Generate an executive summary of findings."""
        prompt = f"""Write a concise executive summary of these research findings.

RESEARCH TOPIC: {topic}
INTERVIEWS COMPLETED: {interview_count}

TOP THEMES:
{', '.join([t.theme for t in themes[:3]]) if themes else 'None identified'}

TOP PAIN POINTS:
{', '.join([t.theme for t in pain_points[:3]]) if pain_points else 'None identified'}

TOP RECOMMENDATIONS:
{chr(10).join(['- ' + r for r in recommendations[:3]]) if recommendations else 'None yet'}

Write a 2-3 paragraph executive summary that:
1. Summarizes the key findings
2. Highlights the most important pain points
3. Gives a clear picture of what we learned

Keep it professional and data-driven. Output only the summary text, no JSON."""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 500,
                    "messages": [
                        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            return data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

        except Exception as e:
            logger.error(f"Executive summary generation failed: {e}")
            return (
                f"Research on '{topic}' conducted with {interview_count} interviews. "
                f"Key themes identified: {', '.join([t.theme for t in themes[:3]])}. "
                f"See detailed report for full findings."
            )

    # =========================================================================
    # Report Retrieval
    # =========================================================================

    def get_latest_report(self, campaign_id: str) -> Optional[ResearchInsight]:
        """Get the most recent report for a campaign."""
        insight_orm = self.db.query(ResearchInsightORM).filter(
            ResearchInsightORM.campaign_id == campaign_id
        ).order_by(ResearchInsightORM.generated_at.desc()).first()

        if not insight_orm:
            return None

        return ResearchInsight(
            id=insight_orm.id,
            campaign_id=insight_orm.campaign_id,
            interviews_analyzed=insight_orm.interviews_analyzed,
            themes=[ThemeInsight(**t) for t in (insight_orm.themes or [])],
            pain_points=[ThemeInsight(**t) for t in (insight_orm.pain_points or [])],
            opportunities=[ThemeInsight(**t) for t in (insight_orm.opportunities or [])],
            top_quotes=insight_orm.top_quotes or [],
            target_segments=insight_orm.target_segments or [],
            recommendations=insight_orm.recommendations or [],
            executive_summary=insight_orm.executive_summary or "",
            generated_at=insight_orm.generated_at,
        )

    def format_report_as_text(self, insight: ResearchInsight) -> str:
        """Format a research insight as readable text."""
        lines = [
            "=" * 60,
            "RESEARCH REPORT",
            "=" * 60,
            "",
            "EXECUTIVE SUMMARY",
            "-" * 40,
            insight.executive_summary,
            "",
            f"Interviews Analyzed: {insight.interviews_analyzed}",
            f"Generated: {insight.generated_at.strftime('%Y-%m-%d %H:%M')}",
            "",
        ]

        if insight.pain_points:
            lines.extend([
                "TOP PAIN POINTS",
                "-" * 40,
            ])
            for i, pp in enumerate(insight.pain_points[:5], 1):
                lines.append(f"{i}. {pp.theme} (mentioned by {pp.frequency} interviewees)")
                lines.append(f"   {pp.description}")
            lines.append("")

        if insight.themes:
            lines.extend([
                "KEY THEMES",
                "-" * 40,
            ])
            for i, theme in enumerate(insight.themes[:5], 1):
                lines.append(f"{i}. {theme.theme} (frequency: {theme.frequency})")
                lines.append(f"   {theme.description}")
            lines.append("")

        if insight.top_quotes:
            lines.extend([
                "NOTABLE QUOTES",
                "-" * 40,
            ])
            for quote in insight.top_quotes[:5]:
                lines.append(f"  {quote}")
            lines.append("")

        if insight.recommendations:
            lines.extend([
                "RECOMMENDATIONS",
                "-" * 40,
            ])
            for i, rec in enumerate(insight.recommendations, 1):
                lines.append(f"{i}. {rec}")
            lines.append("")

        if insight.target_segments:
            lines.extend([
                "RECOMMENDED TARGET SEGMENTS",
                "-" * 40,
            ])
            for seg in insight.target_segments:
                lines.append(f"  - {seg}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)
