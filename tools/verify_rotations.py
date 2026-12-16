"""Verify the reviewed guide snapshots offline. Never retrieve or publish Wiki prose."""
from contextlib import closing
import json
import re
import sqlite3

from atlas import paired
from passages import STORE, digest
from signals import write
from wiki import LOCAL, ROOT, data, require

# Page ID -> revision, exact section number and raw SHA-256. Re-review on drift.
PINS = {
    23767: (2730045, {
        8: 'a1c471bf20465eed135cd3bef8c9220b69c5a72a23f70a74134d18a2080503be',
    }),
    180619: (2760468, {
        2: '6f44fe505f4beeafaeafb9751c516813edc380a66dfae0c8c195f3d4a10a6cfe',
        13: 'ffc2fb2ddd1c227ec79f2e19a0e19f88bf1d486ef78a5feea2632cdb95b45888',
    }),
    367832: (2654932, {
        1: 'f86cc5dc363e11db37db65907390b6587868841eba956d3e997ff14d4388c6e1',
        3: '58417930d0a4325fa2a6f23dd1c1f9a7839d7dd6f8f0103cffc307632bbdc2c2',
    }),
    534729: (2758682, {
        1: '9d2f86c0ecf34d20ea5c462fe5b03ee79514c6de93a52e9b7bd45cdb9ec25477',
        4: 'd6729d9ec7376c77050afb1e6d1a7db5270f15cb79a0a0d02cf05e40e58b66e9',
    }),
    1014641: (2759896, {
        2: 'bbaa065b8036fd205620ac82a76e479f74acecfddad6bdfdc317429cbc126b4a',
    }),
    1350899: (2758694, {
        1: '133a4f051ca799a20e1274fa2b9bcdace2e969419dde3e8dab1848ab08d35dd9',
        9: 'b7f18798947151edf980aab1d363bcbf579f72db5eab48c338974108242cc30e',
    }),
    1396009: (2657010, {
        0: '15ad27a22708d901a2f91bfb4eee35eeb0687089aa0b0cfbbc0af6b8c18c35d4',
    }),
    1421156: (2758698, {
        1: 'b098437395921378e70d57c21ff488bd19eda464c2ca39de1b8ac3ede7c92fa2',
        6: 'e7a34b11beb0e72fb66c6e8c9d5a821bcd43020cd56d91f5aaa591d81b6390c0',
    }),
}
PATCHES = {
    '42-0-0': 'd8349249e4c664a51c8ee9d24e02ef001c8a36e560da5fac9b11b0a7e7cc014e',
    '45-0-0': '140868e304060aeaf325731542c77bd8db15fd25939fb362c84f2081c0fa58ae',
}
ORE = '/Lotus/Types/Items/MiscItems/Cryotic'
MATRIX = ['AAAB', 'AABB', 'ABBC', 'BBCC']


def conduits(raw):
    """A single, literal table. Do not flatten away row or column identity."""
    require(raw.count('{|') == raw.count('|}') == 1 and
            not re.search(r'<!--|<nowiki|<pre\b', raw, re.I), 'Disruption: ambiguous table')
    body = raw.split('{|')[1].split('|}')[0].strip()
    rows = re.split(r'(?m)^\|-[ \t]*$', body)
    require(len(rows) == 6 and re.fullmatch(r'class="wikitable"(?: style="[^"\n]*")?', rows[0].strip()),
            'Disruption: structure')
    header = ['! Round', '1 conduit defended'] + [f'{i} conduits defended' for i in (2, 3, 4)]
    require([s.strip() for s in rows[1].split('!!')] == header, 'Disruption: columns')
    result = []
    for label, row in zip(('1', '2', '3', '4+'), rows[2:]):
        head, *lines = row.strip().splitlines()
        require(head.strip() == '! ' + label and all(line.startswith('|') for line in lines),
                'Disruption: round ' + label)
        cells = [v.strip() for line in lines for v in line[1:].split('||')]
        require(len(cells) == 4 and all(v in ('A', 'B', 'C') for v in cells), 'Disruption: cells')
        result.append(''.join(cells))
    return result


def validate(entries):
    def guide(pid):
        card = entries['guide-' + str(pid)]
        g = card['details']
        require(g['revision'] == PINS[pid][0] and card['summary'] == g['summary'], g['page'])
        return g
    require(guide(1421156)['matrix'] == MATRIX, 'Disruption: pool per round/conduit')
    for pid, step, unit in ((180619, 5, '分钟'), (23767, 3, '波'), (534729, 1, '台'), (367832, 1, '轮')):
        prefix = '第 ' if step == 1 else ''
        expected = [f'{prefix}{i * step} {unit}' for i in range(1, 5)]
        require(guide(pid)['matrix'] == expected, 'AABC ' + str(pid))
    require('matrix' not in guide(1350899) and '全部三份数据' in guide(1350899)['summary'], 'Spy: vaults')
    ore = entries['0c63ca0f8dc1f67e']
    require((ore['game'], ore['en'], ore['zh']) == (ORE, 'Cryotic', '永冻晶矿')
            and '100 个永冻晶矿' in ore['tip']['text'], 'Cryotic: identity and base yield')
    require('200 个永冻晶矿' in guide(534729)['note'] and '10 个反应物' in guide(534729)['note']
            and '10 个反应物' in guide(1014641)['summary'], 'Excavation: fissure conditions')
    require('20%' in guide(1396009)['summary'] and '4 个电池' in guide(1396009)['how'], 'Power Cell')
    require('插入控制台' in guide(180619)['how'] and '交给新生使' in entries['fornax-survival']['details']['how'],
            'Security Bypass: destination')


def inspect():
    book = json.loads((ROOT / 'v4/lookup.json').read_bytes())
    entries = book['entries']
    validate(entries)
    guides = json.loads((ROOT / 'v3/guides.json').read_bytes())
    for version, sha in PATCHES.items():
        require(data('patches.json')['notes'][version]['sha256'] == sha, version + ': review update')
    en, zh = next((e, z) for game, e, z in paired('ExportResources') if game == ORE)
    require((en['name'], zh['name']) == ('Cryotic', '永冻晶矿'), 'Cryotic: export')
    reviewed = []
    with closing(sqlite3.connect(STORE.as_uri() + '?mode=ro', uri=True)) as db:
        revision, = db.execute('select revision from source').fetchone()
        require(revision == data('archive.json')['revision'], 'archive revision')
        for pid, (rev, parts) in PINS.items():
            g = guides[str(pid)]
            require(entries['guide-' + str(pid)]['details'] == g, 'v3/v4: ' + g['page'])
            for part, sha in parts.items():
                rows = db.execute('select heading,signature,raw from section where id=? and rev=? and part=?',
                                  (pid, rev, part)).fetchall()
                require(len(rows) == 1, f'section {pid}/{part}')
                heading, signature, raw = rows[0]
                require(signature == sha == digest(raw), f'review {pid}/{heading}')
                if pid == 1421156 and part == 6:
                    require(conduits(raw) == g['matrix'], 'Disruption: source matrix')
                reviewed.append(dict(id=pid, revision=rev, part=part, heading=heading, sha256=sha))
    return dict(archive=revision, patches=PATCHES, ore=ORE, sections=reviewed, disruption=MATRIX)


if __name__ == '__main__':
    report = inspect()
    out = LOCAL / 'desk-review' / 'rotation-evidence.json'
    out.parent.mkdir(exist_ok=True)
    write(out, report)
    print(len(PINS), 'guides,', len(report['sections']), 'pinned sections,', len(PATCHES), 'patches')
