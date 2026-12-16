"""Optional local audit of an existing consumer export. No writes."""
import json
from collections import Counter
import sqlite3
import sys
from pathlib import Path
from wiki import DB
from collect import digest


def compare(file):
    payload=Path(file).read_bytes()
    items=json.loads(payload)['items']
    expected=Counter((r['section'],r['source'],r.get('rotation',''),k,r['chance'])
                     for k,v in items.items() for r in v['sources'])
    db=sqlite3.connect(DB.as_uri()+'?mode=ro', uri=True)
    actual=Counter(db.execute('select section,origin,stage,reward,cast(percent as real) from rewards'))
    db.close()
    missing,extra=expected-actual,actual-expected
    return dict(reference=digest(payload), rows=actual.total(),missing=missing.total(),
                extra=extra.total(),examples=list(missing)[:3]+list(extra)[:3])


if __name__=='__main__':
    report=compare(sys.argv[1])
    print(json.dumps(report,ensure_ascii=False))
    sys.exit(int(bool(report['missing'] or report['extra'])))
