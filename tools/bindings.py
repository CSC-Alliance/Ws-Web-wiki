"""Approved patterns are a separate edit surface from materialised, backwards-compatible cards."""
import hashlib
import json
import re


def require(test, key):
    if not test:
        raise ValueError("fact drift: " + key)


def quantity(raw):
    match = re.match(r'^(\d+)(?:X | (?=Endo$))', raw)
    return int(match[1]) if match else 1


def bind(db, entries, bindings, full):
    facts = bindings["facts"]
    approvals = bindings["articles"]
    revisions = bindings["revisions"]
    require(set(approvals) == {a['id'] for a in entries}, "unreviewed article set")
    for source, rev in revisions.items():
        require(db.execute("select revision from sources where id=?", (source,)).fetchone() == (rev,), source)
    for key, row in facts.items():
        scope = [row[x] for x in ("section","origin","stage","reward")]
        payload = json.dumps(scope, ensure_ascii=False, separators=(',',':')).encode()
        require(key == 'rw-' + hashlib.sha256(payload).hexdigest()[:16], key)
        require(quantity(row["reward"]) == row["quantity"], key + ".quantity")
        require(row["positions"] and 0 <= float(row["percent"]) <= 100, key)
        db.execute("insert into facts values (?,?,?,?,?,?,?,?)",
                   (key,*scope,row["quantity"],row["percent"],"drops.html"))
        if full:
            pos = db.execute("""select block,pos from rewards where section=? and origin=? and stage=?
                 and reward=? and percent=? and gate is null order by block,pos""", (*scope,row["percent"])).fetchall()
            require([list(r) for r in pos] == row["positions"], key + " source locations")
            db.executemany("insert into fact_rows values (?,?,?)", [(key,*r) for r in pos])
    for a in entries:
        key = a['id']
        approved = approvals[key]
        require(approved['identity'] == [a[x] for x in ('zh','en','game','type')],key+'.identity')
        require(a.get('cycle') == approved.get('cycle'), key+'.cycle')
        proof = [[facts[k][f] for f in ('origin','stage','reward','percent')] for k in approved['proof']]
        require(sorted(proof) == sorted(a.get('proof',[])),key+'.proof')
        rows = {r['title']:r for r in a['rows']}
        require(len(rows) == len(a['rows']) == len(approved['fields'])-1,key+'.rows')
        for field, spec in approved['fields'].items():
            place = key+'.'+field
            title = spec['title']
            item = a if field == 'summary' else rows.get(title)
            require(item and item['sources']==spec['refs'] and set(spec['refs'])<=revisions.keys(),place+'.sources')
            refs = spec['facts']
            require(set(refs)<=set(approved['proof']),place+'.scope')
            values = {}
            for i,k in enumerate(refs):
                values['p'+str(i)] = facts[k]['percent']+'%'
                values['q'+str(i)] = str(facts[k]['quantity'])
            expected = spec['pattern'].format_map(values)
            actual = item['summary' if field=='summary' else 'value']
            require(actual == expected,place+' '+title+' '+','.join(refs)+' expected '+expected)
            db.execute("insert into fields values(?,?,?,?,?)",(key,field,title,spec['pattern'],expected))
            db.executemany("insert into field_sources values(?,?,?)", [(key,field,s) for s in spec['refs']])
            db.executemany("insert into field_facts values(?,?,?,?)",[(key,field,k,i) for i,k in enumerate(refs)])


def impact(db, key):
    return db.execute("""select distinct article,field from field_facts where fact=?
        union select article,field from field_sources where source=? order by 1,2""", (key,key)).fetchall()
