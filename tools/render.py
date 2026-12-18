"""Build a completely self-contained review site from the locked local snapshot."""
import json
from datetime import date
from collect import LOCAL, ROOT
from wiki import data
from release import catalog
from calibrate import sample
from atlas import derive, package, verify
from directory import merge,localized
from editor import normalize
from urllib.parse import quote


def attach(bundle,cards):
    curated={a['game']:a for a in bundle['entries'].values() if a['game']}
    for key,c in cards.items():
        old=curated.get(c['game'])
        if old:
            old['profile']=c['facts']
            old['source']=c['source']
            key=old['id']
        else:
            bundle['entries'][key]=dict(id=key,game=c['game'],en=c['en'],zh=c['zh'],alias=[],
                variant=c.get('variant',''),type=c['kind'],summary=c['summary'],source=c['source'],
                profile=c['facts'],auto=True)
        for word in [c['en'],c['zh'],c['game'],c['id']]:
            hits=bundle['index'].setdefault(normalize(word),[])
            if key not in hits:
                hits.append(key)


def supplement(bundle,lex):
    """Read the public query contract. Reject mismatches even when local inputs exist."""
    import hashlib
    from companion import decorate,OUT
    info=json.loads((OUT/'manifest.json').read_bytes())
    raw=(OUT/'lookup.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=info['sha256']:
        raise ValueError('v4 integrity')
    public=json.loads(raw)
    bundle['sources']={**bundle.get('sources',{}),**public.get('sources',{})}
    topics={k:c['details'] for k,c in public['entries'].items() if 'details' in c and not c.get('guide')}
    decorate(bundle,topics)
    for k,c in public['entries'].items():
        if k in bundle['entries'] and 'reading' in c and 'attributes' in c:
            entry=bundle['entries'][k]
            if (entry['game'],entry.get('profile'))!=(c['game'],c['attributes']):
                raise ValueError('reading profile mismatch '+k)
            entry.update(summary=c['summary'],reading=c['reading'])
        elif 'skill' in c or 'reading' in c or k=='frame-atlas':
            bundle['entries'][k]=dict(c,alias=[])
    if set(bundle['entries'])!=set(public['entries']):
        raise ValueError('mixed versions')
    for k,e in bundle['entries'].items():
        c=public['entries'][k]
        if (e['en'],e['zh'],e['summary'])!=(c['en'],c['zh'],c['summary']):
            raise ValueError('summary mismatch '+k)
        e['links']=c.get('links',[])
        for attr in ('tip','skillSlots','family'):
            if attr in c:
                e[attr]=c[attr]
        if k in topics:
            t=topics[k]
            if 'origin' in t:
                lex['origins'][t['origin']]=('熔城' if t['node']=='熔城' else '佩里塔 · '+t['node'])+' · '+t['zh']
    bundle['foundry']=public['foundry']
    bundle['index']=public['index']
    return topics


def relic_lookup(db,pack):
    """Strictly labelled DE companion data for Wiki references, including template-only pages."""
    from collections import defaultdict
    from atlas import TIER
    import re
    index=defaultdict(dict)
    for n,r in enumerate(pack['drops']):
        if r[4]!='Relics':
            continue
        m=re.fullmatch(r'(.+ Relic) \((Intact|Exceptional|Flawless|Radiant)\)',r[1])
        if m:
            index[m[1]].setdefault(m[2],[]).append(n)
    by_title={}
    for name,zh in db.execute("select en,min(zh) from terms where category='ExportRelicArcane' group by en having count(distinct zh)=1"):
        code={'Requiem II Relic':'Requiem Ii Relic','Requiem III Relic':'Requiem Iii Relic',
              'Requiem IV Relic':'Requiem Iv Relic'}.get(name,name)
        if code in index:
            by_title[name.removesuffix(' Relic').replace(' ','_')]=dict(zh=zh,en=name,
                grades=[[TIER[rank],index[code][rank]] for rank in TIER if rank in index[code]])
    # The unnumbered source is an ExportResources key. Do not alias it to Requiem I or a page.
    if 'Requiem Relic' in index:
        by_title['DE:Requiem_Relic']=dict(zh='Requiem Relic',en='Requiem Relic',
            grades=[[TIER[rank],index['Requiem Relic'][rank]] for rank in TIER if rank in index['Requiem Relic']])
    return by_title


def descriptions():
    from atlas import paired,FACT_TYPES
    from ingest import clean
    import re
    out={}
    for cat in FACT_TYPES:
        for game,en,zh in paired(cat):
            a,b=en.get('description'),zh.get('description')
            if en.get('codexSecret') or zh.get('codexSecret') or not all(isinstance(x,str) and x for x in (a,b)):
                continue
            a,b=clean(a),clean(b)
            digits=lambda s:sorted(re.findall(r'[+-]?\d+(?:\.\d+)?%?',s))
            if (a==b or digits(a)!=digits(b) or not re.search('[一-龥]',b) or
                re.search(r'[\[\]{}<>]|/[Ll]otus/|\|[A-Z_]+\|',b)):
                continue
            out[game]=b
    return out


def render(db):
    sql=lambda s: db.execute(s).fetchall()
    bundle=catalog(db,True)
    comparison=json.loads((ROOT/'v1/catalog.json').read_bytes())
    if bundle!=comparison:
        raise ValueError("preview/public data drift")
    cards,lex,recipes,_=derive(db)
    files=package(cards)
    verify(files)
    manifest=json.loads(files['manifest.json'])
    attach(bundle,cards)
    terms=sql('select zh,en,id,category,comparison,alternate from terms order by en,id')
    extra={s['game']:s['summary'] for s in sample(db) if s['state']=='local-probe'}
    pack=dict(book=bundle, version=data('baseline.json')['de_date'], terms=terms,extra=extra,
              directory=merge(bundle,data('wiki-index.json')),lex=lex,recipes=recipes,atlas=manifest,
              detail=localized(cards,db),
              drops=sql('select reward,origin,stage,percent,section,gate,block,pos from rewards order by block,pos'))
    pack['topics']=supplement(bundle,lex)
    pack['relics']=relic_lookup(db,pack)
    pack['prose']=descriptions()
    pack['modules']=data('modules.json')['revision']
    pack['directory']['headings'].update(data('reading-headings.json'))
    tpl=(ROOT/'tools/preview.html').read_text('utf8')
    day,month,year=pack["version"].replace(',','').split()
    months="January February March April May June July August September October November December".split()
    stamp=date(int(year),months.index(month)+1,int(day))
    tpl=tpl.replace('__SNAPSHOT__',stamp.strftime('%Y.%m.%d')).replace(
        '__REVIEW__',min(c['reviewed'] for c in bundle['entries'].values() if 'reviewed' in c).replace('-', '.'))
    tpl=tpl.replace('__ICON__',quote((ROOT/'design/folio-small.svg').read_text('utf8')))
    for token, file in [('__LOGOA__','design/folio.svg'),
                        ('__CSS__','tools/preview.css'),('__ART__','tools/landscape.svg'),
                        ('__SDK__','examples/reader.mjs'),('__APP__','tools/preview.js')]:
        s=(ROOT/file).read_text('utf8')
        if token=='__SDK__':
            s=s[s.index('export function normalize'):].replace('export function','function')
        if token=='__APP__':
            s='\n'.join((ROOT/'tools'/name).read_text('utf8')
                        for name in ('foundry-text.js','foundry.js','reading.js'))+'\n'+s
        if token=='__CSS__':
            s+='\n'+(ROOT/'tools/reading.css').read_text('utf8')+'\n'+(ROOT/'tools/foundry.css').read_text('utf8')
        tpl=tpl.replace(token,s)
    html=tpl.replace('__PACK__',json.dumps(pack,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    dest=LOCAL/'index.html'
    dest.write_text(html,'utf8')
    return str(dest)
