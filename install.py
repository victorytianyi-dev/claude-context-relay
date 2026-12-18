#!/usr/bin/env python3
"""Install claude-context-relay into ~/.claude (user-level, applies to every project).

  python3 install.py                 # English reminders
  python3 install.py --lang zh       # Chinese reminders
  python3 install.py --no-agents     # skip the researcher / runner subagents
  python3 install.py --compact-window 260000   # also set autoCompactWindow
  python3 install.py --dry-run       # show what would change
  python3 install.py --uninstall     # remove everything this script added

Everything it touches is backed up first to ~/.claude/backups/context-relay-<time>/.
Existing files with the same name are never overwritten silently: they are backed up.
"""
import argparse
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CLAUDE = os.path.join(os.path.expanduser('~'), '.claude')
HOOK_DST = os.path.join(CLAUDE, 'hooks', 'context-reminder.py')
HOOK_CMD = 'python3 "$HOME/.claude/hooks/context-reminder.py"'
EVENTS = ('UserPromptSubmit', 'PostToolUse')
START, END = '<!-- claude-context-relay:start -->', '<!-- claude-context-relay:end -->'
FILES = [  # (source in repo, destination under ~/.claude, needs --agents)
    ('hooks/context-reminder.py', 'hooks/context-reminder.py', False),
    ('skills/handoff/SKILL.md', 'skills/handoff/SKILL.md', False),
    ('agents/researcher.md', 'agents/researcher.md', True),
    ('agents/runner.md', 'agents/runner.md', True),
]


class Installer:
    def __init__(self, dry):
        self.dry = dry
        base = os.path.join(CLAUDE, 'backups', 'context-relay-' + time.strftime('%Y%m%d-%H%M%S'))
        self.backup, i = base, 1
        while os.path.exists(self.backup):
            i += 1
            self.backup = '%s-%d' % (base, i)

    def say(self, msg):
        print(('[dry-run] ' if self.dry else '') + msg)

    def save_backup(self, path):
        if not os.path.exists(path):
            return
        dst = os.path.join(self.backup, os.path.relpath(path, CLAUDE))
        if self.dry:
            return
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)

    def write(self, path, text):
        self.save_backup(path)
        if not self.dry:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)

    def remove(self, path):
        if os.path.exists(path):
            self.save_backup(path)
            self.say('remove ' + path)
            if not self.dry:
                os.remove(path)
                d = os.path.dirname(path)
                if d.endswith(os.path.join('skills', 'handoff')) and not os.listdir(d):
                    os.rmdir(d)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def strip_block(text):
    """Remove an earlier claude-context-relay block from CLAUDE.md."""
    if START in text and END in text:
        a, b = text.index(START), text.index(END) + len(END)
        text = text[:a].rstrip('\n') + '\n' + text[b:].lstrip('\n')
    return text.strip('\n') + '\n' if text.strip() else ''


def has_hook(entries):
    return any('context-reminder.py' in (h.get('command') or '')
               for m in entries for h in m.get('hooks', []))


def load_settings(path):
    if not os.path.exists(path):
        return {}
    try:
        return json.loads(read(path))
    except ValueError:
        sys.exit('~/.claude/settings.json is not valid JSON; fix it first, nothing was changed.')


def install(a, ins):
    for src, dst, is_agent in FILES:
        if is_agent and a.no_agents:
            continue
        dst = os.path.join(CLAUDE, dst)
        new = read(os.path.join(HERE, src))
        if os.path.exists(dst) and read(dst) == new:
            continue
        ins.say(('update ' if os.path.exists(dst) else 'add ') + dst)
        ins.write(dst, new)
    if not ins.dry:
        os.chmod(HOOK_DST, 0o755)

    md = os.path.join(CLAUDE, 'CLAUDE.md')
    old = read(md) if os.path.exists(md) else ''
    block = read(os.path.join(HERE, 'rules', 'CLAUDE.%s.md' % a.lang)).strip('\n')
    new = (strip_block(old) + '\n' if old.strip() else '') + block + '\n'
    if new != old:
        ins.say('add rules block to ' + md)
        ins.write(md, new)

    sp = os.path.join(CLAUDE, 'settings.json')
    s = load_settings(sp)
    before = json.dumps(s, sort_keys=True)
    hooks = s.setdefault('hooks', {})
    for ev in EVENTS:
        entries = hooks.setdefault(ev, [])
        if not has_hook(entries):
            entries.insert(0, {'hooks': [{'type': 'command', 'command': HOOK_CMD, 'timeout': 5}]})
    s.setdefault('env', {})['CONTEXT_RELAY_LANG'] = a.lang
    if a.compact_window:
        s['autoCompactWindow'] = a.compact_window
    if json.dumps(s, sort_keys=True) != before:
        ins.say('register hooks in ' + sp)
        ins.write(sp, json.dumps(s, ensure_ascii=False, indent=2) + '\n')


def uninstall(a, ins):
    for _, dst, _ in FILES:
        ins.remove(os.path.join(CLAUDE, dst))
    md = os.path.join(CLAUDE, 'CLAUDE.md')
    if os.path.exists(md) and START in read(md):
        ins.say('remove rules block from ' + md)
        ins.write(md, strip_block(read(md)))
    sp = os.path.join(CLAUDE, 'settings.json')
    s = load_settings(sp)
    changed = False
    for ev in EVENTS:
        entries = s.get('hooks', {}).get(ev)
        if entries and has_hook(entries):
            for m in entries:
                m['hooks'] = [h for h in m.get('hooks', []) if 'context-reminder.py' not in (h.get('command') or '')]
            s['hooks'][ev] = [m for m in entries if m['hooks']]
            if not s['hooks'][ev]:
                del s['hooks'][ev]
            changed = True
    if 'hooks' in s and not s['hooks']:
        del s['hooks']
    if s.get('env', {}).pop('CONTEXT_RELAY_LANG', None):
        changed = True
        if not s['env']:
            del s['env']
    if changed:
        ins.say('unregister hooks in ' + sp)
        ins.write(sp, json.dumps(s, ensure_ascii=False, indent=2) + '\n')
    ins.say('autoCompactWindow (if you set it) was left as is.')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--lang', choices=['en', 'zh'], default='en')
    p.add_argument('--no-agents', action='store_true')
    p.add_argument('--compact-window', type=int)
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--uninstall', action='store_true')
    a = p.parse_args()
    ins = Installer(a.dry_run)
    (uninstall if a.uninstall else install)(a, ins)
    if not a.dry_run and os.path.isdir(ins.backup):
        print('backup: ' + ins.backup)
    print('done. Start a new Claude Code session to pick it up.')


if __name__ == '__main__':
    main()
