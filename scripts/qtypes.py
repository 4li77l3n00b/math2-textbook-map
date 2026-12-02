#!/usr/bin/env python3
"""Question types by what the question asks (output/thinking/types.txt, written by Claude) and each question's place
in them (output/thinking/qtypes/assign.json: one home group per question, further groups for the other parts of a
multi-part question, a flag for "judge a general statement" questions).

  python3 scripts/qtypes.py batches [N]      write the questions, N per file, to qtypes/batches/bNN.txt for classifying
  python3 scripts/qtypes.py checkbatch NN    validate qtypes/assign/bNN.json against its batch and the type table
  python3 scripts/qtypes.py merge            qtypes/assign/b*.json (+ qtypes/fixes.json on top) -> qtypes/assign.json
  python3 scripts/qtypes.py stats            questions per type and group; open questions ("?" or a note)
  python3 scripts/qtypes.py list GROUP|TYPE  the questions of a group or type, one per line (with the part)
  python3 scripts/qtypes.py show ID ...      a question in full as the classifiers saw it

A record: {"id": "2010-q21", "home": "mv.two", "hp": "Ⅱ", "parts": [{"p": "Ⅰ", "g": "mv.ivt"}], "judge": false,
"note": ""}. Ids are written without the math2- prefix.
"""
from collections import Counter
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_textbook_index import jsonsave  # noqa: E402

OUT = ROOT / 'output/thinking'
WORK = OUT / 'qtypes'


def table(path=OUT / 'types.txt'):
    """[{id, n, sub, ask, groups: [{id, n, crit}]}] in file order."""
    types = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if line.startswith('@ '):
            tid, name, sub, ask = [s.strip() for s in line[2:].split(' | ')]
            types.append({'id': tid, 'n': name, 'sub': sub, 'ask': ask, 'groups': []})
        elif types and re.match(r'[a-z]+\.[a-z0-9]+ \|', line):
            gid, name, crit = [s.strip() for s in (line + ' ').split(' |', 2)]
            types[-1]['groups'].append({'id': gid, 'n': name, 'crit': crit})
    return types


def group_type(types=None):
    return {g['id']: t['id'] for t in types or table() for g in t['groups']}


def questions():
    import methods as mt
    return mt.questions()


def order(qs):
    """Questions of one area next to each other: by the old tree of the first key method, then newest first."""
    import trees as dt
    lab = dt.labels()
    trs = dt.parse()

    def key(q):
        core = [m['id'] for m in lab.get(q['id'], []) if m['role'] == 'core'] or [m['id'] for m in lab.get(q['id'], [])]
        pos = next((i for i, t in enumerate(trs) if core and dt.in_scope(core[0], t['scope'])), len(trs))
        return pos, -q['y'], q['id']
    return sorted(qs, key=key)


def text(q, lab=None):
    """One question as plain text: stem, answer, the solution steps, the key methods."""
    flat = lambda s: ' '.join(str(s or '').split())
    out = [f"#### {q['id'][6:]}  [{ {'x': '选择', 't': '填空', 'j': '解答'}[q['ty']] }]", f"题干：{flat(q['stem'])[:1400]}"]
    if q.get('ans'):
        out.append(f"答案：{flat(q['ans'])[:200]}")
    out += [f"  步骤{n}：{flat(tex or desc)[:260]}" for n, desc, tex in q['steps']]
    if lab is not None:
        out.append('关键方法：' + '、'.join(m['id'] for m in lab.get(q['id'], []) if m['role'] == 'core'))
    return '\n'.join(out)


def cmd_batches(n=55):
    import trees as dt
    lab = dt.labels()
    qs = order(questions())
    (WORK / 'batches').mkdir(parents=True, exist_ok=True)
    (WORK / 'assign').mkdir(parents=True, exist_ok=True)
    n = int(n)
    for k in range(0, len(qs), n):
        part = qs[k:k + n]
        name = f'b{k // n + 1:02d}'
        (WORK / 'batches' / f'{name}.txt').write_text('\n\n'.join(text(q, lab) for q in part) + '\n', encoding='utf-8')
        print(name, len(part), part[0]['id'][6:], '…', part[-1]['id'][6:])


def batch_ids(name):
    return re.findall(r'^#### (\S+)', (WORK / 'batches' / f'{name}.txt').read_text(encoding='utf-8'), re.M)


def problems(recs, ids, gt):
    """What is wrong with a list of records for the question ids it should cover."""
    bad = []
    seen = Counter(r.get('id') for r in recs)
    bad += [f'missing {i}' for i in ids if i not in seen]
    bad += [f'extra {i}' for i in seen if i not in ids]
    bad += [f'twice {i}' for i, c in seen.items() if c > 1]
    for r in recs:
        if set(r) != {'id', 'home', 'hp', 'parts', 'judge', 'note'}:
            bad.append(f"{r.get('id')}: keys {sorted(r)}")
            continue
        if r['home'] != '?' and r['home'] not in gt:
            bad.append(f"{r['id']}: unknown group {r['home']}")
        if r['home'] == '?' and not r['note']:
            bad.append(f"{r['id']}: '?' needs a note")
        for p in r['parts']:
            if set(p) != {'p', 'g'} or p['g'] not in gt or not p['p']:
                bad.append(f"{r['id']}: bad part {p}")
            elif p['g'] == r['home']:
                bad.append(f"{r['id']}: part {p['p']} repeats the home group")
        if r['parts'] and not r['hp']:
            bad.append(f"{r['id']}: parts given but hp empty")
        if not isinstance(r['judge'], bool):
            bad.append(f"{r['id']}: judge must be true or false")
    return bad


def cmd_checkbatch(name):
    name = name if name.startswith('b') else f'b{int(name):02d}'
    recs = json.loads((WORK / 'assign' / f'{name}.json').read_text(encoding='utf-8'))
    bad = problems(recs, batch_ids(name), group_type())
    print('\n'.join(bad) if bad else f'{name}: {len(recs)} records, ok')
    return not bad


def assignments():
    """{question id with prefix: record} from qtypes/assign.json."""
    f = WORK / 'assign.json'
    return {'math2-' + r['id']: r for r in json.loads(f.read_text(encoding='utf-8'))} if f.exists() else {}


def cmd_merge():
    recs = {}
    for f in sorted((WORK / 'assign').glob('b*.json')):
        for r in json.loads(f.read_text(encoding='utf-8')):
            recs[r['id']] = r
    fixes = WORK / 'fixes.json'  # reviewed corrections: full records, or {"id", ...fields to change}
    if fixes.exists():
        for r in json.loads(fixes.read_text(encoding='utf-8')):
            recs[r['id']] = {**recs.get(r['id'], {}), **r}
    ids = [q['id'][6:] for q in questions()]
    bad = problems(list(recs.values()), ids, group_type())
    print('\n'.join(bad[:60]) if bad else f'{len(recs)} records, ok')
    jsonsave(WORK / 'assign.json', [recs[i] for i in ids if i in recs])


def cmd_stats():
    asg = assignments()
    home = Counter(r['home'] for r in asg.values())
    parts = Counter(p['g'] for r in asg.values() for p in r['parts'])
    judge = Counter(group_type().get(r['home'], '?') for r in asg.values() if r['judge'])
    for t in table():
        n = sum(home[g['id']] for g in t['groups'])
        print(f"@ {t['id']:11} {t['n']}  {n} 题" + (f"（命题判断 {judge[t['id']]}）" if judge[t['id']] else ''))
        for g in t['groups']:
            print(f"    {g['id']:13} {home[g['id']]:3} +{parts[g['id']]:<2} {g['n']}")
    print('total', len(asg), '| "?"', home['?'], '| judge', sum(judge.values()), '| multi-part', sum(bool(r['parts']) for r in asg.values()))
    for r in asg.values():
        if r['home'] == '?' or r['note']:
            print(f"  {r['id']:14} {r['home']:13} {r['note']}")


def members(gid, asg=None):
    """[(question id with prefix, part label)] of a group id, or of a type id: homes first, newest first."""
    asg = asg or assignments()
    gt = group_type()
    hit = lambda g: g == gid or gt.get(g) == gid
    year = lambda i: (-int(i.split('-')[1]), i)
    homes = sorted((i for i, r in asg.items() if hit(r['home'])), key=year)
    extra = sorted(((i, p['p']) for i, r in asg.items() for p in r['parts'] if hit(p['g']) and not hit(r['home'])), key=lambda x: year(x[0]))
    return [(i, asg[i]['hp'] if asg[i]['parts'] else '') for i in homes] + extra


def cmd_list(gid):
    qs = {q['id']: q for q in questions()}
    for i, part in members(gid):
        q = qs[i]
        print(f"{i[6:]}{'(' + part + ')' if part else ''} [{q['ty']}] {' '.join(q['stem'].split())[:150]}")


def cmd_show(*ids):
    import trees as dt
    lab = dt.labels()
    qs = {q['id']: q for q in questions()}
    asg = assignments()
    for i in ids:
        print(text(qs['math2-' + i], lab))
        if 'math2-' + i in asg:
            print('归类：', json.dumps(asg['math2-' + i], ensure_ascii=False))
        print()


def export():
    """For build_viz.py: the type table and, per question id, [home group, home part, [[part, group]], judge 1|0]."""
    asg = assignments()
    types = [{'id': t['id'], 'n': t['n'], 'sub': t['sub'], 'ask': t['ask'], 'g': [[g['id'], g['n']] for g in t['groups']]}
             for t in table()]
    per_q = {i: [r['home'], r['hp'] if r['parts'] else '', [[p['p'], p['g']] for p in r['parts']], int(r['judge'])]
             for i, r in asg.items() if r['home'] != '?'}
    return types, per_q


if __name__ == '__main__':
    cmd, *rest = sys.argv[1:] or ['stats']
    {'batches': cmd_batches, 'checkbatch': cmd_checkbatch, 'merge': cmd_merge, 'stats': cmd_stats, 'list': cmd_list,
     'show': cmd_show}[cmd](*rest)
