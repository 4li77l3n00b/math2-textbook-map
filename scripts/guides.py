#!/usr/bin/env python3
"""Solving skeletons: one page per kind of question, written by Claude in output/thinking/guides.txt.

  python3 scripts/guides.py check     parse; report unknown question ids, questions of the tree no group lists,
                                      examples whose stages do not match the skeleton

A guide belongs to the decision tree of the same id (trees.txt) and covers its questions:
  @ id | 名称                         then the lead paragraph
  # 骨架                              the stages:  "N 名称 | 问自己的问题", then "- 要点"
  # 变形 | 标题 | 说明                groups of questions by what the conclusion looks like:
                                      "## 长相 | 搭法", "q: 题号(问) …", "- 要点", "! 易错"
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


def parse(path=OUT / 'guides.txt'):
    guides, g, sec, item = [], None, None, None
    if not path.exists():
        return guides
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
                item = {'t': head, 'how': rest[0] if rest else '', 'q': [], 'it': [], 'warn': []}
            elif sec['k'] == 'ex':
                item = {'q': 'math2-' + head, 't': rest[0] if rest else '', 'st': []}
            else:
                item = {'t': head, 'rows': [], 'eq': ''}
            sec['items'].append(item)
        elif sec['k'] == 'var' and line.startswith('q: '):
            item['q'] += [qref(s) for s in line[3:].split()]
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
            raise ValueError(f'guides.txt line {n}: {line[:40]}')
    return guides


def export():
    """For build_viz.py: the guides by tree id."""
    return {g['id']: g for g in parse()}


def cmd_check():
    import trees as dt
    lab = dt.labels()
    by_id = {t['id']: t for t in dt.parse()}
    for g in parse():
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
    {'check': cmd_check}[(sys.argv[1:] or ['check'])[0]]()
