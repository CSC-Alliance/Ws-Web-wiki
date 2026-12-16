"""Local, read-only comparisons. Neither a translation approval nor a release gate."""
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal
import json
import re
import sqlite3

from archive import INDEX
from atlas import digest, paired
from companion import LOCK, load_module
from modifiers import compare
from passages import STORE
from signals import write
from wiki import LOCAL, data, require


# Only compare a literal, single percentage column. Parallel variants must
# carry explicit captions. Never choose one by position, max rank or name prefix.
PCT = r'[+-]?[0-9]+(?:\.[0-9]+)?%'
CELL = re.compile(r'\|\s*([0-9]+)\s*\|\|\s*(' + PCT + r')\s*\|\|\s*([0-9]+)\s*')
MODIFIER = re.compile('(' + PCT + r')\s+(?:<DT_[A-Z_]+_COLOR>)?([^0-9%<>{}\r\n]+)')


def literal_table(raw, flawed=False):
    tables = re.findall(r'\{\|((?:(?!\{\||\|\}).)*)\|\}', raw, re.S)
    if len(tables) != raw.count('{|') or len(tables) != raw.count('|}') or not tables:
        return None
    if re.search(r'<!--|<nowiki|<pre\b|<ref\b', raw, re.I):
        return None
    wanted = '[[Flawed Mods|Flawed]]' if flawed else 'Normal'
    selected = []
    for table in tables:
        captions = re.findall(r'(?m)^\|\+([^\n]*)', table)
        if (len(tables) == 1 and not captions and not flawed) or (
                len(captions) == 1 and captions[0].strip() == wanted):
            selected.append(re.sub(r'(?m)^\|\+[^\n]*', '', table))
    if len(selected) != 1:
        return None
    table = selected[0]
    parts = re.split(r'(?m)^\|-[ \t]*\r?$', table)
    # The first row separator before the header is optional in MediaWiki.
    if '\n!' in parts[0]:
        start, header = parts[0].split('\n!', 1)
        parts[:1] = [start, '!' + header]
    if len(parts) < 3 or not re.fullmatch(r'\s*class="emodtable"\s*', parts[0]):
        return None
    heads = [line.strip() for line in parts[1].strip().splitlines()]
    if len(heads) != 3 or not all(h.startswith('!') and '!!' not in h for h in heads):
        return None
    if not re.fullmatch(r'!\s*(?:Rank|\[\[Mods?#Mod Rank\|Rank\]\])', heads[0]):
        return None
    if not re.fullmatch(r'!\s*(?:Cost|\[\[Mods?#(?:Attributes|Mod Power Cost)\|Cost\]\])', heads[2]):
        return None
    if not re.fullmatch(r'!\s*(?:[^|!<>{}\[\]]+|\[\[[\w \-]+\]\]|\{\{D\|[A-Za-z]+\}\} Damage)', heads[1]):
        return None
    if not parts[-1].strip():
        parts.pop()
    rows = []
    for body in parts[2:]:
        if '\n' in body.strip():
            return None
        m = CELL.fullmatch(body.strip())
        if not m or int(m[1]) != len(rows):
            return None
        rows.append([m[1], m[2], int(m[3])])
    return (heads[1][1:].strip(), rows) if rows else None


def compare_table(raw, en, zh, flawed=False):
    table = literal_table(raw, flawed)
    if not table:
        return dict(status='complex-or-no-table')
    header, rows = table
    evidence = dict(header=header, rows=len(rows))
    if len(rows) != en['fusionLimit'] + 1 or len(rows) != zh['fusionLimit'] + 1:
        return dict(evidence, status='rank-count')
    values, labels, differences = [], set(), []
    for index, (_, old_pct, cost) in enumerate(rows):
        pair = []
        for lang in (en, zh):
            levels = lang.get('levelStats', [])
            if len(levels) != len(rows) or len(levels[index]['stats']) != 1:
                return dict(evidence, status='non-scalar-export')
            stat = MODIFIER.fullmatch(levels[index]['stats'][0].strip())
            if not stat:
                return dict(evidence, status='non-scalar-export')
            pair.append(stat.groups())
        labels.add(tuple(s[1] for s in pair))
        amounts = [old_pct, pair[0][0], pair[1][0]]
        costs = [cost, en['baseDrain'] + index, zh['baseDrain'] + index]
        values.append(amounts)
        if len({Decimal(v[:-1]) for v in amounts}) != 1 or len(set(costs)) != 1:
            differences.append(dict(rank=index, percent=amounts, drain=costs))
    # Even exact number matches do not verify a generic "Effect" column's meaning.
    if len(labels) != 1:
        return dict(evidence, status='varying-label')
    return dict(evidence, status='different' if differences else 'numeric-match',
                deLabels=next(iter(labels)), differences=differences, amounts=values)


def review_module(name, mod, exports, multiplicity, stats):
    key = mod.get('InternalName')
    item = dict(name=name, game=key)
    if not key or key not in exports:
        return dict(item, status='no-exact-id')
    en, zh = exports[key]
    item['zh'] = zh['name']
    link = mod.get('Link')
    flawed = mod.get('IsFlawed') is True
    if (multiplicity[key] != 1 or link != en['name'] or mod.get('Name') != name
            or (not flawed and name != link)):
        return dict(item, status='variant-or-alias')
    item.update(flawed=flawed, title=link)
    old = [mod.get('MaxRank'), mod.get('BaseDrain')]
    current = [en['fusionLimit'], en['baseDrain']]
    if old != current:
        item['metadataDifference'] = dict(module=old, export=current)
    if len(stats.get(link, [])) != 1:
        return dict(item, status='missing-or-multiple-sections')
    pid, rev, part, signature, raw = stats[link][0]
    require(digest(raw.encode()) == signature, 'section hash')
    item.update(page=pid, revision=rev, part=part, signature=signature)
    return dict(item, **compare_table(raw, en, zh, flawed))


def inspect_levels(exports):
    counts = Counter(ids=len(exports))
    alerts = []
    for key, (en, zh) in exports.items():
        left, right = en.get('levelStats', []), zh.get('levelStats', [])
        require((en['fusionLimit'], en['baseDrain']) == (zh['fusionLimit'], zh['baseDrain']), key)
        require(len(left) == len(right) and (not left or len(left) == en['fusionLimit'] + 1), key)
        if not left:
            counts['noLevels'] += 1
        for rank, (a, b) in enumerate(zip(left, right, strict=True)):
            counts['levels'] += 1
            for i, (x, y) in enumerate(zip(a['stats'], b['stats'], strict=True)):
                counts['fields'] += 1
                issue = compare(x, y)
                if issue:
                    counts[issue.code] += 1
                    alerts.append(dict(game=key, name=en['name'], zh=zh['name'], rank=rank, field=i,
                                       code=issue.code, enHash=digest(x.encode()), zhHash=digest(y.encode())))
    return counts, alerts


def inspect():
    lock = data('sources.lock.json')
    inputs = {f'ExportUpgrades_{lang}.json': lock[f'ExportUpgrades_{lang}.json']['sha256'] for lang in ('en', 'zh')}
    for name, expected in inputs.items():
        require(digest((LOCAL / name).read_bytes()) == expected, name)
    exports = {key: (en, zh) for key, en, zh in paired('ExportUpgrades')}
    module = load_module('Mods-data')['Mods']
    shared = Counter(v.get('InternalName') for v in module.values())
    counts, alerts = inspect_levels(exports)
    stats = defaultdict(list)
    archive = data('archive.json')['revision']
    with closing(sqlite3.connect(STORE.as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('attach ? as a', (INDEX.as_uri() + '?mode=ro',))
        require(db.execute('select revision from source').fetchone() ==
                db.execute('select revision from a.snapshot').fetchone() == (archive,), 'snapshot')
        for title, *section in db.execute("""select y.title,x.id,x.rev,x.part,x.signature,x.raw
                from section x join a.pages y using(id,rev)
                where y.ns=0 and x.heading='Stats' and y.title in (select value from json_each(?))
                order by y.title,x.id,x.part""", (json.dumps([m.get('Link') for m in module.values()]),)):
            stats[title].append(section)
    tables = [review_module(name, module[name], exports, shared, stats) for name in sorted(module)]
    counts['moduleMetadataDifferences'] = sum('metadataDifference' in row for row in tables)
    return dict(inputs=inputs, archive=archive, module=LOCK['revision'], source=LOCK['selected']['Mods-data'],
                totals=counts, alerts=alerts, moduleTotals=Counter(row['status'] for row in tables),
                order=['historical', 'export-en', 'export-zh'], tables=tables)


if __name__ == '__main__':
    report = inspect()
    folder = LOCAL / 'desk-review'
    folder.mkdir(exist_ok=True)
    write(folder / 'mod-evidence.json', report)
    print(report['totals'], report['moduleTotals'])
