# Voice Concierge Agent

A production-pattern **conversational voice agent** that answers customer calls over **Genesys Cloud telephony** (AudioHook), uses **GPT Realtime** for speech-to-text, text-to-speech, and intent collection, and routes each turn through a **router agent → domain agents** architecture with tools, MCP skills, and built-in guardrails that decide when to escalate to a **human queue**.

> Reference implementation extracted from patterns I used to build an enterprise omnichannel support agent (voice + email) serving global operations.

## Architecture

```mermaid
flowchart LR
    C[Caller] --> G[Genesys Cloud<br/>IVR / Telephony]
    G -- AudioHook WS --> T[Telephony Adapter]
    T --> R[GPT Realtime Session<br/>STT · TTS · intent]
    R --> RA[Router Agent]
    RA -->|billing| DA1[Billing Agent]
    RA -->|orders| DA2[Orders Agent]
    RA -->|tech support| DA3[Support Agent]
    DA1 & DA2 & DA3 --> MCP[MCP Gateway<br/>tools · skills]
    RA & DA1 & DA2 & DA3 --> GR[Guardrails Engine]
    GR -->|escalate| HQ[Human Queue<br/>Genesys transfer + context packet]
```

### Components
| Layer | Module | What it does |
|---|---|---|
| Telephony | `telephony/genesys_audiohook.py` | WebSocket server implementing the Genesys AudioHook protocol: open/close handshake, bidirectional PCM frames, DTMF, pause/resume |
| Speech | `speech/realtime_client.py` | GPT Realtime session management — streaming STT, barge-in aware TTS, structured intent extraction on each utterance |
| Orchestration | `agents/router.py` | Classifies intent + confidence, maintains conversation state, routes to a domain agent or asks a clarifying question |
| Domain agents | `agents/domain_agent.py` | Tool-calling agents scoped to a domain; tools resolved through the MCP gateway; per-agent skill prompts |
| Guardrails | `guardrails/policies.py` | Deterministic policy engine: low confidence, repeated failure, negative sentiment, PII/compliance topics, caller request → escalate |
| Escalation | `escalation/human_queue.py` | Warm transfer to Genesys queue with a structured context packet (transcript, intent history, attempted actions) |

## Escalation policy (the part that matters in production)
Escalation is **not an LLM decision**. The guardrails engine evaluates deterministic rules after every turn; the model can *request* escalation but cannot *suppress* it:
- intent confidence below threshold for 2 consecutive turns
- 3 failed tool attempts on the same goal
- sentiment ≤ hard floor, or caller says "agent/representative/human"
- any regulated topic (payments disputes, fraud, PII changes) → always human

## Quickstart
```bash
pip install -e ".[dev]"
pytest                      # unit tests run fully offline (no API keys)
python -m voice_concierge   # starts AudioHook server on :8080 (needs OPENAI_API_KEY, Genesys integration)
```

## Design choices
- **Deterministic control plane, probabilistic content.** Routing thresholds, escalation, and tool allow-lists are code/config; the LLM handles language.
- **Barge-in first.** TTS playback cancels on caller speech; Realtime session is configured for server-side VAD.
- **Every turn auditable.** Structured `TurnRecord` (intent, confidence, agent, tools, guardrail verdicts) for observability and evals.

## License
MIT
