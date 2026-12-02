#!/usr/bin/env python3
"""Solving skeletons: one page per kind of question, written by Claude in output/thinking/guides/<tree id>.txt.

  python3 scripts/guides.py check [ID]     parse; report unknown question ids, questions of the tree no group lists,
                                           examples whose stages do not match the skeleton
  python3 scripts/guides.py dump TREE [N]  every question of the kind on one line (key methods, stem, breakthrough),
                                           for reading before writing its page; with N, at most N lines per
                                           combination of the kind's own key methods, the rest as ids
  python3 scripts/guides.py show ID ...    a question in full: stem, steps, breakthrough

A guide belongs to the decision tree of the same id (trees.txt) and covers its questions:
  @ id | 名称                         then the lead paragraph
  # 骨架                              the stages:  "N 名称 | 问自己的问题", then "- 要点"
  # 变形 | 标题 | 说明                groups of questions by what the conclusion looks like:
                                      "## 长相 | 搭法", "q: 题号(问) …", "- 要点", "! 易错";
                                      "m: 方法id …" adds the kind's questions with one of these key methods that no
                                      group lists by hand; a question several rules match goes to the rule matching
                                      the fewest questions ("m: *" takes all that are left)
  # 例题 | 标题                       "## 题号 | 看点", then "N: 这一阶段在这道题里是什么" for every stage
  # 对比 | 标题                       "## 标题", "- 题号(问) | 说明", "= 区别"
  # 注 | 标题                         "- 要点"
Lines starting with // are comments. Question ids are written without the math2- prefix; [[题号]] in running text
becomes a link in the viz. The 变形 groups, in file order, are also the practice order of the tree in 思路训练.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

OUT = ROOT / 'output/thinking'
KINDS = {'骨架': 'sk', '变形': 'var', '例题': 'ex', '对比': 'cmp', '注': 'note'}


def qref(s):
    """'2013-q18(Ⅱ)' -> ['math2-2013-q18', '（Ⅱ）']"""
    m = re.fullmatch(r'([\w-]+)(?:\((.+)\))?', s.strip())
    return ['math2-' + m[1], f'（{m[2]}）' if m[2] else '']


def parse():
    guides = []
    for path in sorted((OUT / 'guides').glob('*.txt')):
        guides += parse_file(path)
    return guides


def parse_file(path):
    guides, g, sec, item = [], None, None, None
    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('//'):
            continue
        if line.startswith('@ '):
            gid, name = [s.strip() for s in line[2:].split(' | ')]
            g = {'id': gid, 'n': name, 'lead': '', 'sk': [], 'secs': []}
            guides.append(g)
            sec = item = None
        elif line.startswith('# '):
            kind, *rest = [s.strip() for s in line[2:].split(' | ')]
            sec = {'k': KINDS[kind], 't': rest[0] if rest else '', 'lead': rest[1] if len(rest) > 1 else '', 'items': [], 'it': []}
            item = None
            if sec['k'] != 'sk':
                g['secs'].append(sec)
        elif sec is None:
            g['lead'] += line
        elif sec['k'] == 'sk':
            if line.startswith('- '):
                g['sk'][-1]['it'].append(line[2:])
            else:
                name, ask = [s.strip() for s in re.sub(r'^\d+\s*', '', line).split(' | ')]
                g['sk'].append({'n': name, 'ask': ask, 'it': []})
        elif line.startswith('## '):
            head, *rest = [s.strip() for s in line[3:].split(' | ')]
            if sec['k'] == 'var':
                item = {'t': head, 'how': rest[0] if rest else '', 'q': [], 'it': [], 'warn': [], 'm': []}
            elif sec['k'] == 'ex':
                item = {'q': 'math2-' + head, 't': rest[0] if rest else '', 'st': []}
            else:
                item = {'t': head, 'rows': [], 'eq': ''}
            sec['items'].append(item)
        elif sec['k'] == 'var' and line.startswith('q: '):
            item['q'] += [qref(s) for s in line[3:].split()]
        elif sec['k'] == 'var' and line.startswith('m: '):
            item['m'] += line[3:].split()
        elif sec['k'] == 'var' and line.startswith('! '):
            item['warn'].append(line[2:])
        elif sec['k'] == 'ex' and re.match(r'\d+: ', line):
            item['st'].append(line.split(': ', 1)[1])
        elif sec['k'] == 'cmp' and line.startswith('= '):
            item['eq'] = line[2:]
        elif sec['k'] == 'cmp' and line.startswith('- '):
            ref, text = [s.strip() for s in line[2:].split(' | ', 1)]
            item['rows'].append(qref(ref) + [text])
        elif line.startswith('- '):
            (item['it'] if sec['k'] == 'var' else sec['it']).append(line[2:])
        else:
            raise ValueError(f'{path.name} line {n}: {line[:40]}')
    return guides


def resolve(guides):
    """Fill the groups' "m:" rules: questions of the kind by key method, newest first, each taken once."""
    import trees as dt
    lab = dt.labels()
    by_id = {t['id']: t for t in dt.parse()}
    year = lambda q: -int(q.split('-')[1])
    for g in guides:
        groups = [v for s in g['secs'] if s['k'] == 'var' for v in s['items']]
        taken = {q[0] for v in groups for q in v['q']}
        members = sorted(dt.members(by_id[g['id']], lab), key=lambda q: (year(q), q)) if g['id'] in by_id else []
        # a question several rules match goes to the most specific one: the rule matching the fewest questions of
        # the kind (ties: the earlier group); "*" matches everything, so it comes last
        core = {q: {m['id'] for m in lab[q] if m['role'] == 'core'} for q in members}
        hit = lambda v, q: '*' in v['m'] or bool(core[q] & set(v['m']))
        size = {id(v): sum(hit(v, q) for q in members) for v in groups if v['m']}
        for q in members:
            cand = [v for v in groups if v['m'] and hit(v, q)]
            if q not in taken and cand:
                min(cand, key=lambda v: size[id(v)])['q'].append([q, ''])
                taken.add(q)
        for v in groups:
            v['drop'] = bool(v.pop('m')) and not v['q']
        for s in g['secs']:
            if s['k'] == 'var':
                s['items'] = [v for v in s['items'] if not v.pop('drop')]
    return guides


def export():
    """For build_viz.py: the guides by tree id."""
    return {g['id']: g for g in resolve(parse())}


def short(qid):
    return qid[6:]


def cmd_dump(tid, per=0, width=110):
    import trees as dt
    import methods as mt
    lab, tr = dt.labels(), dt.traces()
    t = next(x for x in dt.parse() if x['id'] == tid)
    qs = {q['id']: q for q in mt.questions()}
    clip = lambda s, n: ' '.join(s.split())[:n]
    rows = []
    for qid in dt.members(t, lab):
        core = [m['id'] for m in lab[qid] if m['role'] == 'core']
        own = sorted(m for m in core if dt.in_scope(m, t['scope']))
        rows.append((own, -qs[qid]['y'], qid, core))
    print(f"# {tid} {t['n']}: {len(rows)} questions")
    seen, more = {}, {}
    for own, _, qid, core in sorted(rows):
        key = ' '.join(own)
        seen[key] = seen.get(key, 0) + 1
        if int(per) and seen[key] > int(per):
            more.setdefault(key, []).append(short(qid))
            continue
        q = qs[qid]
        stem = re.sub(r'^[#\s（(]*\d+[)）.、]?\s*(（本题满分\d+分）)?', '', clip(q['stem'], 400))
        idea = tr[qid]['breakthrough']['idea'] if qid in tr else ''
        print(f"{short(qid)} [{q['ty']}] {' '.join(core)} | {stem[:int(width)]} ⇒ {clip(idea, 90)}")
    for key, ids in more.items():
        print(f"+ {key}: {' '.join(ids)}")


def cmd_show(*ids):
    import trees as dt
    import methods as mt
    tr = dt.traces()
    qs = {q['id']: q for q in mt.questions()}
    for i in ids:
        q = qs['math2-' + i]
        print(f"\n#### {i} [{q['ty']}]\n{' '.join(q['stem'].split())[:600]}")
        for n, desc, tex in q['steps']:
            print('  ', n, ' '.join((tex or desc).split())[:230])
        if q['id'] in tr:
            print('  突破口:', tr[q['id']]['breakthrough']['idea'][:200])


def cmd_check(only=None):
    import trees as dt
    lab = dt.labels()
    by_id = {t['id']: t for t in dt.parse()}
    for g in resolve(parse()):
        if only and g['id'] != only:
            continue
        listed = [q[0] for s in g['secs'] if s['k'] == 'var' for v in s['items'] for q in v['q']]
        refs = listed + [x['q'] for s in g['secs'] if s['k'] == 'ex' for x in s['items']] \
            + [r[0] for s in g['secs'] if s['k'] == 'cmp' for x in s['items'] for r in x['rows']] \
            + ['math2-' + m for m in re.findall(r'\[\[([\w-]+)', json.dumps(g, ensure_ascii=False))]
        print(f"{g['id']} {g['n']}: {len(g['sk'])} stages, {len(set(listed))} questions in "
              f"{sum(len(s['items']) for s in g['secs'] if s['k'] == 'var')} groups")
        print('  unknown ids:', sorted({q for q in refs if q not in lab}))
        members = set(dt.members(by_id[g['id']], lab)) if g['id'] in by_id else set()
        print('  in the tree but in no group:', sorted(members - set(listed)))
        print('  listed but not in the tree:', sorted(set(listed) - members))
        print('  examples with a wrong number of stages:',
              [x['q'] for s in g['secs'] if s['k'] == 'ex' for x in s['items'] if len(x['st']) != len(g['sk'])])


if __name__ == '__main__':
    cmd, *rest = sys.argv[1:] or ['check']
    {'check': cmd_check, 'dump': cmd_dump, 'show': cmd_show}[cmd](*rest)
