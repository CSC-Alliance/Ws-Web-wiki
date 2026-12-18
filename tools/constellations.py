"""Distinguish Uranus Proxima Outpost pools and the two Talents."""
from atlas import digest, paired
from wiki import require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/43-0-0'
ZH = 'https://forums.warframe.com/topic/1509594-%E6%9B%B4%E6%96%B0-43%EF%BC%9A%E3%80%8Ajade-%E4%B9%8B%E5%BD%B1%EF%BC%9A%E4%BC%97%E6%98%9F%E3%80%8B/'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/43-0-4'
DE = 'https://www.warframe.com/droptables'
PRICE_REFERENCE = 'https://wiki.warframe.com/w/Hunhow'
PRICE_REPORT = 'https://www.shacknews.com/article/149691/how-to-get-sirius-and-orion-in-warframe'
SHOP_VIDEO = 'https://www.youtube.com/watch?v=cGazh1M1ml4&t=654s'
VENDOR = 'pontis-hunhow'
SIGNAS = {
    'kuva-wytch': ('GarudaBloodCrown', 'Karotic Signa', '嗜血头环', '赤毒女巫号',
                  '在维纳的主力战舰找到 5 台控制台，连续激活以打开密室。',
                  'https://www.youtube.com/watch?v=v3dpn6FnQiI'),
    'scorias-angel': ('ProtoAshCrown', 'Kyzen Signa', '凯圣头环', '火山石天使号',
                      '在忍力的主力战舰连续击碎 7 个绿色全息目标，以打开密室。',
                      'https://www.youtube.com/watch?v=X802KenL9Qo'),
}
FRAME = '3f8de4cd963e3cd7'
MAIN = 'Sirius & Orion Blueprint'
PARTS = {
    'Sirius & Orion Chassis Blueprint': 'Sirius & Orion 机体蓝图',
    'Sirius & Orion Neuroptics Blueprint': 'Sirius & Orion 头部神经光元蓝图',
    'Sirius & Orion Systems Blueprint': 'Sirius & Orion 系统蓝图',
}
ARCANES = {
    'Primary Compression': 'arcane-1c2b7dd8f74da0c5',
    'Arcane Sculptor': 'arcane-a7ceb7c431e9114e',
    'Secondary Cryogenic': 'arcane-60e0258eb6acbea5',
    'Melee Assimilation': 'arcane-6276fe2f37838632',
}
MISSIONS = [
    ('kuva-wytch', 'The Kuva Wytch', '赤毒女巫号', '忍力', '维纳',
     'Emerald Talent', '翠绿天赋', 'AshFavor', 'Pride', 'ced9534fddab10a6'),
    ('scorias-angel', "Scoria's Angel", '火山石天使号', '维纳', '忍力',
     'Crimson Talent', '猩红天赋', 'GarudaFavor', 'Wrath', '67b9811eafb1c663'),
]


def pool(db, origin):
    return db.execute("""select reward,percent,block,pos from rewards
        where section='Missions' and origin=? and stage='' and gate is null order by block,pos""",
        (origin,)).fetchall()


def drop(origin,row,label):
    reward,percent,block,pos = row
    return dict(section='Missions',origin=origin,display=label,reward=reward,
                stage='',gate=None,percent=percent,block=block,pos=pos)


def extend(db,entries,register,bridge):
    sources = [RELEASE,ZH,DE]
    exports = {key:(en,zh) for key,en,zh in paired('ExportResources')}
    customs = {key:(en['name'],zh['name']) for key,en,zh in paired('ExportCustoms')}
    signas = {}
    require(entries[FRAME]['game']=='/Lotus/Powersuits/SiriusOrion/SiriusSuit', FRAME)
    register('pontis-tower',dict(en='Pontis Tower',zh='渡界之塔',type='地图',
        summary='完成《Jade 之影：众星》后解锁的天王星枢纽。可从这里启动两项前哨战、兑换战利品，或切换 Sirius & Orion 的主要战甲。',
        reading=dict(sources=[RELEASE,ZH],steps=[
            ['舰坞出发','到两位指挥官各自的舰坞，从登船控制台进入航道星舰。若想用自己的航道星舰，须在进塔前选择单人匹配。'],
            ['兑换战甲蓝图','完成系列任务后，可在塔内向 Hunhow 兑换 Sirius & Orion 的主蓝图和三个部件。选用翠绿天赋或猩红天赋皆可。'],
            ['更换主要战甲','可以在塔内指定的房间切换主要战甲。更改免费，离开渡界之塔后生效。'],
        ])), ['天王星 渡界之塔','天王星比邻星域','天王星 航道星舰 前哨战','天王星前哨战'])
    register(VENDOR,dict(en='Hunhow',zh='Hunhow',type='商人',
        summary='完成《Jade 之影：众星》后，前往渡界之塔，在暂停菜单或快速移动轮盘选择 Hunhow。',
        reading=dict(sources=[RELEASE,ZH,PRICE_REFERENCE,PRICE_REPORT,SHOP_VIDEO],steps=[
            ['战甲兑换','主蓝图 275 个天赋，头部神经光元、机体、系统各 90 个。每张蓝图有翠绿天赋和猩红天赋两个商品项，任选一项支付。'],
            ['首次制作','系列任务送主蓝图。缺三个部件时，全部兑换需要 270 个天赋。主蓝图也需另换时，四张合计 545 个。'],
            ['兑换武器','用翠绿天赋换骄傲的蓝图，用猩红天赋换愤怒的蓝图。两项前哨战分别提供对应的天赋。'],
        ])), ['Hunhow 兑换','渡界之塔商人','渡界之塔 兑换','Sirius & Orion 兑换价格'])
    for mission,(suffix,en,zh,location,puzzle,video) in SIGNAS.items():
        game='/Lotus/Upgrades/Skins/Crowns/'+suffix
        require(customs[game]==(en,zh),game)
        identity=digest(game.encode())[:16]
        signas[mission]=identity
        register(identity,dict(en=en,zh=zh,game=game,source='ExportCustoms',type='头环',
            summary=f'在{location}的敌方主力战舰解谜并打开密室，领取这件头环。',
            reading=dict(sources=[RELEASE,ZH,video],steps=[
                ['开门',puzzle+' 超时后机关会重置，可以再试。'],
                ['领取','门打开后，到密室内与标为 Secret 的箱子互动。建议在打最终首领前领取。'],
            ])), [game,zh+'怎么获得',location+' 密室',location+' 头环'])
    for key,en,zh,ally,boss,talent,talent_zh,suffix,weapon,weapon_id in MISSIONS:
        origin = 'Uranus/'+en+' (Skirmish)'
        extra = origin+' Extra'
        normal_rows,extra_rows = pool(db,origin),pool(db,extra)
        item = entries[weapon_id]
        require(item['en']==weapon and 'reading' not in item, weapon_id)
        labels = PARTS | {weapon+tail+' Blueprint':item['zh']+name
            for tail,name in (('','主蓝图'),(' Blade','刀刃蓝图'),(' Handle','握柄蓝图'))}
        require(len(normal_rows)==7 and {(r[0],r[1]) for r in normal_rows}==
                {(reward,'14.29') for reward in (MAIN,*labels)}, origin)
        require(len(extra_rows)==4 and {(r[0],r[1]) for r in extra_rows}==
                {(name,'25.00') for name in ARCANES}, extra)
        main, = [drop(origin,r,'常规蓝图池 · Sirius & Orion 主蓝图') for r in normal_rows if r[0]==MAIN]
        drops = [drop(origin,r,'常规蓝图池 · '+labels[r[0]]) for r in normal_rows if r[0]!=MAIN]
        for r in extra_rows:
            arcane = entries[ARCANES[r[0]]]
            require(arcane['en']==r[0] and DE in arcane['reading']['sources'], r[0])
            drops.append(drop(extra,r,'额外赋能池 · '+arcane['zh']))
            arcane['reading'].setdefault('drops',[]).append(drop(extra,r,zh+' · 额外赋能池'))
        register(key,dict(en=en,zh=zh,type='任务',
            summary=f'完成《Jade 之影：众星》后，从天王星比邻星域进入。协助{ally}击败{boss}，完成任务可获得{talent_zh}和各自奖池的奖励。',
            reading=dict(sources=[*sources,HOTFIX],drops=drops,separateSourceRows=[main],
                separateSourceRowsNote=('DE 掉落表在本节点的常规蓝图池列出 Sirius & Orion 主蓝图，单行概率 '+main['percent']+
                    '%。同版 PC Update 43 将前哨战蓝图奖励说明为战甲部件蓝图，并将主蓝图列为系列任务奖励；另确认可向 Hunhow 兑换。两种官方记录口径不同，因此此行按表单独列出，不并入已明确的部件掉落。'),steps=[
                ['进入任务','在航道星舰星图选择该节点，或从渡界之塔对应舰坞登船。可选择普通或钢铁之路。'],
                ['任务过程','先驾驶航道星舰进攻，登上敌方主力战舰后击败目标。'],
                ['三笔奖励',f'完成任务固定获得{talent_zh}，常规池结算战甲或武器蓝图，额外池结算一种赋能。'],
                ['主蓝图','PC Update 43 将系列任务列为主蓝图获取途径，并确认可向 Hunhow 兑换；该说明把前哨战中的战甲蓝图写为部件蓝图。DE 掉落表另列主蓝图行，页面将两种表述分开呈现。'],
            ])), [zh+' 前哨战',en+' Skirmish'])
        item['reading']=dict(sources=sources,drops=[r for r in drops if r['reward'].startswith(weapon+' ')],
            steps=[['材料兑换',f'可在渡界之塔向秘密商人使用{talent_zh}兑换这件武器的主蓝图和部件蓝图。']])

        game = '/Lotus/Types/JadeShadowsPart2Mission/Gameplay/Resources/'+suffix
        bilingual = exports[game]
        require(tuple(r['name'] for r in bilingual)==(talent,talent_zh)
                and not any(r.get('codexSecret') for r in bilingual), game)
        resource_id = digest(game.encode())[:16]
        register(resource_id,dict(en=talent,zh=talent_zh,game=game,source='ExportResources',type='材料',
            summary=f'在天王星比邻星域完成{zh}前哨战获得。可到渡界之塔找秘密商人兑换。',
            reading=dict(sources=[RELEASE,ZH],steps=[
                ['任务结算','DE 更新说明给出的固定数量为普通难度 12–16 个、钢铁之路 18–22 个。前往主力战舰途中射中目标也可奖励天赋。'],
                ['兑换用途',f'可换取 Sirius & Orion 全部蓝图，或兑换{item["zh"]}的蓝图。'],
            ])), [game,talent_zh+'怎么刷',talent_zh+'在哪兑换'])
        for target in ('pontis-tower',FRAME,weapon_id,resource_id,signas[key],*ARCANES.values()):
            bridge(key,target)
            bridge(target,key)
        bridge(resource_id,'pontis-tower')
        bridge(VENDOR,resource_id)
        bridge(resource_id,VENDOR)
        bridge(VENDOR,weapon_id)
        bridge(weapon_id,VENDOR)
        bridge('pontis-tower',resource_id)
    bridge(FRAME,'pontis-tower')
    bridge('pontis-tower',FRAME)
    for target in ('pontis-tower',FRAME):
        bridge(VENDOR,target)
        bridge(target,VENDOR)
