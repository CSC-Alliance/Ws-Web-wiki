"""Join the three Fornax weapons to their ten exact DE recipes and reward entries."""
from collections import Counter,defaultdict
from atlas import digest,encode,paired
from wiki import data,require

BASE='/Lotus/Types/Recipes/Weapons/'
UPDATE='https://www.warframe.com/en/patch-notes/pc/45-0-0'
ZH='https://forums.warframe.com/topic/1534725/'
DE='https://www.warframe.com/droptables'
HOTFIX5='https://www.warframe.com/en/patch-notes/pc/45-0-5'
SOURCES=[UPDATE,ZH,DE]
STANDING='可在万生巢 90-BF 找维亚坦以声望兑换这张蓝图。兑换等级和价格以游戏内商店面板为准。'
EVENT_NOTE='跨据点奖励按 DE 原表的起点和终点列出，括号内为原表标签。具体开放入口以当期接取面板为准。'
EVENTS={
    'Event: Fornax/Lastbloom Lounge To Manifold 90-Bf (Assassination)':'终绽休息室 → 万生巢 90-BF',
    'Event: Fornax/Lastbloom Lounge To Manifold 90-Bf (Void Cascade)':'终绽休息室 → 万生巢 90-BF',
    'Event: Fornax/Manifold 90-Bf To Lastbloom Lounge (Mayhem)':'万生巢 90-BF → 终绽休息室',
    'Event: Fornax/Manifold 90-Bf To Elder Rustgarden (Survival)':'万生巢 90-BF → 长者锈园',
    'Event: Fornax/Elder Rustgarden To Lastbloom Lounge (Racket)':'长者锈园 → 终绽休息室',
    'Event: Fornax/Elder Rustgarden To Lastbloom Lounge (Spy)':'长者锈园 → 终绽休息室',
}


def reward_sources(db,entries,names):
    normal={t['origin']:t['id'] for t in data('tau.json') if t.get('node')=='熔城' and t.get('origin')}
    origins={**normal,**EVENTS}
    slots=','.join('?' for _ in origins)
    blocks=defaultdict(lambda:defaultdict(list))
    for origin,block,stage,name,gate,percent,pos in db.execute(
            "select origin,block,stage,reward,gate,percent,pos from rewards where section='Missions' "
            f"and origin in ({slots}) order by block,pos",tuple(origins)):
        blocks[origin][block].append(((stage,name,gate,percent),pos))
    require(set(blocks)==set(origins),'Fornax reward origins')
    marked=','.join('?' for _ in names)
    observed=db.execute(f"select section,origin,stage,reward,gate,percent from rewards where reward in ({marked})",
                        tuple(names)).fetchall()
    require(digest(encode(sorted(observed,key=encode)))==
            '96fe08d7451252d233f5143bfbadaf0d2c0c60cce4d34dd2bd28f186487be5fa',
            'review changed Fornax weapon reward rows')
    routes=defaultdict(list)
    for origin in origins:
        copies=blocks[origin]
        primary,first=next(iter(copies.items()))
        canon=Counter(key for key,_ in first)
        require(all(Counter(key for key,_ in copy)==canon for copy in copies.values()),
                'review changed Fornax parallel reward blocks: '+origin)
        positions=defaultdict(list)
        for block,copy in copies.items():
            for key,pos in copy:
                if key[1] in names:
                    require(canon[key]==1,'check repeated weight within '+origin)
                    positions[key].append([block,pos])
        target=normal.get(origin)
        if target:
            display='星图 · '+entries[target]['zh'].removeprefix('熔城')
        else:
            table_tag=origin.rsplit(' (',1)[1].rstrip(')')
            display='跨据点 · '+EVENTS[origin]+'（'+table_tag+'）'
        for key,pos in first:
            stage,name,gate,percent=key
            if key in positions:
                routes[name].append(dict(section='Missions',origin=origin,display=display,
                    stage=stage,gate=gate,percent=percent,block=primary,pos=pos,positions=positions[key],entry=target))
    require(set(routes)==set(names) and sum(len(r['positions']) for v in routes.values() for r in v)==len(observed),
            'Fornax weapon reward coverage')
    return routes


def extend(db,entries,register,bridge):
    layout=data('tau-weapons.json')
    recipes={key:(en,zh) for key,en,zh in paired('ExportRecipes')}
    names=[n for info in layout for n in [info['drop'],*(p[2] for p in info['parts'])]]
    require(len(names)==len(set(names))==10,'Fornax weapon blueprint roster')
    rewards=reward_sources(db,entries,names)
    def blueprint(suffix,base,name,zh,owner):
        game=BASE+suffix
        en_rec,zh_rec=recipes[game]
        require(name==base['en']+' Blueprint' and all(r['resultType']==base['game'] and not r['codexSecret']
                for r in (en_rec,zh_rec)),game)
        key='stock' if suffix=='WeaponParts/SentBryskoShotgunStockBlueprint' else digest(game.encode())[:16]
        drops=rewards[name]
        steps=[['声望兑换',STANDING],['跨据点',EVENT_NOTE]]
        sources=list(SOURCES)
        if suffix=='WeaponParts/SentEntBryskoFistRightGauntletBlueprint':
            steps.append(['PC 45.0.5 声望价格',
                'Rain & Shine Right Gauntlet Blueprint 在万生巢 90-BF 由 15,000 降至 5,000 声望；已按旧价购买的玩家会收到熔城联盟卡补偿。'])
            sources.append(HOTFIX5)
        summary='可从熔城任务奖励获取，也可在万生巢 90-BF 向维亚坦用声望兑换。'
        if key=='stock':
            require(entries[key]['game']==game and entries[key]['en']==name,game)
            entries[key]['reading']=dict(sources=[*sources,'https://wiki.warframe.com/w/Racket?oldid=2831556'],
                                        steps=steps,drops=drops)
        else:
            register(key,dict(zh=zh,en=name,game=game,type='蓝图',source='ExportRecipes',summary=summary,
                reading=dict(sources=sources,steps=steps,drops=drops)),[game,zh.replace(' ', '')])
        for target in dict.fromkeys([owner,base['id'],*(r['entry'] for r in drops if r['entry'])]):
            bridge(key,target)
            bridge(target,key)
        if suffix=='WeaponParts/SentEntBryskoFistRightGauntletBlueprint':
            bridge(key,'tau-hotfix-45-0-5')
            bridge('tau-hotfix-45-0-5',key)
        return key

    for info in layout:
        owner=info['weapon']
        weapon=entries[owner]
        title=weapon['zh']
        main=blueprint(info['recipe'],weapon,info['drop'],title+'主蓝图',owner)
        parts=[]
        required={}
        for ident,suffix,name,short,count in info['parts']:
            base=entries[ident]
            require(base['zh']==title+' '+short,name)
            part=blueprint('WeaponParts/'+suffix,base,name,title+short+'蓝图',owner)
            required[base['game']]=count
            parts.append([part,count])
            bridge(main,part)
            bridge(part,main)
        for recipe in recipes[BASE+info['recipe']]:
            require(Counter({r['ItemType']:r['ItemCount'] for r in recipe['ingredients']})==Counter(required)
                    and len(recipe['ingredients'])==len(required),info['recipe'])
        components='、'.join(short+' ×'+str(count) for _,_,_,short,count in info['parts'])
        weapon['summary']='可在熔城任务取得主蓝图和部件蓝图，也可到万生巢 90-BF 用声望兑换。段位要求为 '+str(weapon['attributes']['mastery'])+' 段。'
        weapon_sources=list(SOURCES)
        weapon_steps=[
            ['获取蓝图','熔城任务可获得主蓝图与部件蓝图。也可到万生巢 90-BF，向维亚坦用声望兑换。'],
            ['制造用量','主蓝图 ×1。另需成品部件 '+components+'。先取得对应蓝图，再制造所需数量。'],
            ['游戏内商店','可购买成品，也可通过'+info['bundle']+'获取。'],
        ]
        if owner=='9903ffcc6e5897d3':
            weapon_sources.append(HOTFIX5)
            weapon_steps.insert(1,['右拳套蓝图声望','PC 45.0.5 将 Rain & Shine Right Gauntlet Blueprint 的兑换价从 15,000 降至 5,000 声望。'])
            bridge(owner,'tau-hotfix-45-0-5')
            bridge('tau-hotfix-45-0-5',owner)
        weapon['reading']=dict(sources=weapon_sources,blueprints=dict(main=main,parts=parts),steps=weapon_steps)
