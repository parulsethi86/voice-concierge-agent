"""Guardrails engine — deterministic escalation policy evaluated after every turn.

The model may REQUEST escalation; it can never SUPPRESS one of these rules.
"""
from __future__ import annotations
from dataclasses import dataclass
from voice_concierge.models import CallState, Utterance

SENTIMENT_FLOOR = -0.6
MAX_FAILED_TOOL_ATTEMPTS = 3
HUMAN_REQUEST_MARKERS = ("agent", "representative", "human", "real person", "supervisor")


@dataclass(frozen=True)
class Verdict:
    escalate: bool
    rule: str = ""


def evaluate(state: CallState, utt: Utterance, current_goal: str | None = None) -> Verdict:
    text = utt.text.lower()
    if any(m in text for m in HUMAN_REQUEST_MARKERS):
        return Verdict(True, "caller_requested_human")
    if utt.sentiment <= SENTIMENT_FLOOR:
        return Verdict(True, f"sentiment_floor({utt.sentiment:.2f})")
    if current_goal and state.failed_attempts_for(current_goal) >= MAX_FAILED_TOOL_ATTEMPTS:
        return Verdict(True, f"tool_failures({current_goal})")
    return Verdict(False)
