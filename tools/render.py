"""Build a completely self-contained review site from the locked local snapshot."""
import json
from datetime import date
from collect import LOCAL, ROOT
from wiki import data
from release import catalog
from calibrate import sample


def render(db):
    sql=lambda s: db.execute(s).fetchall()
    bundle=catalog(db,True)
    comparison=json.loads((ROOT/'v1/catalog.json').read_bytes())
    if bundle!=comparison:
        raise ValueError("preview/public data drift")
    terms=sql('select zh,en,id,category,comparison,alternate from terms order by en,id')
    extra={s['game']:s['summary'] for s in sample(db) if s['state']=='local-probe'}
    pack=dict(book=bundle, version=data('baseline.json')['de_date'], terms=terms,extra=extra,
              index=data('wiki-index.json'),
              drops=sql('select reward,origin,stage,percent,section,gate,block,pos from rewards order by block,pos'))
    tpl=(ROOT/'tools/preview.html').read_text('utf8')
    day,month,year=pack["version"].replace(',','').split()
    months="January February March April May June July August September October November December".split()
    stamp=date(int(year),months.index(month)+1,int(day))
    tpl=tpl.replace('__SNAPSHOT__',stamp.strftime('%Y.%m.%d')).replace(
        '__REVIEW__',min(c['reviewed'] for c in bundle['entries'].values()).replace('-', '.'))
    for token, file in [('__LOGOA__','design/folio.svg'),('__LOGOB__','design/orbit.svg'),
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
