---
name: handoff
description: Relay a task to a new chat. Write a handoff note with the current progress so a fresh conversation can continue seamlessly, or read one in a new chat and carry on. Use when the user says "write a handoff / handoff / this chat is too long / switch to a new chat / save progress before a new chat" (or 交接 / 写个交接 / 对话太长了 / 要换个对话), and when a new chat opens with "continue <task> / pick up where we left off / read the handoff" (or 接着做 / 继续上次的) or mentions an unfinished earlier task.
---

# Handoff: relay a task to a new chat

Handoff notes live in `~/.claude/handoffs/`, one file per task: `<task-name>.md`. Handing off the same task again overwrites the same file. When the task is finished, move its file to `~/.claude/handoffs/done/`.

Write the note in the language the user speaks.

## A. Write a handoff note (old chat)

1. Look back over this conversation and fill in the template. Write only what the new chat needs; don't retell the conversation.

```markdown
# <task name>
Updated: <YYYY-MM-DD HH:MM>   Working folder: <path>

## Goal
<what the user ultimately wants, in a sentence or two; how it will be judged done>

## Decided (don't ask the user again)
- <decisions and preferences the user stated; options they rejected, and why>

## Done
- <finished steps> (verified / assumed)

## Next steps (start here)
1. <the first thing the new chat does, down to the command or file>
2. ...

## Key files
- <path> — <what it is>

## Tried and failed (required: this is what gets lost first)
- <approach> — <why it failed / what the user said>

## Key parameters and numbers (required: exact values)
- <name>: <value> (in which file)

## Pitfalls
- <gotchas, things not to touch, points that need the user's approval>

## Skills used
- <skills this task used; the new chat loads them too>
```

2. Then tell the user two things:
   - the note's path, as a link
   - the exact line to send in the new chat: `continue <task-name>`

## B. Read a handoff note (new chat)

1. Find the file in `~/.claude/handoffs/` that matches the task the user named. If they named none, list the 3 most recently changed and let them pick (if there is only one, use it).
2. Sum it up in 3–5 lines: goal, how far it got, which step you'll start with. Then start on "Next steps" right away, without waiting, unless the note says a step needs approval.
3. Load the skills listed under "Skills used" before starting.
4. As work progresses, update the same note ("Done", "Next steps").

## When to offer a handoff

Follow the "New-chat reminder" rule in `CLAUDE.md`: at 🟡 mention it in one line; at 🔴 with the task unfinished, write the note first, then give the user the line to send in the new chat. Never end the conversation on your own.

## Why a handoff note beats auto-compaction

Auto-compaction keeps the gist but tends to drop the trial-and-error history and exact parameters. A note written on purpose keeps "Tried and failed" and "Key parameters", which are what a new chat needs most.
