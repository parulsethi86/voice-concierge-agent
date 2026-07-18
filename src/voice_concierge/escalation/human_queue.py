"""Warm transfer to a human queue with a structured context packet."""
from __future__ import annotations
from voice_concierge.models import CallState


def build_context_packet(state: CallState, reason: str) -> dict:
    """Everything the human agent needs on their screen before saying hello."""
    last = state.turns[-3:]
    return {
        "call_id": state.call_id,
        "escalation_reason": reason,
        "turns_handled_by_ai": len(state.turns),
        "recent_transcript": [t.utterance.text for t in last],
        "intents_seen": sorted({t.utterance.intent.value for t in state.turns}),
        "tools_attempted": [
            {"tool": a.tool, "goal": a.goal, "success": a.success}
            for t in state.turns for a in t.tool_attempts
        ],
    }
