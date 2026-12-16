import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from './api';
import type {
  BriefState,
  ChatAgent,
  ChatGroup,
  ChatModel,
  Conversation,
  ConversationRef,
  ViewerTarget,
} from './types';

const PREPARING_POLL_MS = 2000;
const IDLE_POLL_MS = 10000;

export const refKey = (ref: ConversationRef) => `${ref.agent}:${ref.conversation_id}`;

/** Groups of conversations, their briefs and what is selected. It only polls while `active`. */
export function useChatGroups(active: boolean) {
  const [models, setModels] = useState<ChatModel[]>([]);
  const [conversations, setConversations] = useState<Record<ChatAgent, Conversation[]>>({
    claude: [],
    qwen: [],
  });
  const [groups, setGroups] = useState<ChatGroup[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [watched, setWatched] = useState<ConversationRef[]>([]);
  const [briefs, setBriefs] = useState<Record<string, BriefState>>({});
  const [opened, setOpened] = useState<(ConversationRef & { title: string }) | null>(null);

  /** Run a request; if it fails, show why and return null. */
  const attempt = useCallback(async <T,>(work: () => Promise<T>): Promise<T | null> => {
    try {
      const result = await work();
      setError(null);
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not reach the backend');
      return null;
    }
  }, []);

  const openFirst = useCallback((group: ChatGroup | undefined) => {
    setOpened(group?.chats[0] ?? null);
  }, []);

  const select = useCallback(
    (groupId: string | null, source: ChatGroup[]) => {
      setCreating(false);
      setSelectedId(groupId);
      openFirst(source.find((g) => g.id === groupId));
    },
    [openFirst],
  );

  // Read everything again each time the tab is opened: conversations change outside the cabin
  useEffect(() => {
    if (!active) return;
    let current = true;
    void attempt(async () => {
      const [modelList, claude, qwen, groupList] = await Promise.all([
        api.listChatModels(),
        api.listConversations('claude'),
        api.listConversations('qwen'),
        api.listGroups(),
      ]);
      if (!current) return;
      setModels(modelList);
      setConversations({ claude, qwen });
      setGroups(groupList);
      setLoaded(true);
    });
    return () => {
      current = false;
    };
  }, [active, attempt]);

  useEffect(() => {
    if (loaded && !creating && !groups.some((g) => g.id === selectedId)) {
      select(groups[0]?.id ?? null, groups);
    }
  }, [loaded, creating, groups, selectedId, select]);

  const syncBriefs = useCallback(async (refs: ConversationRef[], retry = false) => {
    const states = await api.syncBriefs(refs, retry);
    setBriefs((prev) => ({ ...prev, ...Object.fromEntries(states.map((s) => [refKey(s), s])) }));
    return states;
  }, []);

  useEffect(() => {
    if (!active || watched.length === 0) return;
    let timer: number | undefined;
    let current = true;
    async function poll() {
      let preparing = false;
      try {
        preparing = (await syncBriefs(watched)).some((s) => s.status === 'preparing');
      } catch {
        // The backend may be restarting: the next round will tell
      }
      if (current) timer = window.setTimeout(poll, preparing ? PREPARING_POLL_MS : IDLE_POLL_MS);
    }
    void poll();
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [active, watched, syncBriefs]);

  const viewer: ViewerTarget = useMemo(
    () => ({
      kind: 'brief',
      title: opened?.title ?? null,
      state: opened ? (briefs[refKey(opened)] ?? null) : null,
    }),
    [opened, briefs],
  );

  return {
    models,
    conversations,
    groups,
    loaded,
    selected: groups.find((g) => g.id === selectedId) ?? null,
    creating,
    error,
    briefs,
    opened,
    viewer,
    attempt,
    dismissError: () => setError(null),
    watch: setWatched,
    open: setOpened,
    select: (groupId: string) => select(groupId, groups),
    startNew: () => {
      setCreating(true);
      setOpened(null);
    },
    cancelNew: () => select(selectedId, groups),
    addGroup: (group: ChatGroup) => {
      const next = [...groups, group];
      setGroups(next);
      select(group.id, next);
    },
    updateGroup: (group: ChatGroup) =>
      setGroups((prev) => prev.map((g) => (g.id === group.id ? group : g))),
    dropGroup: (groupId: string) => setGroups((prev) => prev.filter((g) => g.id !== groupId)),
    retryBrief: () => {
      if (opened) void attempt(() => syncBriefs([opened], true));
    },
  };
}

export type ChatGroupsState = ReturnType<typeof useChatGroups>;
