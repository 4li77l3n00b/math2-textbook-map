#!/usr/bin/env python3
"""Solving skeletons: one page per question type, written by Claude in output/thinking/guides/<type id>.txt.

  python3 scripts/guides.py check [ID]          parse; report groups of the type no section covers, unknown ids,
                                                examples outside the type, examples whose stages do not match
  python3 scripts/guides.py dump TYPE [N] [W]   the questions of the type, group by group, one per line (part, key
                                                methods, stem cut to W chars, breakthrough); with N, at most N per group
  python3 scripts/guides.py show ID ...         a question in full: stem, steps, breakthrough
  python3 scripts/guides.py pack TYPE           everything a reviewer of the page needs, to stdout: the type's entry in
                                                the type table, the page, and every question of the type in full

The types and their groups are output/thinking/types.txt; which question belongs to which group is
output/thinking/qtypes/assign.json (scripts/qtypes.py). A page covers the groups of its type:
  @ id | 名称                         then the lead paragraph
  # 骨架                              the stages:  "N 名称 | 问自己的问题", then "- 要点"
  # 变形 | 标题 | 说明                sections of the page, one per group (or a few groups together):
                                      "## 长相 | 搭法", "g: 组id …" (its questions come from the assignment),
                                      "- 要点", "! 易错". On the page of the type "choice" a section is filled with
                                      "j: 题型id …" instead: the judge-a-statement questions of those types ("j: *"
                                      for the rest)
  # 例题 | 标题                       "## 题号 | 看点", then "N: 这一阶段在这道题里是什么" for every stage
  # 对比 | 标题                       "## 标题", "- 题号(问) | 说明", "= 区别"
  # 注 | 标题                         "- 要点"
Lines starting with // are comments. Question ids are written without the math2- prefix; [[题号]] in running text
becomes a link in the viz. The 变形 sections, in file order, are also the practice order of the type in 思路训练.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import qtypes as qt  # noqa: E402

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
                item = {'t': head, 'how': rest[0] if rest else '', 'g': [], 'j': [], 'q': [], 'it': [], 'warn': []}
            elif sec['k'] == 'ex':
                item = {'q': 'math2-' + head, 't': rest[0] if rest else '', 'st': []}
            else:
                item = {'t': head, 'rows': [], 'eq': ''}
            sec['items'].append(item)
        elif sec['k'] == 'var' and line.startswith(('g: ', 'j: ')):
            item[line[0]] += line[3:].split()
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


def sections(g):
    return [v for s in g['secs'] if s['k'] == 'var' for v in s['items']]


def resolve(guides):
    """Fill the sections' questions [[question id, part]] from the assignment: the groups named by "g:", homes first,
    newest first; on the "choice" page the judge questions of the types named by "j:", each once."""
    asg = qt.assignments()
    gt = qt.group_type()
    year = lambda i: (-int(i.split('-')[1]), i)
    judge = sorted((i for i, r in asg.items() if r['judge']), key=year)
    for g in guides:
        seen = set()
        for v in sections(g):
            for gid in v['g']:
                v['q'] += [[i, p and f'（{p}）'] for i, p in qt.members(gid, asg) if i not in seen and not seen.add(i)]
            for i in judge:
                if v['j'] and i not in seen and ('*' in v['j'] or gt.get(asg[i]['home']) in v['j']):
                    v['q'].append([i, ''])
                    seen.add(i)
    return guides


def export():
    """For build_viz.py: the pages by type id."""
    return {g['id']: g for g in resolve(parse())}


def type_members(tid, asg=None):
    """The question ids a page may draw on: the type's homes and parts; for "choice", the judge questions."""
    asg = asg or qt.assignments()
    return [i for i, r in asg.items() if r['judge']] if tid == 'choice' else [i for i, _ in qt.members(tid, asg)]


def short(qid):
    return qid[6:]


def cmd_dump(tid, per=0, width=110):
    import trees as dt
    lab, tr, asg = dt.labels(), dt.traces(), qt.assignments()
    qs = {q['id']: q for q in qt.questions()}
    clip = lambda s, n: ' '.join(s.split())[:n]
    t = next(x for x in qt.table() if x['id'] == tid)
    print(f"# {tid} {t['n']}（{t['ask']}）: {len(type_members(tid, asg))} questions")
    for grp in t['groups']:
        mem = qt.members(grp['id'], asg)
        print(f"\n## {grp['id']} {grp['n']} [{len(mem)}] — {grp['crit']}")
        for k, (qid, part) in enumerate(mem):
            if int(per) and k >= int(per):
                print('+ ' + ' '.join(short(i) + (f'({p})' if p else '') for i, p in mem[k:]))
                break
            q = qs[qid]
            core = ' '.join(m['id'] for m in lab.get(qid, []) if m['role'] == 'core')
            stem = re.sub(r'^[#\s（(]*\d+[)）.、]?\s*(（本题满分\d+分）)?', '', clip(q['stem'], 500))
            idea = tr[qid]['breakthrough']['idea'] if qid in tr else ''
            print(f"{short(qid)}{'(' + part + ')' if part else ''} [{q['ty']}] {core} | {stem[:int(width)]} ⇒ {clip(idea, 90)}")


def cmd_show(*ids):
    import trees as dt
    tr = dt.traces()
    qs = {q['id']: q for q in qt.questions()}
    for i in ids:
        q = qs['math2-' + i]
        print(f"\n#### {i} [{q['ty']}]\n{' '.join(q['stem'].split())[:600]}")
        for n, desc, tex in q['steps']:
            print('  ', n, ' '.join((tex or desc).split())[:230])
        if q['id'] in tr:
            print('  突破口:', tr[q['id']]['breakthrough']['idea'][:200])


def cmd_pack(tid):
    import trees as dt
    lab, asg = dt.labels(), qt.assignments()
    qs = {q['id']: q for q in qt.questions()}
    t = next(x for x in qt.table() if x['id'] == tid)
    print(f"===== 题型 {tid}：{t['n']}（{t['ask']}）=====")
    for grp in t['groups']:
        print(f"  {grp['id']} | {grp['n']} | {grp['crit']}")
    page = OUT / 'guides' / f'{tid}.txt'
    print(f'\n===== 骨架页 {page} =====\n' + (page.read_text(encoding='utf-8') if page.exists() else '（还没有）'))
    g = next((x for x in resolve(parse()) if x['id'] == tid), None)
    print('\n===== 这一类的全部题目（按页面上的组） =====')
    done = set()
    for v in sections(g) if g else []:
        print(f"\n######## 组：{v['t']}（{' '.join(v['g'] + v['j'])}）共 {len(v['q'])} 题")
        for qid, part in v['q']:
            done.add(qid)
            r = asg[qid]
            print(f"\n{qt.text(qs[qid], lab)}\n归类：home={r['home']}" + (f" hp={r['hp']} parts={json.dumps(r['parts'], ensure_ascii=False)}" if r['parts'] else '')
                  + (f"（本页收的是 {part}）" if part else '') + (' judge' if r['judge'] else '') + (f" note={r['note']}" if r['note'] else ''))
    rest = [i for i in type_members(tid, asg) if i not in done]
    if rest:
        print('\n######## 属于这一类但页面上没有收的题：' + ' '.join(short(i) for i in rest))


def cmd_check(only=None):
    asg = qt.assignments()
    types = {t['id']: t for t in qt.table()}
    pages = resolve(parse())
    ok = True
    for g in pages:
        if only and g['id'] != only:
            continue
        t = types.get(g['id'])
        secs = sections(g)
        listed = [q[0] for v in secs for q in v['q']]
        named = [gid for v in secs for gid in v['g']]
        own = [x['id'] for x in t['groups']] if t else []
        mem = set(type_members(g['id'], asg))
        ex = [x for s in g['secs'] if s['k'] == 'ex' for x in s['items']]
        refs = [x['q'] for x in ex] + [r[0] for s in g['secs'] if s['k'] == 'cmp' for x in s['items'] for r in x['rows']] \
            + ['math2-' + m for m in re.findall(r'\[\[([\w-]+)', json.dumps(g, ensure_ascii=False))]
        bad = {
            'not a type': [] if t else [g['id']],
            'groups no section covers': [x for x in own if x not in named],
            'groups named twice or not of this type': sorted({x for x in named if named.count(x) > 1 or x not in own}),
            'sections without questions': [v['t'] for v in secs if not v['q']],
            'questions of the type on no section': sorted(short(i) for i in mem - set(listed)),
            'unknown question ids': sorted({short(i) for i in refs if i not in asg}),
            'examples outside the type': [short(x['q']) for x in ex if x['q'] in asg and x['q'] not in mem],
            'examples with a wrong number of stages': [short(x['q']) for x in ex if len(x['st']) != len(g['sk'])],
        }
        print(f"{g['id']} {g['n']}: {len(g['sk'])} stages, {len(set(listed))} questions in {len(secs)} sections, {len(ex)} examples")
        for k, v in bad.items():
            if v:
                ok = False
                print(f'  {k}: {v}')
    if not only:
        missing = [i for i in types if i not in {g['id'] for g in pages}]
        if missing:
            ok = False
            print('types without a page:', missing)
    return ok


if __name__ == '__main__':
    cmd, *rest = sys.argv[1:] or ['check']
    {'check': cmd_check, 'dump': cmd_dump, 'show': cmd_show, 'pack': cmd_pack}[cmd](*rest)
