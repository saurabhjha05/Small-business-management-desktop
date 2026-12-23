"""Local dashboard services. No web or GPS access."""
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
import json
import random

SIX_HOURS = 6 * 60 * 60
SNOOZE = 15 * 60


def read_setting(c, name):
    row = c.execute("select v from config where k=?", (name,)).fetchone()
    return json.loads(row[0]) if row else {}


def store_setting(c, name, data):
    c.execute("insert or replace into config(k,v) values(?,?)", (name, json.dumps(data)))


def cash(c, now, action='', expected=None, notify=False):
    """Keep a six-hour cadence across restarts. Collapse missed slots into one."""
    stamp = int(now.timestamp())
    state = read_setting(c, 'cash-check')
    before = state.copy()
    state.setdefault('next', stamp + SIX_HOURS)
    if action == 'disable':
        state = {'off': True}
    if state.get('off'):
        if action == 'enable':
            state = {'next': stamp + SIX_HOURS}
        else:
            if state != before:
                store_setting(c, 'cash-check', state)
            return {'enabled': False}
    closed = bool(c.execute('select 1 from closing where day=?',
                            (now.date().isoformat(),)).fetchone())
    if stamp >= state['next']:
        slot = state['next'] + ((stamp - state['next']) // SIX_HOURS) * SIX_HOURS
        state = {'next': slot + SIX_HOURS, 'pending': slot}
    if closed:
        state = {'next': state['next']}
    pending = state.get('pending')
    if pending and pending == expected:
        if action == 'done':
            state = {'next': state['next']}
        elif action == 'later':
            state['pending'] = min(stamp + SNOOZE, state['next'])
            state.pop('shown', None)
    due = state.get('pending', 0)
    visible = bool(due and stamp >= due)
    announce = visible and notify and state.get('shown') != due
    if announce:
        state['shown'] = due
    if before != state:
        store_setting(c, 'cash-check', state)
    return {'enabled': True, 'due': due if visible else 0,
            'next': state['next'] if visible else due or state['next'], 'announce': announce}


@lru_cache(maxsize=1)
def ideas():
    result = []
    for line in Path(__file__).with_name('Growth-tips.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            topic, category = line[3:].split(' | ')
        elif line.startswith('- '):
            result.append((topic, category, line[2:]))
    return tuple(result)


def next_tip(c, now):
    pool = ideas()
    progress = read_setting(c, 'growth-tips-v1')
    left = progress.get('left') or list(range(len(pool)))
    choices = [n for n in left if n != progress.get('last')] or left
    counts = dict(c.execute(
        "select category,count(*) from ledger where void=0 and kind='Sale' "
        "and substr(stamp,1,10) between ? and ? group by category",
        ((now.date()-timedelta(days=29)).isoformat(), now.date().isoformat())))
    # Every third draw favours a service customers have actually bought.
    if (len(pool)-len(left)) % 3 == 0:
        choices = [n for n in choices if counts.get(pool[n][1])] or choices
    index = random.choice(choices)
    left.remove(index)
    store_setting(c, 'growth-tips-v1', {'left':left, 'last':index})
    topic, category, tip = pool[index]
    return dict(topic=topic, category=category, tip=tip, number=len(pool)-len(left),
                total=len(pool), sales=counts.get(category, 0))
