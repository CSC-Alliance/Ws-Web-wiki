"""Offline reader of an immutable third-party export. Never contacts wiki.warframe.com."""
from collections import Counter,defaultdict,deque
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sqlite3
import sys
import tempfile
import time
import urllib.request
from collect import LOCAL,ROOT
from release import encode
from wiki import require,data

API='https://huggingface.co/api/datasets/LLukas22/wf-wiki'
BASE='https://huggingface.co/datasets/LLukas22/wf-wiki'
HOME=LOCAL/'archive'
INDEX=HOME/'index.sqlite'
KEY=re.compile('[0-9a-f]{40}')
HEAD=re.compile(r'^(={2,6})\s*([^=\n]{1,120}?)\s*\1\s*$',re.M)
LINK=re.compile(r'\[\[\s*([^|#\]\n]{1,180})')
CALL=re.compile(r'\{\{(?!\{)\s*([^|{}\n]{1,160})(?:\|\s*([^|{}\n]{1,160}))?')


def get(url,limit=32<<20):
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'CSC-Alliance Wiki Snapshot/1.0'})
            with urllib.request.urlopen(req,timeout=40) as r:
                raw=r.read(limit+1)
                require(len(raw)<=limit,'response too large')
                return raw
        except OSError:
            if attempt==2:
                raise
            time.sleep(2**attempt)


def inventory(rev):
    require(KEY.fullmatch(rev),'invalid commit')
    rows=json.loads(get(API+'/tree/'+rev+'/latest',2<<20))
    files={r['path'].removeprefix('latest/'):[r['lfs']['oid'],r['size']] for r in rows if 'lfs' in r}
    require(0<len(files)<=512 and len(files)==len(rows),'unexpected file list')
    require(set(files)=={f'train-{i:05}-of-{len(files):05}.parquet' for i in range(len(files))},'partial listing')
    return dict(revision=rev,files=files)


def check_files(lock,fetch=False):
    rev=lock['revision']
    require(KEY.fullmatch(rev),'bad revision')
    folder=HOME/rev
    folder.mkdir(parents=True,exist_ok=True)
    def part(name):
        require(re.fullmatch('train-[0-9]{5}-of-[0-9]{5}[.]parquet',name),'bad path')
        p=folder/name
        raw=p.read_bytes() if p.exists() else get(BASE+'/resolve/'+rev+'/latest/'+name) if fetch else b''
        require([sha256(raw).hexdigest(),len(raw)]==lock['files'][name],'invalid or missing '+name)
        if not p.exists():
            tmp=p.with_suffix('.next')
            tmp.write_bytes(raw)
            tmp.replace(p)
        return str(p)
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(part,sorted(lock['files'])))


def key(title):
    return title.strip().replace(' ','_')


def include_title(title):
    prefix,sep,local=title.strip().partition(':')
    if sep and prefix.casefold() in ('template','module'):
        local=key(local)
        return prefix.capitalize()+':'+local[:1].upper()+local[1:]
    return key(title)


def parse(text):
    # Only literal syntax is indexed. No Lua, remote includes or template execution.
    text=re.sub(r'<!--.*?-->|<nowiki\b[^>]*>.*?</nowiki>','',text,flags=re.I|re.S)
    heads=list(dict.fromkeys(m[2].strip() for m in HEAD.finditer(text) if not re.search(r'[<>{}\[\]]',m[2])))
    refs={key(t) for t in LINK.findall(text) if ':' not in t}
    deps=set()
    for raw,arg in CALL.findall(text):
        t=key(raw)
        if t.casefold()=='transclude' and arg:
            deps.add(include_title(arg))
        elif t.casefold().startswith('#invoke:'):
            deps.add(include_title('Module:'+raw.split(':',1)[1]))
        elif t.startswith(':'):
            deps.add(include_title(raw.strip()[1:]))
        elif t.partition(':')[0].casefold() in ('template','module') and ':' in t:
            deps.add(include_title(raw))
        elif t and t[0] not in '#/' and ':' not in t:
            deps.add('Template:'+t[0].upper()+t[1:])
    return heads,refs,deps


def redirect(value,valid):
    # MediaWiki links can have display text and a section. Only capitalize the first letter.
    name,_,fragment=value.split('|',1)[0].partition('#')
    t=key(name.lstrip(':'))
    cap=t[:1].upper()+t[1:]
    return (cap if t not in valid and cap in valid else t),fragment


def resolve(t,targets,valid):
    seen=set()
    fragment=''
    while t in targets:
        if t in seen:
            return None,'cycle'
        seen.add(t)
        page,part=redirect(targets[t],valid)
        fragment=fragment or part
        t=page
    return (t,fragment) if t in valid else (None,'outside')


def redirect_edges(meta,names):
    for pid,ns,_,_,_,_,target,_ in meta:
        if ns not in (0,10,828) or target is None:
            continue
        destination,_=redirect(target,names)
        if destination not in names:
            destination=include_title(target.split('|',1)[0].partition('#')[0].lstrip(':'))
        if destination in names:
            yield pid,names[destination],'redirect'


def compare(db,prior):
    old=sqlite3.connect(prior.resolve().as_uri()+'?mode=ro',uri=True)
    def state(source):
        return {i:row for i,*row in source.execute('select id,ns,title,rev,digest,target from pages where ns in (0,10,828)')}
    parents=defaultdict(set)
    try:
        a,b=state(old),state(db)
        version=old.execute('select revision from snapshot').fetchone()[0]
        for source in (old,db):
            for src,dst in source.execute("select src,dst from edges where kind!='link'"):
                parents[dst].add(src)
    finally:
        old.close()
    delta={k:sorted(v) for k,v in [('added',b.keys()-a.keys()),('absent',a.keys()-b.keys()),
            ('renamed',{i for i in a.keys()&b.keys() if a[i][:2]!=b[i][:2]}),
            ('revised',{i for i in a.keys()&b.keys() if a[i][2:]!=b[i][2:]})]}
    direct=set().union(*delta.values())
    seen=set(direct)
    todo=deque(seen)
    while todo:
        for p in parents[todo.popleft()]-seen:
            seen.add(p)
            todo.append(p)
    delta['dependents']=sorted(seen-direct)
    delta['older']=[i for i in delta['revised'] if b[i][2]<a[i][2]]
    delta['from']=version
    return delta


def build_archive(lock,fetch=False):
    sys.path.insert(0,str(LOCAL/'columnar'))
    import duckdb
    paths=check_files(lock,fetch)
    con=duckdb.connect(':memory:')
    con.execute("set threads=3; set memory_limit='650MB'")
    con.read_parquet(paths).create_view('records')
    q=con.execute
    total,unique,fail,stamp=q("""select count(*),count(distinct page_id),countif(
        sha1(wikitext) is distinct from revision_sha1 or octet_length(encode(wikitext)) is distinct from text_bytes
        or wikitext is null or page_id<=0 or revision_id<=0 or title is null),max(snapshot_at) from records""").fetchone()
    require(total==unique and not fail,'bad snapshot rows')
    if 'rows' in lock:
        require(total==lock['rows'],'snapshot row-count drift')
    if 'snapshot_at' in lock:
        require(stamp==lock['snapshot_at'],'snapshot timestamp drift')
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        path=Path(tmp)/'index.sqlite'
        db=sqlite3.connect(path)
        try:
            db.executescript("""
               pragma journal_mode=off;
               create table snapshot(revision text primary key,stamp text);
               create table pages(id integer primary key,ns integer,title text,rev integer,stamp text,digest text,target text,bytes integer);
               create index by_title on pages(ns,title);
               create table edges(src integer references pages,dst integer references pages,kind text,primary key(src,dst,kind)) without rowid;
               create index incoming on edges(dst,kind);
               create virtual table body using fts5(title,wikitext,tokenize='unicode61');
               create table sections(id integer primary key,labels text);
            """)
            db.execute('insert into snapshot values(?,?)',(lock['revision'],stamp))
            meta=q("""select page_id,namespace_id,title,revision_id,revision_timestamp,revision_sha1,
                   case when is_redirect then redirect_target end,text_bytes from records order by page_id""").fetchall()
            db.executemany('insert into pages values(?,?,?,?,?,?,?,?)',meta)
            names={key(t):i for i,ns,t,*_ in meta if ns in (0,10,828)}
            require(len(names)==sum(r[1] in (0,10,828) for r in meta),'ambiguous titles')
            main={key(t):i for i,ns,t,*_ in meta if ns==0}
            targets={key(t):v for i,ns,t,r,d,h,v,n in meta if ns==0 and v is not None}
            stats=dict(revision=lock['revision'],snapshot=stamp,rows=total,namespaces=dict(Counter(r[1] for r in meta)),
                       main=len(main),redirects=len(targets),nonRedirect=len(main)-len(targets))
            results=Counter()
            for t,v in targets.items():
                end,anchor=resolve(t,targets,main)
                results['resolved' if end else anchor]+=1
            db.executemany('insert into edges values(?,?,?)',redirect_edges(meta,names))
            stats['redirectStatus']=dict(results)
            cur=q("""select page_id,title,wikitext,namespace_id from records
                    where namespace_id in (0,10,828) and not is_redirect order by page_id""")
            while chunk:=cur.fetchmany(256):
                for pid,title,raw,ns in chunk:
                    heads,refs,deps=parse(raw)
                    if ns==0:
                        db.execute('insert into body(rowid,title,wikitext) values(?,?,?)',(pid,title,raw))
                        db.execute('insert into sections values(?,?)',(pid,json.dumps(heads,ensure_ascii=False)))
                    db.executemany('insert into edges values(?,?,?)',
                        ((pid,names[k],kind) for kind,group in [('link',refs),('include',deps)]
                         for k in sorted(group) if k in names and names[k]!=pid))
            stats['edges']=dict(db.execute('select kind,count(*) from edges group by kind'))
            stats['indexed']=db.execute('select count(*) from body').fetchone()[0]
            stats['sections']=db.execute('select sum(json_array_length(labels)) from sections').fetchone()[0]
            require(stats['indexed']==stats['nonRedirect'],'main-page index coverage')
            db.execute("insert into body(body) values('integrity-check')")
            require(not db.execute('pragma foreign_key_check').fetchall(),'orphan link')
            db.commit()
            active=INDEX
            if active.exists() and sqlite_stamp(active)[0]!=lock['revision']:
                stats['delta']=compare(db,active)
        finally:
            db.close()
            con.close()
        dest=HOME/lock['revision']
        (dest/'report.json').write_bytes(encode(stats))
        if lock['revision']==data('archive.json')['revision']:
            path.replace(INDEX)
        else:
            path.replace(dest/'candidate.sqlite')
    print({k:v for k,v in stats.items() if k not in ('delta','namespaces')})
    return stats

def sqlite_stamp(path):
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        return db.execute('select * from snapshot').fetchone()
    finally:
        db.close()


def poll():
    HOME.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(HOME/'checks.sqlite')
    try:
        db.executescript("""create table if not exists checks(at integer,status text,rev text);
            create table if not exists queue(rev text primary key,seen integer,state text);""")
        now=int(time.time())
        try:
            rev=json.loads(get(API,4<<20))['sha']
            require(KEY.fullmatch(rev),'bad revision')
        except Exception:
            db.execute("insert into checks values(?,'unavailable',null)",(now,))
            db.commit()
            raise
        status='unchanged' if rev==data('archive.json')['revision'] else 'candidate'
        with db:
            db.execute('insert into checks values(?,?,?)',(now,status,rev))
            if status=='candidate':
                db.execute("insert or ignore into queue values(?,?,'pending')",(rev,now))
        baseline=data('archive.json')
        print(status,rev,'baseline_snapshot='+str(baseline.get('snapshot_at','unknown')),
              'baseline_rows='+str(baseline.get('rows','unknown')))
        return rev
    finally:
        db.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['build','fetch','poll','candidate'])
    opt=p.parse_args()
    if opt.action=='poll':
        poll()
    elif opt.action=='candidate':
        rev=poll()
        if rev!=data('archive.json')['revision']:
            candidate=inventory(rev)
            report=build_archive(candidate,True)
            candidate.update(snapshot_at=report['snapshot'],rows=report['rows'])
            (HOME/rev/'candidate.json').write_bytes(encode(candidate))
            with sqlite3.connect(HOME/'checks.sqlite') as status:
                status.execute("update queue set state='built' where rev=?",(rev,))
    else:
        build_archive(data('archive.json'),opt.action=='fetch')
