"""Build a local SQLite snapshot, check evidence, query or render the pilot."""
import argparse
import json
import os
import sqlite3
import tempfile
import re
from pathlib import Path
from collect import ROOT, LOCAL, digest
from ingest import verify, terms, drops, raw, read
from editor import normalize, lookup, inbox, draft

DB = LOCAL/'wiki.sqlite'


def data(file):
    return json.loads((ROOT/'data'/file).read_bytes())


def require(test, what):
    if not test:
        raise ValueError(what)


def term_lookup(db, query):
    """Search exact DE labels, stable IDs, and local-only WFCD comparison labels."""
    return db.execute('select * from terms where en=? or zh=? or alternate=? or id=? order by id',
                      (query,)*4).fetchall()


def articles(db, full):
    refs = data('references.json')
    for key,x in refs.items():
        db.execute('insert into sources values(?,?,?,?)',(key,x['url'],x['revision'],x['licenseReview']))
    entries = data('entries.json')
    for a in entries:
        key = a['id']
        proof = a.get('proof',[])
        if proof:
            require(len({tuple(x) for x in proof})==len(proof),key)
            found = set(re.findall(r'(\d+\.\d+)%',a['summary']+' '.join(x['value'] for x in a['rows'])))
            require(found <= {r[3] for r in proof},'unmatched probability: '+key)
            for origin,stage,reward,chance in proof:
                if full:
                    require(db.execute('select 1 from rewards where origin=? and stage=? and reward=? and percent=? and gate is null',
                                       (origin,stage,reward,chance)).fetchone(),'reward drift: '+key)
        require(a['zh'].strip() and a['en'].strip() and a['type'] and a['rows'] and
                10 <= len(a['summary']) <= 150, key)
        db.execute('insert into articles values(?,?,?,?,?,?,?)',
                   (key,a['type'],a['zh'],a['en'],a['summary'],json.dumps(a,ensure_ascii=False),a['reviewed']))
        labels = {normalize(s) for s in [a['zh'],a['en'],*a['alias']]}
        if proof:
            db.execute('insert into citations values(?,?,?)',(key,'proof','drops.html'))
        require('' not in labels,key)
        db.executemany('insert into aliases values(?,?)',[(s,key) for s in labels])
        for field,part in [('summary',a), *[(str(i),r) for i,r in enumerate(a['rows'])]]:
            require(part['sources'] and (field=='summary' or part['title'] and part['value']),key)
            for sid in part['sources']:
                db.execute('insert into citations values(?,?,?)',(key,field,sid))
        game = a['game']
        if game:
            db.execute('insert into identities values(?,?)',(key,game))
            if full:
                t = db.execute('select en,zh from terms where id=?',(game,)).fetchone()
                if not t:
                    t = db.execute('select en,zh from terms join recipes on terms.id=product where recipes.id=?',(game,)).fetchone()
                    require(t and a['en']==t[0]+' Blueprint' and normalize(a['zh'])==normalize(t[1]+'蓝图'),key)
                else:
                    require(t==(a['en'],a['zh']),key)
    for a in entries:
        db.executemany('insert into edges values(?,?)',[(a['id'],v) for v in a['links']])
    return entries


def build(db,full):
    db.executescript((ROOT/'data/schema.sql').read_text('utf8'))
    for item in data('wiki-index.json'):
        require(item['url'].startswith('https://wiki.warframe.com/w/'),item['title'])
        db.execute('insert into wiki_index values(?,?,?,?)',
                   (item['title'],item['url'],json.dumps(item['revisions']),json.dumps(item['sections'])))
    report = {}
    if full:
        lock=verify(db)
        terms(db,lock)
        report['de_date']=drops(db)
    else:
        for f,x in data('sources.lock.json').items():
            db.execute("insert into sources values(?,?,?,?)",(f,x['url'],x['sha256'],'reference only'))
    from bindings import bind
    bind(db, articles(db,full), data('bindings.json'), full)
    require(not db.execute('pragma foreign_key_check').fetchall(),'broken reference')
    require(db.execute('pragma integrity_check').fetchone()==('ok',),'SQLite integrity')
    for table in ('articles','edges','identities','sources','citations','terms','rewards','recipes'):
        report[table] = db.execute('select count(*) from '+table).fetchone()[0]
    for table,field in [('terms','comparison'),('review','reason'),('rewards','section')]:
        report[field]=dict(db.execute('select '+field+',count(*) from '+table+' group by 1 order by 1'))
    report['unique_rewards']=db.execute('select count(distinct reward) from rewards').fetchone()[0]
    report['same_language']=db.execute('select count(*) from terms where en=zh').fetchone()[0]
    report['ambiguous_en']=db.execute('select count(*) from (select en from terms group by en having count(*)>1)').fetchone()[0]
    report['term_deltas']=db.execute("select id,en,zh,alternate from terms where comparison='different' order by id").fetchall()
    db.commit()
    return report


def preserve_editorial(db,previous):
    db.execute('ATTACH DATABASE ? AS prior',(str(previous),))
    with db:
        for table in ('revisions','dependencies','translations'):
            db.execute('insert into '+table+' select * from prior.'+table)
    db.execute('DETACH DATABASE prior')


def publish_local():
    LOCAL.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
        target=Path(temp)/'next.sqlite'
        db=sqlite3.connect(target)
        try:
            report=build(db,True)
            expected=ROOT/'data/baseline.json'
            if expected.exists():
                require(json.loads(json.dumps(report))==data('baseline.json'),'Unexpected baseline; review candidate before replacing')
            if DB.exists():
                preserve_editorial(db,DB)
        finally:
            db.close()
        os.replace(target,DB)
    (LOCAL/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps(report,ensure_ascii=False))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['build','query','search','terms','rewards','preview','inbox','draft'])
    p.add_argument('arg',nargs='?')
    a=p.parse_args()
    if a.command=='build':
        publish_local()
        return
    if not DB.is_file():
        p.error('run build first')
    if a.command!='preview' and not a.arg:
        p.error('missing query or local file')
    db=sqlite3.connect(DB)
    db.execute('PRAGMA foreign_keys=ON')
    with db:
        if a.command in ('query','search'):
            from release import catalog, query
            bundle=catalog(db,True)
            match=query(bundle,a.arg)
            old={row['id']:row for row in lookup(db,a.arg)}
            result=match if a.command=='search' else [old.get(k,bundle['entries'][k]) for k in match['ids']]
        elif a.command=='terms':
            result=term_lookup(db,a.arg)
        elif a.command=='rewards':
            result=db.execute('select * from rewards where reward=? or origin=? order by block,pos',(a.arg,)*2).fetchall()
        elif a.command=='preview':
            from render import render
            result=render(db)
        else:
            fn=inbox if a.command=='inbox' else draft
            values=json.loads(Path(a.arg).read_bytes())
            result=[fn(db,r) for r in values]
    db.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
