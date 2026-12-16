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
        tpl=tpl.replace(token,s)
    html=tpl.replace('__PACK__',json.dumps(pack,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    dest=LOCAL/'index.html'
    dest.write_text(html,'utf8')
    return str(dest)
