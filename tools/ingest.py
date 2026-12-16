"""All raw inputs stay in a local database. Exact IDs only."""
from collections import Counter, defaultdict
import html
import json
import re
from decimal import Decimal
from collect import LOCAL, ROOT, digest


def raw(name):
    return (LOCAL/name).read_bytes()


def read(name):
    return json.loads(raw(name), strict=False)


def verify(db):
    lock = json.loads((ROOT/'data/sources.lock.json').read_bytes())
    for name, spec in lock.items():
        if digest(raw(name)) != spec['sha256']:
            raise ValueError('hash mismatch: '+name)
        db.execute("INSERT INTO sources VALUES (?,?,?,?)",
                   (name,spec['url'],spec['sha256'],'local input only'))
    return lock


def names(path):
    for category, records in read(path).items():
        if not isinstance(records, list):
            continue
        for row in records:
            yield category, row.get('uniqueName'), row.get('name'), row
            for a in row.get('abilities', []):
                yield 'Ability',a.get('abilityUniqueName'),a.get('abilityName'),a
            if category == 'ExportAbilities':
                yield 'Ability',row.get('abilityUniqueName'),row.get('abilityName'),row


def clean(name):
    return ' '.join(re.sub(r'<[A-Za-z_0-9]+>', '', name or '').strip('\ufeff').split())


def terms(db, lock):
    loc = read('wfcd.json')
    # Abilities live under multiple frames, including Prime variants. Require a single exact label.
    ability_names = defaultdict(set)
    for parent in loc.values():
        for skill in parent.get('abilities',[]):
            game = skill.get('abilityUniqueName')
            name = clean(skill.get('abilityName'))
            if game and name:
                ability_names[game].add(name)
    wf_names = defaultdict(set)
    for f in ('frames.json','weapons.json'):
        for row in read(f):
            wf_names[row['uniqueName']].add(row['name'])
    groups = defaultdict(lambda: defaultdict(set))
    paths = defaultdict(set)
    reviewed = []
    for f in sorted(lock):
        if not f.endswith('_en.json'):
            continue
        twin = f.replace('_en.', '_zh.')
        for path, lang in [(f,'en'),(twin,'zh')]:
            for category, key, label, row in names(path):
                if category == 'ExportRecipes' and lang == 'en':
                    db.execute("INSERT INTO recipes VALUES (?,?,?)",
                               (key,row['resultType'],json.dumps(row['ingredients'],sort_keys=True)))
                if not key or not clean(label):
                    continue
                groups[key][lang].add(clean(label))
                paths[key].add((category,f))
    for key, language in sorted(groups.items()):
        if any(len(language[lang]) != 1 for lang in ('en','zh')):
            reviewed.append((key,'missing or ambiguous DE identity',
                             json.dumps({l:sorted(v) for l,v in language.items()},ensure_ascii=False)))
            continue
        en,zh = [next(iter(language[l])) for l in ('en','zh')]
        wf = clean(loc.get(key,{}).get('name'))
        if key in ability_names and any(cat=='Ability' for cat,_ in paths[key]):
            names_for_id=ability_names[key] | ({wf} if wf else set())
            if len(names_for_id)!=1:
                raise ValueError('conflicting WFCD ability names '+key)
            wf=next(iter(names_for_id))
        status = ('no-reference' if not wf else 'same' if wf == zh else 'different')
        if wf and zh.endswith(' '+wf):
            status = 'short-label'
        elif wf and wf != zh:
            reviewed.append((key,'WFCD vs DE',wf+' <> '+zh))
        if key in wf_names and en not in wf_names[key]:
            reviewed.append((key,'EN variant',str(sorted(wf_names[key]))+' <> '+en))
        db.execute("INSERT INTO terms VALUES (?,?,?,?,?,?,?)",
                   (key,en,zh,','.join(sorted({x for x,_ in paths[key]})),
                    json.dumps(sorted({y for _,y in paths[key]})),status,wf or None))
    db.executemany("INSERT INTO review VALUES (?,?,?)",reviewed)


def chance(raw):
    v = re.search(r'(\d+(?:\.\d+)?)%\)?$',raw.strip())
    if not v or not 0 <= Decimal(v[1]) <= 100:
        raise ValueError('invalid probability '+raw[:80])
    return v[1]


def drops(db):
    text = raw('drops.html').decode('utf8')
    block = count = 0
    skip = {'Mod Drops by Mod','Resource Drops by Resource',
            'Blueprint/Item Drops by Blueprint/Item'}
    sections = re.findall(r'<h3[^>]*>([^<]+):</h3>\s*<table>(.*?)</table>',text,re.S)
    for section,body in sections:
        if section in skip:
            continue
        origin = stage = rotation = ''
        gate = None
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>',body,re.S):
            cols = lambda tag:[html.unescape(s.strip()) for s in re.findall(
                '<'+tag+r'\b[^>]*>(.*?)</'+tag+'>',row,re.S)]
            h, d = cols('th'), cols('td')
            if h:
                if len(h)==1 and (d or h[0] in ('Rotation A','Rotation B','Rotation C','First Completion','Subsequent Completions')):
                    if h[0] in ('Rotation A','Rotation B','Rotation C','First Completion','Subsequent Completions'):
                        rotation = stage = h[0]
                    else:
                        stage = ' · '.join(filter(None,(rotation,h[0])))
                    if not origin:
                        raise ValueError('orphan stage '+stage)
                    continue
                if len(h) not in (1,2):
                    raise ValueError(h)
                # A source header may be 800%. It is not an individual probability.
                rotation = ''
                origin,stage,gate = h[0],'',h[1] if len(h)==2 else None
                if gate and not re.fullmatch(r'.+ Drop Chance: [\d.]+%', gate):
                    raise ValueError(gate)
                if gate and Decimal(gate.split()[-1].rstrip('%')) > 100:
                    db.execute("INSERT INTO review VALUES (?,?,?)",
                               (origin,'non-probability header',gate))
                block += 1
                pos = 0
            elif any(d):
                if not origin or len(d) not in (2,3) or not d[-2] or any(d[:-2]):
                    raise ValueError((section,origin,d))
                pos += 1
                count += 1
                db.execute("INSERT INTO rewards VALUES (?,?,?,?,?,?,?,?)",
                           (block,pos,section,origin,stage,gate,d[-2],chance(d[-1])))
    if len(sections)!=21 or count<40000:
        raise ValueError(('unexpected DE layout',len(sections),count))
    return re.search(r'Last Update:</b>\s*([^<\r\n]+)',text)[1].strip()
