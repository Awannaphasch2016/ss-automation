"""
Contact Selector - Identifies and ranks LinkedIn contacts for research

Per spec at .claude/specs/linkedin-research-bot/spec.yaml:
- Filters contacts by criteria (job title, industry, etc.)
- Excludes: existing clients, recently contacted (<30 days), opted-out
- Returns ranked list by relevance to research topic
"""

import logging
import uuid
from datetime import datetime, timedelta
from typing import Optional, List
from dataclasses import dataclass

import requests
from sqlalchemy.orm import Session

from src.config import UNIPILE_API_KEY, UNIPILE_DSN, OPENROUTER_API_KEY, OPENROUTER_MODEL
from src.linkedin.llm_utils import strip_llm_json
from .schemas import (
    TargetCriteria,
    InterviewSession,
    InterviewStatus,
    ContactExclusion,
    ExclusionReason,
)
from .models import ContactExclusionORM, InterviewSessionORM

logger = logging.getLogger(__name__)


@dataclass
class Contact:
    """Represents a LinkedIn contact for research targeting."""
    id: str  # Unipile provider ID
    name: str
    linkedin_url: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    industry: Optional[str] = None
    headline: Optional[str] = None
    profile_data: dict = None  # Raw profile data

    def __post_init__(self):
        if self.profile_data is None:
            self.profile_data = {}


@dataclass
class RankedContact:
    """Contact with relevance score for research topic."""
    contact: Contact
    relevance_score: float  # 0.0 to 1.0
    relevance_reasons: List[str]  # Why this contact is relevant


class ContactSelector:
    """
    Select and rank contacts for research interviews.

    Usage:
        selector = ContactSelector(db_session)

        # Get ranked contacts for a campaign
        contacts = selector.get_research_targets(
            target_criteria=TargetCriteria(job_titles=["CEO", "Founder"]),
            research_topic="pain points for agency owners",
            limit=20
        )

        for rc in contacts:
            print(f"{rc.contact.name}: {rc.relevance_score:.2f}")
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(
        self,
        db_session: Session,
        api_key: str = None,
        dsn: str = None,
        llm_api_key: str = None,
        llm_model: str = None,
    ):
        self.db = db_session
        self.unipile_api_key = api_key or UNIPILE_API_KEY
        self.unipile_dsn = dsn or UNIPILE_DSN
        self.base_url = f"https://{self.unipile_dsn}/api/v1"
        self.llm_api_key = llm_api_key or OPENROUTER_API_KEY
        self.llm_model = llm_model or OPENROUTER_MODEL

        if not self.unipile_api_key:
            raise ValueError("UNIPILE_API_KEY is required")

    @property
    def _unipile_headers(self) -> dict:
        return {
            "X-API-KEY": self.unipile_api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    @property
    def _llm_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.llm_api_key}",
            "Content-Type": "application/json",
        }

    # =========================================================================
    # Contact Retrieval (from Unipile)
    # =========================================================================

    def get_connections(
        self,
        account_id: str = None,
        limit: int = 100,
        cursor: str = None,
    ) -> tuple[List[Contact], Optional[str]]:
        """
        Get LinkedIn connections (1st degree).

        Args:
            account_id: Unipile account ID (fetches first if not provided)
            limit: Max connections to fetch
            cursor: Pagination cursor

        Returns:
            Tuple of (list of Contacts, next cursor if more available)
        """
        if not account_id:
            accounts = self._get_accounts()
            if not accounts:
                logger.error("No Unipile accounts found")
                return [], None
            account_id = accounts[0].get("id")

        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor

        try:
            response = requests.get(
                f"{self.base_url}/users/{account_id}/relations",
                headers=self._unipile_headers,
                params=params,
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            contacts = []
            for item in data.get("items", []):
                contacts.append(self._parse_contact(item))

            next_cursor = data.get("cursor")
            logger.info(f"Fetched {len(contacts)} connections")

            return contacts, next_cursor

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch connections: {e}")
            raise

    def _get_accounts(self) -> List[dict]:
        """Get connected Unipile accounts."""
        response = requests.get(
            f"{self.base_url}/accounts",
            headers=self._unipile_headers,
            timeout=30,
        )
        response.raise_for_status()
        return response.json().get("items", [])

    def _parse_contact(self, data: dict) -> Contact:
        """Parse Unipile relation/profile data into Contact."""
        # Handle nested user object if present
        user = data.get("user", data)

        return Contact(
            id=user.get("id", user.get("provider_id", "")),
            name=user.get("name", user.get("display_name", "Unknown")),
            linkedin_url=user.get("public_identifier", "") or self._build_linkedin_url(user),
            job_title=user.get("occupation", user.get("job_title", "")),
            company=user.get("company", ""),
            industry=user.get("industry", ""),
            headline=user.get("headline", ""),
            profile_data=data,
        )

    def _build_linkedin_url(self, user: dict) -> str:
        """Build LinkedIn URL from profile data."""
        public_id = user.get("public_identifier", "")
        if public_id:
            return f"https://www.linkedin.com/in/{public_id}"
        return ""

    # =========================================================================
    # Filtering & Exclusions
    # =========================================================================

    def filter_contacts(
        self,
        contacts: List[Contact],
        target_criteria: TargetCriteria,
        campaign_id: str = None,
    ) -> List[Contact]:
        """
        Filter contacts by target criteria and exclusions.

        Args:
            contacts: List of contacts to filter
            target_criteria: Criteria to match
            campaign_id: Current campaign ID (for exclusion checks)

        Returns:
            Filtered list of contacts
        """
        filtered = []

        for contact in contacts:
            # Check exclusions
            if self._is_excluded(contact.linkedin_url, campaign_id):
                continue

            # Check criteria match
            if self._matches_criteria(contact, target_criteria):
                filtered.append(contact)

        logger.info(
            f"Filtered {len(contacts)} contacts to {len(filtered)} matching criteria"
        )
        return filtered

    def _is_excluded(self, linkedin_url: str, campaign_id: str = None) -> bool:
        """Check if contact is in exclusion list."""
        if not linkedin_url:
            return True  # Exclude contacts without LinkedIn URL

        now = datetime.utcnow()

        # Query exclusions
        exclusion = self.db.query(ContactExclusionORM).filter(
            ContactExclusionORM.contact_linkedin_url == linkedin_url,
        ).filter(
            # Include permanent exclusions (expires_at is null)
            # OR unexpired temporary exclusions
            (ContactExclusionORM.expires_at.is_(None)) |
            (ContactExclusionORM.expires_at > now)
        ).first()

        if exclusion:
            logger.debug(f"Contact {linkedin_url} excluded: {exclusion.reason}")
            return True

        # Check if already in this campaign
        if campaign_id:
            existing_session = self.db.query(InterviewSessionORM).filter(
                InterviewSessionORM.campaign_id == campaign_id,
                InterviewSessionORM.contact_linkedin_url == linkedin_url,
            ).first()

            if existing_session:
                logger.debug(f"Contact {linkedin_url} already in campaign {campaign_id}")
                return True

        return False

    def _matches_criteria(self, contact: Contact, criteria: TargetCriteria) -> bool:
        """Check if contact matches target criteria."""
        # If no criteria specified, include all
        if not criteria.job_titles and not criteria.industries and not criteria.keywords:
            return True

        # Check job title match
        if criteria.job_titles:
            contact_title = (contact.job_title or "").lower()
            contact_headline = (contact.headline or "").lower()

            title_match = any(
                title.lower() in contact_title or title.lower() in contact_headline
                for title in criteria.job_titles
            )
            if not title_match:
                return False

        # Check industry match
        if criteria.industries:
            contact_industry = (contact.industry or "").lower()
            industry_match = any(
                ind.lower() in contact_industry
                for ind in criteria.industries
            )
            if not industry_match:
                # Industry not always available, don't exclude if missing
                if contact.industry:
                    return False

        # Check keyword match
        if criteria.keywords:
            searchable = " ".join([
                contact.headline or "",
                contact.job_title or "",
                contact.company or "",
            ]).lower()

            keyword_match = any(
                kw.lower() in searchable for kw in criteria.keywords
            )
            if not keyword_match:
                return False

        # Check exclude keywords
        if criteria.exclude_keywords:
            searchable = " ".join([
                contact.headline or "",
                contact.job_title or "",
                contact.company or "",
            ]).lower()

            excluded = any(
                kw.lower() in searchable for kw in criteria.exclude_keywords
            )
            if excluded:
                return False

        return True

    # =========================================================================
    # Ranking by Relevance
    # =========================================================================

    def rank_contacts(
        self,
        contacts: List[Contact],
        research_topic: str,
        target_insights: List[str] = None,
    ) -> List[RankedContact]:
        """
        Rank contacts by relevance to research topic.

        Uses LLM to score relevance based on profile data.

        Args:
            contacts: Contacts to rank
            research_topic: Research topic for relevance scoring
            target_insights: Specific insights we're seeking

        Returns:
            Sorted list of RankedContacts (highest relevance first)
        """
        if not contacts:
            return []

        # For efficiency, batch score in groups
        batch_size = 10
        ranked = []

        for i in range(0, len(contacts), batch_size):
            batch = contacts[i:i + batch_size]
            batch_ranked = self._score_batch(batch, research_topic, target_insights)
            ranked.extend(batch_ranked)

        # Sort by relevance score (descending)
        ranked.sort(key=lambda x: x.relevance_score, reverse=True)

        logger.info(
            f"Ranked {len(ranked)} contacts. "
            f"Top score: {ranked[0].relevance_score:.2f if ranked else 0}"
        )

        return ranked

    def _score_batch(
        self,
        contacts: List[Contact],
        research_topic: str,
        target_insights: List[str] = None,
    ) -> List[RankedContact]:
        """Score a batch of contacts using LLM."""
        if not self.llm_api_key:
            # Fallback: simple keyword scoring if no LLM
            return [
                RankedContact(
                    contact=c,
                    relevance_score=self._simple_score(c, research_topic),
                    relevance_reasons=["Keyword match"],
                )
                for c in contacts
            ]

        # Build prompt for batch scoring
        contact_summaries = []
        for i, c in enumerate(contacts):
            summary = f"{i+1}. {c.name}"
            if c.job_title:
                summary += f" - {c.job_title}"
            if c.company:
                summary += f" at {c.company}"
            if c.headline:
                summary += f"\n   Headline: {c.headline}"
            contact_summaries.append(summary)

        prompt = f"""Score these LinkedIn contacts for relevance to the research topic.

RESEARCH TOPIC: {research_topic}

{f"TARGET INSIGHTS: {', '.join(target_insights)}" if target_insights else ""}

CONTACTS TO SCORE:
{chr(10).join(contact_summaries)}

For each contact, provide:
1. A relevance score from 0.0 to 1.0
2. Brief reasons why they are/aren't relevant

Output as JSON:
{{
  "scores": [
    {{"contact_number": 1, "score": 0.85, "reasons": ["Agency owner", "Marketing industry"]}},
    ...
  ]
}}"""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._llm_headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 1000,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a market researcher evaluating contacts for interview relevance. Be objective and score based on how likely they can provide valuable insights on the topic.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            scores_text = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            scores_data = self._parse_scores(scores_text)

            ranked = []
            for c in contacts:
                idx = contacts.index(c) + 1
                score_info = next(
                    (s for s in scores_data if s.get("contact_number") == idx),
                    {"score": 0.5, "reasons": ["No specific match"]}
                )
                ranked.append(RankedContact(
                    contact=c,
                    relevance_score=min(1.0, max(0.0, score_info.get("score", 0.5))),
                    relevance_reasons=score_info.get("reasons", []),
                ))

            return ranked

        except Exception as e:
            logger.warning(f"LLM scoring failed, using simple scoring: {e}")
            return [
                RankedContact(
                    contact=c,
                    relevance_score=self._simple_score(c, research_topic),
                    relevance_reasons=["Fallback keyword match"],
                )
                for c in contacts
            ]

    def _parse_scores(self, json_text: str) -> List[dict]:
        """Parse LLM scoring response."""
        import json
        try:
            data = json.loads(strip_llm_json(json_text))
            return data.get("scores", [])
        except Exception:
            return []

    def _simple_score(self, contact: Contact, topic: str) -> float:
        """Simple keyword-based relevance scoring."""
        topic_words = set(topic.lower().split())
        profile_text = " ".join([
            contact.headline or "",
            contact.job_title or "",
            contact.company or "",
            contact.industry or "",
        ]).lower()

        matches = sum(1 for word in topic_words if word in profile_text)
        return min(1.0, matches / max(1, len(topic_words)))

    # =========================================================================
    # Main Selection Flow
    # =========================================================================

    def get_research_targets(
        self,
        target_criteria: TargetCriteria,
        research_topic: str,
        campaign_id: str = None,
        target_insights: List[str] = None,
        limit: int = 20,
        min_relevance: float = 0.3,
    ) -> List[RankedContact]:
        """
        Get ranked research targets for a campaign.

        This is the main entry point for contact selection.

        Args:
            target_criteria: Who to target
            research_topic: Research topic for relevance scoring
            campaign_id: Campaign ID for exclusion checks
            target_insights: Specific insights to optimize for
            limit: Max contacts to return
            min_relevance: Minimum relevance score to include

        Returns:
            Sorted list of RankedContacts
        """
        # 1. Fetch connections
        all_contacts = []
        cursor = None

        # Fetch up to 3 pages of connections (300 max)
        for _ in range(3):
            batch, cursor = self.get_connections(limit=100, cursor=cursor)
            all_contacts.extend(batch)
            if not cursor:
                break

        logger.info(f"Fetched {len(all_contacts)} total connections")

        # 2. Filter by criteria and exclusions
        filtered = self.filter_contacts(
            all_contacts,
            target_criteria,
            campaign_id,
        )

        # 3. Rank by relevance
        ranked = self.rank_contacts(filtered, research_topic, target_insights)

        # 4. Filter by minimum relevance and limit
        qualified = [
            rc for rc in ranked
            if rc.relevance_score >= min_relevance
        ][:limit]

        logger.info(
            f"Selected {len(qualified)} targets "
            f"(min relevance: {min_relevance})"
        )

        return qualified

    # =========================================================================
    # Exclusion Management
    # =========================================================================

    def add_exclusion(
        self,
        linkedin_url: str,
        reason: ExclusionReason,
        campaign_id: str = None,
        expires_in_days: int = None,
        notes: str = None,
    ) -> ContactExclusion:
        """
        Add a contact to the exclusion list.

        Args:
            linkedin_url: Contact's LinkedIn URL
            reason: Why they're being excluded
            campaign_id: Campaign that triggered exclusion
            expires_in_days: Days until exclusion expires (None = permanent)
            notes: Additional context

        Returns:
            Created ContactExclusion
        """
        exclusion_id = f"excl_{uuid.uuid4().hex[:12]}"

        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)

        exclusion = ContactExclusionORM(
            id=exclusion_id,
            contact_linkedin_url=linkedin_url,
            reason=reason,
            campaign_id=campaign_id,
            expires_at=expires_at,
            notes=notes,
        )

        self.db.add(exclusion)
        self.db.commit()

        logger.info(
            f"Added exclusion for {linkedin_url}: {reason.value} "
            f"(expires: {expires_at or 'never'})"
        )

        return ContactExclusion(
            id=exclusion_id,
            contact_linkedin_url=linkedin_url,
            reason=reason,
            campaign_id=campaign_id,
            expires_at=expires_at,
            notes=notes,
        )

    def mark_recently_contacted(
        self,
        linkedin_url: str,
        campaign_id: str = None,
    ) -> ContactExclusion:
        """
        Mark contact as recently contacted (30-day exclusion).

        Per spec: Exclude contacts contacted < 30 days ago.
        """
        return self.add_exclusion(
            linkedin_url=linkedin_url,
            reason=ExclusionReason.RECENTLY_CONTACTED,
            campaign_id=campaign_id,
            expires_in_days=30,
            notes=f"Contacted for research on {datetime.utcnow().date()}",
        )

    def mark_opted_out(
        self,
        linkedin_url: str,
        campaign_id: str = None,
        notes: str = None,
    ) -> ContactExclusion:
        """
        Mark contact as opted out (permanent exclusion).

        Per spec: Opt-out requests must be immediately honored.
        """
        return self.add_exclusion(
            linkedin_url=linkedin_url,
            reason=ExclusionReason.OPTED_OUT,
            campaign_id=campaign_id,
            expires_in_days=None,  # Permanent
            notes=notes or "Opted out of research outreach",
        )
