"""Offline route crosswalk from published historical identities and pinned references."""
import json
from collections import Counter
from urllib.parse import quote, unquote, urlsplit
from wiki import ROOT, LOCAL, data
from atlas import digest


def title_path(title):
    return '/w/'+'/'.join(quote(part, safe=':') for part in title.replace(' ', '_').split('/'))


def inventory():
    raw=(ROOT/'v3/pages.json').read_bytes()
    manifest=json.loads((ROOT/'v3/manifest.json').read_bytes())
    if digest(raw)!=manifest['files']['pages.json']['sha256']:
        raise ValueError('historical directory integrity')
    pages=json.loads(raw)
    titles={row[0]:pid for pid,row in pages.items()}
    if len(titles)!=len(pages):
        raise ValueError('duplicate historical title')
    refs={}
    for key,ref in data('references.json').items():
        url=urlsplit(ref['url'])
        if url.hostname!='wiki.warframe.com' or not url.path.startswith('/w/'):
            continue
        title=unquote(url.path[3:]).replace(' ','_')
        pid=titles.get(title)
        refs[key]=dict(title=title,path=title_path(title),revision=ref['revision'],
            historicalPageId=pid,
            relation='outside-historical-directory' if pid is None else
                'same-revision' if str(pages[pid][1])==ref['revision'] else 'different-revision')
    routes=[]
    for pid,(title,revision,target,label,anchor) in pages.items():
        if target and str(target) not in pages:
            raise ValueError('missing resolved redirect target '+pid)
        routes.append(dict(pageId=pid,namespace=0,title=title,path=title_path(title),
            revision=revision,state='article' if target is None else
                'unresolved-redirect' if target==0 else 'redirect',
            redirectPageId=target,anchor=anchor))
    return dict(scope='fixed historical main namespace only',snapshot=manifest['snapshot'],
        version=manifest['version'],latestFullSiteDenominator=None,
        counts=dict(Counter(r['state'] for r in routes)),routes=routes,references=refs)


if __name__=='__main__':
    report=inventory()
    folder=LOCAL/'atlas-review'
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/'route-inventory.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pages=len(report['routes']),counts=report['counts'],
        references=dict(Counter(r['relation'] for r in report['references'].values())))))
