"""
Conversation Manager - Manages multi-turn research interview conversations

Per spec at .claude/specs/linkedin-research-bot/spec.yaml:
- Sends initial outreach message
- Handles incoming responses via webhook/polling
- Generates contextual follow-up questions
- Tracks conversation state across messages
- Detects conversation end (completed, abandoned, opt-out)

Per spec constraints:
- Messages read naturally (not template-y)
- Acknowledges previous answers before asking next question
- Graceful handling of off-topic, opt-out, questions back
- 5-7 exchanges max
"""

import json
import logging
import uuid
import random
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from dataclasses import dataclass

import requests
from sqlalchemy.orm import Session

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL, UNIPILE_API_KEY, UNIPILE_DSN
from src.linkedin.llm_utils import strip_llm_json
from .schemas import (
    QuestionFlow,
    InterviewSession,
    InterviewStatus,
    ConversationTurn,
    ExclusionReason,
)
from .models import InterviewSessionORM, ResearchCampaignORM, ContactExclusionORM

logger = logging.getLogger(__name__)


# Response type classification
class ResponseType:
    ANSWER = "answer"  # Answered the question
    OFF_TOPIC = "off_topic"  # Unrelated response
    OPT_OUT = "opt_out"  # Wants to stop
    QUESTION_BACK = "question_back"  # Asked a question
    UNCLEAR = "unclear"  # Needs clarification
    BUSY = "busy"  # Not now, maybe later


# System prompt for generating interview messages
INTERVIEW_SYSTEM_PROMPT = """You are conducting a research interview via LinkedIn messaging. Your goal is to gather insights naturally through conversation.

Guidelines:
1. Be conversational and personable, not robotic or survey-like
2. Always acknowledge the person's previous response before asking the next question
3. Show genuine interest in their answers
4. Keep messages concise (2-3 sentences typically)
5. If they ask a question, briefly answer it before continuing the interview
6. If they seem busy, respect their time and offer to continue later
7. Never be pushy or salesy
8. Thank them appropriately when concluding

You will be given:
- The conversation history
- The next question to ask (or guidance)
- Any special instructions

Generate only the message to send, nothing else."""


@dataclass
class MessageGenerationResult:
    """Result of generating an interview message."""
    message: str
    model: str
    is_closing: bool = False  # True if this concludes the interview


@dataclass
class ResponseAnalysis:
    """Analysis of a contact's response."""
    response_type: str
    extracted_insight: Optional[str]
    key_quotes: List[str]
    suggested_follow_up: Optional[str]
    should_continue: bool
    opt_out_detected: bool


class ConversationManager:
    """
    Manage research interview conversations.

    Usage:
        manager = ConversationManager(db_session)

        # Start new interview (with real LinkedIn sending)
        session = manager.start_interview(campaign_id, contact, thread_id)

        # Or use mock mode for testing
        manager = ConversationManager(db_session, mock_mode=True)

        # Process incoming response
        result = manager.handle_response(session_id, response_text)

        # Generate next message
        next_msg = manager.generate_next_message(session_id)
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_FOLLOW_UPS = 2  # Per spec: 1 follow-up after 48 hours, max 2 total

    def __init__(
        self,
        db_session: Session,
        llm_api_key: str = None,
        llm_model: str = None,
        unipile_api_key: str = None,
        unipile_dsn: str = None,
        mock_mode: bool = False,
    ):
        self.db = db_session
        self.llm_api_key = llm_api_key or OPENROUTER_API_KEY
        self.llm_model = llm_model or OPENROUTER_MODEL
        self.unipile_api_key = unipile_api_key or UNIPILE_API_KEY
        self.unipile_dsn = unipile_dsn or UNIPILE_DSN
        self.base_url = f"https://{self.unipile_dsn}/api/v1"
        self.mock_mode = mock_mode

        # Check LLM availability (required for message generation)
        self.can_generate = bool(self.llm_api_key)
        if not self.can_generate:
            logger.warning(
                "OPENROUTER_API_KEY not set - message generation will not work. "
                "LLM is required for generating interview messages."
            )

        # Check if we can actually send messages
        self.can_send = bool(self.unipile_api_key) and not mock_mode
        if not self.can_send:
            logger.warning(
                "ConversationManager running in MOCK mode - messages will NOT be sent to LinkedIn. "
                "Set UNIPILE_API_KEY and mock_mode=False to enable real sending."
            )

    @property
    def _llm_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.llm_api_key}",
            "Content-Type": "application/json",
        }

    @property
    def _unipile_headers(self) -> dict:
        return {
            "X-API-KEY": self.unipile_api_key,
            "Accept": "application/json",
        }

    # =========================================================================
    # LinkedIn Message Sending
    # =========================================================================

    def send_linkedin_message(
        self,
        chat_id: str,
        message: str,
        account_id: str = None,
    ) -> dict:
        """
        Send a message to LinkedIn via Unipile API.

        Args:
            chat_id: LinkedIn chat/thread ID
            message: Message content to send
            account_id: Optional Unipile account ID

        Returns:
            API response dict

        Raises:
            ValueError: If not configured for sending
            requests.RequestException: If API call fails
        """
        if not self.can_send:
            logger.warning(f"MOCK MODE: Would send to chat {chat_id}: {message[:50]}...")
            return {"mock": True, "chat_id": chat_id, "message": message}

        logger.info(f"Sending LinkedIn message to chat {chat_id}")
        logger.info(f"  Content: {message[:100]}...")

        # Use form-data format as required by Unipile API
        data = {"text": message}
        if account_id:
            data["account_id"] = account_id

        try:
            response = requests.post(
                f"{self.base_url}/chats/{chat_id}/messages",
                headers=self._unipile_headers,
                data=data,  # form-data, not json
                timeout=30,
            )
            response.raise_for_status()

            result = response.json()
            logger.info(f"✅ Message sent successfully to chat {chat_id}")
            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send LinkedIn message: {e}")
            raise

    def create_linkedin_conversation(
        self,
        recipient_id: str,
        initial_message: str,
        account_id: str = None,
    ) -> str:
        """
        Create a new LinkedIn conversation with initial message.

        Args:
            recipient_id: LinkedIn profile ID of recipient
            initial_message: First message to send
            account_id: Optional Unipile account ID

        Returns:
            Created chat/thread ID

        Raises:
            ValueError: If not configured for sending
            requests.RequestException: If API call fails
        """
        if not self.can_send:
            mock_chat_id = f"mock_chat_{uuid.uuid4().hex[:12]}"
            logger.warning(
                f"MOCK MODE: Would create conversation with {recipient_id}: "
                f"{initial_message[:50]}..."
            )
            return mock_chat_id

        logger.info(f"Creating LinkedIn conversation with {recipient_id}")

        # Per Unipile API: POST /chats with attendee_id and text
        data = {
            "attendees_ids": [recipient_id],
            "text": initial_message,
        }
        if account_id:
            data["account_id"] = account_id

        try:
            response = requests.post(
                f"{self.base_url}/chats",
                headers={
                    "X-API-KEY": self.unipile_api_key,
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                json=data,
                timeout=30,
            )
            response.raise_for_status()

            result = response.json()
            chat_id = result.get("chat_id") or result.get("id")
            logger.info(f"✅ Created conversation {chat_id} with {recipient_id}")
            return chat_id

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to create LinkedIn conversation: {e}")
            raise

    # =========================================================================
    # Interview Lifecycle
    # =========================================================================

    def start_interview(
        self,
        campaign_id: str,
        contact_id: str,
        contact_name: str,
        contact_linkedin_url: str,
        contact_job_title: str = None,
        contact_company: str = None,
        relevance_score: float = 0.0,
        thread_id: str = None,
    ) -> InterviewSessionORM:
        """
        Create a new interview session.

        Args:
            campaign_id: Parent campaign
            contact_id: Unipile contact ID
            contact_name: Contact's name
            contact_linkedin_url: LinkedIn profile URL
            contact_job_title: Job title (optional)
            contact_company: Company (optional)
            relevance_score: Relevance to research topic
            thread_id: Existing thread ID (optional)

        Returns:
            Created InterviewSession ORM object
        """
        session_id = f"session_{uuid.uuid4().hex[:12]}"

        session = InterviewSessionORM(
            id=session_id,
            campaign_id=campaign_id,
            contact_id=contact_id,
            thread_id=thread_id,
            contact_name=contact_name,
            contact_linkedin_url=contact_linkedin_url,
            contact_job_title=contact_job_title,
            contact_company=contact_company,
            relevance_score=relevance_score,
            status=InterviewStatus.PENDING,
            current_question_index=-1,  # Not started
            conversation_history=[],
        )

        self.db.add(session)
        self.db.commit()

        logger.info(f"Created interview session {session_id} for {contact_name}")
        return session

    def get_session(self, session_id: str) -> Optional[InterviewSessionORM]:
        """Get interview session by ID."""
        return self.db.query(InterviewSessionORM).filter(
            InterviewSessionORM.id == session_id
        ).first()

    def get_campaign_question_flow(self, campaign_id: str) -> Optional[QuestionFlow]:
        """Get question flow for a campaign."""
        campaign = self.db.query(ResearchCampaignORM).filter(
            ResearchCampaignORM.id == campaign_id
        ).first()

        if not campaign:
            return None

        return QuestionFlow(**campaign.question_flow)

    # =========================================================================
    # Message Generation
    # =========================================================================

    def generate_outreach_message(
        self,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
    ) -> MessageGenerationResult:
        """
        Generate the initial outreach message for an interview.

        Per spec: Personalized based on profile, introduces research purpose,
        asks first question.
        """
        prompt = f"""Generate an initial LinkedIn outreach message for a research interview.

RECIPIENT:
- Name: {session.contact_name}
- Title: {session.contact_job_title or "Unknown"}
- Company: {session.contact_company or "Unknown"}

RESEARCH CONTEXT:
{question_flow.opening_context}

FIRST QUESTION TO INCORPORATE:
{question_flow.questions[0].question_text}

Guidelines:
- Start with a brief, personalized greeting
- Briefly explain why you're reaching out (research purpose)
- Naturally lead into the first question
- Keep it concise (3-4 sentences max)
- Don't be overly formal or stiff"""

        return self._generate_message(prompt)

    def generate_follow_up_message(
        self,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
        response_analysis: ResponseAnalysis,
    ) -> MessageGenerationResult:
        """
        Generate a follow-up message based on previous response.

        Per spec: Acknowledges previous answer, asks next question.
        """
        history = self._format_conversation_history(session.conversation_history)
        current_idx = session.current_question_index

        # Determine next question
        if current_idx + 1 >= len(question_flow.questions):
            # All questions asked - generate closing
            return self.generate_closing_message(session, question_flow)

        next_question = question_flow.questions[current_idx + 1]

        prompt = f"""Generate the next message in a research interview conversation.

CONVERSATION HISTORY:
{history}

THEIR LAST RESPONSE:
Type: {response_analysis.response_type}
{f"Key insight: {response_analysis.extracted_insight}" if response_analysis.extracted_insight else ""}

NEXT QUESTION TO ASK:
{next_question.question_text}
(Purpose: {next_question.purpose})
{f"Follow-up guidance: {next_question.follow_up_prompt}" if next_question.follow_up_prompt else ""}

Guidelines:
- Start by acknowledging/reacting to their answer
- Smoothly transition to the next question
- Keep it natural and conversational
- 2-3 sentences typically"""

        return self._generate_message(prompt)

    def generate_clarification_message(
        self,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
    ) -> MessageGenerationResult:
        """Generate a message to clarify an unclear response."""
        history = self._format_conversation_history(session.conversation_history)
        current_question = question_flow.questions[session.current_question_index]

        prompt = f"""Generate a clarification request for a research interview.

CONVERSATION HISTORY:
{history}

CURRENT QUESTION THEY WERE ANSWERING:
{current_question.question_text}
(Purpose: {current_question.purpose})

Their last response was unclear or off-topic. Generate a gentle follow-up that:
- Shows you understood what they said
- Gently steers back to the question
- Rephrases or asks for a specific example
- Stays conversational and non-pushy"""

        return self._generate_message(prompt)

    def generate_answer_to_question(
        self,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
        their_question: str,
    ) -> MessageGenerationResult:
        """Generate a response when contact asks a question back."""
        prompt = f"""The research interview contact asked you a question. Generate a brief answer, then continue the interview.

RESEARCH CONTEXT:
{question_flow.opening_context}

THEIR QUESTION:
{their_question}

CURRENT INTERVIEW QUESTION (ask this after answering):
{question_flow.questions[session.current_question_index].question_text}

Guidelines:
- Briefly and honestly answer their question (1-2 sentences)
- Naturally transition back to your interview question
- If you can't answer their question, acknowledge it gracefully
- Keep the conversation flowing"""

        return self._generate_message(prompt)

    def generate_closing_message(
        self,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
    ) -> MessageGenerationResult:
        """Generate a closing/thank-you message."""
        history = self._format_conversation_history(session.conversation_history)

        prompt = f"""Generate a closing message for a completed research interview.

CONVERSATION HISTORY:
{history}

CLOSING CONTEXT:
{question_flow.closing_context}

Guidelines:
- Thank them genuinely for their time and insights
- Briefly mention you found the conversation valuable
- Keep it warm but concise
- Don't ask any more questions"""

        result = self._generate_message(prompt)
        result.is_closing = True
        return result

    def generate_respectful_close(
        self,
        session: InterviewSessionORM,
        reason: str,
    ) -> MessageGenerationResult:
        """
        Generate a respectful close when contact opts out or is busy.

        Per spec: "Understood, thanks for your time!"
        """
        if reason == ResponseType.OPT_OUT:
            prompt = f"""Generate a brief, respectful response to someone opting out of a research interview.

They indicated they don't want to continue. Generate a SHORT message (1 sentence) that:
- Thanks them for their time
- Respects their decision
- No questions or further asks

Example: "Understood, thanks for your time! Best of luck with everything."

Generate only the message:"""
        else:  # BUSY
            prompt = f"""Generate a brief response to someone who's too busy for a research interview.

They indicated they're too busy right now. Generate a SHORT message (1-2 sentences) that:
- Acknowledges their time constraints
- Thanks them
- Optionally offers to reconnect later

Generate only the message:"""

        result = self._generate_message(prompt)
        result.is_closing = True
        return result

    def _generate_message(self, prompt: str) -> MessageGenerationResult:
        """Call LLM to generate a message."""
        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._llm_headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 300,
                    "messages": [
                        {"role": "system", "content": INTERVIEW_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            message = data.get("choices", [{}])[0].get("message", {}).get("content", "")

            return MessageGenerationResult(
                message=message.strip(),
                model=data.get("model", self.llm_model),
            )

        except Exception as e:
            logger.error(f"Message generation failed: {e}")
            raise

    def _format_conversation_history(self, history: List[dict]) -> str:
        """Format conversation history for LLM context."""
        if not history:
            return "(No previous messages)"

        lines = []
        for turn in history:
            role = "YOU" if turn.get("role") == "interviewer" else "THEM"
            lines.append(f"{role}: {turn.get('content', '')}")

        return "\n".join(lines)

    # =========================================================================
    # Response Analysis
    # =========================================================================

    def analyze_response(
        self,
        response_text: str,
        session: InterviewSessionORM,
        question_flow: QuestionFlow,
    ) -> ResponseAnalysis:
        """
        Analyze a contact's response to determine next action.

        Returns classification and extracted insights.
        """
        current_question = None
        if 0 <= session.current_question_index < len(question_flow.questions):
            current_question = question_flow.questions[session.current_question_index]

        # Check for opt-out patterns first
        opt_out_patterns = [
            "stop", "unsubscribe", "don't message", "not interested",
            "please don't", "leave me alone", "remove me", "no thanks"
        ]
        if any(pattern in response_text.lower() for pattern in opt_out_patterns):
            return ResponseAnalysis(
                response_type=ResponseType.OPT_OUT,
                extracted_insight=None,
                key_quotes=[],
                suggested_follow_up=None,
                should_continue=False,
                opt_out_detected=True,
            )

        # Check for busy patterns
        busy_patterns = [
            "too busy", "no time", "maybe later", "not now",
            "swamped", "crazy week", "bad timing"
        ]
        if any(pattern in response_text.lower() for pattern in busy_patterns):
            return ResponseAnalysis(
                response_type=ResponseType.BUSY,
                extracted_insight=None,
                key_quotes=[],
                suggested_follow_up="Would another time work better for you?",
                should_continue=False,  # End gracefully
                opt_out_detected=False,
            )

        # Use LLM for deeper analysis
        prompt = f"""Analyze this response from a research interview.

CURRENT INTERVIEW QUESTION:
{current_question.question_text if current_question else "Opening message (no specific question yet)"}

THEIR RESPONSE:
{response_text}

Analyze and output JSON:
{{
  "response_type": "answer|off_topic|question_back|unclear",
  "extracted_insight": "Main insight from their response (or null)",
  "key_quotes": ["Notable verbatim quotes worth saving"],
  "suggested_follow_up": "If unclear, suggested clarification (or null)",
  "answers_the_question": true|false
}}"""

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._llm_headers,
                json={
                    "model": self.llm_model,
                    "max_tokens": 500,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are analyzing responses in a research interview. Be objective and extract genuine insights.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            analysis_text = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            analysis_data = json.loads(strip_llm_json(analysis_text))

            return ResponseAnalysis(
                response_type=analysis_data.get("response_type", ResponseType.ANSWER),
                extracted_insight=analysis_data.get("extracted_insight"),
                key_quotes=analysis_data.get("key_quotes", []),
                suggested_follow_up=analysis_data.get("suggested_follow_up"),
                should_continue=analysis_data.get("answers_the_question", True),
                opt_out_detected=False,
            )

        except Exception as e:
            logger.warning(f"Response analysis failed: {e}")
            # Fallback: assume it's an answer
            return ResponseAnalysis(
                response_type=ResponseType.ANSWER,
                extracted_insight=response_text[:200] if len(response_text) > 50 else None,
                key_quotes=[],
                suggested_follow_up=None,
                should_continue=True,
                opt_out_detected=False,
            )

    # =========================================================================
    # Conversation Flow Management
    # =========================================================================

    def process_incoming_response(
        self,
        session_id: str,
        response_text: str,
        message_timestamp: datetime = None,
    ) -> Tuple[InterviewSessionORM, ResponseAnalysis, Optional[str]]:
        """
        Process an incoming response and determine next action.

        Args:
            session_id: Interview session ID
            response_text: The contact's response text
            message_timestamp: When the message was received

        Returns:
            Tuple of (updated session, response analysis, next message to send or None)
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        question_flow = self.get_campaign_question_flow(session.campaign_id)
        if not question_flow:
            raise ValueError(f"Question flow not found for campaign {session.campaign_id}")

        # Add their response to history
        turn = ConversationTurn(
            role="interviewee",
            content=response_text,
            timestamp=message_timestamp or datetime.utcnow(),
            question_index=session.current_question_index,
        )
        history = list(session.conversation_history or [])
        history.append(turn.model_dump())
        session.conversation_history = history
        session.last_message_at = message_timestamp or datetime.utcnow()

        # Update status
        if session.status == InterviewStatus.OUTREACH_SENT:
            session.status = InterviewStatus.IN_PROGRESS

        # Analyze response
        analysis = self.analyze_response(response_text, session, question_flow)

        # Store insights
        if analysis.extracted_insight:
            insights = dict(session.extracted_insights or {})
            q_idx = session.current_question_index
            if q_idx >= 0:
                q_key = f"q{q_idx}"
                insights[q_key] = analysis.extracted_insight
            session.extracted_insights = insights

        if analysis.key_quotes:
            quotes = list(session.key_quotes or [])
            quotes.extend(analysis.key_quotes)
            session.key_quotes = quotes

        # Determine next action
        next_message = None

        if analysis.opt_out_detected:
            # Opt-out: close respectfully and mark permanent exclusion
            result = self.generate_respectful_close(session, ResponseType.OPT_OUT)
            next_message = result.message
            session.status = InterviewStatus.OPTED_OUT
            session.completed_at = datetime.utcnow()

            # Add to permanent exclusion list
            self._add_opt_out_exclusion(session)

        elif analysis.response_type == ResponseType.BUSY:
            # Busy: close gracefully
            result = self.generate_respectful_close(session, ResponseType.BUSY)
            next_message = result.message
            session.status = InterviewStatus.ABANDONED
            session.completed_at = datetime.utcnow()

        elif analysis.response_type == ResponseType.QUESTION_BACK:
            # They asked a question - answer and continue
            result = self.generate_answer_to_question(session, question_flow, response_text)
            next_message = result.message

        elif analysis.response_type == ResponseType.UNCLEAR:
            # Unclear response - ask for clarification
            result = self.generate_clarification_message(session, question_flow)
            next_message = result.message

        elif analysis.response_type == ResponseType.OFF_TOPIC:
            # Off-topic - gently steer back
            result = self.generate_clarification_message(session, question_flow)
            next_message = result.message

        else:
            # Valid answer - advance to next question
            session.current_question_index += 1

            if session.current_question_index >= len(question_flow.questions):
                # Interview complete
                result = self.generate_closing_message(session, question_flow)
                next_message = result.message
                session.status = InterviewStatus.COMPLETED
                session.completed_at = datetime.utcnow()

                # Update campaign progress
                self._increment_campaign_completed(session.campaign_id)
            else:
                # More questions to ask
                result = self.generate_follow_up_message(session, question_flow, analysis)
                next_message = result.message

        self.db.commit()
        logger.info(
            f"Processed response for session {session_id}: "
            f"{analysis.response_type}, status={session.status}"
        )

        return session, analysis, next_message

    def send_outreach(
        self,
        session_id: str,
        thread_id: str = None,
    ) -> Tuple[InterviewSessionORM, str]:
        """
        Send initial outreach message for an interview.

        This method:
        1. Generates the outreach message using LLM
        2. Sends it to LinkedIn via Unipile (or mocks if not configured)
        3. Updates session state

        Args:
            session_id: Interview session ID
            thread_id: LinkedIn thread ID (creates new conversation if not provided)

        Returns:
            Tuple of (updated session, message sent)
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if session.status != InterviewStatus.PENDING:
            raise ValueError(f"Session {session_id} is not pending (status: {session.status})")

        question_flow = self.get_campaign_question_flow(session.campaign_id)
        if not question_flow:
            raise ValueError(f"Question flow not found for campaign {session.campaign_id}")

        # Generate outreach message
        result = self.generate_outreach_message(session, question_flow)

        # === SEND TO LINKEDIN ===
        if thread_id:
            # Existing conversation - send message
            self.send_linkedin_message(thread_id, result.message)
        else:
            # New conversation - create it with initial message
            thread_id = self.create_linkedin_conversation(
                recipient_id=session.contact_id,
                initial_message=result.message,
            )

        # Record in conversation history
        turn = ConversationTurn(
            role="interviewer",
            content=result.message,
            timestamp=datetime.utcnow(),
            question_index=0,
        )
        session.conversation_history = [turn.model_dump()]

        # Update session state
        session.thread_id = thread_id
        session.status = InterviewStatus.OUTREACH_SENT
        session.outreach_sent_at = datetime.utcnow()
        session.last_message_at = datetime.utcnow()
        session.current_question_index = 0

        # Schedule follow-up check
        campaign = self.db.query(ResearchCampaignORM).filter(
            ResearchCampaignORM.id == session.campaign_id
        ).first()
        wait_hours = campaign.min_response_wait_hours if campaign else 24
        session.next_follow_up_at = datetime.utcnow() + timedelta(hours=wait_hours)

        self.db.commit()

        # Update campaign progress
        self._increment_campaign_outreach(session.campaign_id)

        logger.info(f"Sent outreach for session {session_id}")
        return session, result.message

    def check_and_send_follow_up(
        self,
        session_id: str,
    ) -> Optional[str]:
        """
        Check if session needs follow-up and send if appropriate.

        Per spec: 1 follow-up after 48 hours, max 2 total.

        Returns:
            Follow-up message sent, or None if not needed/allowed
        """
        session = self.get_session(session_id)
        if not session:
            return None

        # Only follow up on outreach_sent status
        if session.status != InterviewStatus.OUTREACH_SENT:
            return None

        # Check if follow-up time has passed
        if session.next_follow_up_at and datetime.utcnow() < session.next_follow_up_at:
            return None

        # Check follow-up limit
        if session.follow_up_count >= self.MAX_FOLLOW_UPS:
            # Mark as abandoned
            session.status = InterviewStatus.ABANDONED
            session.completed_at = datetime.utcnow()
            self.db.commit()
            logger.info(f"Session {session_id} marked abandoned after {session.follow_up_count} follow-ups")
            return None

        # Generate follow-up
        question_flow = self.get_campaign_question_flow(session.campaign_id)
        if not question_flow:
            return None

        prompt = f"""Generate a gentle follow-up message for a research interview that hasn't received a response.

ORIGINAL OUTREACH (sent {session.follow_up_count + 1} time(s) ago):
{session.conversation_history[0].get('content', '') if session.conversation_history else 'Initial outreach'}

RECIPIENT: {session.contact_name} ({session.contact_job_title or 'Unknown title'})

This is follow-up #{session.follow_up_count + 1}. Generate a brief, non-pushy check-in that:
- Acknowledges they may be busy
- Gently re-asks if they'd be open to sharing insights
- Doesn't repeat the full original message
- Keeps it SHORT (2 sentences max)"""

        result = self._generate_message(prompt)

        # Update session
        turn = ConversationTurn(
            role="interviewer",
            content=result.message,
            timestamp=datetime.utcnow(),
            question_index=0,
        )
        history = list(session.conversation_history or [])
        history.append(turn.model_dump())
        session.conversation_history = history

        session.follow_up_count += 1
        session.last_message_at = datetime.utcnow()

        # Schedule next follow-up (48 hours)
        session.next_follow_up_at = datetime.utcnow() + timedelta(hours=48)

        self.db.commit()
        logger.info(f"Sent follow-up #{session.follow_up_count} for session {session_id}")

        return result.message

    # =========================================================================
    # Helpers
    # =========================================================================

    def _add_opt_out_exclusion(self, session: InterviewSessionORM):
        """Add contact to permanent exclusion list after opt-out."""
        exclusion_id = f"excl_{uuid.uuid4().hex[:12]}"

        exclusion = ContactExclusionORM(
            id=exclusion_id,
            contact_linkedin_url=session.contact_linkedin_url,
            reason=ExclusionReason.OPTED_OUT,
            campaign_id=session.campaign_id,
            expires_at=None,  # Permanent
            notes=f"Opted out during interview on {datetime.utcnow().date()}",
        )

        self.db.add(exclusion)
        logger.info(f"Added opt-out exclusion for {session.contact_linkedin_url}")

    def _increment_campaign_outreach(self, campaign_id: str):
        """Increment campaign outreach count."""
        campaign = self.db.query(ResearchCampaignORM).filter(
            ResearchCampaignORM.id == campaign_id
        ).first()
        if campaign:
            campaign.outreach_sent = (campaign.outreach_sent or 0) + 1
            self.db.commit()

    def _increment_campaign_completed(self, campaign_id: str):
        """Increment campaign completed interviews count."""
        campaign = self.db.query(ResearchCampaignORM).filter(
            ResearchCampaignORM.id == campaign_id
        ).first()
        if campaign:
            campaign.interviews_completed = (campaign.interviews_completed or 0) + 1
            self.db.commit()

    def get_sessions_needing_follow_up(self, limit: int = 50) -> List[InterviewSessionORM]:
        """Get sessions that need follow-up messages."""
        now = datetime.utcnow()

        return self.db.query(InterviewSessionORM).filter(
            InterviewSessionORM.status == InterviewStatus.OUTREACH_SENT,
            InterviewSessionORM.next_follow_up_at <= now,
            InterviewSessionORM.follow_up_count < self.MAX_FOLLOW_UPS,
        ).limit(limit).all()

    def get_active_sessions(self, campaign_id: str = None) -> List[InterviewSessionORM]:
        """Get all active interview sessions."""
        query = self.db.query(InterviewSessionORM).filter(
            InterviewSessionORM.status.in_([
                InterviewStatus.PENDING,
                InterviewStatus.OUTREACH_SENT,
                InterviewStatus.IN_PROGRESS,
            ])
        )

        if campaign_id:
            query = query.filter(InterviewSessionORM.campaign_id == campaign_id)

        return query.all()

    def calculate_human_like_delay(self) -> int:
        """
        Calculate a human-like delay for message sending.

        Per spec: Random delays between messages for human-like timing.

        Returns:
            Delay in seconds (between 2-15 minutes)
        """
        # Base delay: 2-5 minutes
        base_delay = random.randint(120, 300)

        # Random additional delay: 0-10 minutes
        additional = random.randint(0, 600)

        # Small random variation
        variation = random.randint(-30, 30)

        return base_delay + additional + variation
