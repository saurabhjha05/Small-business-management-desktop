"""Local dashboard services. No web or GPS access."""
from datetime import timedelta, timezone
from functools import lru_cache
from pathlib import Path
import json
import random

IST = timezone(timedelta(hours=5, minutes=30))


def read_setting(c, name):
    row = c.execute("select v from config where k=?", (name,)).fetchone()
    return json.loads(row[0]) if row else {}


def store_setting(c, name, data):
    c.execute("insert or replace into config(k,v) values(?,?)", (name, json.dumps(data)))


def cash(c, now, action='', expected=None, notify=False):
    """Two IST slots. A missed check can still appear within its hour."""
    now = now.astimezone(IST)
    before = read_setting(c, 'cash-check')
    state = {'last': before.get('last', 0)}
    if action == 'disable' or (before.get('off') and action != 'enable'):
        state['off'] = True
        if state != before:
            store_setting(c, 'cash-check', state)
        return {'enabled': False}
    day = now.replace(hour=13, minute=0, second=0, microsecond=0)
    evening = day.replace(hour=20)
    upcoming = next(t for t in (day, evening, day + timedelta(days=1)) if t > now)
    slot = int(now.replace(minute=0, second=0, microsecond=0).timestamp())
    if now.hour in (13, 20):
        closed = c.execute('select 1 from closing where day=?',
                           (now.date().isoformat(),)).fetchone()
        if slot > state['last']:
            state.update(last=slot, pending=slot)
        elif before.get('pending') == slot:
            state = before.copy()
        if closed or (action == 'done' and expected == slot):
            state = {'last': state['last']}
    due = state.get('pending', 0)
    announce = bool(due and notify and not state.get('shown'))
    if announce:
        state['shown'] = True
    if state != before:
        store_setting(c, 'cash-check', state)
    return {'enabled': True, 'due': due, 'next': int(upcoming.timestamp()), 'announce': announce}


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
