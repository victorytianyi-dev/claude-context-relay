# claude-context-relay

**Cut Claude Code token use by switching to a fresh chat at the right moment, without losing your place.**

[中文说明](README.zh-CN.md)

In one week of heavy daily use (Claude Code, mostly Opus), the average context carried by each step dropped from **212k to 121k tokens (−43%)**, and estimated spend per day fell **24%**. The amount of work didn't drop: steps per day went up 7% and output tokens went up 41%. [Full numbers →](docs/results.md)

## Why

Every step Claude takes re-sends the whole conversation. So the cost is roughly:

> **cost ≈ number of steps × conversation length carried by each step**

Long chats get expensive quietly. In our logs before the change, **53% of steps carried more than 200k tokens, and those steps were 64% of the spend.** Most of that was re-reading old conversation that the current step didn't need.

Auto-compaction helps, but it loses detail. In our test on a real long chat, a compacted conversation answered 12 of 15 follow-up questions correctly (it lost the trial-and-error history and exact parameters); a fresh chat started from a written handoff note answered all 15.

People don't switch chats because they can't see how long the chat is, and switching feels like losing their place. This project fixes both.

## What it does

1. **A hook that measures the real context length** (`hooks/context-reminder.py`). Before each of your messages, and again if a long turn crosses a threshold, it reads the latest token usage from the transcript and passes Claude a line like `[Context length] 🟡 ~140k tokens`.
2. **A rule that makes Claude end every reply with a reminder** (`rules/CLAUDE.en.md` / `CLAUDE.zh.md`):
   - 🟢 under 130k: keep going here.
   - 🟡 130k+: switch once this step is done.
   - 🔴 180k+, task unfinished: Claude writes a handoff note first, then tells you to switch.
   - ✅ task finished in a long chat: start the next thing fresh, no handoff needed.
3. **A `handoff` skill** (`skills/handoff/SKILL.md`). Claude writes the progress to `~/.claude/handoffs/<task>.md`: goal, decisions, done, next step, key files, **what was tried and failed**, **exact parameters**. In the new chat you say `continue <task>` and it picks up from there.
4. **Optional extras** that came with the same change:
   - `researcher` (Sonnet) and `runner` (Haiku) subagents, so mechanical multi-step work doesn't fill the main chat.
   - A few habits in the rule: write long command output to a file and grep it, shrink images before viewing, batch independent tool calls.
5. **A report tool** (`tools/token_report.py`) to measure the before/after on your own machine. Nothing leaves your computer.

Example of what you see at the end of a reply:

```
🟡 Conversation is getting long (~150k tokens); a good time to start a new chat once this step is done. Say "write a handoff" when you want to switch.
```

## Install

Requires Claude Code and Python 3.8+ (macOS or Linux; on Windows use WSL, or edit the hook command in `settings.json`).

```bash
git clone https://github.com/victorytianyi-dev/claude-context-relay.git
cd claude-context-relay
python3 install.py --dry-run      # see what will change
python3 install.py                # English reminders (use --lang zh for Chinese)
```

It installs into `~/.claude/` so it applies to every project: copies the hook, skill and agents, appends a marked block to `~/.claude/CLAUDE.md`, and registers the hook in `~/.claude/settings.json`. Every file it changes is backed up to `~/.claude/backups/context-relay-<time>/` first. Start a new session afterwards.

Options:

| Flag | What it does |
|---|---|
| `--lang zh` | Chinese reminder lines and rules |
| `--no-agents` | Skip the researcher / runner subagents |
| `--compact-window 260000` | Also set `autoCompactWindow`, so auto-compaction happens before the chat gets huge (see [results](docs/results.md#auto-compaction-threshold)) |
| `--uninstall` | Remove everything it added (backs up first) |

Tune thresholds with environment variables in `settings.json` → `env`: `CONTEXT_RELAY_YELLOW` (default 130000), `CONTEXT_RELAY_RED` (default 180000), `CONTEXT_RELAY_SKIP_DIRS` (colon-separated path fragments where no reminder is wanted, for example a multi-agent workspace).

## Measure your own before / after

Install it, use it for a week, then:

```bash
python3 tools/token_report.py --split 2026-12-12 --days 7 --daily
```

`--split` is the day you installed. The split day and today are left out by default. Dollar figures use public API list prices as a common yardstick; on a subscription they are not what you pay, but quota use moves the same way.

## How to pick the thresholds

- Our startup context (system prompt, tools, skills, CLAUDE.md) is about 80k. 130k is "you've done a real chunk of work", 180k is "well before auto-compaction kicks in".
- If you have a smaller setup, you can lower both, for example 100k / 150k.
- The point of 🔴 is to switch *before* auto-compaction, while there's still enough room to write a good handoff note.

## FAQ

**Doesn't starting a new chat cost tokens too?** Yes: the first step of a new chat writes the startup context (~80k for us) to the cache once, about $0.50 at Opus list price. After that every step is cheaper than it would have been in the long chat, because a step's cost grows with the length it carries: one step at 220k costs about as much as two steps at 110k.

**Will Claude nag me in the middle of something?** At 🟡 it says one line and keeps working. Only at 🔴 with unfinished work does it write a handoff note.

**Does it change anything about how Claude answers?** Only the last line, plus the habits in the rules block, which you can edit freely: it's plain text in `~/.claude/CLAUDE.md` between the `claude-context-relay` markers.

## License

MIT
