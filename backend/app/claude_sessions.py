"""Read-only index of the conversations that Claude Code saves on this machine.

It extracts the metadata needed to list a conversation and, on request, the text of its turns.
The transcript format is internal to Claude Code and changes between versions, so every field
is optional here and unknown records are skipped.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ORIGIN_LABELS = {"claude-vscode": "VS Code", "claude-desktop": "Desktop", "cli": "Console"}
MAX_TITLE_CHARS = 120


def claude_projects_dir() -> Path:
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(config_dir) if config_dir else Path.home() / ".claude") / "projects"


def _typed_texts(record: dict[str, Any]) -> list[str]:
    """Return what a person typed in a record, ignoring injected tags and tool results."""
    content: Any = None
    if record.get("type") == "user" and not record.get("isMeta") and not record.get("isCompactSummary"):
        content = (record.get("message") or {}).get("content")
    elif record.get("type") == "attachment":
        # What the person writes while Claude is working is saved as a queued command
        queued = record.get("attachment") or {}
        if queued.get("type") == "queued_command" and (queued.get("origin") or {}).get("kind") == "human":
            content = queued.get("prompt")
    texts = [text.strip() for text in _text_blocks(content)]
    return [t for t in texts if t and (not t.startswith("<") or t.startswith("<pasted_content"))]


def _text_blocks(content: Any) -> list[str]:
    if isinstance(content, str):
        return [content]
    return [str(b.get("text") or "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]


def _shorten(text: str) -> str:
    one_line = " ".join(text.split())
    return one_line if len(one_line) <= MAX_TITLE_CHARS else one_line[: MAX_TITLE_CHARS - 1] + "…"


def read_conversation(path: Path) -> dict[str, Any] | None:
    """Extract the metadata of one transcript, or None when nobody has written in it."""
    titles: dict[str, str] = {}
    folder = origin = prompt = ""
    with path.open("rb") as fh:
        for line in fh:
            is_title = line.startswith((b'{"type":"ai-title"', b'{"type":"custom-title"'))
            if not is_title and folder and origin and prompt:
                continue
            if not is_title and b'"type":"user"' not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue  # The last line may be half written while the conversation is open
            kind = record.get("type")
            if kind == "ai-title":
                titles["ai"] = record.get("aiTitle") or ""
            elif kind == "custom-title":
                titles["custom"] = record.get("customTitle") or ""
            elif kind == "user":
                folder = folder or record.get("cwd") or ""
                origin = origin or record.get("entrypoint") or ""
                prompt = prompt or next((t for t in _typed_texts(record) if not t.startswith("<")), "")
    if not prompt:
        return None
    stat = path.stat()
    return {
        "id": path.stem,
        "agent": "claude",
        "title": _shorten(titles.get("custom") or titles.get("ai") or prompt),
        "folder": folder,
        "origin": ORIGIN_LABELS.get(origin, origin or "Unknown"),
        "updated_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        "version": f"{stat.st_mtime_ns}:{stat.st_size}",
    }


def read_turns(path: Path) -> list[dict[str, Any]]:
    """Return the text of a conversation; each message from the person starts a new turn."""
    entries: list[dict[str, Any]] = []
    turn = 0
    with path.open("rb") as fh:
        for line in fh:
            if not any(kind in line for kind in (b'"type":"user"', b'"type":"assistant"', b'"queued_command"')):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get("isSidechain"):
                continue  # Work of a subagent, not part of the conversation
            if record.get("type") == "assistant":
                role = "assistant"
                blocks = [] if record.get("isApiErrorMessage") else _text_blocks((record.get("message") or {}).get("content"))
                texts = [b.strip() for b in blocks if b.strip()]
            else:
                role = "user"
                texts = _typed_texts(record)
                turn += bool(texts)
            if texts:
                entries.append({"turn": turn, "role": role, "text": "\n".join(texts)})
    return entries


class ClaudeSessionIndex:
    """List saved conversations, rereading only the transcripts that changed."""

    def __init__(self, projects_dir: Path | None = None) -> None:
        self.projects_dir = projects_dir or claude_projects_dir()
        self._cache: dict[Path, tuple[tuple[int, int], dict[str, Any] | None]] = {}
        self._lock = threading.Lock()

    def list_conversations(self) -> list[dict[str, Any]]:
        if not self.projects_dir.is_dir():
            return []
        with self._lock:
            fresh: dict[Path, tuple[tuple[int, int], dict[str, Any] | None]] = {}
            # Subagent transcripts live in nested folders, so one level is enough
            for path in self.projects_dir.glob("*/*.jsonl"):
                try:
                    stat = path.stat()
                    key = (stat.st_mtime_ns, stat.st_size)
                    cached = self._cache.get(path)
                    fresh[path] = cached if cached and cached[0] == key else (key, read_conversation(path))
                except OSError:
                    continue  # Deleted or locked between listing and reading
            self._cache = fresh
            found = [dict(meta) for _, meta in fresh.values() if meta]
        return sorted(found, key=lambda c: c["updated_at"], reverse=True)

    def read_turns(self, conversation_id: str) -> list[dict[str, Any]]:
        # The id comes from a request: match it against the listed files instead of building a path
        for path in self.projects_dir.glob("*/*.jsonl"):
            if path.stem == conversation_id:
                return read_turns(path)
        raise FileNotFoundError(conversation_id)
