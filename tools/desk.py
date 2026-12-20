"""Local editorial inbox, immutable source context and append-only decisions."""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from align import expressions
from archive import INDEX
from passages import STORE, PARSE_VERSION, digest
from revise import VERSION, TARGET, JUNK, PAT, WORDS, valid_candidate
from translate import OUTPUT, VER
from wiki import LOCAL, data, require
from modifiers import compare, strike_cost, strike_suggestion, missing_restrictions, Issue

INBOX=LOCAL/'inbox.sqlite'
LOG=LOCAL/'decisions.sqlite'
FREQUENT={'Disruption','Void Relic','Forma','Void Traces','The Steel Path','Serration','Vitality',
          'Void Fissure','Mastery Rank','Orokin Reactor','Orokin Catalyst','Neurodes','The Circuit',
          'Spy','Survival','Defense','Excavation','Interception','Warframes','Damage','Armor','Shield'}
TAU={'Tau','Tau System','Damage/Tau Damage','The Perita Rebellion','Tauron Strike','Tauron Academy',
     'Operation: Blood of Perita','Brysko','Racket','Fornax','Perita','Mayhem'}
SCHEMA="""create table if not exists history(seq integer primary key, stamp text, status text, edit text,
        reason text, time text default current_timestamp);
        create index if not exists by_stamp on history(stamp,seq);"""


def classify(en,zh,review):
    if JUNK.search(en) or re.match(r'^(?:[a-z]{2}(?:-[a-z]+)?:){3}',en):
        return 'markup'
    flags=set(review.split(','))-{'unchecked'}
    if compare(en,zh):
        flags.add('number')
    if re.search(r"\b(if|until|after|before|requires?|must|only|at least|up to|except|unless|per|instead|cannot|not|without|never)\b|n't\b",en,re.I):
        flags.add('condition')
    if any(WORDS[m[0]] not in zh for m in PAT.finditer(en)):
        flags.add('term')
    if re.search(r'\b[0-9]+(?:\.[0-9]+)?\s*(?:ms|seconds?|minutes?|hours?|days?|meters?|x|%)',en,re.I):
        flags.add('unit')
    return ','.join(sorted(flags)) or 'plain'


# Historical translation suggestions only. Changed conditions require fresh review.
PERITA_LINES = {
    'Commandeered Primes (excluding the Vanguard) have a chance to drop a Tektolyst Mod.':
        '被控制的 Prime 战甲（先锋除外）有几率掉落工匠使 Mod。',
    'Tauron Strikes must be charged in order to use.':
        'Tauron 打击充满后才能使用。',
    'If entering the arena with a fully charged Tauron Strike, it will not charge over time after use.':
        '如果进入竞技场时 Tauron 打击已充满能量，施放后就不会随时间自动充能。',
    'Fighting Hunhullus, Dactolyst and Prime Vanguards boss fights at the end of the mission will charge the Tauron Strike meter over time.':
        '在任务末尾与英魂统使、指节使或 Prime 先锋进行头目战时，Tauron 打击会随时间逐渐充能。',
    'Tauron strikes can easily deal high damage to Commandeered Primes, especially if their respective Tektolyst Artifacts have already been unlocked and their buffs active.':
        'Tauron 打击很容易对被控制的 Prime 战甲造成高额伤害，尤其是在已解锁对应的工匠使文物且增益生效时。',
}


def pattern(en,names):
    """Translate only whole, closed sentence forms with known item identities."""
    if en in PERITA_LINES:
        return PERITA_LINES[en]
    if cost:=strike_cost(en):
        return strike_suggestion(cost)
    m=re.fullmatch(r"To equip this skin, go to the \"Arsenal\" page, then click on ([A-Za-z0-9 -]+)'s?\s+\"Appearance\" tab\.",en)
    if m and m[1] in names:
        return f'要装备此外观，请打开军械库，选择{names[m[1]]}的「外观」选项卡。'
    m=re.fullmatch(r'Once all ammunition is expended, the (.+?) reverts to its normal form\.',en)
    if m and m[1] in names:
        return f'弹药耗尽后，{names[m[1]]}会恢复普通形态。'
    m=re.fullmatch(r"The Operation: (Orphix Venom|Scarlet Spear|Gargoyle's Cry) event sold (Arcane [A-Za-z -]+) from (Father|Little Duck|the Vigile Jahu Gargoyle) for ([\d,]+) (Phasic Cells|Scarlet Credits|Grotesque Splinter)\.",en)
    if m and m[2] in names and m[5] in names:
        return f'在「{m[1]}」行动期间，曾可向 {m[3]} 交付 {m[4]} 个{names[m[5]]}，兑换{names[m[2]]}。'
    m=re.fullmatch(r'The Operation: Belly of the Beast event sold (Arcane [A-Za-z -]+) from Ordis for (\d+) Volatile Motes in the first run of the event, and (\d+) Motes in the second, with a purchase limit of (\d+)\.',en)
    if m and m[1] in names:
        return f'「Belly of the Beast」行动期间，曾可在 Ordis 处兑换{names[m[1]]}。首期每份需 {m[2]} 个不稳定微粒，第二期需 {m[3]} 个，限购 {m[4]} 份。'
    return ''


def review_stamp(version,ctx,en,zh,terms,flags,method,alt,game):
    return digest(json.dumps([version,PARSE_VERSION,ctx,en,zh,terms,flags,method,alt,game],ensure_ascii=False))


def previous_reviews(db,row,cache=None):
    """Reproduce earlier candidate fingerprints without inheriting their decisions."""
    cache=TARGET if cache is None else cache
    if not cache.is_file():
        return []
    with closing(sqlite3.connect(cache.as_uri()+'?mode=ro',uri=True)) as retry:
        alternatives={r[0] for r in retry.execute(
            'select text from retry where key=? and text is not null',(row['key'],))}
    alternatives.add('')
    ctx=[tuple(r) for r in db.execute('select * from queue.context where key=? order by id,part,line',
                                     (row['key'],))]
    version=data('archive.json')['revision']
    result=[]
    # A stricter number check may add the number flag to the same initial draft.
    flags={row['flags']}
    if 'number' in row['flags'].split(','):
        flags.add(','.join(x for x in row['flags'].split(',') if x!='number') or 'plain')
    for flag,alt in ((f,a) for f in flags for a in alternatives):
        stamp=review_stamp(version,ctx,row['en'],row['zh'],row['terms'],flag,
                           'retry' if alt else '',alt,[])
        if stamp==row['stamp']:
            continue
        prior=db.execute('select * from history where stamp=? order by seq desc limit 1',(stamp,)).fetchone()
        if prior:
            result.append(dict(prior))
    return sorted(result,key=lambda r:r['seq'],reverse=True)


def prepare():
    temp=INBOX.with_suffix('.building')
    db=sqlite3.connect(temp,uri=True)
    for alias,path in [('d',OUTPUT),('a',INDEX),('p',STORE),('r',TARGET)]:
        db.execute('attach ? as '+alias,(path.as_uri()+'?mode=ro',))
    version=data('archive.json')['revision']
    require(db.execute('select revision from p.source').fetchone()[0]==version==
            db.execute('select revision from a.snapshot').fetchone()[0],'version')
    pairs=expressions()
    with closing(sqlite3.connect((LOCAL/'wiki.sqlite').as_uri()+'?mode=ro',uri=True)) as terms_db:
        names=dict(terms_db.execute('select en,min(zh) from terms group by en having count(distinct zh)=1'))
    db.executescript("""drop table if exists item; drop table if exists context;
    create table item(stamp text primary key,key text unique,title text,topic text,priority int,en text,zh text,
      alt text,method text,flags text,places int,terms text,game text);
    create table context(key text,id int,rev int,part int,line int,title text,heading text,signature text);
    insert into context select x.key,x.id,x.rev,x.part,x.line,y.title,z.heading,z.signature
      from d.position x join a.pages y on y.id=x.id and y.rev=x.rev
      join p.section z on z.id=x.id and z.part=x.part and z.rev=x.rev order by x.id,x.part,x.line;
    create index by_context on context(key);""")
    require(db.execute('select count(*) from context').fetchone()==db.execute('select count(*) from d.position').fetchone(),'missing positions')
    db.execute('create temp table first_row as select key,min(rowid) rid from d.position group by key')
    rows=db.execute("""select f.key,b.en,b.zh,b.review,x.terms,r.text,b.engine from first_row f
      join d.position x on x.rowid=f.rid join d.draft b on f.key=b.key
      left join r.retry r on f.key=r.key and r.version=?""",(VERSION,))
    for k,en,zh,review,terms,alt,engine in rows:
        require(engine==VER and zh,'unknown engine or missing draft')
        ctx=db.execute('select * from context where key=? order by id,part,line',(k,)).fetchall()
        def priority(c):
            return 0 if c[5] in TAU else 1 if c[5] in FREQUENT else 2 if c[6] in ('Acquisition','Rewards','Mechanics') else 3
        first=min(ctx,key=priority)
        topic=('tau','core','guide','other')[priority(first)]
        flags=classify(en,zh,review)
        game=[]
        method='retry' if alt!=zh and valid_candidate(en,alt) else ''
        if en in pairs:
            alt,game=pairs[en]
            method='de'
        elif translated:=pattern(en,names):
            if not compare(en,translated) and not missing_restrictions(en,translated):
                alt,method=translated,'rule'
        if flags=='markup':
            method=''
        if not method:
            alt=''
        stamp=review_stamp(version,ctx,en,zh,terms,flags,method,alt,game)
        score=priority(first)*1000+(first[3]!=0)*100+(flags=='markup')*5000+min(first[4],99)
        db.execute('insert into item values(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                   (stamp,k,first[5],topic,score,en,zh,alt,method,flags,len(ctx),terms,json.dumps(game)))
    db.executescript('create index by_priority on item(priority,title,key);create index by_topic on item(topic,priority,title,key);')
    print(db.execute('select topic,method,count(*),sum(places) from item group by topic,method').fetchall())
    print(db.execute('select count(*),sum(places),sum(flags="markup") from item').fetchone())
    require(db.execute('pragma integrity_check').fetchone()==('ok',),'integrity')
    db.close()
    temp.replace(INBOX)
    with closing(sqlite3.connect(LOG)) as log:
        log.executescript(SCHEMA)


def connect(log=LOG,inbox=INBOX):
    db=sqlite3.connect(log,uri=True,timeout=5)
    db.row_factory=sqlite3.Row
    db.execute('attach ? as queue',(Path(inbox).as_uri()+'?mode=ro',))
    db.execute("""create temp view jobs as select i.*,ifnull(h.seq,0) seq,ifnull(status,'open') status,edit,reason
        from queue.item i left join history h on h.seq=(select max(seq) from history where stamp=i.stamp)""")
    return db


def listing(db,params):
    if 'stamp' in params:
        x=dict(db.execute('select * from jobs where stamp=?',(params['stamp'],)).fetchone() or {})
        if not x:
            raise ValueError('stale')
        x['contexts']=[dict(r) for r in db.execute('select * from context where key=? order by title!=?,id,part,line',(x['key'],x['title']))]
        with closing(sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)) as passages:
            for c in x['contexts'][:24]:
                record=passages.execute('select plain from section where id=? and rev=? and part=? and signature=?',
                         (c['id'],c['rev'],c['part'],c['signature'])).fetchone()
                if record and record[0].count(x['en'])==1:
                    before,after=record[0].split(x['en'])
                    c.update(before=before[-180:],after=after[:180])
        x['history']=[dict(r) for r in db.execute('select * from history where stamp=? order by seq desc limit 20',(x['stamp'],))]
        x['previousReviews']=previous_reviews(db,x)
        return x
    args=[]
    sql=' from jobs where 1'
    for field in ('status','topic','method'):
        if params.get(field):
            sql+=' and '+field+'=?'
            args.append(params[field])
    if params.get('flag') in ('alerts','patterns','modifiers'):
        from concordance import selection
        sql+=' and stamp in (select value from json_each(?))'
        args.append(selection(params['flag'],db))
    elif params.get('flag'):
        sql+=' and instr(flags,?)'
        args.append(params['flag'])
    if q:=params.get('q','').strip()[:120]:
        sql+=' and (instr(lower(title),lower(?)) or instr(lower(en),lower(?)) or instr(zh,?) or instr(alt,?) or instr(edit,?) or key in (select key from context where instr(lower(title),lower(?))))'
        args.extend([q]*6)
    offset=max(0,min(int(params.get('offset',0)),1000000))
    count=db.execute('select count(*)'+sql,args).fetchone()[0]
    order=' lower(title)!=lower(?), ' if q else ' '
    if q:
        args.append(q)
    rows=db.execute('select stamp,title,en,flags,seq,method,status,places'+sql+
                    ' order by'+order+'priority,title,key limit 24 offset ?',args+[offset])
    return dict(total=count,rows=[dict(r) for r in rows],stats=dict(db.execute('select status,count(*) from jobs group by status')))


class ModifierError(ValueError):
    def __init__(self, issue):
        super().__init__('check')
        self.issue = issue


def change(db,body):
    rows=body['rows']
    status=body['status']
    reason=body.get('reason','').strip()
    if (status not in ('open','hold','approved','skip') or not 1<=len(rows)<=24
        or len(reason)>400 or (status!='open' and not reason) or (status=='approved' and len(rows)!=1)):
        raise ValueError('action')
    with db:
        db.execute('begin immediate')
        for row in rows:
            old=db.execute('select * from jobs where stamp=?',(row['stamp'],)).fetchone()
            if not old or old['seq']!=row['seq']:
                raise ValueError('stale')
            edit=body.get('edit','').strip() if status=='approved' else ''
            if status=='approved' and (not edit or len(edit)>1600 or not re.search('[一-龥]',edit)
                or old['flags']=='markup'
                or old['places']!=1 and body.get('positions')!=[list(v) for v in db.execute(
                    'select id,rev,part,line from context where key=? order by title!=?,id,part,line',(old['key'],old['title']))]
                or body.get('checked') is not True):
                raise ValueError('check')
            if status == 'approved':
                issue = compare(old['en'], edit)
                if issue:
                    raise ModifierError(issue)
                missing = missing_restrictions(old['en'], edit)
                if missing:
                    raise ModifierError(Issue('condition',tuple(missing)))
            db.execute('insert into history(stamp,status,edit,reason) values(?,?,?,?)',(old['stamp'],status,edit,reason))
    return dict(saved=len(rows))


if __name__=='__main__':
    prepare()
