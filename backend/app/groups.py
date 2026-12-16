"""Groups: named sets of conversations that will share their context."""

from __future__ import annotations

import sqlite3
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints

from .conversations import AGENT_BY_MODEL, CHAT_MODELS, ConversationCatalog
from .storage import Storage, new_id, utc_now

GroupName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class GroupIn(BaseModel):
    name: GroupName


class GroupChatIn(BaseModel):
    model: str
    conversation_id: str
    in_scope: bool = True


class GroupStore:
    """Persist groups in the cabin's SQLite database."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage
        with storage._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS chat_groups (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS group_chats (
                    id TEXT PRIMARY KEY,
                    group_id TEXT NOT NULL REFERENCES chat_groups(id) ON DELETE CASCADE,
                    agent TEXT NOT NULL,
                    model TEXT NOT NULL,
                    conversation_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    folder TEXT NOT NULL,
                    origin TEXT NOT NULL,
                    in_scope INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE (group_id, agent, conversation_id)
                );
                """
            )

    def list_all(self) -> list[dict[str, Any]]:
        with self._storage._connect() as conn:
            groups = [dict(r) for r in conn.execute("SELECT * FROM chat_groups ORDER BY created_at, rowid")]
            chats = [dict(r) for r in conn.execute("SELECT * FROM group_chats ORDER BY created_at, rowid")]
        for chat in chats:
            chat["in_scope"] = bool(chat["in_scope"])
        for group in groups:
            group["chats"] = [c for c in chats if c["group_id"] == group["id"]]
        return groups

    def create(self, name: str) -> str:
        group_id = new_id()
        self._changed("INSERT INTO chat_groups (id, name, created_at) VALUES (?, ?, ?)", (group_id, name, utc_now()))
        return group_id

    def rename(self, group_id: str, name: str) -> bool:
        return self._changed("UPDATE chat_groups SET name = ? WHERE id = ?", (name, group_id))

    def delete(self, group_id: str) -> bool:
        return self._changed("DELETE FROM chat_groups WHERE id = ?", (group_id,))

    def add_chat(self, group_id: str, chat: dict[str, Any]) -> None:
        self._changed(
            """INSERT INTO group_chats
               (id, group_id, agent, model, conversation_id, title, folder, origin, in_scope, created_at)
               VALUES (:id, :group_id, :agent, :model, :conversation_id, :title, :folder, :origin, :in_scope, :now)""",
            {**chat, "id": new_id(), "group_id": group_id, "now": utc_now()},
        )

    def replace_chat(self, chat_id: str, chat: dict[str, Any]) -> bool:
        return self._changed(
            """UPDATE group_chats SET agent = :agent, model = :model, conversation_id = :conversation_id,
               title = :title, folder = :folder, origin = :origin, in_scope = :in_scope WHERE id = :id""",
            {**chat, "id": chat_id},
        )

    def remove_chat(self, chat_id: str) -> bool:
        return self._changed("DELETE FROM group_chats WHERE id = ?", (chat_id,))

    def _changed(self, sql: str, params: Any) -> bool:
        with self._storage._connect() as conn:
            return conn.execute(sql, params).rowcount > 0


def create_groups_router(storage: Storage, catalog: ConversationCatalog) -> APIRouter:
    router = APIRouter(prefix="/api")
    store = GroupStore(storage)

    def agent_of(model: str) -> str:
        if model not in AGENT_BY_MODEL:
            raise HTTPException(status_code=400, detail=f"Unknown model: {model}")
        return AGENT_BY_MODEL[model]

    def resolve(chat: GroupChatIn) -> dict[str, Any]:
        """Pair the requested chat with the conversation it names."""
        agent = agent_of(chat.model)
        conversation = catalog.by_key({agent}).get((agent, chat.conversation_id))
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        row = {key: conversation[key] for key in ("agent", "title", "folder", "origin")}
        return {**row, **chat.model_dump(), "in_scope": int(chat.in_scope)}

    def list_groups() -> list[dict[str, Any]]:
        """Add the live title and date to each chat; the saved copy remains if its file is gone."""
        groups = store.list_all()
        live = catalog.by_key({chat["agent"] for group in groups for chat in group["chats"]})
        for group in groups:
            for chat in group["chats"]:
                current = live.get((chat["agent"], chat["conversation_id"]))
                chat["available"] = current is not None
                chat["updated_at"] = current["updated_at"] if current else None
                if current:
                    chat["title"] = current["title"]
        return groups

    def get_group(group_id: str) -> dict[str, Any]:
        for group in list_groups():
            if group["id"] == group_id:
                return group
        raise HTTPException(status_code=404, detail="Group not found")

    def duplicated() -> HTTPException:
        return HTTPException(status_code=409, detail="That conversation is already in this group")

    @router.get("/chat-models")
    def chat_models() -> list[dict[str, str]]:
        return CHAT_MODELS

    @router.get("/conversations")
    def list_conversations(agent: str) -> list[dict[str, Any]]:
        if agent not in AGENT_BY_MODEL.values():
            raise HTTPException(status_code=400, detail=f"Unknown agent: {agent}")
        return catalog.list(agent)

    @router.get("/groups")
    def get_groups() -> list[dict[str, Any]]:
        return list_groups()

    @router.post("/groups")
    def create_group(body: GroupIn) -> dict[str, Any]:
        return get_group(store.create(body.name))

    @router.patch("/groups/{group_id}")
    def rename_group(group_id: str, body: GroupIn) -> dict[str, Any]:
        store.rename(group_id, body.name)
        return get_group(group_id)

    @router.delete("/groups/{group_id}")
    def delete_group(group_id: str) -> dict[str, bool]:
        if not store.delete(group_id):
            raise HTTPException(status_code=404, detail="Group not found")
        return {"ok": True}

    @router.post("/groups/{group_id}/chats")
    def add_chat(group_id: str, body: GroupChatIn) -> dict[str, Any]:
        get_group(group_id)
        try:
            store.add_chat(group_id, resolve(body))
        except sqlite3.IntegrityError as exc:
            raise duplicated() from exc
        return get_group(group_id)

    @router.put("/groups/{group_id}/chats/{chat_id}")
    def replace_chat(group_id: str, chat_id: str, body: GroupChatIn) -> dict[str, Any]:
        saved = next((c for c in get_group(group_id)["chats"] if c["id"] == chat_id), None)
        if not saved:
            raise HTTPException(status_code=404, detail="Chat not found")
        if (agent_of(body.model), body.conversation_id) == (saved["agent"], saved["conversation_id"]):
            # Same conversation: its file may be gone, and the scope or the model can still change
            row = {**saved, "model": body.model, "in_scope": int(body.in_scope)}
        else:
            row = resolve(body)
        try:
            store.replace_chat(chat_id, row)
        except sqlite3.IntegrityError as exc:
            raise duplicated() from exc
        return get_group(group_id)

    @router.delete("/groups/{group_id}/chats/{chat_id}")
    def remove_chat(group_id: str, chat_id: str) -> dict[str, Any]:
        if not any(c["id"] == chat_id for c in get_group(group_id)["chats"]):
            raise HTTPException(status_code=404, detail="Chat not found")
        store.remove_chat(chat_id)
        return get_group(group_id)

    return router
