"""Fornax currencies, crafting resources and syndicate medallions."""
from collections import defaultdict
import re
from atlas import digest,encode,paired
from tau_weapons import DE,EVENTS,UPDATE,ZH
from tau_arcanes import HOTFIX5
from wiki import data,require


BASE='/Lotus/Types/Gameplay/TauFornax/Resources/TauFornax'
GUIDE='fornax-standing'
HOTFIX='https://www.warframe.com/en/patch-notes/pc/45-0-2'
BOUNTY='Tau Fornax Bounty Rewards'
HUBS={'Docks':'万生巢 90-BF','Junkyard':'长者锈园','Casino':'终绽休息室'}
RESOURCES=[
    ('Chips','筹码'),
    ('HiveDrownedCore','巢溺核心'),
    ('ChimericDistillate','嵌合蒸馏液'),
    ('SentientVitalizer','Sentient 活化剂'),
    ('UniversalAmniotika','通用羊水'),
    ('LastbloomSignet','终绽图章'),
    ('HydraulysticFluid','液压流体'),
]
CARDS=[
    ('Joker','熔城联盟小丑牌','小丑牌',500),
    ('Jack','熔城联盟 J 牌','J 牌',1000),
    ('Queen','熔城联盟 Q 牌','Q 牌',1500),
    ('King','熔城联盟 K 牌','K 牌',2000),
    ('Ace','熔城联盟 A 牌','A 牌',3000),
]
MISSION='一般任务和赏金中可遇到相关容器与敌人掉落。出发前可在熔城导航节点或赏金面板查看当前资源。'
CARDS_AT='可在熔城任务和夜游拾取。赏金奖励也可能包含波陶牌。还可用熔城资源向加尔文兑换，每张上架牌每轮只能换一次。'
REBALANCED='PC 45.0.2 已将加尔文的兑换成本统一。兑换所需材料以当期商店面板为准。'


def reward_rows(db,entries,names):
    normal={t['origin']:t['id'] for t in data('tau.json') if t.get('node')=='熔城' and t.get('origin')}
    chosen=set(names)
    raw=[]
    for row in db.execute('select section,origin,stage,reward,gate,percent,block,pos from rewards order by block,pos'):
        if re.sub(r'^\d+X ','',row[3]) in chosen:
            raw.append(row)
    require(digest(encode(sorted(raw,key=encode)))==
            'b34dbc1aac7953e53dce28f8a4628e0d3041d42d8d05880f2a8efe678dce6e99','review changed Fornax resource rows')
    result=defaultdict(list)
    grouped={}
    special=[]
    for section,origin,stage,reward,gate,percent,block,pos in raw:
        n,separator,name=reward.partition('X ')
        if not separator or not n.isdigit():
            name,quantity=reward,1
        else:
            quantity=int(n)
        entry=normal.get(origin)
        if section==BOUNTY:
            match=re.fullmatch(r'Level\s+(\d+) - (\d+) Tau Fornax (Docks|Junkyard|Casino) Bounty',origin)
            require(match and stage=='Final stage',origin)
            display=HUBS[match[3]]+' · 原表 '+match[1]+'–'+match[2]+' 级'
        elif entry:
            display='星图 · '+entries[entry]['zh'].removeprefix('熔城')
        else:
            require(section=='Missions' and origin in EVENTS,origin)
            display='跨据点 · '+EVENTS[origin]+'（'+origin.rsplit(' (',1)[1].rstrip(')')+'）'
        fact=dict(section=section,origin=origin,stage=stage,reward=reward,quantity=quantity,gate=gate,
            percent=percent,block=block,pos=pos,positions=[[block,pos]],display=display,entry=entry)
        if section==BOUNTY and name=='Chips' and quantity==270000:
            require(percent=='100.00',origin)
            special.append(fact)
        elif entry:
            key=(section,origin,stage,reward,gate,percent)
            if previous:=grouped.get(key):
                require(block!=previous['block'],reward+' appears twice in one source block')
                previous['positions'].append([block,pos])
            else:
                grouped[key]=fact
                result[name].append(fact)
        else:
            result[name].append(fact)
    for r in grouped.values():
        require([b for b,_ in r['positions']]==entries[r['entry']]['details']['blocks'],r['origin'])
    require(sum(len(r['positions']) for rows in result.values() for r in rows)+len(special)==len(raw),
            'Fornax resource source coverage')
    return result,special


def extend(db,entries,register,bridge):
    live={game:(en,zh) for game,en,zh in paired('ExportResources') if game.startswith(BASE)}
    verified={}
    for suffix,label in [('Resource'+s,z) for s,z in RESOURCES]+[('DogTag'+s,z) for s,z,_,_ in CARDS]:
        game=BASE+suffix
        en,zh=live[game]
        require(zh['name']==label and en['name'] and not en['codexSecret'] and not zh['codexSecret'],game)
        verified[suffix]=(game,digest(game.encode())[:16],en['name'],label)
    drops,special=reward_rows(db,entries,[x[2] for x in verified.values()])
    keys=[]
    for suffix,_,alias,standing in CARDS:
        game,key,en,zh=verified['DogTag'+suffix]
        selected=drops[en]
        summary='每张可交给终绽休息室的加尔文，换取 '+f'{standing:,}'+' 熔城联盟声望。'
        steps=[['获取途径',CARDS_AT],['商店调整',REBALANCED]]
        if not selected:
            steps.append(['赏金结算','当前 DE 掉落表没有单列此牌的赏金结算概率。可先看夜游拾取和加尔文的当期兑换。'])
        register(key,dict(en=en,zh=zh,game=game,type='集团奖章',source='ExportResources',summary=summary,
            reading=dict(sources=[UPDATE,ZH,HOTFIX,DE],standing=standing,steps=steps,drops=selected)),
            [game,'熔城联盟波陶'+alias,'Fornax Alliance Portau '+suffix])
        keys.append(key)
    all_cards='、'.join(alias+' '+f'{standing:,}' for _,_,alias,standing in CARDS)
    register(GUIDE,dict(en='Fornax Alliance Standing',zh='熔城联盟声望',type='指南',
        summary='完成《Tau》后到熔城据点接赏金，也可把捡到的熔城联盟波陶牌交给加尔文换声望。',
        reading=dict(sources=[UPDATE,ZH,HOTFIX,DE],steps=[
            ['交牌地点','终绽休息室的加尔文。波陶奖章也会用于提升集团等级。'],
            ['每张牌的声望',all_cards+'。可打开各牌查看对应赏金档位。'],
            ['哪里找牌',CARDS_AT],
            ['牌桌与奖章','牌桌胜负结算筹码。交给加尔文兑换集团声望的是熔城联盟的波陶牌奖章。'],
        ])),['熔城刷声望','熔城声望','熔城联盟波陶牌','熔城联盟勋章','波陶牌声望','Fornax Alliance Portau Cards'])
    for target in [*keys,'fornax','bounties']:
        bridge(GUIDE,target)
        bridge(target,GUIDE)
    for suffix,_ in RESOURCES:
        game,key,en,zh=verified['Resource'+suffix]
        item=entries[key]
        require((item['game'],item['en'],item['zh'])==(game,en,zh),game)
        selected=drops[en]
        sources=[UPDATE,ZH,DE] if selected else [UPDATE,ZH]
        steps=[['获取途径',MISSION]]
        notes={}
        if suffix=='Chips':
            item['summary']='熔城的支付筹码可从任务和赏金结算、环道驾驶、三眼小丑及波陶牌获胜时取得。'
            steps=[
                ['常规获取','星图任务和赏金的原表数量分别列出。环道驾驶、三眼小丑及终绽休息室的波陶牌胜局也可获得筹码。'],
                ['系列任务阶段','原表另外列出 270,000 筹码的单行表块。玩家流程攻略在《Tau》筹集一百万筹码期间记录了约 27 万的赏金结算。常驻赏金应看下方随机池。'],
            ]
            notes=dict(separateSourceRows=special,separateSourceRowsNote=
                'DE 原表列有 6 条 270,000 筹码、100% 的单行记录；它们独立保留，不并入常驻赏金随机池。常驻赏金请看上方“熔城赏金”分组。')
            sources.append('https://tech.yahoo.com/gaming/articles/million-chips-tau-warframe-103622678.html')
        elif suffix=='HiveDrownedCore':
            source='熔城的秃鹫，以及熔城任务中受黑雨影响的敌人。'
            item['summary']='可从熔城秃鹫和受黑雨影响的敌人掉落。'
            steps=[['敌人掉落',source]]
            bridge(key,'unit-6d1cc4ee20f584cc')
            bridge('unit-6d1cc4ee20f584cc',key)
        elif suffix=='ChimericDistillate':
            item['summary']='可通过破坏熔城容器或击败熔城敌人取得。PC 45.0.5 提高了敌人掉落率，但 DE 未公布具体概率。'
            sources.append(HOTFIX5)
            steps=[['获取途径','可破坏熔城容器，也可击败敌人取得。'],
                   ['PC 45.0.5','DE 提高了敌人掉落率，但没有公布具体概率或按敌人划分的数值。']]
            bridge(key,'tau-hotfix-45-0-5')
            bridge('tau-hotfix-45-0-5',key)
        elif selected:
            steps.append(['赏金档位','下方等级来自 DE 原表。接取时请核对任务面板及奖励预览。'])
        item['reading']=dict(sources=sources,steps=steps,drops=selected,**notes)
        bridge(key,'fornax')
        bridge('fornax',key)
        if any(r['section']==BOUNTY for r in selected):
            bridge(key,'bounties')
            bridge('bounties',key)
        for target in dict.fromkeys(r['entry'] for r in selected if r['entry']):
            bridge(key,target)
        aliases=[zh+'获取',zh+'哪里刷']
        if suffix=='Chips':
            aliases+=['熔城筹码','一百万筹码']
        for alias in aliases:
            yield alias,key
