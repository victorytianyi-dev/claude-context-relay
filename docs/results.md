# Results

Data from one person's local Claude Code transcripts (desktop app, almost all Opus, daily work on video production, scripts and small apps). Made with `tools/token_report.py --split 2026-12-12 --days 7 --daily`.

- **Before:** 2026-12-05 to 12-11 (7 days)
- **After:** 2026-12-13 to 12-17 (5 full days)
- 12-12 (the day of the change) and 12-18 (partial day) are left out.

## Before vs after

| | Before | After | Change |
|---|---|---|---|
| Steps per day | 531 | 569 | +7% |
| Output tokens per day | 386k | 544k | +41% |
| Context tokens processed per day | 112M | 69M | −38% |
| **Avg context per step** | **212k** | **121k** | **−43%** |
| Main-chat steps over 130k | 81% | 50% | −32 pts |
| **Main-chat steps over 200k** | **53%** | **3%** | **−50 pts** |
| Share of spend on steps over 200k | 64% | 5% | −59 pts |
| Est. $ per step | $0.139 | $0.098 | −29% |
| **Est. $ per day** | **$74** | **$56** | **−24%** |
| Subagent share of spend | 0.2% | 11% | +10 pts |
| Chats with 20+ steps | 21 | 46 | +119% |
| Median peak context per chat | 259k | 180k | −30% |
| Median steps per chat | 113 | 46 | −59% |

Dollar figures use API list prices as a yardstick (the user is on a subscription).

## Day by day

| Day | Steps | Avg context per step | Est. $ |
|---|---|---|---|
| 12-05 | 882 | 222k | 127 |
| 12-06 | 114 | 154k | 13 |
| 12-07 | 913 | 213k | 127 |
| 12-08 | 841 | 213k | 114 |
| 12-09 | 529 | 235k | 83 |
| 12-10 | 254 | 171k | 31 |
| 12-11 | 183 | 172k | 22 |
| *12-12* | *change made* | | |
| 12-13 | 204 | 151k | 29 |
| 12-14 | 683 | 125k | 78 |
| 12-15 | 597 | 123k | 56 |
| 12-16 | 402 | 121k | 35 |
| 12-17 | 961 | 111k | 82 |

Daily spend swings with how much work there was that day. Context per step is the steadier signal: from 12-13 on it never went back above about 150k.

## What changed on 12-12, and what we can't separate

Several things went in on the same day:

1. The reminder hook, the rule and the handoff skill (this project).
2. `autoCompactWindow: 260000`.
3. `researcher` / `runner` subagents for mechanical work.
4. Smaller skill listings (`skillListingMaxDescChars: 300`, rarely used skills set to name-only) and `BASH_MAX_OUTPUT_LENGTH: 15000`.

We can't split the 24% between them exactly. What points to switching chats as the main driver: steps over 200k fell from 53% to 3%, and chats got much shorter (median 113 → 46 steps). Subagents explain about 11% of spend moving from Opus to Sonnet.

## Room left

Half of main-chat steps in the "after" week were still above the 130k 🟡 line. The reminder shows up, but people often keep going for a while. Switching as soon as the current step is done at 🟡 should save more.

## Handoff note vs auto-compaction

On one real long conversation, we asked 15 questions about details from earlier in the chat:

| | Correct |
|---|---|
| After auto-compaction | 12 / 15 (lost the trial-and-error history and exact parameters) |
| New chat started from a handoff note | 15 / 15 |

That's why the 🔴 step writes a handoff note instead of waiting for auto-compaction.

## Auto-compaction threshold

We replayed our past transcripts with different `autoCompactWindow` values. Triggering compaction somewhere around 180k–230k tokens came out cheapest; lower settings came out more expensive again (likely because compaction runs more often, and each run is itself a long call). We use 260000, which triggers at about 227k with our setup.
