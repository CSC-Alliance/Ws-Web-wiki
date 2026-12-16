"""Build linked, language-paired community fact cards. Raw exports never enter the package."""
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import json
import re
import sqlite3
import tempfile
from pathlib import Path

from collect import LOCAL, ROOT
from ingest import clean, read
from release import catalog, encode, usage
from wiki import build, data, require

FACT_TYPES = {'ExportWarframes':'战甲','ExportRegions':'地图','ExportUpgrades':'Mod',
              'ExportResources':'材料','ExportWeapons':'装备',
              'ExportGear':'道具','ExportSentinels':'同伴','ExportCustoms':'制作品',
              'ExportDrones':'采集器','ExportKeys':'钥匙','ExportFlavour':'制作品',
              'ExportRelicArcane':'制作品'}
QA=LOCAL/'atlas-review'
TIER={'Intact':'完整','Exceptional':'优良','Flawless':'无暇','Radiant':'光辉'}
UNITS={'Bits Cache':'Bits 现金匣','Höllars Cache':'Höllars 现金匣','Credits Cache':'现金匣','Credits':'现金','Endo':'内融核心','Kuva':'赤毒'}
# Literal display aids. Never use them to infer node, mission pool or game identity.
STAGES={'Stage 4 of 5':'共 5 阶段中的第 4 阶段','Stage 2, Stage 3 of 4, and Stage 3 of 5':'第 2 阶段、四阶段或五阶段任务的第 3 阶段','Final stage':'最终阶段','Final Stage':'最终阶段','Rotation A':'A 轮',
        'Rotation B':'B 轮','Rotation C':'C 轮','First Completion':'首次完成',
        'Subsequent Completions':'后续完成','Extra':'额外奖励'}
SOURCES={'Additional Item Drops by Source':'额外物品来源','Relic Drops by Source':'遗物来源',
         'Resource Drops by Source':'资源来源','Sigil Drops by Source':'纹章来源',
         "Albrecht's Laboratories Bounty Rewards":'阿尔布雷希特的实验室赏金',
         'Cambion Drift Bounty Rewards':'魔胎之境赏金','Cetus Bounty Rewards':'希图斯赏金',
         'Hex Bounty Rewards':'六人组赏金','Orb Vallis Bounty Rewards':'奥布山谷赏金',
         'Zariman Bounty Rewards':'扎里曼赏金','Missions':'任务','Relics':'遗物','Mod Drops by Source':'Mod 来源',
         'Dynamic Location Rewards':'动态地点奖励','Blueprint/Item Drops by Source':'蓝图与物品来源',
         'Tau Fornax Bounty Rewards':'Tau 熔城赏金','Sorties':'突击','Keys':'钥匙任务'}


def digest(raw):
    return sha256(raw).hexdigest()


def paired(section):
    def parse(language):
        rows=read(section+'_'+language+'.json')[section]
        index={}
        for r in rows:
            key=r['uniqueName']
            if key in index and r!=index[key]:
                raise ValueError('conflicting export '+key)
            index[key]=r
        return index
    en,zh=parse('en'),parse('zh')
    require(en.keys()==zh.keys(),'identity mismatch '+section)
    for k in sorted(en):
        yield k,en[k],zh[k]


def recipe_graph(names):
    products,used=defaultdict(list),defaultdict(list)
    holes=[]
    for key,x,y in paired('ExportRecipes'):
        require(x==y,'recipe drift '+key)
        product=x['resultType']
        if product not in names:
            holes.append({'recipe':key,'missingProduct':product})
        inputs=[]
        for i in x['ingredients']:
            mat=i['ItemType']
            require(mat in names and type(i['ItemCount'])==int and i['ItemCount']>0,'bad ingredient '+key)
            inputs.append([mat,i['ItemCount']])
            used[mat].append(key)
        require(x['num']>0 and x['buildTime']>=0,'bad recipe '+key)
        products[product].append(dict(recipeId=key,count=x['num'],seconds=x['buildTime'],
                  credits=x['buildPrice'],materials=inputs,restricted=bool(x['codexSecret'] or x['secretIngredients'])))
    return products,used,holes


def dictionary(db,names,products):
    # A matching display name is not a game-ID link. Several relic qualities share one label.
    by_en=defaultdict(set)
    for key,(en,zh,cat) in names.items():
        by_en[en].add(zh)
    known={k:next(iter(v)) for k,v in by_en.items() if len(v)==1}
    blueprint=defaultdict(set)
    for key in products:
        if key in names:
            en,zh,_=names[key]
            blueprint[en+' Blueprint'].add(zh+' 蓝图')
    # Display only. Never use case folding to join game objects.
    variants=defaultdict(set)
    for source in by_en,blueprint:
        for en,labels in source.items():
            variants[en.casefold()].update(labels)
    # DE short displays with multiple meanings. Resolve only with an explicit source class.
    disambiguate={'Thumper':'ExportUpgrades','Crash Course':'ExportUpgrades',
                  'Twitch':'ExportUpgrades','Lightning Dash':'ExportUpgrades',
                  'Warhead':'ExportAvionics','Isos':'ExportResources'}
    def translate(raw,sections=()):
        if raw in disambiguate and (set(sections)=={'Mod Drops by Source'} or raw=='Isos'):
            same={zh for en,zh,c in names.values() if en==raw and c==disambiguate[raw]}
            if len(same)==1:
                return next(iter(same)),'class'
        if raw=='Universal Medallions' and 'Universal Medallion' in known:
            return known['Universal Medallion'],'plural'
        if raw=='Ducats' and 'Orokin Ducats' in known:
            return known['Orokin Ducats'],'unit'
        if raw.endswith(' Booster') and known.get('3 Day '+raw,'').startswith('3 天'):
            return known['3 Day '+raw][3:].strip(),'unit'
        if re.fullmatch(r'Return: [0-9,]+',raw):
            return '返还 '+raw[8:],'generic'
        if raw.endswith(' Resource Bundle'):
            system=raw[:-16]
            planet={'Earth':'地球','Venus':'金星','Pluto':'冥王星','Neptune':'海王星','Saturn':'土星'}.get(system)
            if planet:
                return planet+'资源包','generic'
        if raw=='Region Resource':
            return '地区资源（种类随地区变化）','generic'

        if raw in known:
            return known[raw],'de'
        if raw in by_en:
            return None,'ambiguous'
        if raw in blueprint and len(blueprint[raw])==1:
            return next(iter(blueprint[raw])),'recipe'
        values=variants.get(raw.casefold(),set())
        if len(values)==1:
            return next(iter(values)),'display-case'
        m=re.fullmatch(r'(.+ Relic) \((Intact|Exceptional|Flawless|Radiant)\)',raw)
        if m and m[1] in known:
            return known[m[1]]+' · '+TIER[m[2]],'relic'
        m=re.fullmatch(r'([\d,]+) (Bits Cache|Höllars Cache|Endo|Credits Cache|Credits|Kuva)',raw)
        if m:
            return m[1]+' '+UNITS[m[2]],'unit'
        return None,'unresolved'
    labels={}
    additions=data('drop-labels.json')['labels']
    checked=set()
    missing=[]
    reasons=Counter()
    for reward,n,sections in db.execute("select reward,count(*),group_concat(distinct section) from rewards group by reward order by reward"):
        m=re.fullmatch(r'([1-9]\d*)X (.+)',reward)
        base=m[2] if m else reward
        label,source=translate(base,sections.split(','))
        if reward in additions:
            ref=additions[reward]
            require(label is None and sorted(sections.split(','))==ref['sections']
                    and n==ref['count'],'recheck drop label '+reward)
            if reward=='Lightning Dash':
                require({z for e,z,c in names.values() if e==reward and c=='ExportUpgrades'}=={ref['zh']},
                        'recheck Lightning Dash')
            label=ref['zh']
            source='market' if 'marketId' in ref else 'project'
            checked.add(reward)
        reasons[source]+=n
        if label:
            labels[reward]=[label+(' ×'+m[1] if m else ''),source]
        else:
            missing.append(dict(en=reward,reason=source,occurrences=n))
    require(checked==set(additions),'obsolete display mapping')
    origins={}
    for origin, in db.execute('select distinct origin from rewards order by origin'):
        if origin.endswith(tuple('('+s+')' for s in TIER)):
            tr,why=translate(origin)
            if why=='relic':
                origins[origin]=tr
    for key,x,y in paired('ExportRegions'):
        prefix=x['systemName']+'/'+x['name']+' ('
        for origin, in db.execute('select distinct origin from rewards where section="Missions" and instr(origin,?)=1',(prefix,)):
            origins[origin]=y['systemName']+' · '+clean(y['name'])+' '+origin[len(prefix)-1:]
    stages={}
    for stage, in db.execute('select distinct stage from rewards'):
        translated=' · '.join(STAGES.get(s,re.sub(r'^Stage (\d+)$',r'第 \1 阶段',s)) for s in stage.split(' · '))
        if translated!=stage:
            stages[stage]=translated
    return dict(labels=labels,origins=origins,stages=stages,sections=SOURCES),missing,dict(reasons)


def profile(cat,x,y,used,names):
    def exact(key):
        require(x[key]==y[key],x['uniqueName']+' '+key)
        return x[key]
    if cat=='ExportWarframes' and exact('productCategory')=='Suits':
        ids=[a['abilityUniqueName'] for a in x['abilities']]
        require(ids==[a['abilityUniqueName'] for a in y['abilities']],x['uniqueName'])
        skills=[clean(a['abilityName']) for a in y['abilities']]
        require(len(skills)==4 and all(skills),x['uniqueName'])
        for k,zh in zip(ids,skills):
            require(k not in names or names[k][1]==zh,'ability drift '+k)
        return dict(skills=skills,abilityIds=ids)
    if cat=='ExportRegions':
        lo,hi=exact('minEnemyLevel'),exact('maxEnemyLevel')
        require(0<lo<=hi,x['uniqueName'])
        return dict(region=clean(y['systemName']),regionEn=clean(x['systemName']),levels=[lo,hi])
    if cat=='ExportUpgrades':
        return dict(maxRank=exact('fusionLimit'),baseDrain=exact('baseDrain'))
    if cat=='ExportWeapons' and exact('productCategory') not in ('OperatorAmps','SpecialItems'):
        return dict(mastery=exact('masteryReq'),category=x['productCategory'])
    if cat=='ExportResources' and used.get(x['uniqueName']):
        return dict(recipeCount=len(set(used[x['uniqueName']])))
    return None


def summary(zh,p):
    name=zh+(' ' if re.search('[0-9A-Za-z]$',zh) else '')
    if 'blueprints' in p:
        return f"{name}有 {p['blueprints']} 张制作配方。所需材料和产量按每次制作列出。"
    if 'skills' in p:
        return name+'的四个技能为'+'、'.join(p['skills'])+'。'
    if 'levels' in p:
        lo,hi=p['levels']
        level=str(lo) if lo==hi else f'{lo} 至 {hi}'
        return f"{name}位于{p['region']}，星图敌人等级为 {level} 级。特殊任务的等级可能不同。"
    if 'maxRank' in p:
        limit=p['maxRank']
        rank=f'最高可升至 {limit} 级' if limit else '的等级上限为 0'
        cost=p['baseDrain']
        drain=f'基础消耗为 {cost}' if cost>=0 else f'容量消耗在原表中记为 {cost}'
        return f"{name}{rank}，{drain}。"
    if 'mastery' in p:
        return f"{name}的段位要求为 {p['mastery']} 段。具体获取条件以对应途径为准。"
    return f"{name}用于 {p['recipeCount']} 张配方，按蓝图 ID 分别计数。"



def derive(db):
    names={k:(en,zh,cat) for k,en,zh,cat in db.execute('select id,en,zh,category from terms')}
    products,used,holes=recipe_graph(names)
    visible={r['recipeId'] for k,rs in products.items() if k in names for r in rs if not r['restricted']}
    lex,missing,reasons=dictionary(db,names,products)
    cards={}
    for cat,kind in FACT_TYPES.items():
        for key,x,y in paired(cat):
            if key not in names or x.get('codexSecret') or y.get('codexSecret'):
                continue
            p=profile(cat,x,y,used,names)
            if not p:
                n=sum(not r['restricted'] for r in products.get(key,()))
                if not n:
                    continue
                p=dict(blueprints=n)
                kind='制作品' if cat in ('ExportWarframes','ExportWeapons') else FACT_TYPES[cat]
            else:
                kind=FACT_TYPES[cat]
            if 'recipeCount' in p:
                p['visibleRecipeCount']=len(set(used[key]) & visible)
            en,zh,_=names[key]
            sid=digest(key.encode())[:16]
            require(sid not in cards and en and zh,'incomplete card '+key)
            card=dict(id=sid,game=key,en=en,zh=zh,kind=kind,source=cat,
                      summary=summary(zh,p),facts=p)
            recipes=[]
            for r in products.get(key,[]):
                if r['restricted']:
                    continue
                ingredients=[dict(game=m,en=names[m][0],zh=names[m][1],quantity=n) for m,n in r['materials']]
                recipes.append(dict(recipeId=r['recipeId'],count=r['count'],credits=r['credits'],
                                    seconds=r['seconds'],ingredients=ingredients))
            if recipes:
                card['recipes']=recipes
                r=recipes[0]
                if 'skills' in p and len(recipes)==1 and r['seconds']>0 and r['seconds']%3600==0:
                    card['summary']=(f"制作 {zh} 需要 {len(r['ingredients'])} 项材料和 "
                                     f"{r['credits']:,} 现金，用时 {r['seconds']//3600} 小时。")
            cards[sid]=card
    # Keep the documented historical v1 rank. Do not infer other hidden stats from this exception.
    editorial=catalog(db,True)
    require(encode(editorial)==(ROOT/'v1/catalog.json').read_bytes(),'v1 catalog drift')
    for old in editorial['entries'].values():
        key=old.get('game')
        if not key:
            continue
        sid=digest(key.encode())[:16]
        if old['id']=='serration-3' and sid not in cards:
            cards[sid]=dict(id=sid,game=key,en=old['en'],zh=old['zh'],source='ExportUpgrades',
                summary=old['summary'],kind='Mod',facts=dict(maxRank=3),scope='v1-variant')
        if sid in cards:
            require(cards[sid]['game']==key,'short ID collision')
            cards[sid]['editorial']=old['id']
    counts=Counter(c['en'].casefold() for c in cards.values())
    for c in cards.values():
        if counts[c['en'].casefold()]>1:
            p=c['facts']
            old=editorial['entries'].get(c.get('editorial'),{})
            c['variant']=old.get('variant') or ('最高 '+str(p['maxRank'])+' 级' if 'maxRank' in p else p.get('region',c['kind']))+' · '+c['id'][:6]
    all_recipes={r['recipeId']:{**r,'product':k} for k,rs in products.items() if k in names for r in rs if not r['restricted']}
    report=dict(terms=len(names),byKind=dict(Counter(x['kind'] for x in cards.values())),
                byCategory=dict(Counter(x[2] for x in names.values())),
                totalRecipes=sum(map(len,products.values())),visibleRecipes=len(all_recipes),
                linkedMaterials=sum(map(len,used.values())),missingProducts=holes,
                publicRecipes=sum(len(x.get('recipes',())) for x in cards.values()),
                publicCardCount=len(cards),sameSpelling=sum(c['en']==c['zh'] for c in cards.values()),
                localOnly=sorted(set(all_recipes)-{r['recipeId'] for c in cards.values() for r in c.get('recipes',())}),
                restricted=sorted(r['recipeId'] for rs in products.values() for r in rs if r['restricted']),
                rewards=sum(reasons.values()),labelRows=reasons,localizedLabels=len(lex['labels']),
                unmatched=missing,origins=len(lex['origins']),
                differences=db.execute("select id,en,zh,alternate from terms where comparison='different' order by id").fetchall(),
                withoutComparison=[k for k, in db.execute("select id from terms where comparison='no-reference' order by id")])
    return cards,lex,all_recipes,report


def package(cards):
    files={}
    def put(name,obj):
        raw=encode(obj)
        files[name]=(raw,dict(bytes=len(raw),sha256=digest(raw),count=len(obj)))
    put('names.json',{i:[c['zh'],c['en'],c['kind'],c.get('variant',''),digest(encode(c))]
                      for i,c in cards.items()})
    for prefix in '0123456789abcdef':
        put('part-'+prefix+'.json',{i:c for i,c in cards.items() if i.startswith(prefix)})
    policies=usage()
    lock=data('sources.lock.json')
    sources={}
    for category in [*FACT_TYPES,'ExportRecipes']:
        for lang in ('en','zh'):
            f=category+'_'+lang+'.json'
            require(policies[f]['public_export']=='pilot_facts' and policies[f]['downstream']=='pilot_read',f)
            sources[f]={k:lock[f][k] for k in ('url','sha256')}
    manifest=dict(schema=2,count=len(cards),editorial=digest((ROOT/'v1/catalog.json').read_bytes()),
                  byKind=dict(Counter(c['kind'] for c in cards.values())),
                  sources=sources,files={n:m for n,(_,m) in files.items()})
    manifest['version']='v2-'+digest(encode(manifest))[:16]
    return {**{n:b for n,(b,_) in files.items()},'manifest.json':encode(manifest)}


def verify(files):
    require({p.name for p in (ROOT/'v2').glob('*.json')}==set(files),'unexpected v2 files')
    for name,raw in files.items():
        require((ROOT/'v2'/name).read_bytes()==raw,'v2 drift '+name)


def local_index(db,lex,report):
    # Rebuild an isolated, disposable read model. Do not touch the editorial database.
    with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
        target=Path(temp)/'atlas.sqlite'
        out=sqlite3.connect(target)
        try:
            db.backup(out)
            out.executescript("""
                CREATE TABLE localized(block INTEGER, pos INTEGER, zh TEXT, method TEXT, location TEXT,
                  phase TEXT, area TEXT NOT NULL, PRIMARY KEY(block,pos),
                  FOREIGN KEY(block,pos) REFERENCES rewards);
                CREATE INDEX by_label ON localized(zh);
                CREATE INDEX by_place ON localized(location);
                CREATE TABLE component(recipe TEXT REFERENCES recipes, pos INTEGER,
                  material TEXT REFERENCES terms, quantity INTEGER CHECK(quantity>0),
                  PRIMARY KEY(recipe,pos));
                CREATE INDEX by_component ON component(material);
                CREATE VIEW bilingual_rewards AS SELECT r.*,l.zh,l.method,l.location,l.phase,l.area
                  FROM rewards r JOIN localized l USING(block,pos);
            """)
            misses={r['en']:r['reason'] for r in report['unmatched']}
            rows=db.execute('select block,pos,reward,origin,stage,section from rewards')
            out.executemany('insert into localized values(?,?,?,?,?,?,?)',
                ((b,p,*lex['labels'].get(name,[None,misses.get(name)]),lex['origins'].get(src),
                  lex['stages'].get(stage),lex['sections'][section]) for b,p,name,src,stage,section in rows))
            out.executemany('insert into component values(?,?,?,?)',
                ((key,j,r['ItemType'],r['ItemCount']) for key,x,_ in paired('ExportRecipes')
                 for j,r in enumerate(x['ingredients'])))
            require(out.execute('select count(*) from bilingual_rewards').fetchone()[0]==report['rewards'],'row loss')
            require(not out.execute('pragma foreign_key_check').fetchall(),'broken atlas references')
            out.commit()
        finally:
            out.close()
        target.replace(LOCAL/'atlas.sqlite')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    db=sqlite3.connect(':memory:')
    require(json.loads(encode(build(db,True)))==data('baseline.json'),'locked snapshot drift')
    cards,lex,_,report=derive(db)
    files=package(cards)
    if args.write:
        for name,raw in files.items():
            (ROOT/'v2'/name).write_bytes(raw)
    verify(files)
    local_index(db,lex,report)
    QA.mkdir(exist_ok=True,parents=True)
    (QA/'coverage.json').write_bytes(encode(report))
    print(len(cards),json.loads(files['manifest.json'])['version'],sum(map(len,files.values())))
    print({k:v for k,v in report.items() if type(v)!=list})


if __name__=='__main__':
    main()
