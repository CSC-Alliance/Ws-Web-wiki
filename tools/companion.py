"""Build one version-bound search bundle. v1, v2 and v3 remain independently readable."""
import argparse
from collections import Counter,defaultdict
import json
import re
import sqlite3
from atlas import encode,digest,derive
from directory import objects, merge
from editor import normalize
from signals import BASE
from wiki import DB, ROOT, LOCAL, data, require

OUT=ROOT/'v4'
LOCK=data('modules.json')
HOT='https://www.warframe.com/en/patch-notes/pc/45-0-'


def load_module(name):
    src=(BASE/LOCK['revision']/(name+'.json')).read_bytes()
    require(digest(src)==LOCK['selected'][name]['sha256'],name)
    return json.loads(src)


def official(s):
    m=re.fullmatch(r'(\d+)X ([\d,]+) Bits Cache',s)
    if m:
        return 'Bits Cache',int(m[1])*int(m[2].replace(',',''))
    m=re.fullmatch(r'(\d+)X? (Chips|Endo)',s)
    if m:
        return m[2],int(m[1])
    return s,1


def compare(rows,ref):
    def pool(k):
        return k.removeprefix('Rotation ') if k else 'single'
    src=Counter((pool(s),*official(en),float(p)) for s,en,p in rows)
    wiki=Counter()
    for stage,items in ref.items():
        for en,kind,p,*qty in items:
            key=stage if len(ref)>1 else 'single'
            wiki[key,en+' Relic' if kind=='Relic' else en,qty[0] if qty else 1,float(p)]+=1
    return dict(same=sum((src&wiki).values()),onlyDE=list((src-wiki).elements()),onlyWiki=list((wiki-src).elements()))


def facts(db,labels):
    missions=load_module('DropTables-data')['Missions']
    source_registry=data('references.json')
    topics={}
    checks={}
    for t in data('tau.json'):
        key=t['id']
        require(key not in topics,key)
        topics[key]=t
        t['sources']=[HOT+'0']
        source_keys=t.pop('sourceRefs',[])
        monitor_keys=t.pop('monitorRefs',[])
        t['_sourceRegistryKeys']=list(dict.fromkeys([*source_keys,*monitor_keys]))
        if t.get('patch'):
            prior={'meso-change':2,'garnet':2,'tau-start':2,'mayhem':3}.get(key)
            if prior is not None and prior<t['patch']:
                t['sources'].append(HOT+str(prior))
            t['sources'].append(HOT+str(t['patch']))
        for source_key in source_keys:
            require(source_key in source_registry,key+' missing source '+source_key)
            t['sources'].append(source_registry[source_key]['url'])
        for source_key in monitor_keys:
            require(source_key in source_registry,key+' missing monitor '+source_key)
        if issue:=t.get('knownIssue'):
            require(issue['version'].replace('.','-') in data('patches.json')['notes'] and issue['text'] and
                    re.fullmatch(r'https://forums\.warframe\.com/topic/[0-9]+-[a-z0-9-]+/',issue['source']),key)
        if 'origin' not in t:
            continue
        groups=defaultdict(list)
        for b,s,n,p in db.execute("""select block,stage,reward,percent from rewards
          where origin=? and section='Missions' order by block,pos""",(t['origin'],)):
            groups[b].append((s,n,p))
        first=next(iter(groups.values()))
        require(all(Counter(a)==Counter(first) for a in groups.values()),key+' independent blocks')
        t['blocks']=list(groups)
        t['pools']={}
        for stage,n,p in first:
            t['pools'].setdefault(stage.removeprefix('Rotation ') or 'single',[]).append([labels[n][0],n,p])
        region='熔城' if t['node']=='熔城' else '佩里塔'
        names=[t['zh'],t['en'],t['origin'].split('/')[1].split(' (')[0].strip()]
        if region=='佩里塔':
            names.extend([t['node'],region+t['zh']])
        else:
            names.extend([region+t['zh'].removeprefix(region)])
        for s in t['pools']:
            if s!='single':
                # Only the chapter-specific English name may claim the short pool alias.
                if t['en'] not in {'Survival','Spy','Void Cascade','Assassination'}:
                    t['alias'].extend([t['en']+' '+s, t['en']+' Rotation '+s])
                for word in names:
                    if word not in {'Survival','Spy','Void Cascade','Assassination'}:
                        t['alias'].append(word+' '+s+' 轮')
        t['alias']=list(dict.fromkeys(t['alias']))
        checks[key]=compare(first,missions[t['module']]['Rewards'])
        t['sources'].append('https://www.warframe.com/droptables')
    bounty=topics['bounties']
    bounty['parts']=[]
    for hub,loc,part,zh in [('Casino','终绽休息室','Neuroptics','头部神经光元'),('Junkyard','长者锈园','Chassis','机体'),
                            ('Docks','万生巢 90-BF','Systems','系统')]:
        name='Brysko '+part+' Blueprint'
        values=[]
        for i in range(55,86,10):
            src=f'Level  {i} - {i+5} Tau Fornax {hub} Bounty'
            rows=db.execute("""select percent,block,pos from rewards where section='Tau Fornax Bounty Rewards'
                  and reward=? and origin=? and stage='Final stage'""",(name,src)).fetchall()
            require(len(rows)==1,src)
            values.append([f'{i}–{i+5}',*rows[0]])
        bounty['parts'].append([zh,loc,name,values])
    bounty['sources'].append('https://www.warframe.com/droptables')
    project=data('tau-labels.json')['labels']
    for zone,area,mod in [('perita','佩里塔','Enemies-data-sumpdazannah'),('fornax','熔城','Enemies-data-fornaxdrowners')]:
        for name,src in load_module(mod).items():
            if name.startswith('_'):
                continue
            g=src['General']
            require(g['Planets']==g['TileSets']==[zone.title()],name)
            ident=g.get('InternalName') or mod+'/'+name
            key='unit-'+digest(ident.encode())[:16]
            require(key not in topics,key)
            role={'Boss':'首领','Melee':'近战','Ranged':'远程','Transport':'运输','Support':'支援','Heavy':'重型'}.get(g['Type'])
            node={'Jeldrin':'twins','Zoff':'twins','Jeldrin & Zoff':'twins','Ancient Thumper':'garnet'}.get(name)
            note=LOCK['selected'][mod]
            topics[key]=dict(id=key,zh=project.get(name,name),en=name,alias=[ident],labelSource='project' if name in project else 'en',type='敌人',zone=area,faction=g['Faction'],
                role=role,scans=g.get('Scans') if (g.get('Scans') or 0)>0 else None,
                summary=area+' · '+g['Faction']+(' · '+role if role else ''),
                module=mod,stamp=note['stamp'],links=[zone]+([node] if node else []),
                sources=['https://wiki.warframe.com/w/'+note['page']]+([HOT+'0'] if node else []))
    return topics,checks


def decorate(book,topics):
    for key,t in topics.items():
        c=book['entries'].setdefault(key,dict(id=key,type=t['type'],game=None,zh=t['zh'],en=t['en'],alias=[],summary=t['summary']))
        c['alias']=list(dict.fromkeys([*c['alias'],*t['alias']]))
        for name in [t['zh'],t['en'],*t['alias']]:
            ids=book['index'].setdefault(normalize(name),[])
            if key not in ids:
                ids.append(key)
    for choices in book['index'].values():
        choices.sort(key=lambda k:k not in topics)
    return book


def generate(db):
    cards={c['id']:c for c in objects()}
    catalogue=json.loads((ROOT/'v1/catalog.json').read_bytes())
    from render import attach
    attach(catalogue,cards)
    directory=merge(catalogue,data('wiki-index.json'))
    _,lex,recipes,_=derive(db)
    labels=lex['labels']
    topics,report=facts(db,labels)
    references=data('references.json')
    for topic in topics.values():
        for source_key in topic.pop('_sourceRegistryKeys',[]):
            catalogue['sources'][source_key]=references[source_key]
    for topic in topics.values():
        rotation=topic.get('rotation')
        if not rotation:
            continue
        require(rotation.get('pattern')==['A','A','B','C'],topic['id']+' rotation pattern')
        require(len(rotation.get('milestones',[]))==len(rotation['pattern']),topic['id']+' rotation milestones')
        require(rotation.get('basis') in {'mission-explicit','general-endless-rule'},topic['id']+' rotation basis')
        require(rotation.get('basisNote') and rotation.get('sources'),topic['id']+' rotation evidence')
        for source in rotation['sources']:
            require(source in references or source in catalogue['sources'],topic['id']+' missing rotation source '+source)
            if source in references:
                catalogue['sources'][source]=references[source]
    decorate(catalogue,topics)
    output={}
    for k,c in catalogue['entries'].items():
        fields={f:c[f] for f in ['zh','en','type','summary','variant','game','guide','source','links'] if f in c}
        fields.update(id=k,path='#entry/'+k)
        if k in topics:
            fields['details']=dict(topics[k],summary=c['summary'])
            fields['links']=topics[k]['links']
        elif c.get('guide'):
            fields['details']=directory['notes'][c['guide']]
        if 'profile' in c:
            fields['attributes']=c['profile']
        if 'rows' in c:
            fields['rows']=c['rows']
            fields['sources']=c['sources']
            if 'cycle' in c:
                fields['cycle']=c['cycle']
        output[k]=fields
    require(all(i in output for c in output.values() for i in c.get('links',[])),'missing link')
    for k,v in output.items():
        catalogue['index'].setdefault(normalize(k),[k])
        if v.get('game') and k not in catalogue['index'].setdefault(normalize(v['game']),[]):
            catalogue['index'][normalize(v['game'])].append(k)
    for i in catalogue['index'].values():
        require(all(k in output for k in i),'dangling key')
    bridges={'tau':['tau-start','fornax','perita','steel-tau'],'u45':['tau-fixes','tau-start','bounties','perita'],
        'racket':['stock','tau','u45'],'brysko':['bounties','tau-start'],'stock':['racket','twins'],
        'vondar':['twins','stock'],'9903ffcc6e5897d3':['mayhem','racket'],'e6f5fd8062b65b2b':['racket'],
        'fornax':['tau-fissure'],'perita':['steel-tau','tau-fissure']}
    for key,c in cards.items():
        if not c['game'].startswith('TauNode'):
            continue
        linked=next((k for k,t in topics.items() if t.get('origin') and (
            t['node']==c['zh'] or t['origin'].startswith('Fornax/'+c['en'].title()+' ('))),None)
        if linked:
            bridges[key]=[linked]
            bridges.setdefault(linked,[]).append(key)
    for k,ids in bridges.items():
        output[k]['links']=list(dict.fromkeys([*output[k].get('links',[]),*ids]))
        require(all(i in output for i in ids),k)
    for v in output.values():
        if v['id'] in topics:
            v['details']['links']=v['links']
    payload=dict(entries=output,index=catalogue['index'],exclusions=catalogue['exclusions'],sources=catalogue['sources'],patches=data('patches.json'),labelSource=data('tau-labels.json')['version'])
    from field import extend
    gaps=extend(payload,db,load_module,LOCK,labels)
    from foundry import assemble
    assemble(payload,db,recipes,lex)
    if __name__=='__main__':
        (LOCAL/'skill-gaps.json').write_text(json.dumps(gaps,ensure_ascii=False),'utf8')
    return payload,report


def package(payload):
    versions={p:json.loads((ROOT/p/'manifest.json').read_bytes())['version'] for p in ['v1','v2','v3']}
    raw=encode(payload)
    pages=(ROOT/'v3/pages.json').read_bytes()
    meta=dict(schema=4,sha256=digest(raw),bytes=len(raw),entries=len(payload['entries']),versions=versions,
              wikiHash=digest(pages),wikiBytes=len(pages),modules=LOCK['revision'],drops=data('baseline.json')['de_date'])
    meta['version']='v4-'+digest(raw)[:16]
    return {'lookup.json':raw,'manifest.json':encode(meta)}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    pool,report=generate(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True))
    (LOCAL/'tau-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print(len(pool['entries']),sum(r['same'] for r in report.values()),[(k,len(r['onlyDE']),len(r['onlyWiki'])) for k,r in report.items()])
    for name,raw in package(pool).items():
        path=OUT/name
        if args.write:
            OUT.mkdir(exist_ok=True)
            path.write_bytes(raw)
        require(path.read_bytes()==raw,name)
