"""Independent, release-pinned acquisition records. Family membership always comes from reviewed DE IDs."""
from collections import Counter,defaultdict
from urllib.parse import urlsplit
import re
from collect import digest
from editor import normalize
from release import encode
from wiki import data,require

FILTERS={'all':'全部','dojo':'道场整套','dojo-parts':'道场部件','research':'道场研究','market':'商城主蓝图','quest':'系列任务',
         'standing':'声望兑换','replacement':'补领','exchange':'材料兑换','circuit':'普通回廊','random':'随机掉落',
         'nightwave':'午夜电波','junction':'接合点','mission':'定位器'}


def plan(parts,rules):
    labels=[{rules[r]['kind'] for r in part['routes']} for part in parts]
    tags=set.union(*labels)&FILTERS.keys()
    if any(rules[t]['kind']=='dojo' and rules[t]['value'] in ('Tenno 实验室','通风小子重工实验室')
           for part in parts for t in part['routes']):
        tags.add('research')
    if 'dojo' in tags and not all('dojo' in row for row in labels):
        tags.remove('dojo')
        tags.add('dojo-parts')
    if any(any(not r['archive'] for r in part['drops']) for part in parts):
        tags.add('random')
    names={part['entry'] for part in parts}
    materials={}
    for part in parts:
        for row in part['materials']:
            if row['entry'] in names:
                continue
            if row['game'] in materials:
                materials[row['game']]['quantity']+=row['quantity']
            else:
                materials[row['game']]=dict(row)
    return dict(filters=[k for k in FILTERS if k in tags],credits=sum(p['credits'] for p in parts),
                materials=list(materials.values()))


KINDS={'market':'商城','quest':'系列任务','dojo':'道场','junction':'接合点','circuit':'普通回廊',
       'replacement':'任务补领','standing':'声望','exchange':'材料兑换','nightwave':'午夜电波',
       'mission':'定位器任务','condition':'前置条件'}
ARCHIVE={'Vay Hek Frequency Triangulator','Orokin Derelict Assassinate','Operation: Orphix Venom'}
MODES={'Assassination':'刺杀','Survival':'生存','Spy':'间谍','Skirmish':'前哨战','Caches':'储藏箱',
       'Disruption':'中断','Defense':'防御','Interception':'拦截','Sabotage':'破坏','Defection':'叛逃'}


def drop_label(origin,lex):
    bounty=re.fullmatch(r'Level\s+(\d+) - (\d+) (.+?) Bounty',origin)
    if bounty:
        start,end,zone=bounty.groups()
        location={'Cetus':'希图斯','Orb Vallis':'奥布山谷','Cambion Drift':'魔胎之境','WF1999':'六人组',
                  'Zariman':'扎里曼','Entrati Lab':'英择谛实验室','Tau Fornax Casino':'熔城 · 赌场',
                  'Tau Fornax Docks':'熔城 · 码头','Tau Fornax Junkyard':'熔城 · 废料场'}.get(zone,zone)
        return location+'赏金 · 等级 '+(start if start==end else start+'–'+end)
    named={'Void Fissure Corrupted Enemy':'虚空裂缝 · 堕落敌人','Orokin Storage Container':'月球音乐谜题 · 奖励容器',
           'Exploiter Orb':'剥削者圆蛛','The Descendia: Roathe':'沉沦之地 · 罗瑟','Void Storm (Neptune)':'海王星 · 虚空风暴',
           'Void Storm (Pluto)':'冥王星 · 虚空风暴','Phorid Assassination':'Phorid 刺杀'}
    if origin in named:
        return named[origin]
    label=lex['origins'].get(origin,origin)
    for mode,zh in MODES.items():
        label=label.replace('('+mode+')','· '+zh)
    return label.removesuffix(' Extra')+(' · 额外奖励' if label.endswith(' Extra') else '')


def reviewed_reward(review,reward,drops):
    identity=sorted(((d['section'],d['origin'],d['stage'],d['gate'],d['percent']) for d in drops),key=encode)
    require(review['reward']==reward and drops and review['rowsSha256']==digest(encode(identity)),
            'reviewed drop rows changed: '+reward)
    require(review['caution'] and review['evidence'],'missing acquisition evidence: '+reward)
    for ref in review['evidence']:
        url=urlsplit(ref['url'])
        require(ref['label'] and url.scheme=='https' and
                url.netloc in {'www.youtube.com','wiki.warframe.com','www.warframe.com','www.gamesnews.gg',
                               'forums.warframe.com','www.whisperofthehouse.com','media.itemlevel.net'},reward)
    return dict(caution=review['caution'],evidence=review['evidence'])


def validate_panel_pool(db, review, reward, drops):
    panel=review['panel']
    require(any(ref['url']==panel['url'] for ref in review['evidence']),'panel source: '+reward)
    expected=Counter(panel['rewards'])
    pools=defaultdict(Counter)
    for row in drops:
        if row['archive'] or row['section']!='Tau Fornax Bounty Rewards':
            continue
        pool=(row['block'],row['origin'],row['stage'])
        if pool not in pools:
            pools[pool]=Counter(name for name, in db.execute(
                'select reward from rewards where block=? and origin=? and stage=?',
                (row['block'],row['origin'],row['stage'])))
    matches=[origin for (_,origin,_),names in pools.items() if names==expected]
    require(matches==[panel['origin']],'panel reward pool changed: '+reward)


def assemble(book,db,recipes,lex):
    entries=book['entries']
    idx=book['index']
    owners={e['game']:k for k,e in entries.items() if e.get('game')}
    terms={k:(en,zh) for k,en,zh in db.execute('select id,en,zh from terms')}
    source=data('warframes.json')
    rules=source['rules']
    reviews=source['rewardEvidence'].copy()
    for key,r in rules.items():
        u=urlsplit(r['source'])
        require(r['kind'] in KINDS and r['value'] and u.scheme=='https' and u.netloc in
                {'support.warframe.com','wiki.warframe.com','www.warframe.com','forums.warframe.com'},key)
    targets={item['drop'] for f in source['frames'] for item in f['parts']}
    rows=defaultdict(list)
    for row in db.execute('select reward,section,origin,stage,gate,percent,block,pos from rewards order by block,pos'):
        name,section,origin,stage,gate,pct,block,pos=row
        if name not in targets:
            continue
        rows[name].append(dict(section=section,origin=origin,display=drop_label(origin,lex),stage=stage,
            gate=gate,percent=pct,block=block,pos=pos,archive=origin.startswith('Event:') or origin.endswith(' Plague Star') or origin in ARCHIVE))
    legacy={'brysko':set(),'loki-system':set()}
    def alias(word,k):
        ids=idx.setdefault(normalize(word),[])
        if not ids:
            ids.append(k)
        # Keep historical deep links and *only* audited legacy exceptions.
        require(ids==[k] or len(ids)==1 and k in legacy.get(ids[0],set()),word)
    plans={}
    frames={}
    products=set()
    count=Counter()
    for f in source['frames']:
        gid=f['game']
        owner=owners[gid]
        frame=entries[owner]
        require(frame['en']==f['name'] and frame['type']=='战甲' and owner not in frames,gid)
        by_game={recipes[x['recipe']]['product']:x for x in f['parts']}
        require(len(by_game)==len(f['parts']) and next(iter(by_game))==gid,gid)
        parent={}
        for game,item in by_game.items():
            for child,n in recipes[item['recipe']]['materials']:
                if child in by_game:
                    require(child!=gid and child not in parent and n==1,child)
                    parent[child]=game
        parts=[]
        for game,item in by_game.items():
            rid=item['recipe']
            recipe=recipes[rid]
            k=owners[game]
            require(game not in products and not recipe['restricted'] and recipe['count']==1,rid)
            products.add(game)
            seen=set()
            g=game
            while g!=gid:
                require(g in parent and g not in seen,rid)
                seen.add(g)
                g=parent[g]
            links=item['rules']
            kinds=[rules[t]['kind'] for t in links]
            require(len(kinds)==len(set(kinds)) and len(links)==len(set(links)),rid)
            count.update(kinds)
            drops=rows[item['drop']]
            require(item['drop']==entries[k]['en']+' Blueprint',item['drop'])
            require(bool(drops)==item['random'] and (set(kinds)-{'condition'} or drops),rid)
            review=reviews.pop(rid,None)
            provenance=reviewed_reward(review,item['drop'],drops) if review else {'caution':''}
            if review and 'panel' in review:
                validate_panel_pool(db,review,item['drop'],drops)
            ingredients=[dict(game=g,entry=owners.get(g),en=terms[g][0],zh=terms[g][1],quantity=q) for g,q in recipe['materials']]
            parts.append(dict(entry=k,recipe=rid,reward=item['drop'],label=item['label'],
                parent=owners.get(parent.get(game)),routes=links,drops=drops,materials=ingredients,
                credits=recipe['credits'],seconds=recipe['seconds'],**provenance))
            entries[k]['family']=owner
            if owner=='brysko':
                legacy[owner].add(k)
            if rid in owners:
                legacy[owners[rid]].add(k)
                entries[owners[rid]]['family']=owner
            alias(item['drop'],k)
            alias(entries[k]['zh']+'蓝图',k)
            if game==gid:
                for suffix in ('主蓝图','怎么获得','在哪刷','制作材料','获取途径'):
                    alias(f['name']+suffix,k)
            else:
                alias(f['name']+item['label']+'蓝图',k)
        frames[owner]=parts
        plans[owner]=plan(parts,rules)
    require(len(products)==len(targets)==273 and len(frames)==67 and len(rows)==273,'review roster')
    require(not reviews,'unused acquisition evidence: '+', '.join(reviews))
    require(set(rules)=={t for parts in frames.values() for p in parts for t in p['routes']},'unused rules')
    require(sum(map(len,rows.values()))==425 and sum(bool(r) for r in rows.values())==168,'review DE rows')
    require(sum(count.values())-count['condition']==331,'review fixed paths')
    # Retain legacy entry IDs while selecting the requested recipe in query and share links.
    targets={}
    for word,ids in idx.items():
        if len(ids)!=1 or not (owner:=entries[ids[0]].get('family')):
            continue
        parts=frames[owner]
        part=next((p for p in parts if ids[0]==p['entry'] or entries[ids[0]].get('game')==p['recipe']),None)
        if ids[0]!=owner:
            require(part is not None,word)
            targets[word]=part['entry']
        elif word==normalize(entries[owner]['en']+'制作材料'):
            targets[word]='bill'
        elif '整套' not in word and not word.startswith('/'):
            # Exact aliases were already positively matched. Never turn unknown search text into a hit.
            requested=[p['entry'] for p in parts[1:] if normalize(p['label'].replace('头部神经光元','头部')) in word]
            if len(requested)==1:
                targets[word]=requested[0]
            elif '蓝图' in word or word==normalize(parts[0]['reward']):
                targets[word]=owner
    book['foundry']=dict(targets=targets,order=list(FILTERS),frames=frames,rules=rules,kinds=KINDS,plans=plans,filters=FILTERS)
    key='frame-atlas'
    entries[key]=dict(id=key,zh='战甲获取图册',en='Warframe Blueprints',type='图册',path='#entry/'+key,
        summary='按蓝图的获取地点和条件筛选普通战甲。点开战甲，可查看主蓝图、部件和制作材料。',links=[])
    for w in [key,'战甲获取图册','普通战甲','战甲图册','Warframe Blueprints','战甲获取','哪些战甲需要去道场研究',
              '道场战甲','道场研究','道场','商城战甲','商城主蓝图','道场整套','道场部件','系列任务战甲','无尽回廊战甲']:
        alias(w,key)
