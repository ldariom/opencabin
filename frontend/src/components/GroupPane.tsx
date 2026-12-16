import { useEffect, useRef, useState } from 'react';
import { Check, Plus, X } from 'lucide-react';
import { api } from '../api';
import { refKey, type ChatGroupsState } from '../useChatGroups';
import type { BriefState, Conversation, GroupChat, GroupChatInput } from '../types';

interface GroupPaneProps {
  state: ChatGroupsState;
  projectRoot: string | null;
  onShowBrief: () => void;
}

/** A line of the table: `chat` is what is confirmed, null while the line is new. */
interface Row {
  key: string;
  chat: GroupChat | null;
}

interface Choice {
  model: string;
  conversationId: string;
}

const MAX_OPTION_TITLE = 60;
let lastKey = 0;
const newRow = (): Row => ({ key: `new-${(lastKey += 1)}`, chat: null });

function conversationLabel(title: string, origin: string, updatedAt: string | null): string {
  const short = title.length > MAX_OPTION_TITLE ? `${title.slice(0, MAX_OPTION_TITLE - 1)}…` : title;
  const date = updatedAt
    ? new Date(updatedAt).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
    : 'deleted';
  return `${short} · ${origin} · ${date}`;
}

function sameFolder(a: string, b: string | null): boolean {
  const clean = (path: string) => path.replace(/[\\/]+/g, '/').replace(/\/$/, '').toLowerCase();
  return b !== null && clean(a) === clean(b);
}

const BRIEF_LABELS: Record<BriefState['status'], [label: string, tone: string]> = {
  preparing: ['Preparing…', 'wait'],
  ready: ['Up to date', 'ok'],
  stale: ['Out of date', 'wait'],
  empty: ['No messages', 'off'],
  offline: ['Qwen is off', 'wait'],
  error: ['Failed', 'bad'],
  missing: ['Not found', 'bad'],
};

/** Mount it with a `key` per group: what is being edited belongs to one group only. */
export function GroupPane({ state, projectRoot, onShowBrief }: GroupPaneProps) {
  const { models, conversations, creating, briefs, opened, attempt, watch } = state;
  // While a new group is being named, the one selected before must not show through
  const group = creating ? null : state.selected;

  // A group starts with no conversations: offer the first line right away
  const [draftRows, setDraftRows] = useState<Row[]>(() => (group?.chats.length === 0 ? [newRow()] : []));
  const [edits, setEdits] = useState<Record<string, Choice>>({});
  const [asking, setAsking] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [bar, setBar] = useState<'rename' | 'delete' | null>(null);
  const [name, setName] = useState('');
  const nameRef = useRef<HTMLInputElement | null>(null);

  const confirmed = group?.chats ?? [];
  const rows: Row[] = [...confirmed.map((chat) => ({ key: chat.id, chat })), ...draftRows];
  const sharing = confirmed.filter((chat) => chat.in_scope);
  const naming = creating || bar === 'rename';
  const cleanName = name.trim();

  // The key says when the list really changes; `sharing` is a new array on every render
  const watchedKey = sharing.map(refKey).join('|');
  useEffect(() => {
    watch(sharing.map(({ agent, conversation_id }) => ({ agent, conversation_id })));
  }, [watchedKey, watch]);

  useEffect(() => {
    if (naming) nameRef.current?.focus();
  }, [naming]);

  const agentOf = (modelId: string) => models.find((m) => m.id === modelId)?.agent ?? 'claude';
  const choiceOf = (row: Row): Choice =>
    edits[row.key] ?? {
      model: row.chat?.model ?? models[0]?.id ?? '',
      conversationId: row.chat?.conversation_id ?? '',
    };

  function setEdit(key: string, choice: Choice | null) {
    setEdits((prev) => {
      const next = { ...prev };
      if (choice) next[key] = choice;
      else delete next[key];
      return next;
    });
  }

  function edit(row: Row, choice: Choice) {
    const unchanged =
      row.chat?.model === choice.model && row.chat.conversation_id === choice.conversationId;
    setAsking(null);
    setEdit(row.key, unchanged ? null : choice);
  }

  async function save(work: () => Promise<void>) {
    setBusy(true);
    await attempt(work);
    setBusy(false);
  }

  function show(chat: GroupChat) {
    state.open(chat);
    onShowBrief();
  }

  async function confirm(row: Row) {
    if (!group) return;
    const choice = choiceOf(row);
    const agent = agentOf(choice.model);
    const input: GroupChatInput = {
      model: choice.model,
      conversation_id: choice.conversationId,
      in_scope: row.chat?.in_scope ?? true,
    };
    await save(async () => {
      const updated = row.chat
        ? await api.replaceGroupChat(group.id, row.chat.id, input)
        : await api.addGroupChat(group.id, input);
      state.updateGroup(updated);
      setDraftRows((prev) => prev.filter((r) => r.key !== row.key));
      setEdit(row.key, null);
      const chat = updated.chats.find(
        (c) => c.agent === agent && c.conversation_id === input.conversation_id,
      );
      if (chat) show(chat);
    });
  }

  async function toggle(chat: GroupChat) {
    if (!group) return;
    const input = { model: chat.model, conversation_id: chat.conversation_id, in_scope: !chat.in_scope };
    await save(async () => state.updateGroup(await api.replaceGroupChat(group.id, chat.id, input)));
  }

  async function remove(row: Row) {
    const { chat } = row;
    setAsking(null);
    if (chat && group) {
      await save(async () => state.updateGroup(await api.removeGroupChat(group.id, chat.id)));
    }
    setDraftRows((prev) => prev.filter((r) => r.key !== row.key));
    setEdit(row.key, null);
    if (chat && opened && refKey(opened) === refKey(chat)) state.open(null);
  }

  /** The cross undoes the pending change; on a confirmed line, it asks before removing it. */
  function cross(row: Row) {
    if (!row.chat) void remove(row);
    else if (edits[row.key]) setEdit(row.key, null);
    else setAsking(asking === row.key ? null : row.key);
  }

  async function create() {
    if (cleanName === '' || busy) return;
    await save(async () => state.addGroup(await api.createGroup(cleanName)));
  }

  async function rename() {
    if (!group || cleanName === '' || busy) return;
    await save(async () => {
      state.updateGroup(await api.renameGroup(group.id, cleanName));
      setBar(null);
    });
  }

  async function removeGroup() {
    if (!group) return;
    await save(async () => {
      await api.deleteGroup(group.id);
      state.dropGroup(group.id);
    });
  }

  const cancelName = creating ? state.cancelNew : () => setBar(null);
  const leaks = sharing.some((c) => c.agent === 'qwen') && sharing.some((c) => c.agent === 'claude');

  function statusOf(row: Row): [label: string, tone: string] {
    if (asking === row.key) return ['Remove?', 'bad'];
    if (!row.chat || edits[row.key]) return ['Not saved', 'wait'];
    if (!row.chat.in_scope) return ['Out of scope', 'off'];
    const brief = briefs[refKey(row.chat)];
    return brief ? BRIEF_LABELS[brief.status] : ['Checking…', 'wait'];
  }

  function renderRow(row: Row) {
    const { chat } = row;
    const choice = choiceOf(row);
    const agent = agentOf(choice.model);
    const dirty = !chat || Boolean(edits[row.key]);
    const askingThis = asking === row.key;
    const isOpen = Boolean(chat && opened && refKey(opened) === refKey(chat));
    const [label, tone] = statusOf(row);

    const taken = new Set(confirmed.filter((c) => c !== chat).map(refKey));
    const offered = conversations[agent].filter(
      (c) => !taken.has(refKey({ agent: c.agent, conversation_id: c.id })),
    );
    const here = offered.filter((c) => sameFolder(c.folder, projectRoot));
    const elsewhere = offered.filter((c) => !sameFolder(c.folder, projectRoot));
    const deleted =
      chat && agent === chat.agent && !offered.some((c) => c.id === chat.conversation_id) ? chat : null;
    const option = (c: Conversation) => (
      <option key={c.id} value={c.id}>
        {conversationLabel(c.title, c.origin, c.updated_at)}
      </option>
    );

    let crossLabel = 'Remove from the group';
    if (dirty) crossLabel = 'Discard';
    else if (askingThis) crossLabel = 'Keep';

    return (
      <div
        key={row.key}
        className={`group-row ${isOpen ? 'open' : ''} ${chat && !chat.in_scope ? 'out' : ''}`}
      >
        <input
          type="checkbox"
          checked={Boolean(chat?.in_scope)}
          disabled={dirty || busy}
          onChange={() => chat && void toggle(chat)}
          aria-label={`Share context with the group: ${chat?.title ?? 'new conversation'}`}
          title="Share context with the group"
        />
        <select
          className="group-field"
          aria-label="Model"
          value={choice.model}
          disabled={busy}
          onChange={(e) => {
            const model = e.target.value;
            const conversationId = agentOf(model) === agent ? choice.conversationId : '';
            edit(row, { model, conversationId });
          }}
        >
          {models.map((m) => (
            <option key={m.id} value={m.id}>
              {m.label}
            </option>
          ))}
        </select>
        <select
          className="group-field"
          aria-label="Conversation"
          title={conversations[agent].find((c) => c.id === choice.conversationId)?.title ?? chat?.title}
          value={choice.conversationId}
          disabled={busy}
          onChange={(e) => edit(row, { ...choice, conversationId: e.target.value })}
        >
          <option value="" disabled>
            {offered.length > 0 ? 'Choose a conversation…' : 'No conversations left'}
          </option>
          {deleted && (
            <option value={deleted.conversation_id}>
              {conversationLabel(deleted.title, deleted.origin, null)}
            </option>
          )}
          {here.length > 0 && <optgroup label="This project">{here.map(option)}</optgroup>}
          {elsewhere.length > 0 && <optgroup label="Other folders">{elsewhere.map(option)}</optgroup>}
        </select>
        <button
          type="button"
          className={`group-status ${tone}`}
          disabled={!chat}
          onClick={() => chat && show(chat)}
          title={chat ? 'See what the group will know about it' : undefined}
        >
          {label}
        </button>
        <span className="group-actions">
          {(dirty || askingThis) && (
            <button
              type="button"
              className="icon-btn confirm"
              disabled={busy || (dirty && choice.conversationId === '')}
              onClick={() => void (askingThis ? remove(row) : confirm(row))}
              aria-label="Confirm"
              title="Confirm"
            >
              <Check size={15} />
            </button>
          )}
          <button
            type="button"
            className="icon-btn"
            disabled={busy}
            onClick={() => cross(row)}
            aria-label={crossLabel}
            title={crossLabel}
          >
            <X size={15} />
          </button>
        </span>
      </div>
    );
  }

  return (
    <main className="group-pane" aria-label="Conversation group">
      {state.error && (
        <div className="error-banner" role="alert">
          <span>{state.error}</span>
          <button type="button" onClick={state.dismissError} aria-label="Dismiss error">
            <X size={14} />
          </button>
        </div>
      )}

      {naming && (
        <form
          className="group-bar"
          onSubmit={(e) => {
            e.preventDefault();
            void (creating ? create() : rename());
          }}
        >
          <label htmlFor="group-name">{creating ? 'New group' : 'Rename'}</label>
          <input
            id="group-name"
            ref={nameRef}
            className="group-field group-name"
            value={name}
            maxLength={80}
            placeholder="Group name"
            autoComplete="off"
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') cancelName();
            }}
          />
          {creating ? (
            <>
              <button type="submit" className="btn-primary" disabled={cleanName === '' || busy}>
                Create group
              </button>
              <button type="button" className="btn-secondary" onClick={cancelName}>
                Cancel
              </button>
              <span className="group-hint">Then you add its conversations</span>
            </>
          ) : (
            <>
              <button
                type="submit"
                className="icon-btn confirm"
                disabled={cleanName === '' || busy}
                aria-label="Save name"
                title="Save name"
              >
                <Check size={15} />
              </button>
              <button
                type="button"
                className="icon-btn"
                onClick={cancelName}
                aria-label="Cancel"
                title="Cancel"
              >
                <X size={15} />
              </button>
            </>
          )}
        </form>
      )}

      {group && bar === 'delete' && (
        <div className="group-bar">
          <span>
            Delete the group <strong>{group.name}</strong>? Its conversations are kept.
          </span>
          <button
            type="button"
            className="btn-danger"
            onClick={() => void removeGroup()}
            disabled={busy}
          >
            Delete
          </button>
          <button type="button" className="btn-secondary" onClick={() => setBar(null)}>
            Cancel
          </button>
        </div>
      )}

      {group && bar === null && (
        <div className="group-bar">
          <h1>{group.name}</h1>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => {
              setName(group.name);
              setBar('rename');
            }}
          >
            Rename
          </button>
          <button type="button" className="btn-secondary" onClick={() => setBar('delete')}>
            Delete
          </button>
        </div>
      )}

      {!group && !creating && state.loaded && (
        <p className="group-empty">
          Create a group to join conversations. Each one will know the context of the others.
        </p>
      )}

      {group && models.length > 0 && (
        <div className="group-table">
          <div className="group-row group-head">
            <span />
            <span>Model</span>
            <span>Conversation</span>
            <span>Context</span>
            <span />
          </div>
          {rows.map(renderRow)}
          <div className="group-add">
            <button type="button" onClick={() => setDraftRows((prev) => [...prev, newRow()])}>
              <Plus size={13} />
              <span>Add conversation</span>
            </button>
          </div>
        </div>
      )}

      {leaks && (
        <p className="group-notice">
          This group includes a local conversation. Its context will be sent to Anthropic when you write
          in a Claude chat.
        </p>
      )}
    </main>
  );
}
