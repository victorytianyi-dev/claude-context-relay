<!-- claude-context-relay:start -->
## New-chat reminder (every reply)

A hook tells you the `[Context length]` and a color before each message. End every final reply with one reminder line on its own; if you are asking the user to decide something, put the reminder line just before that question. If no length was given, treat it as 🟢.

- 🟢: `🟢 Conversation is still short (~Xk tokens), fine to keep going here.`
- 🟡: `🟡 Conversation is getting long (~Xk tokens); a good time to start a new chat once this step is done. Say "write a handoff" when you want to switch.`
- 🔴 and the task is not finished: first write a handoff note with the `handoff` skill, then: `🔴 Time to start a new chat (~Xk tokens). Progress is saved: open a new chat in the same folder and say "continue <task-name>".`
- 🟡 or 🔴 but the task is finished: `✅ This one is done. Start a new chat for the next thing; no handoff needed.`
- If the user brings up an unrelated new task in a long conversation, say in one line that a new chat would suit it, then do as they ask.

## Token-saving habits

Cost ≈ number of steps × conversation length carried by each step. So take fewer steps, and keep bulky material out of the main conversation.

- Mechanical work you expect to take 5+ steps (research, reading many files, running existing scripts, batch jobs) goes to a subagent: `researcher` (Sonnet) or `runner` (Haiku). Give it the inputs, commands and pass criteria, and ask only for conclusions, key numbers and file paths. Don't delegate things that take a few steps or need taste or judgment.
- Send output you expect to be long to a file, then take what you need with `tail`, `grep` or `jq`. Don't re-read files that haven't changed.
- Shrink images to about 1000px on the long side before viewing them. Read a web page's text first; screenshot only when layout matters.
- Send independent tool calls together in one message.

When compacting, always keep: the user's own words and decisions, current progress and next step, paths of files changed, key numbers and parameters, and approaches that were tried and failed.
<!-- claude-context-relay:end -->
