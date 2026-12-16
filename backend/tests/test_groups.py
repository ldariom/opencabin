"""Tests for conversation groups, the index of saved Claude Code conversations, and their briefs."""

from __future__ import annotations

import json
import os
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.briefs import fit_transcript
from app.claude_sessions import ClaudeSessionIndex, read_turns
from app.config import Settings
from app.llm_client import StreamResult
from app.main import create_app

SONNET = "claude-sonnet-5-5"
OPUS = "claude-opus-5-5"
QWEN = "qwen4-35b-a3b"
BRIEF = {
    "goal": "Plan the API",
    "decisions": [
        {"text": "Use SQLite", "turn": 1, "accepted": True},
        {"text": "Only proposed", "turn": 1, "accepted": False},
        {"text": "Invented turn", "turn": 99, "accepted": True},
    ],
    "status": "Planned.",
    "pending": [],
}


class FakeLlama:
    """Answer every request with `answer`, or raise it when it is an exception."""

    def __init__(self) -> None:
        self.answer: Any = BRIEF
        self.finish_reason = "stop"
        self.prompts: list[str] = []

    async def stream_chat(self, **request: Any):
        self.prompts.append(request["messages"][-1]["content"])
        if isinstance(self.answer, Exception):
            raise self.answer
        content = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        yield {"type": "done", "result": StreamResult(content=content, finish_reason=self.finish_reason)}


def write_transcript(config_dir: Path, name: str, *records: dict, folder: str = "C:\\repo") -> Path:
    path = config_dir / "projects" / "c--repo" / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    base = {"cwd": folder, "entrypoint": "claude-vscode"}
    lines = [json.dumps({**base, **r} if r["type"] == "user" else r, separators=(",", ":")) for r in records]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def user(text: object, **extra: object) -> dict:
    return {"type": "user", "message": {"role": "user", "content": text}, **extra}


def assistant(*blocks: dict, **extra: object) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": list(blocks)}, **extra}


def text(value: str) -> dict:
    return {"type": "text", "text": value}


@pytest.fixture
def llama() -> FakeLlama:
    return FakeLlama()


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, llama: FakeLlama) -> Iterator[TestClient]:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    write_transcript(tmp_path / "claude", "conv-a", user("Plan the API"), {"type": "ai-title", "aiTitle": "API plan"})
    write_transcript(tmp_path / "claude", "conv-b", user("Build the UI", entrypoint="cli"))
    write_transcript(tmp_path / "claude", "conv-c", user("Write the docs"))
    cfg = replace(Settings.load(), db_path=tmp_path / "db.sqlite", uploads_dir=tmp_path / "uploads")
    # Entering the client keeps one event loop alive, so the background briefs can finish
    with TestClient(create_app(settings=cfg, llama_client=llama)) as client:  # type: ignore[arg-type]
        yield client


def chat(conversation_id: str, model: str = SONNET, **extra: object) -> dict:
    return {"model": model, "conversation_id": conversation_id, **extra}


def create_group(client: TestClient, *chats: dict, name: str = "Shop") -> dict:
    response = client.post("/api/groups", json={"name": name})
    for body in chats:
        assert response.status_code == 200, response.text
        response = client.post(f"/api/groups/{response.json()['id']}/chats", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def sync(client: TestClient, conversation_id: str = "conv-a", retry: bool = False) -> dict:
    """Ask for a brief until it stops being prepared."""
    for _ in range(200):
        body = {"conversations": [{"agent": "claude", "conversation_id": conversation_id}], "retry": retry}
        state = client.post("/api/briefs/sync", json=body).json()[0]
        if state["status"] != "preparing":
            return state
        retry = False
        time.sleep(0.01)
    raise AssertionError("The brief was never finished")


# --- Index and text of the saved conversations ---


def test_index_reads_title_folder_and_origin(tmp_path: Path):
    write_transcript(
        tmp_path,
        "one",
        user([{"type": "tool_result", "content": "ignored"}]),
        user([text("<ide_opened_file>x</ide_opened_file>"), text("Fix\n the bug")]),
        {"type": "ai-title", "aiTitle": "First title"},
        {"type": "custom-title", "customTitle": "My title"},
        {"type": "ai-title", "aiTitle": "Later title"},
    )
    write_transcript(tmp_path, "two", user("Fix\n the bug", entrypoint="cli"))
    write_transcript(tmp_path, "nobody-wrote", {"type": "ai-title", "aiTitle": "Empty"})

    found = {c["id"]: c for c in ClaudeSessionIndex(tmp_path / "projects").list_conversations()}

    assert set(found) == {"one", "two"}
    assert found["one"]["title"] == "My title"  # The person's title wins over the generated one
    assert (found["one"]["folder"], found["one"]["origin"]) == ("C:\\repo", "VS Code")
    assert (found["two"]["title"], found["two"]["origin"]) == ("Fix the bug", "Console")


def test_index_tolerates_damaged_lines_and_notices_changes(tmp_path: Path):
    path = write_transcript(tmp_path, "open", user("Hello"))
    index = ClaudeSessionIndex(tmp_path / "projects")
    assert index.list_conversations()[0]["title"] == "Hello"

    with path.open("a", encoding="utf-8") as fh:
        fh.write('{"type":"ai-title","aiTitle":"Greeting"}\n{"type":"ai-title","aiTi')
    assert index.list_conversations()[0]["title"] == "Greeting"

    path.unlink()
    assert index.list_conversations() == []
    assert ClaudeSessionIndex(tmp_path / "missing").list_conversations() == []


def test_turns_keep_only_what_was_said(tmp_path: Path):
    def queued(kind: str, value: object) -> dict:
        return {"type": "attachment", "attachment": {"type": "queued_command", "prompt": value, "origin": {"kind": kind}}}

    path = write_transcript(
        tmp_path,
        "talk",
        user("Use SQLite"),
        assistant({"type": "thinking", "thinking": "secret"}, text("Done"), {"type": "tool_use", "name": "Bash"}),
        user([{"type": "tool_result", "content": "output"}]),
        assistant(text("Subagent"), isSidechain=True),
        assistant(text("API Error"), isApiErrorMessage=True),
        user("Injected", isMeta=True),
        user("Summary of the above", isCompactSummary=True),
        user("<task-notification>x</task-notification>"),
        queued("task-notification", "<task-notification>y</task-notification>"),
        queued("human", [text("Better Postgres")]),
        assistant(text("Changed")),
    )
    assert [(e["turn"], e["role"], e["text"]) for e in read_turns(path)] == [
        (1, "user", "Use SQLite"),
        (1, "assistant", "Done"),
        (2, "user", "Better Postgres"),
        (2, "assistant", "Changed"),
    ]


def test_long_transcripts_keep_the_start_and_the_end():
    entries = [{"turn": n, "role": "user", "text": f"message {n} " + "x" * 80} for n in range(1, 101)]
    whole, partial = fit_transcript(entries, 100_000)
    assert "[turn 50]" in whole and not partial

    cut, partial = fit_transcript(entries, 3000)
    assert partial and len(cut) <= 3100
    assert "[turn 1]" in cut and "[turn 100]" in cut and "[turn 40]" not in cut


# --- Groups ---


def test_group_lifecycle(client: TestClient):
    empty = create_group(client, name="Empty")
    assert (empty["name"], empty["chats"]) == ("Empty", [])
    assert client.delete(f"/api/groups/{empty['id']}").status_code == 200

    group = create_group(client, chat("conv-a"), chat("conv-b", in_scope=False), name="  Shop  ")
    assert group["name"] == "Shop"
    assert [(c["title"], c["origin"], c["in_scope"], c["available"]) for c in group["chats"]] == [
        ("API plan", "VS Code", True, True),
        ("Build the UI", "Console", False, True),
    ]
    url = f"/api/groups/{group['id']}"
    first, second = (f"{url}/chats/{c['id']}" for c in group["chats"])

    assert client.patch(url, json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert client.put(second, json=chat("conv-b")).json()["chats"][1]["in_scope"] is True
    changed = client.put(first, json=chat("conv-c", OPUS)).json()["chats"][0]
    assert (changed["title"], changed["model"]) == ("Write the docs", OPUS)
    assert len(client.post(f"{url}/chats", json=chat("conv-a")).json()["chats"]) == 3

    assert [c["conversation_id"] for c in client.delete(first).json()["chats"]] == ["conv-b", "conv-a"]
    assert client.get("/api/groups").json()[0]["name"] == "Renamed"
    assert client.delete(url).status_code == 200
    assert client.get("/api/groups").json() == []


def test_groups_reject_invalid_requests(client: TestClient):
    assert client.post("/api/groups", json={"name": "   "}).status_code == 422
    assert client.get("/api/groups").json() == []

    group = create_group(client, chat("conv-a"), chat("conv-b"))
    url = f"/api/groups/{group['id']}"
    first = f"{url}/chats/{group['chats'][0]['id']}"
    assert client.post(f"{url}/chats", json=chat("conv-a", OPUS)).status_code == 409
    assert client.post(f"{url}/chats", json=chat("nope")).status_code == 404
    assert client.post(f"{url}/chats", json=chat("conv-c", "nope")).status_code == 400
    assert client.post("/api/groups/nope/chats", json=chat("conv-c")).status_code == 404
    assert client.put(first, json=chat("conv-b")).status_code == 409
    assert client.put(f"{url}/chats/nope", json=chat("conv-c")).status_code == 404
    assert client.delete(f"{url}/chats/nope").status_code == 404
    assert client.patch("/api/groups/nope", json={"name": "x"}).status_code == 404
    assert client.delete("/api/groups/nope").status_code == 404
    assert client.get("/api/conversations", params={"agent": "nope"}).status_code == 400


def test_chat_survives_when_its_transcript_is_deleted(client: TestClient, tmp_path: Path):
    group = create_group(client, chat("conv-a"), chat("conv-b"))
    assert sync(client)["status"] == "ready"
    (tmp_path / "claude" / "projects" / "c--repo" / "conv-a.jsonl").unlink()

    saved = client.get("/api/groups").json()[0]["chats"][0]
    assert (saved["title"], saved["available"]) == ("API plan", False)
    out = client.put(f"/api/groups/{group['id']}/chats/{saved['id']}", json=chat("conv-a", in_scope=False))
    assert out.json()["chats"][0]["in_scope"] is False
    assert sync(client)["brief"]["goal"] == "Plan the API"


def test_each_agent_offers_its_own_conversations(client: TestClient, tmp_path: Path):
    project = client.post("/api/projects", json={"root_path": str(tmp_path)}).json()
    session = client.post(f"/api/projects/{project['id']}/sessions", json={"title": "Local chat"}).json()

    claude = client.get("/api/conversations", params={"agent": "claude"}).json()
    qwen = client.get("/api/conversations", params={"agent": "qwen"}).json()

    assert {c["id"] for c in claude} == {"conv-a", "conv-b", "conv-c"}
    assert [(c["id"], c["title"], c["origin"]) for c in qwen] == [(session["id"], "Local chat", "Cabin")]
    group = create_group(client, chat("conv-a"), chat(session["id"], QWEN))
    assert [c["agent"] for c in group["chats"]] == ["claude", "qwen"]


# --- Briefs ---


def test_brief_is_prepared_once_and_checked(client: TestClient, llama: FakeLlama):
    state = sync(client)
    assert (state["status"], state["partial"], state["error"]) == ("ready", False, None)
    assert state["brief"]["decisions"] == [{"text": "Use SQLite", "turn": 1}, {"text": "Invented turn", "turn": None}]
    assert state["brief"]["pending"] == [{"text": "Only proposed", "turn": 1}]  # Nobody accepted it
    assert "[turn 1] PERSON: Plan the API" in llama.prompts[0]

    assert sync(client)["status"] == "ready"
    assert len(llama.prompts) == 1


def test_brief_is_refreshed_when_the_conversation_pauses(client: TestClient, llama: FakeLlama, tmp_path: Path):
    sync(client)
    path = tmp_path / "claude" / "projects" / "c--repo" / "conv-a.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(user("Now use Postgres"), separators=(",", ":")) + "\n")

    in_use = sync(client)
    assert (in_use["status"], in_use["brief"]["goal"]) == ("stale", "Plan the API")
    assert len(llama.prompts) == 1

    an_hour_ago = time.time() - 3600
    os.utime(path, (an_hour_ago, an_hour_ago))
    assert sync(client)["status"] == "ready"
    assert "[turn 2] PERSON: Now use Postgres" in llama.prompts[1]


def test_brief_waits_for_the_model_and_then_recovers(client: TestClient, llama: FakeLlama, monkeypatch):
    llama.answer = httpx.ConnectError("refused")
    assert sync(client)["status"] == "offline"
    llama.answer = BRIEF
    assert sync(client)["status"] == "offline"  # It does not insist on every request
    monkeypatch.setattr("app.briefs.OFFLINE_RETRY_SECONDS", 0)
    assert sync(client)["status"] == "ready"


@pytest.mark.parametrize(("answer", "finish_reason"), [("not json", "stop"), (BRIEF, "length"), (RuntimeError("x"), "stop")])
def test_failed_brief_is_reported_and_can_be_retried(client: TestClient, llama: FakeLlama, answer, finish_reason):
    llama.answer, llama.finish_reason = answer, finish_reason
    failed = sync(client)
    assert (failed["status"], failed["brief"]) == ("error", None) and failed["error"]
    assert sync(client)["status"] == "error"
    assert len(llama.prompts) == 1

    llama.answer, llama.finish_reason = BRIEF, "stop"
    assert sync(client, retry=True)["status"] == "ready"


def test_empty_conversation_is_not_a_failure(client: TestClient, llama: FakeLlama, tmp_path: Path):
    project = client.post("/api/projects", json={"root_path": str(tmp_path)}).json()
    session = client.post(f"/api/projects/{project['id']}/sessions", json={"title": "Local chat"}).json()
    body = {"conversations": [{"agent": "qwen", "conversation_id": session["id"]}]}
    for _ in range(200):
        status = client.post("/api/briefs/sync", json=body).json()[0]["status"]
        if status != "preparing":
            break
        time.sleep(0.01)
    assert (status, llama.prompts) == ("empty", [])


def test_unknown_conversation_has_no_brief(client: TestClient, llama: FakeLlama):
    assert sync(client, "nope")["status"] == "missing"
    assert llama.prompts == []
