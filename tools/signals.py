"""Audit a public metadata mirror alongside the slower full text source. No Wiki requests."""
import argparse
import hashlib
import json
import re
import time
from urllib.request import urlopen, Request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from wiki import LOCAL, ROOT, data, require

REPO='420gaming420/wf-wiki-module-data'
BASE=LOCAL/'modules'
URL='https://api.github.com/repos/'+REPO
MODULES='''Warframes-data Ability-data Mods-data Blueprints-data Weapons-data-primary Weapons-data-secondary
Weapons-data-melee Resources-data Enemies-data-fornaxdrowners Enemies-data-sumpdazannah Enemies-data-anarchs
Vendors-data Syndicates-data Factions-data Version-data DropTables-data DropTables-JSON-Missions
Acquisition-data Arcane-data GuaranteedRewards-data Companions-data Void-data Honorias-data'''.split()


def read(url,limit=12000000):
    for i in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'WFSpeed-Wiki/1.0 GitHub-source-review'}),timeout=35) as r:
                payload=r.read(limit+1)
            require(len(payload)<=limit,'oversized input')
            return payload
        except OSError as e:
            if i==2 or getattr(e,'code',0) in (403,404,429):
                raise
            time.sleep(2**i)


def write(path,d):
    tmp=path.with_suffix('.next')
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n','utf8')
    tmp.replace(path)


def classify(old,new):
    return {k:('added' if k not in old else 'absent' if k not in new else 'modified')
            for k in sorted(set(old)|set(new)) if old.get(k)!=new.get(k)}


def tree(rev,fetch=None):
    require(re.fullmatch('[0-9a-f]{40}',rev),'revision')
    t=json.loads((fetch or read)(URL+'/git/trees/'+rev+'?recursive=1'))
    require(not t['truncated'] and t['sha']==rev,'tree')
    return {i['path'][12:-5]:i['sha'] for i in t['tree'] if i['path'].startswith('json/Module-')
            and i['path'].endswith('.json') and not i['path'].endswith('.meta.json')}


def inspect(rev,blobs,n):
    home=BASE/rev
    def get(s):
        path=home/(n+s)
        if not path.exists():
            raw=read('https://raw.githubusercontent.com/'+REPO+'/'+rev+'/json/Module-'+n+s)
        else:
            raw=path.read_bytes()
        if s=='.json':
            require(hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()==blobs[n],n)
        val=json.loads(raw)
        if not path.exists():
            path.write_bytes(raw)
        return val,hashlib.sha256(raw).hexdigest()
    obj,h=get('.json')
    meta,mh=get('.meta.json')
    require(meta['status']=='success' and meta['page'].startswith('Module:') and
        meta['page'].replace(':','-').replace('/','-')=='Module-'+n,n)
    stamp=meta['wiki_timestamp']
    require(datetime.fromisoformat(stamp).tzinfo is not None,n)
    return dict(page=meta['page'],stamp=stamp,sha256=h,metadata=mh)


def scan(rev,blobs):
    d=BASE/rev
    d.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(3) as pool:
        selected=dict(zip(MODULES,pool.map(lambda k:inspect(rev,blobs,k),MODULES)))
    out=dict(repo=REPO,revision=rev,blobs=blobs,selected=selected)
    write(d/'lock.json',out)
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['candidate','check','poll'])
    p.add_argument('--revision')
    opts=p.parse_args()
    if opts.mode=='check':
        old=data('modules.json')
        require(scan(old['revision'],old['blobs'])==old,'lock mismatch')
        print('verified',len(old['selected']))
        return
    rev=opts.revision or json.loads(read(URL+'/commits/dev'))['sha']
    blobs=tree(rev)
    BASE.mkdir(exist_ok=True,parents=True)
    lock=ROOT/'data/modules.json'
    old=data('modules.json') if lock.exists() else {}
    delta=classify(old.get('blobs',{}),blobs)
    report=dict(previous=old.get('revision'),current=rev,changed=delta)
    if opts.mode=='candidate':
        candidate=scan(rev,blobs)
        report['older']=[n for n,r in candidate['selected'].items() if
            n in old.get('selected',{}) and r['stamp']<old['selected'][n]['stamp']]
        write(BASE/rev/'review.json',report)
    write(BASE/'observation.json',report)
    print(rev,'tracked',len(blobs),'changed',len(delta))


if __name__=='__main__':
    main()
