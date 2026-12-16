"""Bind Ascension guide, currencies and equipment to the separate DE reward sources."""
from atlas import digest, paired
from wiki import require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/36-0-0'
ZH = 'https://forums.warframe.com/topic/1400331-%E6%9B%B4%E6%96%B0-360%EF%BC%9A%E3%80%8Ajade-%E4%B9%8B%E5%BD%B1%E3%80%8B/'
DE = 'https://www.warframe.com/droptables'
MISSION = 'Uranus/Brutus (Ascension)'
SISTER = 'Sister Of Parvos (Ascension Mode'
JADE = 'd88fcb42caba7ab0'
WEAPONS = {'Harmony': 'b5d6864210f47300', 'Cantare': '480f4a6fc2d58e5a', 'Evensong': 'd10f6a1e782527cb'}
ARCANES = {
    'Arcane Ice Storm': 'arcane-e6fc32cbe01d9560',
    'Secondary Surge': 'arcane-9fef6964d47b2855',
    'Melee Afflictions': 'arcane-f2e95ca30e34571e',
    'Arcane Battery': 'arcane-f06aeedb804f2d22',
    'Secondary Fortifier': 'arcane-c87086651abe7182',
}
JADE_PARTS = {
    'Jade Chassis Blueprint': 'Jade 机体蓝图',
    'Jade Neuroptics Blueprint': 'Jade 头部神经光元蓝图',
    'Jade Systems Blueprint': 'Jade 系统蓝图',
}
CURRENCIES = (
    ('AscensionResourceItem', 'Vestigial Motes', '残存微粒', 'Vestigial Mote',
     '完成布鲁图斯扬升或击败召唤出的帕尔沃斯姐妹，可获得残存微粒。在漂泊者营地向 Ordis 兑换。',
     [['任务完成', '完成任务会结算一份残存微粒。DE 更新说明给出的钢铁之路任务结算量为 16–18 个。'],
      ['召唤帕尔沃斯姐妹', '击败她另获普通难度 5–7 个、钢铁之路 8–10 个。'],
      ['兑换用途', 'Ordis 接受残存微粒兑换 Jade 主蓝图与部件、和谐、歌颂、晚祷蓝图和扬升赋能。']]),
    ('AscensionEventResourceItem', 'Volatile Motes', '不稳定微粒', 'Volatile Mote',
     '《行动代号：兽之腹》的活动货币。活动开放时按游戏内的行动入口获取和兑换。',
     [['活动入口', '首期活动的扬升变体和限时警报均可发放不稳定微粒。'],
      ['使用范围', '活动兑换点位于水星 Larunda 中继站。漂泊者营地常规布鲁图斯商店使用残存微粒。']]),
)


def extend(db, entries, labels, register, bridge):
    sources = [RELEASE, ZH, DE]
    rewards = db.execute("""select reward,percent,block,pos from rewards
        where section='Missions' and origin=? and stage='' and gate is null order by block,pos""",
        (MISSION,)).fetchall()
    gear = {name+' Blueprint': entries[key]['zh']+'蓝图' for name,key in WEAPONS.items()}
    blueprints = JADE_PARTS | gear
    require(len(rewards)==15 and len({block for _,_,block,_ in rewards})==1
            and {name for name,rate,_,_ in rewards if rate=='4.63'}==blueprints.keys()
            and 'Jade Blueprint' not in {name for name,_,_,_ in rewards}, MISSION)
    display = labels | blueprints
    pool = [dict(display=display[name],reward=name,origin=MISSION,section='Missions',
                 percent=rate,block=block,pos=pos,stage='',gate=None) for name,rate,block,pos in rewards]
    register('ascension',dict(en='Ascension',zh='扬升',type='任务',
        summary='完成《Jade 之影》后，前往天王星布鲁图斯。结算可得残存微粒并抽取任务奖励，途中还可召唤帕尔沃斯姐妹刷赋能。',
        reading=dict(sources=sources,drops=pool,steps=[
            ['任务流程','先保护微粒收集器，再收集离子充能，用次要开火将它投向提取器为电梯供电。到顶后护送提取器撤离。'],
            ['蓝图结算','任务完成时有机会获得 Jade 的三张部件蓝图或晚祷、歌颂、和谐蓝图。Jade 主蓝图来自系列任务，也可兑换。'],
            ['召唤姐妹','在电梯沿途收集 3 个姐妹信标。到达井顶后击败出现的帕尔沃斯姐妹，可独立取得额外奖励。'],
            ['刷赋能','普通难度击败姐妹有 33% 几率掉落一个扬升赋能。钢铁之路击败她必掉一个。抽中赋能后，五种赋能各占 20%。'],
            ['微粒兑换','常规扬升用残存微粒，Ordis 位于漂泊者营地。兽之腹活动使用不稳定微粒，按当期活动指引兑换。'],
        ])), ['Brutus','Brutus Ascension','布鲁图斯','天王星 布鲁图斯','扬升怎么打','扬升 姐妹信标'])
    require(entries[JADE]['game']=='/Lotus/Powersuits/Choir/Choir', JADE)

    for name,key in WEAPONS.items():
        card = entries[key]
        require(card['en']==name and 'reading' not in card, key)
        reward = name+' Blueprint'
        (_,rate,block,pos), = [r for r in rewards if r[0]==reward]
        card['reading'] = dict(sources=sources,steps=[
            ['蓝图兑换','用残存微粒在漂泊者营地向 Ordis 兑换。'],
            ['其他获取方式','游戏内商城可用白金购买成品。'],
        ],drops=[dict(section='Missions',origin=MISSION,display='布鲁图斯 · 扬升任务结算',
                      stage='',gate=None,reward=reward,percent=rate,block=block,pos=pos)])

    for suffix,zh,expected_gate in ((')','普通','33.00'),(' Steel Path)','钢铁之路','100.00')):
        origin = SISTER+suffix
        rows = db.execute("""select reward,gate,percent,block,pos from rewards
            where section='Mod Drops by Source' and origin=? and stage='' order by block,pos""",
            (origin,)).fetchall()
        require(len(rows)==5 and {r[0] for r in rows}==ARCANES.keys()
                and {(r[1],r[2]) for r in rows}=={('Mod Drop Chance: '+expected_gate+'%','20.00')}, origin)
        for reward,gate,rate,block,pos in rows:
            card = entries[ARCANES[reward]]
            require(card['en']==reward and DE in card['reading']['sources'], reward)
            card['reading'].setdefault('drops',[]).append(dict(section='Mod Drops by Source',
                origin=origin,display='扬升 · 帕尔沃斯姐妹 · '+zh,stage='',gate=gate,
                reward=reward,percent=rate,block=block,pos=pos))

    currency_ids = []
    exports = {key:(en,zh) for key,en,zh in paired('ExportResources')}
    for suffix,en,zh,alias,summary,steps in CURRENCIES:
        game = '/Lotus/Types/Gameplay/JadeShadows/Resources/'+suffix
        observed_en,observed_zh = exports[game]
        require((observed_en['name'],observed_zh['name'])==(en,zh)
                and not any(r.get('codexSecret') for r in (observed_en,observed_zh)), game)
        key = digest(game.encode())[:16]
        register(key,dict(en=en,zh=zh,game=game,source='ExportResources',type='材料',
            summary=summary,reading=dict(sources=[RELEASE,ZH],steps=steps)),
            [game,alias,zh+'怎么获得',zh+'在哪兑换'])
        currency_ids.append(key)
    for key in (JADE,*WEAPONS.values(),*ARCANES.values(),*currency_ids):
        bridge('ascension',key)
        bridge(key,'ascension')
