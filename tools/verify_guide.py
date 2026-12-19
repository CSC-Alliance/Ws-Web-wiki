"""Local preflight for recurring acquisition sentences. Never approve or publish a draft."""
from collections import Counter,defaultdict
from contextlib import closing
import json
import re
import sqlite3
from concordance import candidate
from atlas import paired
from desk import connect,STORE
from wiki import DB,LOCAL


def inspect(db,source,terms,ranks):
    for row in db.execute("select * from jobs where topic='guide' order by title,key"):
        proposal=candidate(row)
        if not proposal:
            continue
        name,text=proposal
        evidence=[]
        notes=[]
        for en,zh in json.loads(row['terms']):
            if terms.get(en)!={zh}:
                notes.append([en,'term',sorted(terms.get(en,set()))])
        for c in db.execute('select * from context where key=? order by id,part,line',(row['key'],)):
            part=source.execute('select plain from section where id=? and rev=? and part=? and signature=?',
                (c['id'],c['rev'],c['part'],c['signature'])).fetchone()
            if not part or part[0].count(row['en'])!=1 or c['heading'] not in ('Acquisition','Incarnon Genesis'):
                notes.append([c['title'],'context',c['part']])
            if name in ('段位条件','接收条件'):
                old=int(re.search('[0-9]+',row['en'])[0])
                now=ranks.get(c['title'],set())
                if not now:
                    notes.append([c['title'],'current mastery reference unavailable',old])
                elif now!={old}:
                    notes.append([c['title'],'historical requirement vs DE masteryReq',old,sorted(now)])
            evidence.append([c['id'],c['rev'],c['part'],c['line'],c['signature']])
        if len(evidence)!=row['places']:
            notes.append(['position count'])
        yield dict(stamp=row['stamp'],title=row['title'],kind=name,positions=evidence,notes=notes)


def run():
    terms=defaultdict(set)
    ranks=defaultdict(set)
    for key,en,zh in paired('ExportWeapons'):
        if not en.get('codexSecret') and isinstance(en.get('masteryReq'),int):
            ranks[en['name']].add(en['masteryReq'])
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as labels:
        for en,zh in labels.execute('select en,zh from terms'):
            terms[en].add(zh)
    with closing(connect()) as db,closing(sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)) as passages:
        result=list(inspect(db,passages,terms,ranks))
    folder=LOCAL/'desk-review'
    folder.mkdir(exist_ok=True)
    (folder/'guide-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    print(len(result),'groups',sum(len(r['positions']) for r in result),'references',
          dict(Counter(n[1] for r in result for n in r['notes'] if len(n)>1)))


if __name__=='__main__':
    run()
