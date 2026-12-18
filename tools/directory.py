"""Publish original notes and factual citation keys only. Never copy raw Wiki prose or user namespaces."""
from collections import defaultdict
import argparse
import json
import sqlite3
from archive import INDEX,resolve,key
from atlas import digest,encode
from wiki import data,require,ROOT,LOCAL

BASE=ROOT/'v3'
GUIDES=data('guides.json')


def objects():
    for name in sorted((ROOT/'v2').glob('part-*.json')):
        yield from json.loads(name.read_bytes()).values()


def metrics():
    """Publish only paired numeric fields. Keep localized descriptions in the local reader."""
    from atlas import paired
    cards={c['game']:c for c in objects()}
    fields={'ExportWarframes':['health','shield','armor','power'],
            'ExportWeapons':['criticalChance','criticalMultiplier','procChance']}
    out={}
    for cat,keys in fields.items():
        for game,x,y in paired(cat):
            if game not in cards or cards[game]['kind'] not in ('战甲','装备'):
                continue
            require(all(k in x and type(x[k]) in (int,float) and x[k]==y[k] and x[k]>=0 for k in keys),game)
            if cat=='ExportWeapons' and not x['criticalMultiplier']:
                continue
            out[cards[game]['id']]={k:x[k] for k in keys}
    return out


def localized(cards,db):
    from mod_notes import RANKS,RANK_EVIDENCE,reviewed_ranks
    from atlas import paired
    from ingest import clean
    import re
    ids={c['game']:c for c in cards.values()}
    out={}
    def numbers(text):
        return sorted(re.findall(r'[+-]?\d+(?:\.\d+)?%?',text))
    for game,x,y in paired('ExportUpgrades'):
        if game not in ids or x['codexSecret'] or y['codexSecret']:
            continue
        en,zh=x.get('levelStats',[]),y.get('levelStats',[])
        if game in RANKS:
            out[game]=dict(ranks=reviewed_ranks(game,en,zh),compat=clean(y.get('compatName')))
            if game in RANK_EVIDENCE:
                out[game]['rankEvidence']=RANK_EVIDENCE[game]
            continue
        if not len(en)==len(zh)==x['fusionLimit']+1 or len(en)<2:
            continue
        def rows(levels):
            return [clean(' · '.join(r.get('stats',[]))) for r in levels]
        a,b=rows(en),rows(zh)
        if not all(i and j and numbers(i)==numbers(j) for i,j in zip(a,b)):
            continue
        if any([numbers(clean(t)) for t in left['stats']] != [numbers(clean(t)) for t in right['stats']]
               for left,right in zip(en,zh)):
            continue
        out[game]=dict(ranks=b,compat=clean(y.get('compatName')))
    for game,x,y in paired('ExportWarframes'):
        if game not in ids or ids[game]['kind']!='战甲':
            continue
        skills=[clean(i.get('description')) for i in y['abilities']]
        if all(skills):
            out[game]=dict(abilities=skills)
    origins=defaultdict(list)
    for origin, in db.execute("select distinct origin from rewards where section='Missions' order by origin"):
        origins[origin.split(' (')[0]].append(origin)
    for game,x,y in paired('ExportRegions'):
        node=x['systemName']+'/'+x['name']
        if game in ids and origins.get(node):
            out[game]=dict(locations=origins[node])
    for sid,m in json.loads((BASE/'metrics.json').read_bytes()).items():
        out.setdefault(cards[sid]['game'],{})['values']=m
    return out


def crosswalk(db):
    main={key(t):(pid,rev,target) for pid,t,rev,target in db.execute(
        'select id,title,rev,target from pages where ns=0 order by id')}
    targets={name:target for name,(pid,rev,target) in main.items() if target is not None}
    labels=defaultdict(set)
    with sqlite3.connect((LOCAL/'wiki.sqlite').as_uri()+'?mode=ro',uri=True) as terms:
        for en,zh in terms.execute('select en,zh from terms'):
            labels[key(en)].add(zh)
    # Label candidates are display aids only, not identity evidence.
    pages={}
    for name,(pid,rev,target) in main.items():
        resolved,anchor=resolve(name,targets,main)
        dest=main[resolved][0] if resolved and target is not None else 0 if target is not None else None
        zh=next(iter(labels[name])) if len(labels[name])==1 else ''
        pages[str(pid)]=[name,rev,dest,zh if key(zh)!=name else '',anchor if dest else '']
    notes={}
    for note in GUIDES:
        title=key(note['page'])
        pid,rev,target=main[title]
        require(rev==note['revision'] and target is None,'guide review required '+title)
        pages[str(pid)][3]=note['zh']
        notes[str(pid)]=dict(note,links=[main[key(t)][0] for t in note['related']])
    require(len(notes)==len(GUIDES),'duplicate guide')
    products=defaultdict(list)
    skills=defaultdict(list)
    for c in objects():
        for r in c.get('recipes',[]):
            for i in r['ingredients']:
                products[i['game']].append([c['id'],r['recipeId'],i['quantity']])
        for i in c['facts'].get('abilityIds',[]):
            skills[i].append(c['id'])
    return dict(pages=pages,guides=notes,uses=dict(products),skills=dict(skills),metrics=metrics(),headings=data('headings.json'))


def bundle(db):
    revision,stamp=db.execute('select * from snapshot').fetchone()
    require(revision==data('archive.json')['revision'],'archive revision')
    files={}
    meta=dict(schema=3,source=revision,snapshot=stamp,atlas=json.loads((ROOT/'v2/manifest.json').read_bytes())['version'],
        attribution='WARFRAME Wiki contributors · historical references via LLukas22/wf-wiki · see NOTICE.md',
        files={})
    for label,obj in crosswalk(db).items():
        raw=encode(obj)
        name=label+'.json'
        files[name]=raw
        meta['files'][name]=dict(bytes=len(raw),sha256=digest(raw),count=len(obj))
    meta['version']='v3-'+digest(encode(meta))[:16]
    files['manifest.json']=encode(meta)
    return files


def merge(bundle,records):
    # Merge the two sets of citations while keeping an old snapshot separate from later page references.
    refs={p['title']:p for p in records}
    pages=json.loads((BASE/'pages.json').read_bytes())
    notes=json.loads((BASE/'guides.json').read_bytes())
    order=sorted(pages,key=lambda i:(pages[i][2] is not None,pages[i][0]))
    bytitle={pages[i][0]:i for i in order}
    for i,row in notes.items():
        gid='guide-'+i
        bundle['entries'][gid]=dict(id=gid,zh=row['zh'],en=row['page'],type=row['kind'],summary=row['summary'],
                                    alias=row['aliases'],guide=i,game=None)
        from editor import normalize
        for term in [row['zh'],row['page'],*row['aliases']]:
            ids=bundle['index'].setdefault(normalize(term),[])
            if gid not in ids:
                ids.append(gid)
    rows=[]
    for t in dict.fromkeys([*refs,*bytitle]):
        pid=bytitle.get(t)
        hit=refs.get(t,{})
        rows.append([t,pid,hit.get('revisions',[]),hit.get('sections',[])])
    return dict(rows=rows,notes=notes,pages=pages,headings=data('headings.json'),
                version=json.loads((BASE/'manifest.json').read_bytes())['snapshot'][:10])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    db=sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)
    files=bundle(db)
    BASE.mkdir(exist_ok=True)
    for name,raw in files.items():
        if args.write:
            (BASE/name).write_bytes(raw)
        require((BASE/name).read_bytes()==raw,name+' drift')
    pages=json.loads(files['pages.json'])
    print(json.loads(files['manifest.json'])['version'],len(pages),'labels',sum(bool(v[3]) for v in pages.values()))
    print({k:len(v) for k,v in files.items()})
