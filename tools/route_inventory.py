"""Offline route crosswalk from published historical identities and pinned references."""
import json
from collections import Counter
from urllib.parse import quote, unquote, urlsplit
from wiki import ROOT, LOCAL, data
from atlas import digest


def title_path(title):
    return '/w/'+'/'.join(quote(part, safe=':') for part in title.replace(' ', '_').split('/'))


def source_ids(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in ('source','url') and isinstance(item,str):
                yield item
            if key=='sources' and isinstance(item,list):
                yield from (x for x in item if isinstance(x,str))
            else:
                yield from source_ids(item)
    elif isinstance(value,list):
        for item in value:
            yield from source_ids(item)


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
    public_raw=(ROOT/'v4/lookup.json').read_bytes()
    public_manifest=json.loads((ROOT/'v4/manifest.json').read_bytes())
    if digest(public_raw)!=public_manifest['sha256']:
        raise ValueError('public lookup integrity')
    public=json.loads(public_raw)
    consumers={}
    for entry_id,entry in public['entries'].items():
        for source in set(source_ids(entry)):
            consumers.setdefault(source,[]).append(entry_id)
    foundry_consumers={}
    foundry=public.get('foundry',{})
    for family,parts in foundry.get('frames',{}).items():
        for part in parts:
            for source in set(source_ids(part)):
                foundry_consumers.setdefault(source,[]).append(
                    dict(family=family,entry=part['entry'],evidence=True))
            for rule_id in part['routes']:
                source=foundry['rules'][rule_id]['source']
                foundry_consumers.setdefault(source,[]).append(
                    dict(family=family,entry=part['entry'],rule=rule_id))
    monitor_consumers={}
    for topic in data('tau.json'):
        for source in topic.get('monitorRefs',[]):
            monitor_consumers.setdefault(source,[]).append(topic['id'])
    for key,ref in data('references.json').items():
        url=urlsplit(ref['url'])
        if url.hostname!='wiki.warframe.com' or not url.path.startswith('/w/'):
            continue
        title=unquote(url.path[3:]).replace(' ','_')
        pid=titles.get(title)
        refs[key]=dict(title=title,path=title_path(title),revision=ref['revision'],
            historicalPageId=pid,registeredPageId=ref.get('pageId'),
            publicConsumers=sorted(set(consumers.get(key,[])+consumers.get(ref['url'],[]))),
            monitorConsumers=sorted(monitor_consumers.get(key,[])),
            acquisitionConsumers=foundry_consumers.get(ref['url'],[]),
            relation='outside-historical-directory' if pid is None else
                'unversioned-reference' if ref['revision'] is None else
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
        version=manifest['version'],publicVersion=public_manifest['version'],latestFullSiteDenominator=None,
        counts=dict(Counter(r['state'] for r in routes)),routes=routes,references=refs,
        acquisitionSources=foundry_consumers,
        familiesWithoutRuleSources=sorted(set(foundry.get('frames',{}))-
            {row['family'] for rows in foundry_consumers.values() for row in rows}))


if __name__=='__main__':
    report=inventory()
    folder=LOCAL/'atlas-review'
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/'route-inventory.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pages=len(report['routes']),counts=report['counts'],
        references=dict(Counter(r['relation'] for r in report['references'].values())))))
