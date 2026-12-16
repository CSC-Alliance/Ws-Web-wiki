"""Produce only checked pilot facts. No raw game exports, crawled texts, local state or translations."""
import argparse
import hashlib
from itertools import permutations
from fnmatch import fnmatchcase
import json
import sqlite3
from pathlib import Path
from wiki import ROOT, build, data
from editor import normalize
from calibrate import EXACT
from ingest import read

# Phrases are curated per route. Never infer a match from multiple unrelated paragraphs.
PHRASES = {
 'racket':['黑产 C','黑产轮次','黑产怎么打','黑产C轮怎么打','黑产 C 轮怎么达成','普通黑产','熔城 黑产 C','Racket rotation C'],
 'stock':['万噩枪托','万噩 枪托 黑产','万噩 枪托 蓝图 黑产','万噩 枪托 黑产 C','Vondar Stock','黑产 万噩枪托','万噩 枪托 虚空覆涌'],
 'loki':['Loki 整套','Loki 主蓝图','Loki 商城','Loki 头部','Loki 机体','Loki 头部神经光元'],
 'loki-system':['Loki 系统','Loki 系统 Psamathe','Loki Systems','Loki 系统蓝图 Psamathe'],
 'rhino':['Rhino 机体','Rhino 系统','Rhino 头部','Rhino Fossa'],
 'brysko':['Brysko 机体 蓝图','Brysko 系统 蓝图','Brysko 头部 蓝图','Brysko 机体 长者锈园','Brysko 系统 万生巢','Brysko 头部 终绽休息室','Brysko 主蓝图'],
 'yareli':['Yareli 道场','Yareli 主蓝图','Yareli 部件 道场','Yareli 主蓝图 驭浪者','Yareli 头部 道场','Yareli 系统 道场','Yareli 机体 道场'],
 'u45':['更新45','Tau 更新','Update 45'],
 'tau':['Tau 任务','Tau quest'],
 'lith-a1':['古纪 A1 Forma','Forma 古纪 A1','Lith A1 Forma'],
 'axi-a22':['后纪 A22 Forma','Forma 后纪 A22','Forma x2','Axi A22 Forma','Forma 蓝图 ×2'],
 'serration':['标准 膛线','膛线 标准版','膛线 10级','Serration 10','Standard Serration'],
 'serration-3':['Serration 3','膛线 3级','Beginner Serration','Serration Beginner'],
 'serration-5':['Serration 5','膛线 5级','Intermediate Serration','Serration Intermediate'],
 'wiki-move':['Wiki 迁移','英文维基迁移'],
 'energize':['Arcane Energize','充沛 满级'],
 'vondar':['万噩 段位'],
}
EXCLUSIONS = {'Yareli 主蓝图 道场':('yareli','主蓝图来自《驭浪者》。道场研究提供三张部件蓝图。'),
              'Yareli 道场 主蓝图':('yareli','道场提供部件。主蓝图来自《驭浪者》。')}


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',',':'))+'\n').encode()


def usage():
    rules=data("usage.json")
    result={}
    for source in {**data("sources.lock.json"),**data("references.json")}:
        matched=[k for k,globs in rules['assign'].items() if any(fnmatchcase(source,g) for g in globs)]
        if len(matched)!=1:
            raise ValueError('unclassified source '+source)
        result[source]=dict(zip(rules['fields'],rules['profiles'][matched[0]],strict=True))
    return result


def catalog(db, full=False):
    approvals = data("bindings.json")
    refs = {**data('sources.lock.json'), **data('references.json')}
    sources = {k:dict(refs[k],revision=v) for k,v in approvals['revisions'].items()}
    policies=usage()
    for k in sources:
        if policies[k]['public_export'] not in ('pilot_facts','citation') or policies[k]['downstream']!='pilot_read':
            raise ValueError('not distributable: '+k)
        sources[k]['usage']=policies[k]['public_export']
    articles = {}
    for body, in db.execute("select body from articles order by rowid"):
        raw=json.loads(body)
        c={k:raw[k] for k in ('id','zh','en','type','game','links','alias','summary','reviewed','sources')}
        c['rows']=[{k:r[k] for k in ('title','value','sources')} for r in raw['rows']]
        if 'cycle' in raw:
            c['cycle']=raw['cycle']
        approved=approvals['articles'][c['id']]
        c['facts']=approved['proof']
        c['fields']={f:{'title':spec['title'],'facts':spec['facts'],'sources':spec['refs']}
                     for f,spec in approved['fields'].items()}
        articles[c['id']]=c
    articles['serration']['variant']='标准版 · 最高 10 级'
    for level, name in ((3,'Beginner'),(5,'Intermediate')):
        key=EXACT['Serration@'+str(level)]
        if full:
            row=next(i for i in read('ExportUpgrades_zh.json')['ExportUpgrades'] if i['uniqueName']==key)
            if row['fusionLimit']!=level or row['name']!='膛线':
                raise ValueError(key)
        sid='serration-'+str(level)
        refs_mod=['ExportUpgrades_zh.json']
        articles[sid]=dict(id=sid, zh='膛线',en='Serration',type='Mod',game=key,variant=f'{name} · 最高 {level} 级',
          summary=f'{name} 对应的膛线最高 {level} 级。标准版满级数值不适用于这条记录。',
          sources=refs_mod,alias=[],links=['serration'],facts=[],fields={
              'summary':dict(title='summary',facts=[],sources=refs_mod),
              'variant':dict(title='版本',facts=[],sources=refs_mod)},
          rows=[dict(title='版本',value=name,sources=refs_mod)],reviewed=articles['serration']['reviewed'])
    index={}
    for key,c in articles.items():
        for term in [c['zh'],c['en'],*c['alias'],*PHRASES.get(key,[])]:
            # Only permute reviewed combinations. Never combine labels from distinct routes.
            phrases=[term]
            if term in PHRASES.get(key,[]) and 2<=len(term.split())<=4:
                phrases.extend(''.join(parts) for parts in permutations(term.split()))
            for phrase in phrases:
                ids=index.setdefault(normalize(phrase),[])
                if key not in ids:
                    ids.append(key)
    return dict(schema=1, entries=articles,index=index,facts=approvals['facts'],sources=sources,
                exclusions={normalize(''.join(parts)):list(v) for k,v in EXCLUSIONS.items()
                            for parts in permutations(k.split())})


def query(bundle,term):
    q=normalize(term)
    if q in bundle['exclusions']:
        link,reason=bundle['exclusions'][q]
        return {'status':'conflict','ids':[],'reason':reason,'see':link}
    ids=bundle['index'].get(q,[])
    return dict(status='match' if len(ids)==1 else 'choose' if ids else 'missing',ids=ids)


def package(db, full=False):
    records=catalog(db,full)
    payload=encode(records)
    digest=hashlib.sha256(payload).hexdigest()
    manifest=dict(schema=1,version='v1-'+digest[:16],scope='pilot',entries=len(records['entries']),
                  path='catalog.json',sha256=digest,bytes=len(payload),
                  attribution='CSC-Alliance · independent Warframe community pilot. See NOTICE.md and field sources.',
                  update='full',removed=[],dropDate=data('baseline.json')['de_date'])
    return {'catalog.json':payload,'manifest.json':encode(manifest)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    db=sqlite3.connect(':memory:')
    report=build(db,args.write)
    if args.write and json.loads(json.dumps(report))!=data('baseline.json'):
        raise ValueError('baseline drift')
    for name,body in package(db,args.write).items():
        path=ROOT/'v1'/name
        if args.write:
            path.write_bytes(body)
        if path.read_bytes()!=body:
            raise ValueError('stale public file: '+name)
        print(name,len(body))
