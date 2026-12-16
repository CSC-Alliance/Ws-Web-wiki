"""Compare old Railjack acquisition claims with the pinned PC drop table, locally."""
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal
import re
import sqlite3

from desk import INBOX, STORE
from passages import digest
from signals import write
from wiki import DB, LOCAL, data, require

# Literal names in the archived acquisition sections. No inferred elite aliases.
ENEMIES = {
    'Axio Crewships': 'Axio Crewship',
    'Axio Gox': 'Axio Gox',
    'Axio Weavers': 'Axio Weaver',
    'Elite Exo Gokstad Crewships': 'Elite Exo Gokstad Crewship',
    'Elite Exo Outriders': 'Elite Exo Outrider',
    'Elite Gyre Outriders': 'Elite Gyre Outrider',
    'Elite Kosma Outriders': 'Elite Kosma Outrider',
    'Elite Orm Weavers': 'Elite Orm Weaver',
    'Exo Gokstad Crewships': 'Exo Gokstad Crewship',
    'Exo Skold Crewships': 'Exo Skold Crewship',
    'Gyre Gokstad Crewships': 'Gyre Gokstad Crewship',
    'Kosma Gokstad Crewships': 'Kosma Gokstad Crewship',
    'Orm Crewships': 'Orm Crewship',
    'Orm Gox': 'Orm Gox',
    'Taro Crewships': 'Taro Crewship',
    'Taro Weavers': 'Taro Weaver',
    'Vorac Crewships': 'Vorac Crewship',
    'Vorac Gox': 'Vorac Gox',
    'Vorac Weavers': 'Vorac Weaver',
}
REGIONS = {'Earth Proxima': 'Earth', 'Venus Proxima': 'Venus', 'Neptune Proxima': 'Neptune',
           'Saturn Proxima': 'Saturn', 'Pluto Proxima': 'Pluto', 'Veil Proxima': 'Veil Proxima'}
EQUIPMENT = ('Engines', 'Reactor', 'Shield Array', 'Plating', 'Apoc', 'Carcinnox', 'Cryophon',
             'Glazio', 'Laith', 'Photor', 'Pulsar', 'Talyn', 'Vort')
ITEM = re.compile(r'(?:The )?(Lavan|Vidar|Zetki) (.+?) Mk (I{1,3}) (.+)\.')
DROP = re.compile(r'(.+?) \((\d+(?:\.\d+)?)%\)')
GATE = re.compile(r'Blueprint/Item Drop Chance: (\d+(?:\.\d+)?)%')
ROUTE = 'can be rewarded when completing missions in '
TIER = {'I': 'Mk I', 'II': 'Mk Ii', 'III': 'Mk Iii'}


def claims(title, text):
    match = ITEM.fullmatch(text)
    require(match and match[2] == title and title in EQUIPMENT, 'equipment identity')
    house, _, grade, rest = match.groups()
    regions, enemies = [], []
    if rest.startswith(ROUTE):
        missions, sep, rest = rest[len(ROUTE):].partition(', and can be dropped as wreckage by ')
        require(not sep or rest, 'empty list')
        regions = missions.split(' or ')
        require(all(r in REGIONS for r in regions), 'region')
    else:
        start, sep, rest = rest.partition(' as wreckage by ')
        require(start in ('is dropped', 'can be dropped') and sep and rest, 'source list')
    if rest:
        for entry in re.split(', | and ', rest):
            m = DROP.fullmatch(entry)
            require(m and m[1] in ENEMIES and Decimal(m[2]) <= 100, 'source or probability')
            enemies.append((ENEMIES[m[1]], m[2]))
    require(len(set(regions)) == len(regions) and len({s for s, _ in enemies}) == len(enemies), 'duplicates')
    return f'{house} {title} MK {grade}', regions, enemies


def classify(name, percent, records):
    """The product is only for checking old claims. Never sum levels or reward blocks."""
    selected = []
    for row in records:
        enemy = re.sub(r' \(Level \d+ - \d+\)$', '', row['origin'])
        if enemy != name:
            continue
        gate = GATE.fullmatch(row['gate'] or '')
        require(gate and 0 <= Decimal(gate[1]) <= 100 and 0 <= Decimal(row['percent']) <= 100, 'gate')
        product = Decimal(gate[1]) * Decimal(row['percent']) / 100
        selected.append(dict(**row, agrees=product == Decimal(percent)))
    n = sum(r['agrees'] for r in selected)
    state = ('missing' if not selected else 'different' if not n else
             'partial' if n < len(selected) else 'consistent')
    return dict(enemy=name, cited=percent, state=state, blocks=selected)


def inspect():
    out = []
    with closing(sqlite3.connect(INBOX.as_uri() + '?mode=ro', uri=True)) as desk, \
            closing(sqlite3.connect(STORE.as_uri() + '?mode=ro', uri=True)) as src, \
            closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as game:
        desk.row_factory = sqlite3.Row
        game.row_factory = sqlite3.Row
        drops_hash = data('sources.lock.json')['drops.html']['sha256']
        require(game.execute("select revision from sources where id='drops.html'").fetchone()[0] == drops_hash,
                'DE drop snapshot')
        rev, = src.execute('select revision from source').fetchone()
        require(rev == data('archive.json')['revision'], 'snapshot')
        table = defaultdict(list)
        for record in game.execute("""select * from rewards where section in
                    ('Blueprint/Item Drops by Source','Missions') order by block,pos"""):
            table[record['reward']].append(dict(record))
        terms = defaultdict(list)
        for row in game.execute('select id,en,zh from terms'):
            terms[row['en']].append(row)
        jobs = desk.execute("""select stamp, title, en, key, places from item where
                en like '%as wreckage by%' or en like '%can be rewarded when completing missions in %'
                order by stamp""")
        for stamp, title, en, key, places in jobs:
            name, regions, enemies = claims(title, en)
            require(places == 1 and len(terms[name]) == 1, name)
            term = terms[name][0]
            ctx = desk.execute('select * from context where key=?', (key,)).fetchall()
            require(len(ctx) == 1 and ctx[0]['title'] == title and ctx[0]['heading'] == 'Acquisition', name)
            c = ctx[0]
            raw, plain = src.execute('select raw,plain from section where id=? and rev=? and part=?',
                                     (c['id'],c['rev'],c['part'])).fetchone()
            require(digest(raw) == c['signature'] and plain.count(en) == 1, name)
            base, grade = name.rsplit(' MK ', 1)
            pool = table[base + ' ' + TIER[grade]]
            require(pool, 'DE reward identity ' + name)
            drops = [r for r in pool if r['section'] == 'Blueprint/Item Drops by Source']
            nodes = [r for r in pool if r['section'] == 'Missions' and r['origin'].endswith(' (Skirmish)')]
            checked = [classify(s, p, drops) for s, p in enemies]
            missions = {r: [m for m in nodes if m['origin'].partition('/')[0] == REGIONS[r]] for r in regions}
            out.append(dict(game=term['id'], en=name, zh=term['zh'], stamp=stamp, missions=missions,
                            page=c['id'], revision=c['rev'], part=c['part'], line=c['line'],
                            sha256=c['signature'], comparisons=checked, allRecords=pool))
    require(len({e['game'] for e in out}) == len(out) == 117, 'scope changed')
    stats = Counter(m['state'] for e in out for m in e['comparisons'])
    regions = [bool(matches) for e in out for matches in e['missions'].values()]
    return dict(archive=rev, date=data('baseline.json')['de_date'], dropsHash=drops_hash, counts=dict(stats),
                regions=len(regions), matchedRegions=sum(regions), items=out)


if __name__ == '__main__':
    report = inspect()
    output = LOCAL/'desk-review'/'wreckage.json'
    output.parent.mkdir(exist_ok=True)
    write(output, report)
    print(len(report['items']), report['counts'], report['matchedRegions'], '/', report['regions'])
