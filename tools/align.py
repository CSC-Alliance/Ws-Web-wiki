"""Pair exact English passages with unique, structurally matching in-game translations."""
from collections import defaultdict
import json
import re
import sqlite3
from atlas import FACT_TYPES,paired
from passages import STORE
from wiki import LOCAL,require,data

TARGET=LOCAL/'parallel.sqlite'


def eligible(en,zh):
    if not all(isinstance(s,str) for s in (en,zh)):
        return False
    numbers=lambda s:sorted(re.findall(r'[+-]?\d+(?:\.\d+)?%?',s))
    return (22<=len(en)<=1000 and en!=zh and numbers(en)==numbers(zh)
        and bool(re.search('[一-龥]',zh)) and not re.search(r'[<>{}|]|\[\[|/Lotus/',en+zh))


def expressions():
    candidates=defaultdict(lambda:defaultdict(set))
    def record(k,x,y):
        a,b=x.get('description'),y.get('description')
        if eligible(a,b):
            candidates[' '.join(a.split())][' '.join(b.split())].add(k)
    for cat in FACT_TYPES:
        for key,x,y in paired(cat):
            if x.get('codexSecret') or y.get('codexSecret'):
                continue
            record(key,x,y)
            if cat=='ExportWarframes':
                skills={s['abilityUniqueName']:s for s in x['abilities']}
                for skill in y['abilities']:
                    k=skill['abilityUniqueName']
                    if k in skills:
                        record(k,skills[k],skill)
    return {a:(next(iter(b)),sorted(next(iter(b.values())))) for a,b in candidates.items() if len(b)==1}


def run():
    pairs=expressions()
    src=sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)
    require(src.execute('select revision from source').fetchone()[0]==data('archive.json')['revision'],'version')
    temp=TARGET.with_suffix('.building')
    db=sqlite3.connect(temp)
    db.executescript("""drop table if exists parallel;
        create table parallel(id integer,rev integer,part integer,signature text,offset integer,en text,zh text,
          games text,primary key(id,part,offset));""")
    with db:
        for pid,rev,i,sha,text in src.execute("select id,rev,part,signature,plain from section where length(plain)>=22"):
            for m in re.finditer(r'[^\r\n]+',text):
                en=m[0].strip()
                if en not in pairs:
                    continue
                zh,keys=pairs[en]
                db.execute('insert into parallel values(?,?,?,?,?,?,?,?)',
                    (pid,rev,i,sha,m.start(),en,zh,json.dumps(keys)))
    print('eligible, distinct page, matches, distinct texts',len(pairs),db.execute(
        'select count(distinct id),count(*),count(distinct en) from parallel').fetchone())
    db.close()
    src.close()
    temp.replace(TARGET)


if __name__=='__main__':
    run()
