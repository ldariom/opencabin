# opencabin vision

| Field | Value |
| --- | --- |
| Status | Proposal. What already works is listed in [What exists and what is missing](#what-exists-and-what-is-missing) |
| Date | 2026-12-15 |
| Other languages | [Español](../es/vision.md) (primary version) |

opencabin is a local harness for frontier agents. It retrieves context on your machine, trims it, and hands it to the agent when the agent needs it, so that fewer tokens go into searching and reading.

## The problem

A frontier agent such as Claude Code or Codex spends part of its work getting its bearings: it searches for files, opens them whole, and reads long test and build output. All of that fills its context window and is paid for in tokens, even when only a few lines matter in the end.

Much of that groundwork does not need a frontier model. Simple rules, or a small model running on your machine, can do it.

## Armor for the agent

opencabin goes around the agent, like a suit of armor. The agent is the same and makes its own decisions as before, but it reaches the task better equipped.

- **It does not replace the agent or its program.** "Harness" often means the program that runs the agent. opencabin is another layer, placed outside that program.
- **It serves one agent or several.** Context is prepared once, and each agent receives only the part it needs for its task.
- **It does not lock the agent in.** If the context it receives is not enough, the agent can open the original.

## How it works

```text
  your machine                                                 model provider
┌───────────────────────────────────────────────────────┐    ┌──────────────────┐
│ retrieve   →   trim   →   authorize   →   deliver ────┼──→ │  frontier agent  │
│     ↑                                        │        │    └──────────────────┘
│     └──────────────── measure ←──────────────┘        │
└───────────────────────────────────────────────────────┘
```

1. **Retrieve:** gather what may help with the task, such as files, search results, command output, screenshots, and earlier decisions.
2. **Trim:** keep what affects the task. Rules go first, and the local model covers what they cannot.
3. **Authorize:** check what may leave the machine.
4. **Deliver:** give the context to the agent at the moment it will use it.
5. **Measure:** compare what the agent spends with and without opencabin.

### What a context package contains

- **What the task needs**, not a general summary of the project.
- **The source of each item:** file and lines, or the command that was run, so that the agent can check it.
- **The version it came from:** a package built before the latest change may be out of date.
- **What was left out**, so that the agent knows it exists and can ask for it.

## The right moment

Context can arrive in two ways:

- **The agent asks for it.** opencabin offers a query tool, for example over MCP, and the agent calls it when needed.
- **opencabin gets ahead.** It delivers context at a fixed point in the work, through the hooks of the agent's program, if it has them.

| Moment | What the agent would receive |
| --- | --- |
| Starting a task | The files and decisions that affect it, with their paths |
| Before editing a file | What uses the file and which tests cover it |
| Running a command with long output | The errors and the lines that matter, instead of the full log |
| Handing work to another agent or session | What is done, what was decided, and what remains |

There is a saving only if the content goes through opencabin **before** it reaches the agent. Summarizing a log the agent has already read does not recover those tokens.

## What exists and what is missing

The starting point is the local agent from [GraviQwen 4](https://github.com/0utKast/graviqwen4-local) by 0utKast. It already covers part of each step, but for its own use.

| Step | What already works | What is missing |
| --- | --- | --- |
| Retrieve | The local agent searches and reads files, runs commands, and analyzes images and short videos | Doing so on behalf of another agent |
| Trim | It summarizes its long conversations and cuts output after 12,000 characters | Choosing what matters instead of cutting by length, and keeping the source |
| Authorize | A person approves commands and file changes | Deciding which context may leave the machine |
| Deliver | Nothing: copy and paste by hand | The connection to the frontier agent |
| Measure | Speed, memory, and context use of the local model | The frontier agent's tokens |

## How we will know it works

The same task is repeated several times with and without opencabin, comparing:

- whether the task is solved correctly;
- the frontier agent's tokens: input, output, and cached counted separately, because they do not cost the same;
- total time, including the time the local model takes to prepare the context;
- how often the agent reopens the original because the package was not enough.

It works if the agent spends fewer tokens **without solving the task any worse**. A small package that forces the agent to read everything again saves nothing.

## Limits

- **Fewer tokens, not zero.** The agent still reads the package and reasons about it.
- **The harness is local; the frontier agent is not.** Whatever it receives leaves the machine for its provider. That is why authorizing comes before delivering, and why keys and private data must stay out.
- **The local model makes mistakes.** It can omit something important or misread it. The source of each item makes that detectable.

## Open decisions

- **First use case.** Proposal: long test and build output, because the saving is easy to measure and the result can be checked against the original log.
- **First frontier agent** to connect, and whether it asks for context or receives it ahead of time.
- **Authorization.** Reviewing every package by hand is safe but slow. The alternative is per-project rules, with manual review only for what falls outside them.

Progress is tracked in the [backlog](../../BACKLOG.md) (in Spanish).
