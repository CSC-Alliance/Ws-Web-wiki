"""Local only. Exact sentence families, risk checks and live concordance of reviewed sources."""
import csv
import hashlib
from pathlib import Path
import json
import re
from collections import Counter
from contextlib import closing
from desk import connect,INBOX
from wiki import LOCAL
from modifiers import compare,missing_restrictions

LABS={'Tenno':'Tenno','Bio':'生物','Energy':'能源','Chem':'化学'}
CHECKS=[
    ('否定',r"\b(?:not|never|no|without|cannot|neither|unless)\b|n't\b",'不|无|非|未|没|禁|免|无法|除非|无需|切勿|否则|以外'),
    ('上限',r'\b(?:(?<!stand )up to|at most|no more than)\b','最高|至多|最多|上限|不超过|高达|最大|可达|为止'),
    ('下限',r'\b(?:at least|or more|no less than)\b','至少|起|最低|以上|及更高|不低于|不少于'),
    ('例外',r'\b(?:except|excluding|other than|with the exception of)\b','除|例外|以外|不包括|不适用'),
    ('历史条件',r'\b(?:formerly|previously|originally|prior to|used to be)\b','原|曾|早期|之前|过去|最初|以前|此前|一度|先前|旧'),
    ('时长',r'\b(?:seconds|minutes?|hours?)\b|(?:\b(?:per|a|one|every|each)|\d)[ -]+second(?!\s+chances?\b)','秒|分钟|小时|时长|分内')]
GUARDS=[(k,re.compile(a,re.I),re.compile(b)) for k,a,b in CHECKS]


# DE Simplified Chinese event notice names Operation: Scarlet Spear 猩红之矛.
# This is an evidence-backed context cue, never a replacement or an item ID.
# https://www.warframe.com/zh-hans/news/operatsiya-aloe-kope-ru
CONTEXT_TERMS=(('Scarlet Spear','猩红之矛'),)


def term_hints(en,zh,terms):
    # A shorter label inside a correctly translated longer label is not independent
    # evidence. Suppress it only when every occurrence is covered; a standalone
    # occurrence remains a hint. These strings are cues, not resolved game IDs.
    pairs=list(dict.fromkeys((source,target) for source,target in terms if source and target))
    guards=pairs+[(source,target) for source,target in CONTEXT_TERMS if source in en and target in zh]
    spans={source:[(m.start(),m.end()) for m in re.finditer(re.escape(source),en)] for source,_ in guards}
    for source,target in CONTEXT_TERMS:
        if (source,target) in guards and (source,target) not in pairs:
            spans[source]=[(m.start(),m.end()) for m in re.finditer(
                r'(?<![A-Za-z0-9])'+re.escape(source)+r'(?![A-Za-z0-9])',en)]
    flags=[]
    for source,target in pairs:
        if target in zh or not spans[source]:
            continue
        covered=[]
        for a,b in spans[source]:
            covered.append(any(other!=source and translated in zh and
                               any(c<=a and b<=d for c,d in spans[other])
                               for other,translated in guards))
        if not all(covered):
            flags.append('术语候选未出现 · '+source+' → '+target)
    return flags


def risk(en,zh,terms=()):
    flags=[name for name,pattern,expected in GUARDS if pattern.search(en) and not expected.search(zh)]
    flags.extend(term_hints(en,zh,terms))
    flags.extend('条件缺失或表述不明 · '+label for label in missing_restrictions(en,zh))
    issue = compare(en, zh)
    if issue:
        flags.append({'numbers': '数字或单位', 'ambiguous': '属性归属待核对',
                      'mismatch': '属性数值错位'}[issue.code])
    return flags


def closed(en,terms):
    """Require all variable names to appear in this segment's resolved bilingual terms."""
    names=dict(terms)
    if any(names[k]!=v or not v or k not in en for k,v in terms):
        return None
    m=re.fullmatch(r"The (.+?)'s blueprint can be purchased from the Market\.",en)
    if m and m[1] in names:
        return '商城蓝图',f'可在游戏内商城购买「{names[m[1]]}」的蓝图。'
    m=re.fullmatch(r"The (.+?)'s blueprint can be researched from the (Tenno|Bio|Energy|Chem) Lab in the dojo\.",en)
    if m and m[1] in names:
        return '道场研究',f'可在氏族道场的{LABS[m[2]]}实验室研究「{names[m[1]]}」的蓝图。'
    m=re.fullmatch(r"The (.+?) Mk (III|II|I) is researched in the Clan Dojo's Dry Dock\.",en)
    if m and m[1] in names:
        return '干船坞研究',f'可在氏族道场的干船坞研究「{names[m[1]]} Mk {m[2]}」。'
    m=re.fullmatch(r"Upon completion of The Duviri Paradox and Angels of the Zariman, and unlocking The Steel Path, players can earn (.+?) Incarnon Genesis from The Circuit's Steel Path to place on their \1 with the help of Cavalero in the Chrysalith\.",en)
    if m and all(k in names for k in [m[1],m[1]+' Incarnon Genesis','The Duviri Paradox','Angels of the Zariman','The Circuit']):
        return '灵化之源',f"完成《{names['The Duviri Paradox']}》与《{names['Angels of the Zariman']}》并解锁钢铁之路后，可在钢铁之路的{names['The Circuit']}中获得「{names[m[1]+' Incarnon Genesis']}」，再到扎里曼的羽化之穹找卡瓦莱罗，为「{names[m[1]]}」安装。"
    m=re.fullmatch(r"Players must have a Mastery Rank of at least (\d+) to acquire the (.+?), either through trading or through the Syndicates themselves\.",en)
    if m and m[2] in names:
        return '段位条件',f'无论通过交易还是直接从集团获取「{names[m[2]]}」，玩家都必须至少达到段位 {m[1]}。'
    m=re.fullmatch(r"The trading recipient must also have a Mastery Rank of at least (\d+)\.",en)
    if m:
        return '接收条件',f'交易中接收物品的一方也必须至少达到段位 {m[1]}。'


def candidate(row):
    pair=closed(row['en'],json.loads(row['terms']))
    if pair and row['flags']!='markup' and not risk(row['en'],pair[1],json.loads(row['terms'])):
        return pair


def phrases(s):
    words=re.findall(r"[a-z]+(?:'[a-z]+)?",s.lower())
    return set(zip(words,words[1:],words[2:]))-{('one','of','the'),('as','well','as')}


def suggest(db,row):
    """Re-evaluate decisions on each request, so reverted or stale edits cannot be reused."""
    needles=phrases(row['en'])
    hits=[]
    for r in db.execute("""select i.stamp,i.title,i.en,i.terms,h.edit,h.reason,h.seq from history h
            join queue.item i on h.stamp=i.stamp where h.status='approved' and h.stamp!=?
            and h.seq=(select max(seq) from history where stamp=h.stamp)""",(row['stamp'],)):
        same=needles & phrases(r['en'])
        if same and not risk(r['en'],r['edit'],json.loads(r['terms'])):
            hits.append((len(same),dict(r)))
    hits.sort(key=lambda p:(-p[0],p[1]['stamp']))
    examples=[]
    for score,x in hits[:3]:
        c=db.execute('select id,rev,part,line from context join item using(key) where stamp=? order by id,part,line limit 1',(x['stamp'],)).fetchone()
        examples.append(dict(x,source=dict(c),shared=score))
    return dict(examples=examples,checks=risk(row['en'],row['alt'] or row['zh'],json.loads(row['terms'])),candidate=candidate(row))


INDEX=LOCAL/'desk-review'/'checks.json'


def inputs():
    rules = Path(__file__).read_bytes() + Path(__file__).with_name('modifiers.py').read_bytes()
    rules += Path(__file__).with_name('counts.py').read_bytes()
    return [hashlib.sha256(rules).hexdigest(),INBOX.stat().st_mtime_ns,INBOX.stat().st_size]


def history_fingerprint(db,limit):
    digest=hashlib.sha256()
    for row in db.execute('select seq,stamp,status,edit,reason,time from history where seq<=? order by seq',(limit,)):
        digest.update(json.dumps(tuple(row),ensure_ascii=False,separators=(',',':')).encode('utf8'))
        digest.update(b'\n')
    return digest.hexdigest()


def updated_selection(record,name,db):
    # Pattern candidates depend only on the immutable inbox, not review history.
    if name=='patterns':
        return sorted(record[name])
    baseline=record.get('decisionSeq')
    if type(baseline) is not int or baseline<0:
        raise ValueError('audit')
    current=db.execute('select coalesce(max(seq),0) from history').fetchone()[0]
    if current<baseline or record.get('decisionHash')!=history_fingerprint(db,baseline):
        raise ValueError('audit')
    selected=set(record[name])
    if name in ('alerts','modifiers') and current>baseline:
        for row in db.execute('select * from jobs where stamp in (select stamp from history where seq>?)',(baseline,)):
            flags=risk(row['en'],row['edit'] if row['status']=='approved' else row['alt'] or row['zh'],
                       json.loads(row['terms']))
            matches=bool(flags) if name=='alerts' else any(label.startswith('属性') for label in flags)
            if matches:
                selected.add(row['stamp'])
            else:
                selected.discard(row['stamp'])
    return sorted(selected)


def selection(name,db):
    if name not in ('alerts','patterns','modifiers') or not INDEX.is_file():
        raise ValueError('audit')
    record=json.loads(INDEX.read_bytes())
    if record['inputs']!=inputs():
        raise ValueError('audit')
    return json.dumps(updated_selection(record,name,db))


def audit():
    out=LOCAL/'desk-review'
    out.mkdir(exist_ok=True,parents=True)
    totals=Counter()
    index=dict(inputs=inputs(),alerts=[],patterns=[],modifiers=[])
    with closing(connect()) as db,(out/'language.csv').open('w',newline='',encoding='utf-8-sig') as f:
        index['decisionSeq']=db.execute('select coalesce(max(seq),0) from history').fetchone()[0]
        index['decisionHash']=history_fingerprint(db,index['decisionSeq'])
        report=csv.writer(f)
        report.writerow(['stamp','topic','status','priority','scope','existing','risks','proposal','method'])
        for r in db.execute('select * from jobs order by priority,title,key'):
            flags=risk(r['en'],r['edit'] if r['status']=='approved' else r['alt'] or r['zh'],
                       json.loads(r['terms']))
            pattern=candidate(r)
            scope='priority' if r['topic'] in ('core','guide','tau') else 'other'
            totals[scope]+=1
            if flags:
                index['alerts'].append(r['stamp'])
                totals[scope+'-alerts']+=1
            if any(label.startswith('属性') for label in flags):
                index['modifiers'].append(r['stamp'])
                totals[scope+'-modifiers']+=1
            if pattern:
                index['patterns'].append(r['stamp'])
                totals[pattern[0]]+=1
            report.writerow([r['stamp'],r['topic'],r['status'],r['priority'],r['places'],r['method'],
                             '、'.join(flags),pattern[1] if pattern else '',pattern[0] if pattern else ''])
        if (db.execute('select coalesce(max(seq),0) from history').fetchone()[0]!=index['decisionSeq'] or
            history_fingerprint(db,index['decisionSeq'])!=index['decisionHash']):
            raise ValueError('decisions changed while scanning')
    if index['inputs']!=inputs():
        raise ValueError('changed while scanning')
    temp=INDEX.with_suffix('.next')
    temp.write_text(json.dumps(index),'utf8')
    temp.replace(INDEX)
    print(totals)


if __name__=='__main__':
    audit()
