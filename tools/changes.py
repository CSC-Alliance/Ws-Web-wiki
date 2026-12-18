"""Read DE snapshot metadata on demand. Compare local revisions without visiting Wiki or sending alerts."""
import argparse
import lzma
from collections import defaultdict
import json
from pathlib import Path
import sqlite3
import tempfile
from urllib.parse import unquote, urlsplit
from collect import LOCAL, download, manifest
from impact import audit
from wiki import DB, data

SITE='wiki.warframe.com'


def check_de(lock,get=download):
    result={}
    with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
        for name in ('index_en.txt.lzma','index_zh.txt.lzma','drops.html'):
            spec=lock[name]
            try:
                _,_,sha=get((name,spec['url'],None),Path(tmp))
                raw=(Path(tmp)/name).read_bytes()
                item=dict(status='unchanged' if sha==spec['sha256'] else 'changed',
                          previous=spec['sha256'],observed=sha)
                if name.startswith('index'):
                    lang=name[6:8]
                    nxt=manifest(raw,lang)
                    prior={k:v['url'] for k,v in lock.items() if k.endswith('_'+lang+'.json')}
                    item['changedFiles']=sorted(k for k in nxt.keys()|prior.keys() if nxt.get(k)!=prior.get(k))
                elif b'<h3' not in raw or b'Missions:' not in raw or b'Relics:' not in raw:
                    raise ValueError('unexpected response')
            except (ValueError,OSError,EOFError,lzma.LZMAError) as error:
                item=dict(status='unavailable',reason=type(error).__name__)
            result[name]=item
    return result


def inventory(db):
    # Use exact historical titles to discover page IDs, then follow only those IDs across renames.
    pages=defaultdict(set)
    latest={}
    recovered=set()
    for pid,rev,title,state in db.execute(
        'select page_id,rev,title,status from revisions where site=? order by page_id,rev',(SITE,)):
        pages[title.replace(' ','_')].add(pid)
        prior=latest.get(pid)
        if prior and prior[2] in ('removed','redirect') and state=='active':
            recovered.add(pid)
        latest[pid]=(rev,title,state)
    deps=defaultdict(set)
    for pid,rev,dep in db.execute('select page_id,rev,dependency from dependencies where site=?',(SITE,)):
        if latest[pid][0]==rev:
            deps[pid].add(dep)
    refs=defaultdict(list)
    for key,x in data('references.json').items():
        url=urlsplit(x['url'])
        if url.hostname==SITE:
            refs[unquote(url.path.split('/w/')[-1])].append(audit(db,key))
    output=[]
    for page in data('wiki-index.json'):
        title=page['title']
        old=[int(v) for v in page['revisions']]
        ids=pages[title]
        row=dict(page,consumers=refs[title],state='historical-only')
        if len(ids)>1:
            row.update(state='ambiguous',ids=sorted(ids))
        elif ids:
            pid=next(iter(ids))
            rev,now,status=latest[pid]
            seen=set()
            stack=[pid]
            while stack:
                dep=stack.pop()
                if dep in seen:
                    continue
                seen.add(dep)
                stack.extend(deps[dep]-seen)
            seen.remove(pid)
            state=status if status!='active' else (
                'renamed' if now.replace(' ','_')!=title else
                'recovered' if pid in recovered else
                'unversioned' if not old else 'newer' if rev>max(old) else
                'same-revision' if rev==max(old) else 'older-input')
            row.update(state=state,pageId=pid,observedRevision=rev,observedTitle=now,
                dependencies=[dict(id=i,revision=latest[i][0] if i in latest else None) for i in sorted(seen)])
        output.append(row)
    return output


def diff(before,after):
    prior={r['title']:r for r in before}
    return [r['title'] for r in after if r!=prior.get(r['title'])]+sorted(prior.keys()-{r['title'] for r in after})


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--check-de',action='store_true')
    opts=p.parse_args()
    db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
    rows=inventory(db)
    dest=LOCAL/'atlas-review'/'changes.json'
    dest.parent.mkdir(exist_ok=True,parents=True)
    prior=json.loads(dest.read_bytes()) if dest.is_file() else {}
    report=dict(pages=rows,changed=diff(prior.get('pages',rows),rows),initial=not prior,notify=False)
    if opts.check_de:
        report['de']=check_de(data('sources.lock.json'))
    tmp=dest.with_suffix('.next')
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    tmp.replace(dest)
    print('indexed',len(rows),'changed',len(report['changed']),'historical-only',
          sum(r['state']=='historical-only' for r in rows))
    if opts.check_de:
        print({k:v['status'] for k,v in report['de'].items()})
        if any(v['status']=='unavailable' for v in report['de'].values()):
            raise SystemExit(2)


if __name__=='__main__':
    main()
