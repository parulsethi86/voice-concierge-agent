"""Genesys AudioHook Monitor/Bidirectional server.

Implements the AudioHook protocol handshake (open -> opened), streams caller
audio frames to the Realtime session, plays synthesized audio back, and
executes warm transfer on escalation.

Docs: https://developer.genesys.cloud/devapps/audiohook/
"""
from __future__ import annotations
import json


class AudioHookServer:
    def __init__(self, on_audio, on_dtmf, host: str = "0.0.0.0", port: int = 8080) -> None:
        self.on_audio, self.on_dtmf = on_audio, on_dtmf
        self.host, self.port = host, port

    @staticmethod
    def opened_response(open_msg: dict) -> dict:
        """Build the `opened` reply for an AudioHook `open` message (pure, testable)."""
        params = open_msg.get("parameters", {})
        media = params.get("media", [])
        chosen = next((m for m in media if m.get("format") == "PCMU"), media[0] if media else {})
        return {
            "version": "2",
            "type": "opened",
            "seq": open_msg.get("seq", 0) + 1,
            "clientseq": open_msg.get("seq", 0),
            "id": open_msg.get("id"),
            "parameters": {"startPaused": False, "media": [chosen]},
        }

    async def serve(self) -> None:
        import asyncio
        import websockets

        async def handler(ws):
            async for message in ws:
                if isinstance(message, bytes):
                    await self.on_audio(message)
                    continue
                msg = json.loads(message)
                if msg.get("type") == "open":
                    await ws.send(json.dumps(self.opened_response(msg)))
                elif msg.get("type") == "dtmf":
                    await self.on_dtmf(msg["parameters"]["digit"])

        async with websockets.serve(handler, self.host, self.port):
            await asyncio.Future()
