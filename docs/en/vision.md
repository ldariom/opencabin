# opencabin vision

| Field | Value |
| --- | --- |
| Status | Proposal. What already works is listed in [What exists and what is missing](#what-exists-and-what-is-missing) |
| Date | 2026-12-15 |
| Other languages | [Español](../es/vision.md) (primary version) |

opencabin is a local cabin for working with coding agents. You choose which agent does the work, local or remote, and around the chat you have tools to follow the conversation and keep its context.

## The problem

- **Each agent lives in its own program.** Moving from a local model to Claude Code means changing windows and leaving the conversation behind.
- **Replies are long.** After several turns it is hard to remember what was asked, what was answered, and what is waiting for a decision.
- **Conversations do not know about each other.** What is decided in one has to be copied into the other by hand.

## The model: cabin, agents, and tools

| Part | What it is |
| --- | --- |
| **Cabin** | The place where you work: project, sessions, chat, changes, and approvals |
| **Agent** | Whoever does the work in each session. It can be local or remote |
| **Tools** | What helps you while you talk, whichever agent you use |

A tool does not have to use the same model as the chat. For example, Claude can do the work while a local model summarizes its replies.

## What it extends from GraviQwen 4

[GraviQwen 4](https://github.com/0utKast/graviqwen4-local), by 0utKast, shows that you can code with an agent on your own machine without paying per token. opencabin keeps that agent and its cabin, and opens them to other agents.

| In GraviQwen 4 | In opencabin |
| --- | --- |
| One agent: Qwen, on your machine | Several agents: Qwen stays, and Claude Code joins |
| The local model does the work | The local model can do the work or help you follow another agent's work |
| An automatic summary when the session gets very long | A summary of each question and its answer |
| Independent sessions | Groups of conversations that share context |

Fixes that also help GraviQwen 4 are proposed in its repository.

## Claude Code as the chat agent

The cabin opens the Claude Code that the person already has installed and passes messages to it. The reply, the tools it uses, and the permissions it asks for appear in the cabin.

- **Account:** each person uses their own installation and their own account. With a subscription plan, this use [counts toward that plan's limits](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan).
- **Sign-in:** it happens in Claude Code, not in opencabin. opencabin does not offer it or store credentials, and it uses the unmodified program, as [Anthropic's terms](https://code.claude.com/docs/en/legal-and-compliance) require.
- **Model:** Sonnet 5.5 by default, and you can change it. It requires [Claude Code 2.1.284 or later](https://code.claude.com/docs/en/model-config).

opencabin is an independent project and is not affiliated with Anthropic.

Other agents, such as Copilot CLI and Codex, can be added later.

## The tools

### 1. A summary of each turn

A few lines appear next to each question and its answer:

> **You asked:** for the tests not to depend on the network.
> **It answered:** it replaced the real calls with saved data in 3 files. The tests pass.
> **Your turn:** decide whether to delete the old data.

The model that writes the summary is chosen separately. The original reply always stays in view.

### 2. Conversation groups

A group joins two or more conversations so that each one knows the context of the others, from their first message. They can be Claude Code conversations opened in different places, such as one in VS Code and another in the console. Wherever you write, there is no need to bring the agent up to date.

Groups are created in a new tab, **Chats**, next to the ones for files, sessions, and plans. You name the group first, and then add its conversations:

| Model | Conversation | |
| --- | --- | --- |
| Sonnet 5.5 ▾ | Conversation opened in VS Code ▾ | ✓ ✕ |
| Sonnet 5.5 ▾ | Conversation opened in the console ▾ | ✓ ✕ |

The chosen model determines which conversations are offered: with a Claude model, the ones saved by Claude Code; with Qwen, the ones in the cabin.

This happens behind the scenes:

1. **Each conversation has a brief:** goal, decisions, status, and open items. The first one is prepared by reading the conversation from the beginning, and it is then updated with each turn.
2. **With the first message after joining the group,** the agent receives the briefs of the others.
3. **With each later message,** it receives only what has changed since last time.
4. **If it needs more detail,** it can ask for the original turn.

The whole conversation is not copied, because that would fill the context window and cost more.

For conversations opened outside the cabin, delivery uses Claude Code's [hooks](https://code.claude.com/docs/en/hooks): before each message they query the cabin and add the context. If the cabin is closed, the conversation carries on as usual, but without that context.

### 3. Later: preparing the context for a task

An agent spends part of its work getting its bearings: it searches for files, opens them whole, and reads long output. opencabin can prepare what it needs beforehand, **like a suit of armor**: the agent is the same, but it arrives better equipped.

Tools such as [RTK](https://github.com/rtk-ai/rtk) already trim command output. Using them is better than rebuilding them.

## What exists and what is missing

| Part | What already works, inherited from GraviQwen 4 | What is missing |
| --- | --- | --- |
| Cabin | Project, sessions, chat, changes, approvals, and telemetry | Choosing the agent for each session |
| Agent | Qwen, on your machine | Claude Code and other agents |
| Summary | Automatic, only in very long Qwen sessions | One for each turn, with the model you choose |
| Groups | The Chats tab and the briefs, added by opencabin | The delivery of the briefs to the other conversations |

## How we will know it works

- **Claude Code in the chat:** the same task can be started with Qwen and with Claude Code, and in both cases the reply, the tools, and the permissions are visible.
- **Summary:** reading only the summary is enough to know what is pending. Compared with the original, nothing that would change a decision is missing.
- **Group:** what is decided in one conversation can be asked about in any other in the group without copying anything. If the decision changes, the others answer with the new one.
- **Cost:** the number of tokens the group adds to each message is measured.

## Limits

- **With a remote agent, content leaves the machine.** The same goes for the brief: joining a local conversation with a Claude one sends the local brief to Anthropic. The cabin must warn you first.
- **A summary can be wrong.** It can omit something important or misread it, and the brief inherits that mistake. That is why each item keeps the turn it came from.
- **Knowing the context is not remembering everything.** The agent receives the brief, not the full conversation.
- **Changes arrive with the next message.** A reply already under way does not learn what happens in the other conversations.
- **Plan terms can change.** Using a subscription from other programs depends on each provider.

## Open decisions

- **Summary model.** Proposal: Qwen, because it does not use up the plan or send anything out.
- **Conversations from different projects.** Proposal: allow them, showing those of the open project first and always the folder of each one.
- **Contradictions.** If two conversations decide opposite things, show both with their dates and let the person decide.
- **One conversation in several groups.** Proposal: only one at a time, so that it is always clear which context it receives.

Progress is tracked in the [backlog](../../BACKLOG.md) (in Spanish).
