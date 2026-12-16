"""Run independent read-only update checks. Never publish, schedule or send notifications."""
from datetime import datetime,timezone
from html import unescape
import hashlib
import json
import re
import sqlite3
import archive
from changes import check_de
from signals import URL,read,tree,classify,write
from wiki import LOCAL,data,require

BASE='https://www.warframe.com/en/patch-notes'
WATCH=LOCAL/'watch'


def patches():
    html=read(BASE).decode()
    versions={k for k in re.findall(r'/patch-notes/pc/(\d+(?:-\d+){2,3})"',html)}
    require('45-0-0' in versions and len(versions)>=4,'patch index missing')
    last=max(versions,key=lambda v:tuple(map(int,v.split('-'))))
    keys=set(['45-0-'+str(i) for i in range(4)]+[last])
    keys.update(k for k in versions if tuple(map(int,k.split('-')))>(45,0,3))
    out={}
    for v in sorted(keys):
        url=BASE+'/pc/'+v
        page=read(url).decode()
        payload=page.split('<div class="content">',1)
        require(len(payload)==2 and 'detail-navigation' in payload[1],v)
        text=' '.join(unescape(re.sub('<[^>]*>',' ',payload[1].split('detail-navigation')[0])).split())
        require((len(text)>100 and v.replace('-','.') in page) or (len(text)>10000 and v=='45-0-0'),v)
        out[v]=dict(url=url,sha256=hashlib.sha256(text.encode()).hexdigest())
    return dict(latest=last,notes=out)


def patch_check():
    previous=data('patches.json')
    now=patches()
    changes=classify(previous['notes'],now['notes'])
    write(WATCH/'observed-patches.json',now)
    return dict(status='candidate' if changes else 'unchanged',changed=changes,version=now['latest'])


def modules():
    rev=json.loads(read(URL+'/commits/dev'))['sha']
    old=data('modules.json')
    changes=classify(old['blobs'],tree(rev))
    affected=[]
    for t in data('tau.json'):
        if (t.get('module') and 'DropTables-data' in changes) or 'Version-data' in changes:
            affected.append(t['id'])
    groups=[m for m in changes if m.startswith('Enemies-data-')]
    return dict(status='candidate' if changes else 'unchanged',revision=rev,changed=changes,
                topics=affected,enemyGroups=groups)


def release():
    rev=archive.poll()
    return dict(status='unchanged' if rev==data('archive.json')['revision'] else 'candidate',revision=rev)


def exports():
    records=check_de(data('sources.lock.json'))
    flags={r['status'] for r in records.values()}
    return dict(status='unavailable' if 'unavailable' in flags else 'candidate' if 'changed' in flags else 'unchanged',
                records=records)


def observe(probes):
    out={}
    for name,fn in probes.items():
        try:
            out[name]=fn()
        except Exception as ex:
            out[name]=dict(status='unavailable',reason=type(ex).__name__)
    return out


if __name__=='__main__':
    WATCH.mkdir(exist_ok=True,parents=True)
    results=observe(dict(snapshot=release,modules=modules,publicExport=exports,patches=patch_check))
    now=datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(WATCH/'events.sqlite') as db:
        db.executescript("""create table if not exists history(at text, source text, status text, payload text);
           create table if not exists queue(id text primary key,source text,seen text,payload text);""")
        for k,r in results.items():
            payload=json.dumps(r,sort_keys=True)
            db.execute('insert into history values(?,?,?,?)',(now,k,r['status'],payload))
            if r['status']=='candidate':
                key=hashlib.sha256((k+payload).encode()).hexdigest()
                db.execute('insert or ignore into queue values(?,?,?,?)',(key,k,now,payload))
    write(WATCH/'report.json',dict(observed=now,checks=results))
    print({k:r['status'] for k,r in results.items()})
    if any(r['status']=='unavailable' for r in results.values()):
        raise SystemExit(2)
