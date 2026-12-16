"""Local-only read model. No arbitrary URL, SQL, Wiki markup execution or template expansion."""
import json
import sqlite3
from archive import INDEX
from wiki import data,LOCAL
from contextlib import closing
import re


def simple_tables(raw):
    """No executable HTML and no guessed spans, cells or dynamic template values."""
    if len(raw)>150000:
        return []
    try:
        import sys
        if str(LOCAL/'lingua') not in sys.path:
            sys.path.insert(0,str(LOCAL/'lingua'))
        import mwparserfromhell as mw
    except ImportError:
        return []
    grids=[]
    for tag in mw.parse(raw).ifilter_tags(matches=lambda t:t.tag=='table',recursive=False):
        if re.search(r'(?i)rowspan|colspan|\{\{|\{\||\[\[(file|image):',str(tag.contents)):
            continue
        rows=[]
        for row in tag.contents.ifilter_tags(recursive=False):
            if row.tag!='tr':
                rows=[]
                break
            cells=[c.contents.strip_code().strip() for c in row.contents.ifilter_tags(recursive=False)
                   if c.tag in ('th','td') and c.contents is not None]
            if not 2<=len(cells)<=9 or max(map(len,cells))>160 or rows and len(rows[0])!=len(cells):
                rows=[]
                break
            rows.append(cells)
        if 2<=len(rows)<=70 and len(grids)<4:
            grids.append(rows)
    return grids


def expand(x,part,sha):
    path=LOCAL/'expansion.sqlite'
    if not path.is_file():
        return
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        release=json.loads((LOCAL.parent/'v4/manifest.json').read_text('utf8'))['version']
        if db.execute('select * from meta').fetchone()!=(data('archive.json')['revision'],release):
            return
        rows=db.execute("""select name,target,kind,ids from binding
            where id=? and rev=? and part=? and signature=? and kind in ('card','link','choose','title','term','article')
            order by ordinal""",(x['id'],x['revision'],part,sha))
        x['bindings']=[[n,t,k,json.loads(ids)] for n,t,k,ids in dict.fromkeys(rows)]


def passages(x,params):
    source=LOCAL/'passages.sqlite'
    if not source.is_file():
        return
    key=x['id'],x['revision']
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('select revision from source').fetchone()[0]!=data('archive.json')['revision']:
            return
        if 'part' not in params:
            x['chapters']=[list(r) for r in db.execute("""select part,heading,depth,length(plain),tables
                from section where id=? and rev=? and kind='article' order by part""",key)]
            return
        pos=int(params.get('start',0))
        part=int(params['part'])
        if pos<0 or pos>x['bytes'] or part<0:
            raise ValueError('bad section')
        rec=db.execute("""select heading,substr(plain,?,3601),json_array_length(calls),tables,signature,raw
            from section where id=? and rev=? and part=? and kind='article'""",(pos+1,*key,part)).fetchone()
        if not rec:
            raise ValueError('missing section')
        title,plain,calls,tables,sha,raw=rec
        if pos==0:
            expand(x,part,sha)
        terms=[]
        for word in dict.fromkeys(re.findall(r"\b[A-Z][A-Za-z'-]{2,}(?: [A-Z][A-Za-z'-]{1,}){0,3}",plain[:3600])):
            label=db.execute('select zh from lemma where en=?',(word.strip(),)).fetchone()
            if label:
                terms.append([word.strip(),label[0]])
            if len(terms)>=8:
                break
        aligned=LOCAL/'parallel.sqlite'
        if aligned.is_file():
            with closing(sqlite3.connect(aligned.as_uri()+'?mode=ro',uri=True)) as mem:
                x['parallel']=[list(row) for row in mem.execute("""select en,zh from parallel where
                    id=? and rev=? and part=? and signature=? and offset>=? and offset<? order by offset""",
                    (*key,part,sha,pos,pos+3600))]
        x.update(part=part,heading=title,plain=plain[:3600],next=pos+3600 if len(plain)>3600 else None,
            calls=calls,tables=tables,signature=sha,terms=terms,grids=simple_tables(raw) if tables and pos==0 else [])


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
        if 'offset' not in params:
            passages(x,params)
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
