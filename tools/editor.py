"""Offline editorial boundaries. No automatic publication or remote calls."""
import hashlib
import json
import re
import unicodedata
from collections import Counter

def normalize(s):
    return ''.join(unicodedata.normalize('NFKC',s).casefold().split()).rstrip('?')


def inbox(db, record):
    """Intake of permission-reviewed metadata, not a web crawler."""
    if record.get('approved') is not True or not record.get('proof','').strip():
        raise ValueError('missing review record')
    site = record['site']
    if site not in ('wiki.warframe.com','forums.warframe.com','www.warframe.com'):
        raise ValueError(site)
    pid,rev,title = record['id'],record['revision'],record['title']
    state = record['status']
    deps = sorted(set(record['dependencies']))
    if not all(type(x) is int and x>0 for x in [pid,rev,*deps]) or not title.strip():
        raise ValueError('invalid identity')
    if state not in ('active','redirect','removed') or pid in deps:
        raise ValueError('invalid event')
    proof = record['proof']
    fingerprint = record.get('sha256')
    if not re.fullmatch(r'[0-9a-f]{64}',fingerprint or ''):
        raise ValueError('missing content digest')
    key = (site,pid,rev)
    old = db.execute("select title,fingerprint,status from revisions where site=? and page_id=? and rev=?",key).fetchone()
    if old:
        existing = [r[0] for r in db.execute("select dependency from dependencies where site=? and page_id=? and rev=? order by dependency",key)]
        if old != (title,fingerprint,state) or existing != deps:
            raise ValueError('conflicting immutable revision')
        return []
    query = """WITH RECURSIVE changed(id) AS (
       SELECT ? UNION SELECT d.page_id FROM dependencies d JOIN changed c ON d.dependency=c.id
       WHERE d.site=? AND d.rev=(SELECT max(rev) FROM revisions r WHERE r.site=d.site AND r.page_id=d.page_id)
    ) SELECT id FROM changed ORDER BY id"""
    affected = [r[0] for r in db.execute(query,(pid,site))]
    db.execute("insert into revisions values(?,?,?,?,?,?,?)",(*key,title,fingerprint,state,proof))
    db.executemany("insert into dependencies values(?,?,?,?)",[(*key,k) for k in deps])
    return affected


def check_translation(db, en, zh, ids):
    # Mechanical checks cannot establish semantic correctness. Always require review.
    if not en.strip() or not zh.strip():
        return ['empty']
    errors = []
    for key in ids:
        row = db.execute('select en,zh from terms where id=?',(key,)).fetchone()
        if not row or row[0] not in en or row[1] not in zh:
            errors.append('identity:'+key)
    def tokens(s):
        return Counter(re.findall(r'[+-]?\d+(?:[.,]\d+)*%?|\{[^{}]+\}|https?://[^\s，。]+',
                                  unicodedata.normalize('NFKC',s)))
    if tokens(en)!=tokens(zh):
        errors.append('numbers or placeholders')
    errors.extend(check_attributes(db,en,zh,ids))
    if bool(re.search(r"\b(not|never|no|without|except)\b|n't\b",en,re.I)) != bool(re.search('不|无|未|除外|禁止',zh)):
        errors.append('negation')
    for unit,zhunit in [(r'seconds?|s','秒'),(r'meters?|m','米'),(r'minutes?|min','分钟')]:
        a = re.findall(r'(\d+(?:\.\d+)?)\s*(?:'+unit+r')\b',en)
        b = re.findall(r'(\d+(?:\.\d+)?)\s*'+zhunit,zh)
        if Counter(a)!=Counter(b):
            errors.append('unit:'+zhunit)
    return errors


def check_attributes(db, en, zh, ids):
    """Compare modifier/quantity pairs. Unknown multi-stat syntax needs a human."""
    number = re.compile(r'(?<![\w.])([+-]?\d+(?:\.\d+)?%)', re.ASCII)
    phrases = [('critical chance','暴击几率'),('damage','伤害'),('critical damage','暴击伤害'),
               ('status chance','触发几率'),('multishot','多重射击'),('fire rate','射速')]
    for key in ids:
        row = db.execute('select en,zh from terms where id=?',(key,)).fetchone()
        if row:
            phrases.append(row)
    def pairs(text, lang):
        text = unicodedata.normalize('NFKC', text).casefold()
        result = []
        for clause in re.split(r'[,;，。；、\n]|\band\b|以及',text):
            values = number.findall(clause)
            if not values:
                continue
            tags = sorted((len(p[lang]),p[0]) for p in phrases if p[lang].casefold() in clause)
            label = re.search(r'(?<![a-z])[a-z](?![a-z])',clause)
            subject = tags[-1][1] if tags else label[0] if label else None
            result.extend((subject, v) for v in values)
        return result
    left,right = pairs(en,0),pairs(zh,1)
    if max(len(left),len(right))<2:
        return []
    if any(k is None for k,v in left+right) or len({k for k,v in left})!=len(left):
        return ['multi-stat manual review']
    return [] if Counter(left)==Counter(right) else ['attribute/value mismatch']


def draft(db, record):
    en,zh=record['en'],record['zh']
    if not record.get('segment') or not record.get('ids'):
        raise ValueError('segment and exact identities required')
    issues = check_translation(db,en,zh,record['ids'])
    source_hash = hashlib.sha256(en.encode()).hexdigest()
    db.execute("insert into translations values(?,?,?,?,?,?)",
               (record['segment'],'zh-Hans',source_hash,en,zh,'blocked' if issues else 'candidate'))
    return issues


def lookup(db, term):
    key = normalize(term)
    if not key:
        return []
    return [json.loads(row[0]) for row in db.execute(
        'select body from articles join aliases on article=id where label=? order by id',(key,))]
