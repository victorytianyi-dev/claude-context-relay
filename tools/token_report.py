#!/usr/bin/env python3
"""Compare Claude Code token use before and after a date, from your local transcripts.

  python3 tools/token_report.py --split 2026-12-12
  python3 tools/token_report.py --split 2026-12-12 --days 7 --daily

Reads ~/.claude/projects/**/*.jsonl (nothing leaves your machine). Each API call is
counted once. "Context" of a step = input + cache read + cache write tokens.
Dollar figures use public API list prices as a yardstick, so before/after can be
compared on one scale; on a subscription plan they are not what you pay.

By default the split day itself is left out (it is usually the day you changed
things), and so is today (it is not over yet).
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os

# USD per million tokens: input, cache write (5 min), cache read, output.
PRICES = {
    'opus': (5, 6.25, 0.5, 25),
    'sonnet': (3, 3.75, 0.3, 15),
    'haiku': (1, 1.25, 0.1, 5),
}


def family(model):
    return next((k for k in PRICES if k in model), 'opus')


def load(root, since):
    seen, rows = set(), []
    for f in glob.glob(os.path.join(root, '**', '*.jsonl'), recursive=True):
        if os.path.getmtime(f) < since.timestamp():
            continue
        sub = os.sep + 'subagents' + os.sep in f
        with open(f, errors='ignore') as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get('message') or {}
                u = m.get('usage')
                if d.get('type') != 'assistant' or not u or m.get('model') == '<synthetic>' or not d.get('timestamp'):
                    continue
                key = (m.get('id'), d.get('requestId'))
                if key in seen:
                    continue
                seen.add(key)
                t = dt.datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00')).astimezone()
                p = PRICES[family(m.get('model', ''))]
                i, cw = u.get('input_tokens') or 0, u.get('cache_creation_input_tokens') or 0
                cr, o = u.get('cache_read_input_tokens') or 0, u.get('output_tokens') or 0
                rows.append({
                    'day': t.date(), 'session': d.get('sessionId'), 'model': family(m.get('model', '')),
                    'sub': sub or bool(d.get('isSidechain')), 'ctx': i + cw + cr, 'out': o,
                    'usd': (i * p[0] + cw * p[1] + cr * p[2] + o * p[3]) / 1e6,
                })
    return rows


def stats(rows):
    days = len({r['day'] for r in rows}) or 1
    n = len(rows) or 1
    usd = sum(r['usd'] for r in rows) or 1e-9
    main = [r for r in rows if not r['sub']] or [{'ctx': 0, 'usd': 0}]
    sess = collections.defaultdict(list)
    for r in rows:
        if not r['sub']:
            sess[r['session']].append(r)
    big = [s for s in sess.values() if len(s) >= 20]
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
    by_model = collections.Counter()
    for r in rows:
        by_model[r['model']] += r['usd']
    return collections.OrderedDict([
        ('Days counted', days),
        ('Steps per day', len(rows) / days),
        ('Output tokens per day (k)', sum(r['out'] for r in rows) / days / 1e3),
        ('Context tokens processed per day (M)', sum(r['ctx'] for r in rows) / days / 1e6),
        ('Avg context per step (k)', sum(r['ctx'] for r in rows) / n / 1e3),
        ('Main-chat steps over 130k (%)', 100 * sum(r['ctx'] > 130e3 for r in main) / len(main)),
        ('Main-chat steps over 200k (%)', 100 * sum(r['ctx'] > 200e3 for r in main) / len(main)),
        ('Spend on steps over 200k (%)', 100 * sum(r['usd'] for r in main if r['ctx'] > 200e3) / usd),
        ('Est. $ per step', usd / n),
        ('Est. $ per day', usd / days),
        ('Subagent share of spend (%)', 100 * sum(r['usd'] for r in rows if r['sub']) / usd),
        ('Non-Opus share of spend (%)', 100 * sum(v for k, v in by_model.items() if k != 'opus') / usd),
        ('Chats with 20+ steps', len(big)),
        ('Median peak context per chat (k)', med([max(r['ctx'] for r in s) for s in big]) / 1e3),
        ('Median steps per chat', med([len(s) for s in big])),
    ])


def fmt(v):
    return '%d' % v if isinstance(v, int) else ('%.3f' % v if abs(v) < 1 else '%.1f' % v)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--split', required=True, help='the day you started (YYYY-MM-DD)')
    p.add_argument('--days', type=int, default=7, help='days on each side (default 7)')
    p.add_argument('--include-split-day', action='store_true')
    p.add_argument('--include-today', action='store_true')
    p.add_argument('--daily', action='store_true', help='also print one line per day')
    p.add_argument('--root', default=os.path.join(os.path.expanduser('~'), '.claude', 'projects'))
    a = p.parse_args()

    split = dt.date.fromisoformat(a.split)
    today = dt.date.today()
    b0, b1 = split - dt.timedelta(days=a.days), split - dt.timedelta(days=1)
    a0 = split if a.include_split_day else split + dt.timedelta(days=1)
    a1 = min(a0 + dt.timedelta(days=a.days - 1), today if a.include_today else today - dt.timedelta(days=1))
    rows = load(a.root, dt.datetime.combine(b0 - dt.timedelta(days=1), dt.time()))
    before = [r for r in rows if b0 <= r['day'] <= b1]
    after = [r for r in rows if a0 <= r['day'] <= a1]
    if not before or not after:
        raise SystemExit('Not enough data on one side of %s.' % split)

    sb, sa = stats(before), stats(after)
    print('| | Before %s – %s | After %s – %s | Change |' % (b0, b1, a0, a1))
    print('|---|---|---|---|')
    for k in sb:
        if k == 'Days counted':
            ch = ''
        elif k.endswith('(%)'):
            ch = '%+.1f pts' % (sa[k] - sb[k])
        else:
            ch = '%+.0f%%' % (100 * (sa[k] - sb[k]) / sb[k]) if sb[k] else ''
        print('| %s | %s | %s | %s |' % (k, fmt(sb[k]), fmt(sa[k]), ch))

    if a.daily:
        print('\n| Day | Steps | Avg context (k) | Est. $ |')
        print('|---|---|---|---|')
        for d in sorted({r['day'] for r in before + after} | ({split} if a.include_split_day else set())):
            rs = [r for r in rows if r['day'] == d]
            if rs:
                print('| %s | %d | %.0f | %.0f |' % (d, len(rs), sum(r['ctx'] for r in rs) / len(rs) / 1e3,
                                                   sum(r['usd'] for r in rs)))


if __name__ == '__main__':
    main()
