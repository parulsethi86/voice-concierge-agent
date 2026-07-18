import pytest
from voice_concierge.agents.domain_agent import ToolGateway
from voice_concierge.escalation.human_queue import build_context_packet
from voice_concierge.models import CallState, TurnRecord, Utterance
from voice_concierge.telephony.genesys_audiohook import AudioHookServer


def test_gateway_blocks_tools_outside_allow_list():
    gw = ToolGateway()
    gw.register("issue_refund", lambda order_id: "ok")
    gw.allow("billing_agent", "issue_refund")
    assert gw.call("billing_agent", "issue_refund", "refund", order_id="1") == "ok"
    with pytest.raises(PermissionError):
        gw.call("support_agent", "issue_refund", "refund", order_id="1")
    assert [a.success for a in gw.audit] == [True, False]


def test_context_packet_contains_transcript_and_reason():
    s = CallState(call_id="c9")
    s.record(TurnRecord(turn=1, utterance=Utterance(text="hi")))
    pkt = build_context_packet(s, "sentiment_floor")
    assert pkt["escalation_reason"] == "sentiment_floor"
    assert pkt["recent_transcript"] == ["hi"]


def test_audiohook_opened_handshake_prefers_pcmu():
    msg = {"type": "open", "seq": 1, "id": "x",
           "parameters": {"media": [{"format": "L16"}, {"format": "PCMU"}]}}
    out = AudioHookServer.opened_response(msg)
    assert out["type"] == "opened" and out["parameters"]["media"][0]["format"] == "PCMU"
