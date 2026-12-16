"""Cross-reference Hex bounty board tiers with exact official reward rows."""
from stage_defense import reward_rows
from wiki import require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/38-0-0'
ZH = 'https://forums.warframe.com/topic/1425833-%E6%9B%B4%E6%96%B0-38%EF%BC%9A%E3%80%8Awarframe%EF%BC%9A1999%E3%80%8B/'
DE = 'https://www.warframe.com/droptables'
WIKI = 'https://wiki.warframe.com/w/Bounty#Höllvania'
VENDORS = 'https://wiki.warframe.com/w/Module:Vendors/data'
CYTE = '62e778e37ceec0c7'
WEAPONS = {
    '0136c923d72f828a': ('Vesper 77', '夜语者 77', 3, ('Barrel','Receiver','Handle')),
    'ad08aef093aa2fe3': ('Reconifex', '侦察者', 4, ('Barrel','Receiver','Stock')),
}
# The board levels are a reviewed reference for these tiers only. The DE
# origin is a literal key used to read the rate; never offset levels by math.
TIERS = [
    ('Cyte-09 Chassis Blueprint', 'Cyte-09 机体蓝图', '55 - 60', '65–70', '12.20'),
    ('Cyte-09 Neuroptics Blueprint', 'Cyte-09 头部神经光元蓝图', '65 - 70', '75–80', '11.63'),
    ('Cyte-09 Systems Blueprint', 'Cyte-09 系统蓝图', '75 - 80', '85–90', '13.33'),
    ('Vesper 77 Blueprint', '夜语者 77 主蓝图', '85 - 90', '95–100', '3.70'),
    ('Reconifex Blueprint', '侦察者主蓝图', '95 - 100', '105–110', '3.92'),
]


def extend(db,entries,load,register,bridge):
    guide, vendor = 'hex-bounties', 'amir-beckett'
    require(entries[CYTE]['game']=='/Lotus/Powersuits/Frumentarius/Frumentarius',CYTE)
    sources = [RELEASE, ZH, DE, WIKI]
    drops = []
    for tier,(name,label,raw,board,rate) in enumerate(TIERS,1):
        origin = 'Level  '+raw+' WF1999 Bounty'
        row, = [r for r in reward_rows(db,origin,'Hex Bounty Rewards') if r['reward']==name]
        require((row['stage'],row['percent'],row['gate'])==('Final stage',rate,None), name)
        drops.append(dict(row,display=f'{label} · 普通第 {tier} 档 · {board} 级',
                          stageLabel='最终阶段'))
    register(guide,dict(en='Höllvania Bounties',zh='六人组赏金',type='任务',
        summary='霍瓦尼亚中央商场停车场的赏金任务板可接取。按奖励预览找 Cyte-09 三个部件，以及夜语者 77 和侦察者的主蓝图。',
        reading=dict(sources=[*sources,'https://wiki.warframe.com/w/Cyte-09#Acquisition',
                              'https://www.youtube.com/watch?v=KgbwYgFy04o&t=231s',
                              'https://wiki.warframe.com/w/Vesper_77#Acquisition',
                              'https://wiki.warframe.com/w/Reconifex#Acquisition'],
                     drops=drops,steps=[
            ['接取赏金','完成《六人组》系列任务后，在霍瓦尼亚中央商场打开赏金任务板。暂停菜单或装备轮盘可快速前往。'],
            ['选择对应档位','下列普通档位及等级来自英文 Wiki，前三档另与历史面板对照。DE 掉落表的等级是原表索引，接取时请以奖励预览里的蓝图为准。'],
            ['完成条件','接赏金时留意追加目标或任务改造。完成任务目标及该场赏金要求后撤离，蓝图概率对应当次赏金最终阶段。'],
            ['找武器部件','夜语者 77 和侦察者的部件另查地狱净化、传承种收割的轮次奖励，或找阿米尔·贝克特兑换。'],
        ])),['Hex Bounties','霍瓦尼亚赏金','霍瓦尼亚中央商场赏金','1999 赏金',
             'Cyte-09 赏金','夜语者 77 赏金','侦察者 赏金'])

    shop=load('Vendors-data')['Vendors']['Amir']
    prices={item['1']:(item['3'],item['Prereq'])
            for item in shop['Offerings'] if isinstance(item,dict) and item.get('2')=='Blueprint'
            and item.get('4')==1 and item.get('Prereq')}
    require(shop['Currency']=='Standing' and prices['Cyte-09 Blueprint']==(50000,4)
            and all(prices[name]==(20000,2) for name,*_ in TIERS[:3]),'Amir Cyte-09 vendors')
    for key,(name,zh,rank,parts) in WEAPONS.items():
        card=entries[key]
        require((card['en'],card['zh'])==(name,zh) and 'reading' not in card,name)
        require(prices[name+' Blueprint']==(15000,rank) and
                all(prices[name+' '+part+' Blueprint']==(5000,rank) for part in parts),name)
        row, = [r for r in drops if r['reward']==name+' Blueprint']
        card['reading']=dict(sources=[*sources,VENDORS],drops=[row],steps=[
            ['主蓝图','在六人组赏金的奖励预览中找主蓝图，再完成当次赏金。'],
            ['部件','通过霍瓦尼亚的地狱净化或传承种收割轮次奖励获得。'],
            ['声望兑换',f'六人组达到 {rank} 级，可向阿米尔·贝克特兑换主蓝图（15,000 声望）和部件蓝图（各 5,000 声望）。'],
        ])
    register(vendor,dict(en='Amir Beckett',zh='阿米尔·贝克特',type='商人',
        summary='完成《六人组》后，在霍瓦尼亚中央商场找阿米尔·贝克特，用六人组声望兑换蓝图。',
        reading=dict(sources=[RELEASE,ZH,VENDORS],steps=[
            ['Cyte-09','六人组 2 级可兑换三个部件，每张 20,000 声望。4 级可换主蓝图，需 50,000 声望。首次完成系列任务也会收到主蓝图。'],
            ['夜语者 77','需六人组 3 级，主蓝图 15,000 声望，部件蓝图各 5,000 声望。'],
            ['侦察者','需六人组 4 级，主蓝图 15,000 声望，部件蓝图各 5,000 声望。'],
        ])),['Amir','阿米尔','阿米尔兑换','六人组蓝图兑换'])
    for key in (CYTE,*WEAPONS):
        for target in (guide,vendor):
            bridge(key,target)
            bridge(target,key)
    bridge(guide,vendor)
    bridge(vendor,guide)
