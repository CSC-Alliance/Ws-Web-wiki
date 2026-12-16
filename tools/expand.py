"""Index typed, non-executable template references without reproducing MediaWiki runtime."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import re
import sqlite3
from archive import INDEX
from passages import STORE
from wiki import LOCAL, require, data

DST = LOCAL/'expansion.sqlite'
BOX = {'WarframePage':'ExportWarframes', 'WarframeInfobox':'ExportWarframes',
       'ModBox':'ExportUpgrades', 'ArcaneBox':'ExportRelicArcane',
       'MissionPage':'ExportRegions','ResourceInfobox':'ExportResources',
       'WeaponInfoboxAutomatic':'ExportWeapons'}
INLINE = {'A':'Ability','WF':'ExportWarframes','Warframe':'ExportWarframes','Weapon':'ExportWeapons',
          'Mod':'ExportUpgrades','M':'ExportUpgrades','Arcane':'ExportRelicArcane',
          'Resource':'ExportResources'}
TYPES = {**BOX, **INLINE}
ARTICLE={'D','E','Faction'}
DAMAGE=dict(zip('Impact Puncture Slash Heat Cold Electricity Toxin Blast Corrosive Gas Magnetic Radiation Viral Void Tau True'.split(),
                '冲击 穿刺 切割 火焰 冰冻 电击 毒素 爆炸 腐蚀 毒气 磁力 辐射 病毒 虚空 Tau 真实'.split(),strict=True))


def article_index(src):
    """Link only to actual, non-redirect pages, never interpolate a template as code."""
    from companion import load_module
    pages=json.loads((LOCAL.parent/'v3/pages.json').read_text('utf8'))
    titles={v[0].replace('_',' '):k for k,v in pages.items() if v[2] is None}
    refs={}
    for element,zh in DAMAGE.items():
        if pid:=titles.get('Damage/'+element+' Damage'):
            refs['D',element]=[pid,zh+'伤害']
    for pid,title in src.execute("""select s.id,title from section s join a.pages p on s.id=p.id and s.rev=p.rev
            where p.ns=0 and p.target is null and s.part=0 and instr(s.calls,'"Enemy"')>0"""):
        if titles.get(title)==str(pid):
            refs['E',title]=[str(pid),pages[str(pid)][3] or title]
    for key,item in load_module('Factions-data').items():
        if key.startswith('_') or item.get('Link') not in (key,key+' (Syndicate)'):
            continue
        if pid:=titles.get(item['Link']):
            refs['Faction',key]=[pid,pages[pid][3] or key]
    return refs


def extract(row):
    import mwparserfromhell as mw
    pid,rev,title,part,signature,raw,expected=row
    found=[]
    for i,t in enumerate(mw.parse(raw).ifilter_templates()):
        name=str(t.name).strip()
        target=None
        if name in BOX and part==0:
            # An unknown override or nested expression must not select an unrelated game object.
            if not t.params or (name=='WarframePage' and all(
                re.fullmatch('[a-z]{2}(-[a-z]{2})?',str(p.name).strip()) for p in t.params)):
                target=title
            elif len(t.params)==1 and t.has('name'):
                target=str(t.get('name').value).strip()
        elif (name in INLINE or name in ARTICLE) and t.has(1) and len(t.params)==1:
            target=str(t.get(1).value).strip()
        elif name=='PAGENAME' and not t.params:
            target=title
        if target=='{{PAGENAME}}':
            target=title
        if target and (len(target)>180 or re.search(r'[\n<>{}\[\]|]',target)):
            target=None
        found.append((name,target))
    if [n for n,_ in found]!=json.loads(expected):
        return pid,rev,part,signature,[(n,None) for n in json.loads(expected)]
    return pid,rev,part,signature,found


def build():
    catalog=defaultdict(list)
    book=json.loads((LOCAL.parent/'v4/lookup.json').read_text('utf8'))
    version=data('archive.json')['revision']
    for k,r in book['entries'].items():
        if r.get('game'):
            catalog[r.get('source'),r['en']].append(k)
            if r.get('skill') and '’' in r['en']:
                catalog['Ability',r['en'].replace('’',"'")].append(k)
    terms=defaultdict(list)
    with sqlite3.connect((LOCAL/'wiki.sqlite').as_uri()+'?mode=ro',uri=True) as labels:
        for category,en,k in labels.execute('select category,en,id from terms'):
            terms[category,en].append(k)
    labels.close()
    src=sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)
    src.execute('attach ? as a',(INDEX.as_uri()+'?mode=ro',))
    require(src.execute('select revision from source').fetchone()[0]==version==
            src.execute('select revision from a.snapshot').fetchone()[0],'archive')
    articles=article_index(src)
    temp=DST.with_suffix('.building')
    db=sqlite3.connect(temp)
    db.executescript("""drop table if exists binding; drop table if exists meta;
        create table meta(archive text, release text);
        create table binding(id integer,rev integer,part integer,signature text,ordinal integer,
          name text,target text,kind text,ids text,primary key(id,part,ordinal));""")
    db.execute('insert into meta values(?,?)',(version,json.loads(
        (LOCAL.parent/'v4/manifest.json').read_text('utf8'))['version']))
    rows=src.execute("""select s.id,s.rev,title,part,signature,raw,calls from section s
        join a.pages p on p.id=s.id and p.rev=s.rev where calls!='[]'""")
    with ProcessPoolExecutor(max_workers=4) as pool:
        while batch:=rows.fetchmany(500):
            for pid,rev,part,sha,found in pool.map(extract,batch,chunksize=8):
                for i,(n,t) in enumerate(found):
                    ids=sorted(catalog.get((TYPES.get(n),t),[])) if n in TYPES and t else []
                    kind=('choose' if len(ids)>1 else ('card' if n in BOX else 'link') if ids
                          else 'title' if t and n=='PAGENAME' else 'unbound' if t else 'unsupported')
                    if (n,t) in articles:
                        ids,kind=articles[n,t],'article'
                    if kind=='unbound' and n in TYPES:
                        labels=terms.get((TYPES[n],t),[])
                        if len(labels)==1:
                            ids,kind=labels,'term'
                        elif labels:
                            kind='ambiguous-term'
                    db.execute('insert into binding values(?,?,?,?,?,?,?,?,?)',
                               (pid,rev,part,sha,i,n,t,kind,json.dumps(ids)))
            db.commit()
    require(db.execute('select count(*) from binding').fetchone()==src.execute(
        'select sum(json_array_length(calls)) from section').fetchone(),'coverage')
    print(db.execute('select kind,count(*),count(distinct id) from binding group by kind').fetchall())
    db.close()
    src.close()
    temp.replace(DST)


if __name__=='__main__':
    build()
