"""Shared domain models. Pure pydantic — no LLM dependencies, fully unit-testable."""
from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class Intent(str, Enum):
    BILLING = "billing"
    ORDERS = "orders"
    TECH_SUPPORT = "tech_support"
    FRAUD_OR_DISPUTE = "fraud_or_dispute"
    PII_CHANGE = "pii_change"
    SMALL_TALK = "small_talk"
    UNKNOWN = "unknown"


class Utterance(BaseModel):
    text: str
    intent: Intent = Intent.UNKNOWN
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    sentiment: float = Field(0.0, ge=-1.0, le=1.0)  # -1 very negative .. +1 very positive


class ToolAttempt(BaseModel):
    tool: str
    goal: str
    success: bool
    error: Optional[str] = None


class TurnRecord(BaseModel):
    """Audit record emitted after every conversational turn."""
    turn: int
    utterance: Utterance
    routed_agent: Optional[str] = None
    tool_attempts: list[ToolAttempt] = []
    guardrail_verdict: Optional[str] = None


class CallState(BaseModel):
    call_id: str
    turns: list[TurnRecord] = []
    low_confidence_streak: int = 0
    escalated: bool = False

    def record(self, rec: TurnRecord) -> None:
        self.turns.append(rec)

    def failed_attempts_for(self, goal: str) -> int:
        return sum(
            1 for t in self.turns for a in t.tool_attempts
            if a.goal == goal and not a.success
        )
