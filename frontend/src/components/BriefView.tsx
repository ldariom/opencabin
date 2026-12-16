import { RotateCcw } from 'lucide-react';
import type { BriefPoint, BriefState } from '../types';

interface BriefViewProps {
  title: string | null;
  state: BriefState | null;
  onRetry: () => void;
}

function note(state: BriefState | null): string {
  if (!state) return 'It has not been prepared yet.';
  switch (state.status) {
    case 'preparing':
      return state.brief ? 'Updating…' : 'Reading the conversation from its first message…';
    case 'stale':
      return 'The conversation has new messages. This is updated when it pauses for a minute.';
    case 'empty':
      return 'It has no messages yet. This is prepared when it has some.';
    case 'offline':
      return 'The local model is not running. Start it and this is prepared by itself.';
    case 'missing':
      return 'The conversation is no longer on this computer.';
    case 'error':
      return state.error ?? 'The brief could not be prepared.';
    case 'ready':
      return 'What the rest of the group will know about it';
  }
}

function Points({ name, points }: { name: string; points: BriefPoint[] }) {
  return (
    <section>
      <h3>{name}</h3>
      {points.length === 0 ? (
        <p>None.</p>
      ) : (
        <ul>
          {points.map((point, index) => (
            <li key={index}>
              {point.text}
              {point.turn !== null && <span className="brief-turn"> (turn {point.turn})</span>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** What a conversation will tell the rest of its group. */
export function BriefView({ title, state, onRetry }: BriefViewProps) {
  if (title === null) {
    return (
      <p className="brief-note">Confirm a conversation to see what the group will know about it.</p>
    );
  }
  const brief = state?.brief;
  return (
    <article className="brief">
      <header>
        <h2>{title}</h2>
        <p className="brief-note" role="status">
          {note(state)}
        </p>
        {state?.status === 'error' && (
          <button type="button" className="btn-secondary" onClick={onRetry}>
            <RotateCcw size={12} />
            <span>Retry</span>
          </button>
        )}
      </header>
      {brief && (
        <>
          <section>
            <h3>Goal</h3>
            <p>{brief.goal}</p>
          </section>
          <Points name="Decisions" points={brief.decisions} />
          <section>
            <h3>Status</h3>
            <p>{brief.status}</p>
          </section>
          <Points name="Pending" points={brief.pending} />
          {state.partial && (
            <p className="brief-note">
              The conversation was too long to read in full: part of it was left out.
            </p>
          )}
        </>
      )}
    </article>
  );
}
