#!/usr/bin/env python3
"""claude-context-relay: tell Claude how long the current conversation really is,
so it can end each reply with a "time to start a new chat?" line.

Runs as two Claude Code hooks:
  UserPromptSubmit - reports the length every time you send a message.
  PostToolUse      - reports only when a long tool-using turn crosses into a higher level.

Reads the token count from the last main-thread API call in the transcript
(input + cache read + cache write + output), so it is the real context size,
not an estimate. Any error exits silently and never blocks the conversation.

Settings (environment variables, all optional):
  CONTEXT_RELAY_YELLOW     default 130000  suggest a new chat once this task is done
  CONTEXT_RELAY_RED        default 180000  write a handoff note and switch now
  CONTEXT_RELAY_LANG       zh | en (default en)
  CONTEXT_RELAY_SKIP_DIRS  colon-separated path fragments; sessions whose cwd
                           contains one of them get no reminder
"""
import json
import os
import sys
import time

YELLOW = int(os.environ.get('CONTEXT_RELAY_YELLOW', 130_000))
RED = int(os.environ.get('CONTEXT_RELAY_RED', 180_000))
LANG = os.environ.get('CONTEXT_RELAY_LANG', 'en').lower()
SKIP = [p for p in os.environ.get('CONTEXT_RELAY_SKIP_DIRS', '').split(':') if p]
STATE = os.path.join(os.path.expanduser('~'), '.claude', 'cache', 'context-relay')

TEXT = {
    'zh': {
        'size': '约 {:.0f} 万 token',
        'start': '刚开始',
        'compacted': '，已自动压缩过 {} 次',
        'line': '[对话长度] {dot} {size}{extra}。按「换对话提醒」规则写回复的提醒行。',
    },
    'en': {
        'size': '~{:.0f}k tokens',
        'start': 'just started',
        'compacted': ', auto-compacted {} time(s)',
        'line': '[Context length] {dot} {size}{extra}. Write the reminder line required by the "New-chat reminder" rule.',
    },
}


def last_usage(path):
    """Walk back from the end of the transcript to the latest main-thread usage."""
    size = os.path.getsize(path)
    for span in (512 * 1024, 8 * 1024 * 1024, 64 * 1024 * 1024):
        with open(path, 'rb') as f:
            f.seek(max(0, size - span))
            lines = f.read().split(b'\n')
        for raw in reversed(lines):
            if b'"usage"' not in raw:
                continue
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            m = d.get('message') or {}
            u = m.get('usage')
            if d.get('type') != 'assistant' or d.get('isSidechain') or not u or m.get('model') == '<synthetic>':
                continue
            n = sum(u.get(k) or 0 for k in ('input_tokens', 'cache_read_input_tokens',
                                            'cache_creation_input_tokens', 'output_tokens'))
            if n:
                return n
        if span >= size:
            break
    return 0


def main():
    e = json.load(sys.stdin)
    cwd = e.get('cwd') or ''
    if e.get('agent_id') or any(p in cwd for p in SKIP):
        return
    event, path, sid = e.get('hook_event_name'), e.get('transcript_path') or '', e.get('session_id') or ''
    n = last_usage(path) if os.path.isfile(path) else 0

    os.makedirs(STATE, exist_ok=True)
    sf = os.path.join(STATE, os.path.basename(sid) + '.json')
    try:
        with open(sf) as f:
            s = json.load(f)
    except (OSError, ValueError):
        s = {'n': 0, 'compacted': 0, 'level': 0}
        for name in os.listdir(STATE):  # drop state files older than 30 days
            p = os.path.join(STATE, name)
            if time.time() - os.path.getmtime(p) > 30 * 86400:
                os.remove(p)

    # A sharp drop after a long conversation means it was auto-compacted:
    # details are already lost, so keep at least yellow from now on.
    if s['n'] > 100_000 and n and n < s['n'] * 0.7:
        s['compacted'] += 1
        s['level'] = 0
    level = 2 if n >= RED else 1 if (n >= YELLOW or s['compacted']) else 0
    report = event == 'UserPromptSubmit' or level > s['level']
    s.update(n=n or s['n'], level=level)
    with open(sf, 'w') as f:
        json.dump(s, f)
    if not report:
        return

    t = TEXT.get(LANG, TEXT['en'])
    if n:
        size = t['size'].format(n / 10_000 if LANG == 'zh' else n / 1000)
    else:
        size = t['start']
    extra = t['compacted'].format(s['compacted']) if s['compacted'] else ''
    text = t['line'].format(dot='🟢🟡🔴'[level], size=size, extra=extra)
    print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}},
                     ensure_ascii=False))


try:
    main()
except Exception:
    pass
