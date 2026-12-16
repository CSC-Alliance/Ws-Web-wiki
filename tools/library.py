"""Local-only read model. No arbitrary URL, SQL, Wiki markup execution or template expansion."""
import json
import sqlite3
from archive import INDEX
from wiki import data


def read(params):
    if not INDEX.is_file():
        return {'error':'archive unavailable'}
    db=sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)
    try:
        if db.execute('select revision from snapshot').fetchone()[0]!=data('archive.json')['revision']:
            return {'error':'version mismatch'}
        if 'q' in params:
            text=params['q'].strip()
            if not 2<=len(text)<=100 or not any(c.isalnum() for c in text):
                return {'hits':[]}
            query='"'+text.replace('"','""')+'"'
            rows=db.execute('select rowid from body where body match ? order by rank limit 40',(query,))
            return {'hits':[i for i, in rows]}
        pid=int(params['id'])
        info=db.execute('select title,rev,target,bytes from pages where ns=0 and id=?',(pid,)).fetchone()
        if not info or info[2] is not None:
            return {'error':'not an article'}
        related=db.execute("""select p.id from edges e join pages p on e.dst=p.id where e.src=?
                             and e.kind='link' and p.ns=0 and p.target is null order by p.title limit 16""",(pid,))
        heads=db.execute('select labels from sections where id=?',(pid,)).fetchone()
        x=dict(id=pid,revision=info[1],sections=json.loads(heads[0]) if heads else [],
               links=[x for x, in related],bytes=info[3])
        if 'offset' in params:
            pos=int(params['offset'])
            if not 0<=pos<=info[3]:
                raise ValueError('invalid offset')
            raw=db.execute('select substr(wikitext,?,6001) from body where rowid=?',(pos+1,pid)).fetchone()
            if raw:
                x.update(text=raw[0][:6000],more=pos+6000 if len(raw[0])>6000 else None)
        return x
    finally:
        db.close()
