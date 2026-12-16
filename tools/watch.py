"""Run independent read-only update checks. Never publish, schedule or send notifications."""
from datetime import datetime,timezone
from difflib import SequenceMatcher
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


def article_text(html):
    return ' '.join(unescape(re.sub('<[^>]*>', ' ', html)).split())


def paragraph_hashes(html):
    html=re.sub(r'<(style|script)\b[^>]*>.*?</\1>', ' ', html, flags=re.I|re.S)
    html=re.sub(r'<[^>]*$', '', html)
    blocks=re.split(r'</(?:p|li|h[1-6]|tr)\s*>', html, flags=re.I)
    return [hashlib.sha256(text.encode()).hexdigest() for block in blocks if (text:=article_text(block))]


def compare_paragraphs(previous, current):
    return [
        dict(kind=kind,previous=[old_start,old_end],current=[new_start,new_end])
        for kind,old_start,old_end,new_start,new_end in
        SequenceMatcher(None,previous,current,autojunk=False).get_opcodes()
        if kind!='equal'
    ]


def patches(paragraphs):
    """Keep the original full-page fingerprint while recording precise body blocks separately."""
    html=read(BASE).decode()
    versions={k for k in re.findall(r'/patch-notes/pc/(\d+(?:-\d+){2,3})"',html)}
    require('45-0-0' in versions and len(versions)>=4,'patch index missing')
    last=max(versions,key=lambda v:tuple(map(int,v.split('-'))))
    keys=set(data('patches.json')['notes']) | {last}
    keys.update(k for k in versions if tuple(map(int,k.split('-')))>(45,0,3))
    out={}
    for v in sorted(keys):
        url=BASE+'/pc/'+v
        page=read(url).decode()
        payload=page.split('<div class="content">',1)
        require(len(payload)==2 and 'detail-navigation' in payload[1],v)
        body=payload[1].split('detail-navigation')[0]
        text=article_text(body)
        require((len(text)>100 and v.replace('-','.') in page) or (len(text)>10000 and v in ('34-0-0','35-5-0','37-0-0','38-5-0','42-0-0','45-0-0')),v)
        out[v]=dict(url=url,sha256=hashlib.sha256(text.encode()).hexdigest())
        paragraphs[v]=paragraph_hashes(body)
    return dict(latest=last,notes=out)


def record_paragraphs(approved, observed, now, paragraphs):
    store=WATCH/'patch-paragraphs'
    store.mkdir(exist_ok=True,parents=True)
    report={}
    for version, blocks in paragraphs.items():
        fingerprint=now[version]['sha256']
        current=store/f'{version}-{fingerprint}.json'
        item=dict(sha256=fingerprint,blocks=len(blocks),baseline='unavailable',
                  approvedSha256=approved.get(version,{}).get('sha256'))
        for label, notes in [('approved',approved),('prior observation',observed)]:
            predecessor=notes.get(version,{}).get('sha256','')
            if not re.fullmatch('[0-9a-f]{64}',predecessor):
                continue
            candidate=store/f'{version}-{predecessor}.json'
            if candidate.exists():
                item.update(baseline=label,baselineSha256=predecessor,
                            changes=compare_paragraphs(json.loads(candidate.read_text('utf8')),blocks))
                break
        if not current.exists():
            write(current,blocks)
        report[version]=item
    write(WATCH/'patch-paragraph-report.json',report)


def patch_check():
    previous=data('patches.json')
    paragraphs={}
    now=patches(paragraphs)
    changes=classify(previous['notes'],now['notes'])
    observed=WATCH/'observed-patches.json'
    prior=json.loads(observed.read_text('utf8'))['notes'] if observed.exists() else {}
    record_paragraphs(previous['notes'],prior,now['notes'],paragraphs)
    write(observed,now)
    return dict(status='candidate' if changes else 'unchanged',changed=changes,version=now['latest'])


def localized_digest(html):
    body=html.split('<div class="content">',1)
    require(len(body)==2 and 'detail-navigation' in body[1],'article structure')
    text=body[1].split('detail-navigation')[0]
    text=re.sub(r'<(style|script)\b[^>]*>.*?</\1>',' ',text,flags=re.I|re.S)
    text=' '.join(unescape(re.sub('<[^>]*>',' ',text)).split())
    require(len(re.findall('[一-龥]',text))>=10000,'unexpected language or incomplete article')
    return hashlib.sha256(text.encode()).hexdigest()


def terminology():
    baseline=data('zh-patches.json')
    now={}
    for version,original in baseline.items():
        url='https://www.warframe.com/zh-hans/patch-notes/pc/'+version
        require(original['url']==url,'language source')
        now[version]=dict(url=url,sha256=localized_digest(read(url).decode()))
    changes=classify(baseline,now)
    write(WATCH/'observed-zh.json',now)
    return dict(status='candidate' if changes else 'unchanged',changed=changes,
                topics=['perita-rebellion','tauron-strike'] if changes else [])


def github_read(url):
    """Optional maintenance mode. Limit gh to the fixed public repository only."""
    import subprocess
    path=url.removeprefix(URL+'/')
    require(url.startswith(URL+'/') and re.fullmatch(r'commits/dev|git/trees/[0-9a-f]{40}\?recursive=1',path),'endpoint')
    return subprocess.check_output(['gh','api','--hostname','github.com',url.removeprefix('https://api.github.com/')],
                                   timeout=45,stderr=subprocess.DEVNULL)


def modules(fetch=read):
    rev=json.loads(fetch(URL+'/commits/dev'))['sha']
    old=data('modules.json')
    changes=classify(old['blobs'],tree(rev,fetch))
    affected=[]
    for t in data('tau.json'):
        if (t.get('module') and 'DropTables-data' in changes) or 'Version-data' in changes:
            affected.append(t['id'])
    groups=[m for m in changes if m.startswith('Enemies-data-')]
    return dict(status='candidate' if changes else 'unchanged',revision=rev,changed=changes,
                topics=affected,enemyGroups=groups,
                skillReview=any(k in changes for k in ('Ability-data','Mods-data')))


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
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--github-cli',action='store_true',help='Read the two module metadata endpoints via gh')
    args=parser.parse_args()
    WATCH.mkdir(exist_ok=True,parents=True)
    results=observe(dict(snapshot=release,modules=(lambda:modules(github_read)) if args.github_cli else modules,publicExport=exports,patches=patch_check,zh=terminology))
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
