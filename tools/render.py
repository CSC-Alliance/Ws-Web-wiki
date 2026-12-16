"""Single-file local review surface. Never fetch external images or third-party scripts."""
import json
from collect import LOCAL, ROOT
from wiki import data


def render(db):
    sql=lambda s: db.execute(s).fetchall()
    entries=[json.loads(r[0]) for r in sql('select body from articles order by rowid')]
    pack=dict(entries=entries, refs={**data('sources.lock.json'),**data('references.json')},
              terms=sql('select zh,en,id,category,comparison,alternate from terms order by en,id'),
              index=data('wiki-index.json'),
              drops=sql('select reward,origin,stage,percent,section,gate,block from rewards order by block,pos'))
    tpl=(ROOT/'tools/preview.html').read_text('utf8')
    html=tpl.replace('__PACK__',json.dumps(pack,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    dest=LOCAL/'index.html'
    dest.write_text(html,'utf8')
    return str(dest)
