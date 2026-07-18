from voice_concierge.agents.router import route
from voice_concierge.models import CallState, Intent, Utterance


def _state():
    return CallState(call_id="c1")


def test_high_confidence_routes_to_domain_agent():
    d = route(_state(), Utterance(text="my bill is wrong", intent=Intent.BILLING, confidence=0.92))
    assert d.action == "route" and d.target == "billing_agent"


def test_regulated_intent_always_escalates_even_at_high_confidence():
    d = route(_state(), Utterance(text="someone stole my card", intent=Intent.FRAUD_OR_DISPUTE, confidence=0.99))
    assert d.action == "escalate"


def test_single_low_confidence_asks_clarifying_question():
    d = route(_state(), Utterance(text="uh the thing", intent=Intent.ORDERS, confidence=0.3))
    assert d.action == "clarify"


def test_two_consecutive_low_confidence_turns_escalate():
    s = _state()
    route(s, Utterance(text="hmm", intent=Intent.UNKNOWN, confidence=0.2))
    d = route(s, Utterance(text="err", intent=Intent.UNKNOWN, confidence=0.1))
    assert d.action == "escalate"


def test_confident_turn_resets_streak():
    s = _state()
    route(s, Utterance(text="hmm", intent=Intent.UNKNOWN, confidence=0.2))
    route(s, Utterance(text="track my order", intent=Intent.ORDERS, confidence=0.9))
    assert s.low_confidence_streak == 0
