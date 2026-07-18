"""Domain agent: tool-calling agent scoped to one business domain.

Tools are resolved through an MCP-style gateway with a per-agent allow-list —
an agent physically cannot call a tool outside its scope. LLM client is
injected (Protocol) so the agent shell is testable offline.
"""
from __future__ import annotations
from typing import Any, Callable, Protocol

from voice_concierge.models import ToolAttempt


class LLMClient(Protocol):
    def complete(self, system: str, messages: list[dict], tools: list[dict]) -> dict: ...


class ToolGateway:
    """Minimal MCP-gateway shape: registry + per-agent allow-list + audit."""

    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {}
        self._allow: dict[str, set[str]] = {}
        self.audit: list[ToolAttempt] = []

    def register(self, name: str, fn: Callable[..., Any]) -> None:
        self._tools[name] = fn

    def allow(self, agent: str, *tool_names: str) -> None:
        self._allow.setdefault(agent, set()).update(tool_names)

    def call(self, agent: str, tool: str, goal: str, **kwargs: Any) -> Any:
        if tool not in self._allow.get(agent, set()):
            self.audit.append(ToolAttempt(tool=tool, goal=goal, success=False, error="not_allowed"))
            raise PermissionError(f"{agent} is not allowed to call {tool}")
        try:
            result = self._tools[tool](**kwargs)
            self.audit.append(ToolAttempt(tool=tool, goal=goal, success=True))
            return result
        except Exception as e:  # noqa: BLE001 - audit then re-raise
            self.audit.append(ToolAttempt(tool=tool, goal=goal, success=False, error=str(e)))
            raise


class DomainAgent:
    def __init__(self, name: str, system_prompt: str, gateway: ToolGateway, llm: LLMClient) -> None:
        self.name, self.system_prompt, self.gateway, self.llm = name, system_prompt, gateway, llm

    def handle(self, user_text: str, goal: str) -> str:
        resp = self.llm.complete(self.system_prompt, [{"role": "user", "content": user_text}], tools=[])
        for call in resp.get("tool_calls", []):
            self.gateway.call(self.name, call["tool"], goal, **call.get("args", {}))
        return resp.get("text", "")
