"""
Research Planner - Converts research topics into interview question flows

Per spec at .claude/specs/linkedin-research-bot/spec.yaml:
- Converts research topic into interview strategy
- Generates 5-7 relevant questions with logical flow (general -> specific)
- Includes branching logic for follow-ups based on answers
"""

import json
import logging
import uuid
from dataclasses import dataclass
from typing import Optional, List

import requests

from src.config import OPENROUTER_API_KEY, OPENROUTER_MODEL
from src.linkedin.llm_utils import strip_llm_json
from .schemas import (
    QuestionFlow,
    QuestionItem,
    BranchingRule,
    TargetCriteria,
    ResearchCampaign,
    CampaignStatus,
)

logger = logging.getLogger(__name__)


# Default system prompt for question generation
QUESTION_GENERATION_PROMPT = """You are an expert market researcher specializing in qualitative research through conversational interviews.

Your task is to create a question flow for LinkedIn-based research interviews. The questions should:
1. Start with general, easy-to-answer questions to build rapport
2. Progress to more specific, insight-rich questions
3. Be conversational and natural (not survey-like)
4. Be open-ended to encourage detailed responses
5. Flow logically from one to the next
6. Total 5-7 questions (no more, respect interviewee's time)

Each question should:
- Be clear and concise
- Avoid jargon unless targeting specific professionals
- Not be leading or assumptive
- Invite personal experiences and stories

For each question, specify:
1. The question text
2. Its purpose (what insight it seeks)
3. Optional follow-up prompt for clarifying answers

Output as JSON matching the schema provided."""


@dataclass
class QuestionGenerationResult:
    """Result of question flow generation."""
    question_flow: QuestionFlow
    model: str
    input_tokens: int
    output_tokens: int


class ResearchPlanner:
    """
    Generate research interview question flows from topics.

    Usage:
        planner = ResearchPlanner()

        # Generate question flow
        result = planner.generate_question_flow(
            topic="Pain points for agency owners",
            target_criteria=TargetCriteria(
                job_titles=["Agency Owner", "Founder"],
                industries=["Marketing", "Advertising"]
            )
        )

        print(result.question_flow.questions)
    """

    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MAX_TOKENS = 2000  # Enough for detailed question flow

    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        system_prompt: str = None,
    ):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.model = model or OPENROUTER_MODEL
        self.system_prompt = system_prompt or QUESTION_GENERATION_PROMPT

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required. "
                "Set it in environment or pass to constructor."
            )

    @property
    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ss-automation",
            "X-Title": "LinkedIn Research Bot",
        }

    def generate_question_flow(
        self,
        topic: str,
        target_criteria: Optional[TargetCriteria] = None,
        num_questions: int = 6,
        target_insights: Optional[List[str]] = None,
        additional_context: Optional[str] = None,
    ) -> QuestionGenerationResult:
        """
        Generate an interview question flow for a research topic.

        Args:
            topic: Research topic (e.g., "pain points for agency owners")
            target_criteria: Who we're targeting (job titles, industries, etc.)
            num_questions: Target number of questions (5-7)
            target_insights: Specific insights we're seeking
            additional_context: Extra context for generation

        Returns:
            QuestionGenerationResult with the generated question flow
        """
        # Clamp num_questions to valid range
        num_questions = max(5, min(7, num_questions))

        # Build the prompt
        user_prompt = self._build_generation_prompt(
            topic=topic,
            target_criteria=target_criteria,
            num_questions=num_questions,
            target_insights=target_insights,
            additional_context=additional_context,
        )

        logger.info(f"Generating question flow for topic: {topic}")

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.model,
                    "max_tokens": self.MAX_TOKENS,
                    "messages": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            # Extract response
            choice = data.get("choices", [{}])[0]
            generated_text = choice.get("message", {}).get("content", "")
            usage = data.get("usage", {})

            # Parse the JSON response
            question_flow = self._parse_question_flow(
                generated_text,
                topic=topic,
                target_insights=target_insights or [],
            )

            result = QuestionGenerationResult(
                question_flow=question_flow,
                model=data.get("model", self.model),
                input_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("completion_tokens", 0),
            )

            logger.info(
                f"Generated {len(question_flow.questions)} questions "
                f"({result.output_tokens} tokens)"
            )

            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Question flow generation failed: {e}")
            raise

    def _build_generation_prompt(
        self,
        topic: str,
        target_criteria: Optional[TargetCriteria],
        num_questions: int,
        target_insights: Optional[List[str]],
        additional_context: Optional[str],
    ) -> str:
        """Build the user prompt for question generation."""
        parts = [
            f"Generate a {num_questions}-question interview flow for the following research topic:",
            f"\nRESEARCH TOPIC: {topic}",
        ]

        if target_criteria:
            parts.append("\nTARGET AUDIENCE:")
            if target_criteria.job_titles:
                parts.append(f"- Job titles: {', '.join(target_criteria.job_titles)}")
            if target_criteria.industries:
                parts.append(f"- Industries: {', '.join(target_criteria.industries)}")
            if target_criteria.company_sizes:
                parts.append(f"- Company sizes: {', '.join(target_criteria.company_sizes)}")

        if target_insights:
            parts.append("\nTARGET INSIGHTS (what we want to learn):")
            for insight in target_insights:
                parts.append(f"- {insight}")

        if additional_context:
            parts.append(f"\nADDITIONAL CONTEXT: {additional_context}")

        parts.append("\n\nOutput JSON in this format:")
        parts.append("""
{
  "questions": [
    {
      "index": 0,
      "question_text": "The question to ask",
      "purpose": "What insight this question seeks",
      "follow_up_prompt": "Optional: guidance for follow-up if answer is vague"
    }
  ],
  "opening_context": "Context for generating personalized opening message",
  "closing_context": "Context for generating thank-you message"
}
""")

        return "\n".join(parts)

    def _parse_question_flow(
        self,
        json_text: str,
        topic: str,
        target_insights: List[str],
    ) -> QuestionFlow:
        """Parse LLM response into QuestionFlow schema."""
        try:
            data = json.loads(strip_llm_json(json_text))
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse question flow JSON: {e}")
            raise ValueError(f"Invalid JSON in LLM response: {e}")

        # Build QuestionItem list
        questions = []
        for q in data.get("questions", []):
            questions.append(QuestionItem(
                index=q.get("index", len(questions)),
                question_text=q.get("question_text", ""),
                purpose=q.get("purpose", ""),
                follow_up_prompt=q.get("follow_up_prompt"),
                branches=self._parse_branches(q.get("branches", [])),
                is_optional=q.get("is_optional", False),
                max_follow_ups=q.get("max_follow_ups", 1),
            ))

        # Ensure questions are properly indexed
        for i, q in enumerate(questions):
            if q.index != i:
                questions[i] = q.model_copy(update={"index": i})

        return QuestionFlow(
            questions=questions,
            opening_context=data.get("opening_context", f"Research on {topic}"),
            closing_context=data.get("closing_context", "Thank them for their insights"),
            research_topic=topic,
            target_insights=target_insights,
        )

    def _parse_branches(self, branches_data: List[dict]) -> List[BranchingRule]:
        """Parse branching rules from JSON."""
        branches = []
        for b in branches_data:
            branches.append(BranchingRule(
                trigger_keywords=b.get("trigger_keywords", []),
                trigger_sentiment=b.get("trigger_sentiment"),
                next_question_index=b.get("next_question_index", 0),
            ))
        return branches

    def create_campaign(
        self,
        topic: str,
        client_id: str,
        question_flow: QuestionFlow,
        target_criteria: Optional[TargetCriteria] = None,
        target_interviews: int = 10,
        max_outreach: int = 30,
    ) -> ResearchCampaign:
        """
        Create a new research campaign with the generated question flow.

        Args:
            topic: Research topic
            client_id: Client running this research
            question_flow: Generated question flow
            target_criteria: Who to target
            target_interviews: Target number of completed interviews
            max_outreach: Maximum contacts to reach out to

        Returns:
            ResearchCampaign ready to be saved
        """
        campaign_id = f"campaign_{uuid.uuid4().hex[:12]}"

        return ResearchCampaign(
            id=campaign_id,
            client_id=client_id,
            topic=topic,
            question_flow=question_flow,
            target_criteria=target_criteria or TargetCriteria(),
            target_interviews=target_interviews,
            max_outreach=max_outreach,
            status=CampaignStatus.DRAFT,
        )

    def validate_question_flow(self, question_flow: QuestionFlow) -> tuple[bool, List[str]]:
        """
        Validate a question flow before campaign activation.

        Args:
            question_flow: The question flow to validate

        Returns:
            Tuple of (is_valid, list of issues)
        """
        issues = []

        # Check question count
        if len(question_flow.questions) < 3:
            issues.append("Need at least 3 questions")
        if len(question_flow.questions) > 7:
            issues.append("Too many questions (max 7)")

        # Check question content
        for i, q in enumerate(question_flow.questions):
            if not q.question_text or len(q.question_text) < 10:
                issues.append(f"Question {i}: text is too short or missing")
            if not q.purpose:
                issues.append(f"Question {i}: missing purpose")

            # Check for leading questions
            leading_phrases = ["don't you think", "isn't it true", "wouldn't you agree"]
            for phrase in leading_phrases:
                if phrase.lower() in q.question_text.lower():
                    issues.append(f"Question {i}: appears to be a leading question")

            # Check for closed questions (yes/no)
            if q.question_text.lower().startswith(("do you", "are you", "have you", "is your")):
                issues.append(f"Question {i}: appears to be a closed (yes/no) question")

        # Check opening/closing context
        if not question_flow.opening_context:
            issues.append("Missing opening context")
        if not question_flow.closing_context:
            issues.append("Missing closing context")

        return len(issues) == 0, issues

    def refine_question_flow(
        self,
        question_flow: QuestionFlow,
        feedback: str,
    ) -> QuestionGenerationResult:
        """
        Refine an existing question flow based on feedback.

        Args:
            question_flow: Current question flow
            feedback: User feedback for improvements

        Returns:
            Updated QuestionGenerationResult
        """
        user_prompt = f"""Here is an existing interview question flow that needs refinement:

CURRENT QUESTIONS:
{json.dumps([q.model_dump() for q in question_flow.questions], indent=2)}

OPENING CONTEXT: {question_flow.opening_context}
CLOSING CONTEXT: {question_flow.closing_context}

USER FEEDBACK FOR IMPROVEMENT:
{feedback}

Please refine the question flow based on this feedback. Output the improved version in the same JSON format."""

        logger.info(f"Refining question flow based on feedback")

        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self._headers,
                json={
                    "model": self.model,
                    "max_tokens": self.MAX_TOKENS,
                    "messages": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()

            choice = data.get("choices", [{}])[0]
            generated_text = choice.get("message", {}).get("content", "")
            usage = data.get("usage", {})

            refined_flow = self._parse_question_flow(
                generated_text,
                topic=question_flow.research_topic,
                target_insights=question_flow.target_insights,
            )

            return QuestionGenerationResult(
                question_flow=refined_flow,
                model=data.get("model", self.model),
                input_tokens=usage.get("prompt_tokens", 0),
                output_tokens=usage.get("completion_tokens", 0),
            )

        except Exception as e:
            logger.error(f"Question flow refinement failed: {e}")
            raise
