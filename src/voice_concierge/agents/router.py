"""Router agent: deterministic routing shell around a probabilistic intent classifier.

The LLM (GPT Realtime structured output) supplies `Utterance.intent` and
`Utterance.confidence`; this module decides what actually happens. Keeping the
decision logic in plain Python makes it testable and audit-friendly.
"""
from __future__ import annotations
from dataclasses import dataclass
from voice_concierge.models import CallState, Intent, Utterance

CONFIDENCE_THRESHOLD = 0.6

DOMAIN_AGENTS: dict[Intent, str] = {
    Intent.BILLING: "billing_agent",
    Intent.ORDERS: "orders_agent",
    Intent.TECH_SUPPORT: "support_agent",
}

# Regulated intents never reach an autonomous agent.
ALWAYS_HUMAN: frozenset[Intent] = frozenset({Intent.FRAUD_OR_DISPUTE, Intent.PII_CHANGE})


@dataclass(frozen=True)
class RoutingDecision:
    action: str            # "route" | "clarify" | "escalate" | "chitchat"
    target: str | None = None
    reason: str = ""


def route(state: CallState, utt: Utterance) -> RoutingDecision:
    if utt.intent in ALWAYS_HUMAN:
        return RoutingDecision("escalate", "human_queue", f"regulated intent: {utt.intent.value}")

    if utt.intent is Intent.SMALL_TALK:
        return RoutingDecision("chitchat", None, "small talk handled inline")

    if utt.confidence < CONFIDENCE_THRESHOLD or utt.intent is Intent.UNKNOWN:
        state.low_confidence_streak += 1
        if state.low_confidence_streak >= 2:
            return RoutingDecision("escalate", "human_queue", "low confidence on 2 consecutive turns")
        return RoutingDecision("clarify", None, f"confidence {utt.confidence:.2f} below {CONFIDENCE_THRESHOLD}")

    state.low_confidence_streak = 0
    agent = DOMAIN_AGENTS[utt.intent]
    return RoutingDecision("route", agent, f"intent {utt.intent.value} @ {utt.confidence:.2f}")
