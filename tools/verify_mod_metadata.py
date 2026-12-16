"""Local rank/cost audit. A name, even with matching numbers, never selects an ID."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
import re
import sqlite3

from atlas import digest, paired
from collect import BASE, LOCAL, ROOT, WFCD
from directory import objects
from passages import STORE
from signals import read, write
from verify_mods import inspect
from wiki import require

FOLDER = LOCAL / 'desk-review'
SAMPLE = FOLDER / 'wfcd-mods-f74c0f9d.json'
SHA256 = 'e203cedf4838c349f97f45ef50e52d9513f2aa3c85fc9ddf0c618d5721689031'
LABELS = {'Normal': 'normal', 'Flawed': 'flawed', '[[Flawed Mods|Flawed]]': 'flawed'}
RANK = re.compile(r'!\s*(?:Rank|\[\[Mods?#(?:Attributes|Mod Rank)\|Rank\]\])')
COST = re.compile(r'!\s*(?:Cost|\[\[Mods?#(?:Attributes|Mod Power Cost)\|Cost\]\])')


def parse_costs(table, parent):
    """Read a literal Rank ... Cost table without assigning meaning to the middle columns."""
    lines = [s.strip() for s in table.strip().splitlines()]
    if not lines or lines.pop(0) != 'class="emodtable"':
        return
    label = parent
    if lines and lines[0].startswith('|+'):
        caption = lines.pop(0)[2:].strip()
        if caption:
            if caption not in LABELS or parent and LABELS[caption] != parent:
                return
            label = LABELS[caption]
    if lines and lines[0] == '|-':
        lines.pop(0)
    heads = []
    while lines and lines[0].startswith('!'):
        heads.append(lines.pop(0))
    if not (3 <= len(heads) <= 4 and RANK.fullmatch(heads[0]) and COST.fullmatch(heads[-1])):
        return
    if any(not re.fullmatch(r'![^|!<>{}\n]+', h.replace('{{D|Impact}}', 'Impact')) or
           COST.fullmatch(h) or RANK.fullmatch(h) for h in heads[1:-1]):
        return
    costs = []
    while lines:
        if lines.pop(0) != '|-' or not lines:
            return
        row = lines.pop(0)
        if not row.startswith('|'):
            return
        cells = [s.strip() for s in row[1:].split('||')]
        if (len(cells) != len(heads) or cells[0] != str(len(costs)) or
                not re.fullmatch(r'[0-9]+', cells[-1]) or
                any(not re.fullmatch(r'(?:[+-]?[0-9]+(?:\.[0-9]+)?(?: ?[%ms])?|x[0-9]+(?:\.[0-9]+)?)', s) for s in cells[1:-1])):
            return
        costs.append(int(cells[-1]))
    if costs:
        return dict(label=label or 'unlabelled', costs=costs)


def observe(raw, parent=''):
    blocks = re.findall(r'\{\|((?:(?!\{\||\|\}).)*)\|\}', raw, re.S)
    if (len(blocks) != raw.count('{|') or len(blocks) != raw.count('|}') or
            re.search(r'<!--|<nowiki|<pre\b|<ref\b', raw, re.I)):
        return []
    found = []
    for i, block in enumerate(blocks):
        result = parse_costs(block, parent)
        if result:
            found.append(dict(result, table=i))
        elif re.search(r'(?m)^!.*(?:Rank|Cost)', block):
            captions = re.findall(r'(?m)^\s*\|\+([^\n]*)', block)
            context = LABELS.get(captions[0].strip(), '') if len(captions) == 1 else ''
            if parent:
                context = parent if not captions or context == parent else ''
            found.append(dict(table=i, label='unparsed', context=context))
    return found


def history(db, row):
    key = (row['page'], row['revision'])
    sections = db.execute("""select part,depth,heading,signature,raw from section
          where id=? and rev=? and part>=? order by part""", (*key, row['part']))
    part, depth, heading, signature, raw = next(sections)
    require(part == row['part'] and signature == row['signature'] and heading == 'Stats', key)
    records = [(part, '', signature, raw)]
    for index, level, name, sig, content in sections:
        if level <= depth:
            break
        if level == depth + 1 and name in LABELS:
            records.append((index, LABELS[name], sig, content))
    output = []
    for index, label, sig, content in records:
        require(digest(content.encode()) == sig, key)
        for item in observe(content, label):
            output.append(dict(item, part=index, signature=sig))
    return output


def assess(tables, flawed, pair):
    wanted = 'flawed' if flawed else 'normal'
    candidates = [t for t in tables if t['label'] == wanted]
    if not candidates and not flawed:
        candidates = [t for t in tables if t['label'] == 'unlabelled']
    if any(t['label'] == 'unparsed' and t['context'] in ('', wanted) for t in tables):
        return 'unparsed' if not candidates else 'ambiguous'
    if len(candidates) != 1:
        return 'ambiguous' if candidates else 'no-literal-costs'
    table = candidates[0]
    rank, base = pair
    match = table['costs'] == list(range(base, base + rank + 1))
    return table['label'] + ('-consistent' if match else '-different')


def unique(rows, field):
    index = {}
    for row in rows:
        key = row[field]
        require(key and key not in index, 'missing or duplicate ID ' + str(key))
        index[key] = row
    return index


def metadata(row):
    values = [row['fusionLimit'], row['baseDrain']]
    require(all(type(v) is int for v in values), row.get('uniqueName'))
    return values


def compare_levels(en, wf):
    """Preserve order, punctuation, words and signs. Normalize only WFCD line breaks."""
    left = en.get('levelStats', [])
    right = wf.get('levelStats', [])
    if left == right:
        return 'identical' if left else 'no-levels'
    def lines(levels):
        return [dict(level, stats=[s.replace('\r\n', '\n').replace('\\n', '\n')
                                  for s in level['stats']]) for level in levels]
    return 'line-breaks' if lines(left) == lines(right) else 'different'


def check_card(key, en, zh, card, lookup):
    ident = digest(key.encode())[:16]
    require(card['id'] == ident and card['game'] == lookup['game'] == key, key)
    require(lookup['id'] == card.get('editorial', ident) and lookup['path'] == '#entry/' + lookup['id'], key)
    require(card['kind'] == lookup['type'] == 'Mod' and card['facts'] == lookup['attributes'], key)
    require(card['en'] == lookup['en'] == en['name'] and card['zh'] == lookup['zh'] == zh['name'], key)
    attrs = card['facts']
    require(type(attrs['maxRank']) is int and attrs['maxRank'] == en['fusionLimit'], key)
    if 'baseDrain' not in attrs:
        return 'rank-only'
    require(type(attrs['baseDrain']) is int and attrs['baseDrain'] == en['baseDrain'], key)
    return 'both'


def audit(fetch=False):
    raw = read(BASE + 'Mods.json') if fetch else SAMPLE.read_bytes()
    require(digest(raw) == SHA256, 'WFCD Mods.json hash')
    wf = unique(json.loads(raw), 'uniqueName')
    if fetch and not SAMPLE.exists():
        FOLDER.mkdir(parents=True, exist_ok=True)
        with SAMPLE.open('xb') as file:
            file.write(raw)
    prior = inspect()
    exports = {k: (en, zh) for k, en, zh in paired('ExportUpgrades')}
    v2 = unique((c for c in objects() if c['source'] == 'ExportUpgrades'), 'game')
    manifest = json.loads((ROOT / 'v4/manifest.json').read_bytes())
    lookup = (ROOT / 'v4/lookup.json').read_bytes()
    require(digest(lookup) == manifest['sha256'] and len(lookup) == manifest['bytes'], 'v4 hash')
    bundle = json.loads(lookup)
    require(all(i == c['id'] for i, c in bundle['entries'].items()), 'lookup identity')
    v4 = unique((c for c in bundle['entries'].values() if c.get('source') == 'ExportUpgrades'), 'game')
    require(v2.keys() == v4.keys() and v2.keys() <= exports.keys(), 'published ID drift')
    group, coverage, labels, parallel = defaultdict(list), Counter(), Counter(), []
    levels, level_issues = Counter(), []
    for key, (en, zh) in exports.items():
        group[en['name']].append(key)
        pair = metadata(en)
        require(pair == metadata(zh), key)
        if key not in wf or metadata(wf[key]) != pair:
            parallel.append(key)
        elif wf[key]['name'] != en['name']:
            labels['case' if wf[key]['name'].casefold() == en['name'].casefold() else 'other'] += 1
        if key in wf:
            comparison = compare_levels(en, wf[key])
            levels[comparison] += 1
            if comparison == 'different' or en.get('compatName') != wf[key].get('compatName'):
                level_issues.append(key)
        if key not in v2:
            if en.get('codexSecret') or zh.get('codexSecret'):
                coverage['not-published-secret'] += 1
            elif not en['name'] or not zh['name']:
                coverage['not-published-no-name'] += 1
            else:
                coverage['not-published-other'] += 1
        else:
            coverage[check_card(key, en, zh, v2[key], v4[key])] += 1
    changes = []
    with closing(sqlite3.connect(STORE.as_uri() + '?mode=ro', uri=True)) as db:
        for row in prior['tables']:
            if 'metadataDifference' not in row:
                continue
            key = row['game']
            old = row['metadataDifference']['module']
            en, zh = exports[key]
            pair = metadata(en)
            require(pair == row['metadataDifference']['export'], key)
            siblings = {k: metadata(exports[k][0]) for k in group[en['name']] if k != key}
            tables = history(db, row) if 'page' in row else []
            changes.append(dict(game=key, name=row['name'], zh=zh['name'], module=old, export=pair,
                wfcd=metadata(wf[key]) if key in wf else None,
                fields=[s for i, s in enumerate(('maxRank', 'baseDrain')) if old[i] != pair[i]],
                sameName=siblings, sameNumbers=[k for k, value in siblings.items() if value == old],
                card=v4.get(key, {}).get('id'), attributes=v4.get(key, {}).get('attributes'),
                page=row.get('page'), revision=row.get('revision'), part=row.get('part'),
                signature=row.get('signature'), tables=tables, history=assess(tables, row['flawed'], pair)))
    totals = dict(levelStats=levels, levelIssues=len(level_issues), wfcd=len(wf), de=len(exports), parallelIssues=len(parallel), labels=labels, cards=coverage,
                  differences=len(changes), history=Counter(r['history'] for r in changes),
                  fields=Counter(f for r in changes for f in r['fields']),
                  homonyms=sum(bool(r['sameName']) for r in changes),
                  siblingTuple=sum(bool(r['sameNumbers']) for r in changes))
    sources = {k: prior[k] for k in ('inputs', 'archive', 'module', 'source')}
    sources.update(wfcd=WFCD, file=BASE + 'Mods.json', sha256=SHA256, version=manifest['version'])
    return dict(totals=totals, sources=sources, parallelIssues=parallel, levelIssues=level_issues,
                order=['maxRank', 'baseDrain'], differences=changes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fetch', action='store_true', help='read the pinned Mods.json from WFCD')
    report = audit(parser.parse_args().fetch)
    write(FOLDER / 'mod-metadata.json', report)
    print(json.dumps(report['totals'], ensure_ascii=False))
    require(not report['parallelIssues'] and not report['levelIssues'], 'WFCD input drift')
