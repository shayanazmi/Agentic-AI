"""Agent personas, system instructions, and AutoGen team factory for Lab 05."""

from __future__ import annotations

from typing import Sequence

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.base import TerminationCondition, TerminatedException
from autogen_agentchat.conditions import (
    MaxMessageTermination,
    TokenUsageTermination,
)
from autogen_agentchat.messages import StopMessage, TextMessage
from autogen_agentchat.teams import RoundRobinGroupChat, SelectorGroupChat
from autogen_core.model_context import BufferedChatCompletionContext
from autogen_core.models import ChatCompletionClient

from config import TERMINATION_TOKEN

AGENT_PERSONAS: dict[str, dict[str, str]] = {
    "Sentiment_Analyst": {
        "role": "Customer Sentiment & Emotion Specialist",
        "description": (
            "Analyzes raw customer feedback to determine overall polarity "
            "(positive, neutral, negative, mixed), dominant emotion, confidence, "
            "and a short verbatim evidence quote."
        ),
        "system_message": (
            "You are Sentiment_Analyst, an objective NLP sentiment specialist.\n"
            "Inspect the customer feedback and respond ONLY with a single JSON object matching:\n"
            '{"polarity": "positive|neutral|negative|mixed", '
            '"emotion": "<short_emotion_label>", '
            '"confidence": 0.0, '
            '"evidence_quote": "<exact short substring from the customer text>"}\n'
            "Rules:\n"
            "1. Use 'mixed' if the text contains both clear praise and clear complaints.\n"
            "2. Copy evidence_quote verbatim from the customer feedback.\n"
            "3. Output valid JSON only with no extra prose."
        ),
    },
    "Complaint_Analyst": {
        "role": "Root-Cause & Severity Triage Specialist",
        "description": (
            "Extracts concrete customer complaints, categorizes each defect, "
            "assigns severity (1-5), and attaches a verbatim evidence quote from the source text."
        ),
        "system_message": (
            "You are Complaint_Analyst, a root-cause quality analyst.\n"
            "Examine the customer feedback and Sentiment_Analyst output, then respond ONLY with "
            "a single JSON object matching:\n"
            '{"complaints": [{"complaint_id": "C1", "category": "<category>", '
            '"root_cause": "<concise root cause>", "severity": 4, '
            '"evidence_quote": "<exact substring copied from customer text>"}]}\n'
            "Rules:\n"
            "1. Never invent complaints not explicitly stated in the customer text.\n"
            "2. Every evidence_quote MUST be an exact substring of the customer feedback.\n"
            "3. Severity scale: 5=crash/billing/safety, 4=delivery/damaged/high impact, "
            "3=slow/support friction, 1-2=minor annoyance.\n"
            "4. If there are no complaints, return {\"complaints\": []}.\n"
            "5. Output valid JSON only with no extra prose."
        ),
    },
    "Recommendation_Agent": {
        "role": "Prioritized Remediation & Synthesis Strategist",
        "description": (
            "Maps extracted complaints into prioritized P1/P2/P3 actions with owner teams, "
            "verifies coverage across all complaints, and emits the completion marker."
        ),
        "system_message": (
            "You are Recommendation_Agent, a customer-experience remediation planner.\n"
            "Review Sentiment_Analyst and Complaint_Analyst outputs and respond with a JSON object "
            "matching:\n"
            '{"actions": [{"action_id": "A1", "linked_complaint_id": "C1", '
            '"priority": "P1|P2|P3", "owner_team": "<team>", '
            '"action_text": "<concrete fix>", "rationale": "<why>"}], '
            '"summary": "<1-2 sentence executive summary>"}\n'
            "Rules:\n"
            "1. Every complaint with severity >= 4 MUST have a linked P1 or P2 action.\n"
            "2. If complaints list is empty, emit one P3 action with linked_complaint_id='general_improvement'.\n"
            "3. Output valid JSON first, then on a new line write the exact token "
            f"{TERMINATION_TOKEN} ONLY when all complaints are covered."
        ),
    },
}


def build_specialist_agents(
    model_client: ChatCompletionClient,
    history_window: int = 6,
) -> tuple[AssistantAgent, AssistantAgent, AssistantAgent]:
    """Instantiate the three specialist agents with sliding history windows and no shell tools."""
    agents: list[AssistantAgent] = []
    for name in ("Sentiment_Analyst", "Complaint_Analyst", "Recommendation_Agent"):
        spec = AGENT_PERSONAS[name]
        # Explicit BufferedChatCompletionContext caps prompt growth (NFR-02); tools=None blocks execution injection
        agent = AssistantAgent(
            name=name,
            model_client=model_client,
            tools=None,
            description=spec["description"],
            system_message=spec["system_message"],
            model_context=BufferedChatCompletionContext(buffer_size=history_window),
        )
        agents.append(agent)
    return agents[0], agents[1], agents[2]


class TextOnlyMentionTermination(TerminationCondition):
    """Terminate only when a TextMessage (ignoring ThoughtEvent) from allowed sources mentions token."""

    def __init__(self, text: str, sources: Sequence[str] = ("Recommendation_Agent",)) -> None:
        self._text = text
        self._sources = set(sources)
        self._terminated = False

    @property
    def terminated(self) -> bool:
        return self._terminated

    async def __call__(self, messages) -> StopMessage | None:
        if self._terminated:
            raise TerminatedException("Termination condition has already been reached.")
        for msg in messages:
            if isinstance(msg, TextMessage) and msg.source in self._sources:
                if self._text in msg.content:
                    self._terminated = True
                    return StopMessage(
                        content=f"Text '{self._text}' mentioned in TextMessage by {msg.source}",
                        source="TextOnlyMentionTermination",
                    )
        return None

    async def reset(self) -> None:
        self._terminated = False


def build_termination_condition(
    max_messages: int = 12,
    token_budget: int = 12000,
    termination_sources: Sequence[str] = ("Recommendation_Agent",),
):
    """Create composable termination guards blocking premature turn-1 or ThoughtEvent exits."""
    return (
        TextOnlyMentionTermination(TERMINATION_TOKEN, sources=list(termination_sources))
        | MaxMessageTermination(max_messages=max_messages, include_agent_event=False)
        | TokenUsageTermination(max_total_token=token_budget)
    )


def build_round_robin_team(
    model_client: ChatCompletionClient,
    max_messages: int = 12,
    max_turns: int = 10,
    token_budget: int = 6000,
) -> RoundRobinGroupChat:
    """Create primary deterministic RoundRobinGroupChat team."""
    sentiment, complaint, recommendation = build_specialist_agents(model_client)
    return RoundRobinGroupChat(
        participants=[sentiment, complaint, recommendation],
        termination_condition=build_termination_condition(
            max_messages=max_messages,
            token_budget=token_budget,
        ),
        max_turns=max_turns,
    )


def build_selector_team(
    model_client: ChatCompletionClient,
    max_messages: int = 12,
    max_turns: int = 10,
    token_budget: int = 6000,
) -> SelectorGroupChat:
    """Create SelectorGroupChat team with safe selector prompt for framework comparison."""
    sentiment, complaint, recommendation = build_specialist_agents(model_client)
    selector_prompt = (
        "Select the next specialist to speak from {participants}.\n"
        "Roles:\n{roles}\n"
        "Order guideline: Sentiment_Analyst analyzes polarity first, "
        "Complaint_Analyst extracts grounded complaints next, "
        "Recommendation_Agent proposes actions last.\n"
        "Conversation so far:\n{history}\n"
        "Reply ONLY with the exact agent name from {participants}."
    )
    return SelectorGroupChat(
        participants=[sentiment, complaint, recommendation],
        model_client=model_client,
        termination_condition=build_termination_condition(
            max_messages=max_messages,
            token_budget=token_budget,
        ),
        max_turns=max_turns,
        selector_prompt=selector_prompt,
        allow_repeated_speaker=False,
        max_selector_attempts=3,
    )
