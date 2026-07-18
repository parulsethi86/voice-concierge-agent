from voice_concierge.guardrails.policies import evaluate
from voice_concierge.models import CallState, ToolAttempt, TurnRecord, Utterance


def test_caller_asking_for_human_escalates():
    v = evaluate(CallState(call_id="c"), Utterance(text="let me talk to a REAL PERSON", sentiment=0.0))
    assert v.escalate and v.rule == "caller_requested_human"


def test_sentiment_floor_escalates():
    v = evaluate(CallState(call_id="c"), Utterance(text="this is useless", sentiment=-0.8))
    assert v.escalate


def test_three_failed_tool_attempts_escalate():
    s = CallState(call_id="c")
    fails = [ToolAttempt(tool="refund", goal="refund_order", success=False)] * 3
    s.record(TurnRecord(turn=1, utterance=Utterance(text="refund please"), tool_attempts=fails))
    v = evaluate(s, Utterance(text="try again", sentiment=0.0), current_goal="refund_order")
    assert v.escalate and "tool_failures" in v.rule


def test_normal_turn_does_not_escalate():
    v = evaluate(CallState(call_id="c"), Utterance(text="what are your hours", sentiment=0.4))
    assert not v.escalate
