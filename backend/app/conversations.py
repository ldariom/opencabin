"""Conversations the cabin can join: the ones saved by Claude Code and its own local sessions."""

from __future__ import annotations

from typing import Any

from .claude_sessions import ClaudeSessionIndex
from .storage import Storage

# The agent decides which conversations a model can be paired with
CHAT_MODELS = [
    {"id": "claude-sonnet-5-5", "label": "Sonnet 5.5", "agent": "claude"},
    {"id": "claude-opus-5-5", "label": "Opus 5.5", "agent": "claude"},
    {"id": "claude-haiku-5-5", "label": "Haiku 5.5", "agent": "claude"},
    {"id": "claude-fable-5-2", "label": "Fable 5.2", "agent": "claude"},
    {"id": "qwen4-35b-a3b", "label": "Qwen4 (local)", "agent": "qwen"},
]
AGENT_BY_MODEL = {m["id"]: m["agent"] for m in CHAT_MODELS}


class ConversationCatalog:
    """One read-only view over both kinds of conversation."""

    def __init__(self, storage: Storage, claude_index: ClaudeSessionIndex) -> None:
        self._storage = storage
        self._claude = claude_index

    def list(self, agent: str) -> list[dict[str, Any]]:
        if agent == "claude":
            return self._claude.list_conversations()
        found = [
            {
                "id": session["id"],
                "agent": "qwen",
                "title": session["title"],
                "folder": project["root_path"],
                "origin": "Cabin",
                "updated_at": session["updated_at"],
                "version": session["updated_at"],
            }
            for project in self._storage.list_projects()
            for session in self._storage.list_sessions(project["id"])
        ]
        return sorted(found, key=lambda c: c["updated_at"], reverse=True)

    def by_key(self, agents: set[str]) -> dict[tuple[str, str], dict[str, Any]]:
        return {(agent, c["id"]): c for agent in agents for c in self.list(agent)}

    def read_turns(self, agent: str, conversation_id: str) -> list[dict[str, Any]]:
        if agent == "claude":
            return self._claude.read_turns(conversation_id)
        entries: list[dict[str, Any]] = []
        turn = 0
        for message in self._storage.list_messages(conversation_id):
            text = (message.get("content") or "").strip()
            if message["role"] not in ("user", "assistant") or not text:
                continue
            turn += message["role"] == "user"
            entries.append({"turn": turn, "role": message["role"], "text": text})
        return entries
