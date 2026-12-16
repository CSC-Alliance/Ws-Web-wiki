"""Offline report for scoped review. A changed source is a lead, not a new published value."""
import argparse
import json
import sqlite3
from wiki import build
from bindings import impact


def audit(db,key):
    if not db.execute('select 1 from sources where id=? union select 1 from facts where id=?',(key,key)).fetchone():
        raise ValueError('unknown source or fact: '+key)
    rows=impact(db,key)
    if key=='drops.html':
        rows=sorted(set(rows)|set(db.execute('select article,field from field_facts')))
    ids=sorted(set(a for a,_ in rows))
    related=sorted({a for k in ids for a, in db.execute('select article from edges where related=?',(k,))}-set(ids))
    return dict(key=key,fields=rows,review=ids,linkCheck=related,
                action='review-only',notify=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('key')
    args=p.parse_args()
    db=sqlite3.connect(':memory:')
    build(db,False)
    print(json.dumps(audit(db,args.key),indent=2,ensure_ascii=False))
