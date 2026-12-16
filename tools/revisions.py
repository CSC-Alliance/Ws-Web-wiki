"""Read a local, reviewed MediaWiki page revision export. Stage only changed sections outside Git."""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path
from archive import INDEX,key
from passages import STORE,digest,parse
from signals import write
from wiki import data,LOCAL,require


def compare_sections(old,new):
    """Keep duplicate headings and reordered blocks. Equal text can reuse draft memory."""
    balance=Counter(r[2] for r in old)
    changed=[]
    for i,h,s in new:
        if balance[s]:
            balance[s]-=1
        else:
            changed.append(dict(part=i,heading=h,signature=s))
    return dict(changed=changed,removed=sum(balance.values()),reused=len(new)-len(changed))


def inspect(page,db,chapters,floors):
    pid,rev,title=page['pageid'],page['revid'],page['title']
    require(page['ns']==0 and all(type(n)==int and n>0 for n in (pid,rev)),'identity')
    require(isinstance(title,str) and 0<len(title)<512 and '\n' not in title,'title')
    raw=page['content']
    require(isinstance(raw,str) and len(raw.encode())<=12000000 and
            digest(raw)==page['sha256'],'body digest')
    date=datetime.fromisoformat(page['timestamp'])
    require(date.tzinfo is not None,'UTC offset required')
    prior=db.execute('select ns,title,rev,stamp,digest from pages where id=?',(pid,)).fetchone()
    require(not prior or prior[0]==0,'namespace changed')
    floor=max(floors.get(key(title),0),floors.get(key(prior[1]),0) if prior else 0,prior[2] if prior else 0)
    row=dict(id=pid,revision=rev,title=title,known=floor,previous=prior[1] if prior else None)
    if rev<floor or (prior and date<datetime.fromisoformat(prior[3])):
        return dict(row,status='older'),[]
    if prior and prior[2]==rev:
        require(prior[4]==hashlib.sha1(raw.encode()).hexdigest(),'immutable revision mismatch')
        return dict(row,status='same' if key(title)==key(prior[1]) else 'rename'),[]
    owner=db.execute('select id from pages where ns=0 and title=?',(title.replace('_',' '),)).fetchone()
    if owner and owner[0]!=pid:
        return dict(row,status='title-conflict'),[]
    if not raw.strip():
        return dict(row,status='empty'),[]
    _,_,_,parts,_=parse((pid,rev,title,raw))
    old=chapters.execute('select part,heading,signature from section where id=? order by part',(pid,)).fetchall()
    diff=compare_sections(old,[(i,p[0],digest(p[2])) for i,p in enumerate(parts)])
    payload=[dict(**c,raw=parts[c['part']][2]) for c in diff['changed']]
    return dict(row,**diff,status='new' if not prior else 'updated'),payload


def stage(path):
    raw=path.read_bytes()
    require(len(raw)<128000000,'split large exports into batches')
    batch=json.loads(raw)
    require(batch['site']=='wiki.warframe.com' and batch.get('sourceReview','').strip(),'source record missing')
    home=LOCAL/'revisions'/hashlib.sha256(raw).hexdigest()
    floors={key(t['title']):max(map(int,t['revisions']),default=0) for t in data('wiki-index.json')}
    with closing(sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)) as db, \
         closing(sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)) as book:
        version=data('archive.json')['revision']
        require(db.execute('select revision from snapshot').fetchone()[0]==version==
                book.execute('select revision from source').fetchone()[0],'baseline mismatch')
        reports={}
        pending={}
        for p in batch['pages']:
            report,blocks=inspect(p,db,book,floors)
            pid=str(report['id'])
            require(pid not in reports,'duplicate page')
            reports[pid]=report
            if blocks:
                pending[pid]=blocks
    home.mkdir(parents=True,exist_ok=True)
    write(home/'changed.json',pending)
    write(home/'review.json',dict(baseline=version,pages=reports))
    print('candidate pages',len(reports),'bodies with new sections',len(pending),home.name)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('path',type=Path)
    stage(cli.parse_args().path)
