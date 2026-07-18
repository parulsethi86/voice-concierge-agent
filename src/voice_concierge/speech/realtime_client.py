"""GPT Realtime session wrapper (STT + TTS + structured intent).

Connects to the OpenAI Realtime API over WebSocket, streams caller PCM in,
receives assistant audio out, and asks the model for a structured intent
object after each caller utterance (server-side VAD turn detection).

Network I/O lives here and only here; everything downstream consumes the
typed `Utterance` model.
"""
from __future__ import annotations
import json
import os
from typing import AsyncIterator

from voice_concierge.models import Intent, Utterance

INTENT_SCHEMA = {
    "name": "collect_intent",
    "schema": {
        "type": "object",
        "properties": {
            "intent": {"type": "string", "enum": [i.value for i in Intent]},
            "confidence": {"type": "number"},
            "sentiment": {"type": "number"},
        },
        "required": ["intent", "confidence", "sentiment"],
    },
}


def parse_intent_event(text: str, payload: str) -> Utterance:
    """Parse the model's structured-output payload into an Utterance (pure, testable)."""
    try:
        data = json.loads(payload)
        return Utterance(
            text=text,
            intent=Intent(data.get("intent", "unknown")),
            confidence=float(data.get("confidence", 0.0)),
            sentiment=float(data.get("sentiment", 0.0)),
        )
    except (ValueError, KeyError):
        return Utterance(text=text, intent=Intent.UNKNOWN, confidence=0.0)


class RealtimeSession:
    URL = "wss://api.openai.com/v1/realtime?model=gpt-realtime"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["OPENAI_API_KEY"]
        self._ws = None

    async def connect(self) -> None:
        import websockets
        self._ws = await websockets.connect(
            self.URL, additional_headers={"Authorization": f"Bearer {self.api_key}"}
        )
        await self._ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "turn_detection": {"type": "server_vad"},
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
            },
        }))

    async def send_audio(self, pcm16: bytes) -> None:
        import base64
        await self._ws.send(json.dumps(
            {"type": "input_audio_buffer.append", "audio": base64.b64encode(pcm16).decode()}
        ))

    async def events(self) -> AsyncIterator[dict]:
        async for raw in self._ws:
            yield json.loads(raw)
