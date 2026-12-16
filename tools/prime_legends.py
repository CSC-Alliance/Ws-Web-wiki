"""Bind the Perita Prime Legends relics to both kinds of DE reward records."""
from collections import defaultdict

from atlas import TIER, digest, paired
from perita_resources import MISSIONS, UPDATE, UPDATE_ZH
from stage_defense import reward_rows
from wiki import require

DE = 'https://www.warframe.com/droptables'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/45-0-2'
OFFICIAL = 'https://www.warframe.com/zh-hans/shop/prime/legends'
SHOP = 'https://www.whisperofthehouse.com/images/warframe-tau/warframe-perita-prime-legends-relics.webp'
SHOP_RANKS = {
    'Neo R7':1, 'Axi N26':2, 'Lith G16':2, 'Lith M12':2, 'Meso B14':2, 'Meso S24':2, 'Neo R8':2,
    'Axi B13':3, 'Axi S22':3, 'Neo A26':3, 'Neo L9':3,
}
PROJECTION = '/Lotus/Types/Game/Projections/'
REFINEMENTS = ('Bronze', 'Silver', 'Gold', 'Platinum')
RELICS = {
    "Lith G16": "T1VoidProjectionGlaivePrimeA",
    "Lith M11": "T1VoidProjectionMagPrimeA",
    "Lith M12": "T1VoidProjectionMesaPrimeE",
    "Lith N27": "T1VoidProjectionNovaPrimeA",
    "Lith O8": "T1VoidProjectionOdonataPrimeA",
    "Lith V20": "T1VoidProjectionVectisPrimeA",
    "Meso B14": "T2VoidProjectionBoltorPrimeA",
    "Meso C16": "T2VoidProjectionCarrierPrimeA",
    "Meso E9": "T2VoidProjectionEmberPrimeA",
    "Meso S23": "T2VoidProjectionSomaPrimeA",
    "Meso S24": "T2VoidProjectionSicarusPrimeA",
    "Meso V19": "T2VoidProjectionVoltPrimeA",
    "Neo A26": "T3VoidProjectionAshPrimeA",
    "Neo D11": "T3VoidProjectionDakraPrimeA",
    "Neo L9": "T3VoidProjectionLokiPrimeA",
    "Neo R7": "T3VoidProjectionRedeemerPrimeA",
    "Neo R8": "T3VoidProjectionRhinoPrimeA",
    "Axi A27": "T4VoidProjectionAkjagaraPrimeA",
    "Axi B13": "T4VoidProjectionBoarPrimeA",
    "Axi F6": "T4VoidProjectionFrostPrimeA",
    "Axi N26": "T4VoidProjectionNyxPrimeA",
    "Axi S22": "T4VoidProjectionScindoPrimeA",
}
FRAMES = {
    'bfcb09331e8da381':'Ash Prime', 'e978f28a35831490':'Ember Prime',
    'f177de2e0cf7274d':'Frost Prime', '5b192774c4cb9732':'Loki Prime',
    'a3d6c2f9ba0ac4ca':'Mag Prime', 'f912b57a14728cc1':'Mesa Prime',
    '23451924011f2c2b':'Nova Prime', 'b16b670098463033':'Nyx Prime',
    '71421655717a86e0':'Rhino Prime', 'dd65a6befd058796':'Volt Prime',
}
CORRECTIONS = {
    'Axi B13': ('/Lotus/Types/Recipes/SentinelRecipes/PrimeCarrierSentinelBlueprint',
                '45.0.2 修正了误发成品的问题。当前奖励为搬运者 Prime 蓝图，可到铸造厂制作。'),
    'Meso V19': ('/Lotus/Types/Recipes/SentinelRecipes/PrimeWyrmSentinelBlueprint',
                 '45.0.2 修正了误发成品的问题。当前遗物所列的是蛟龙 Prime 蓝图，可到铸造厂制作。'),
}


def opening_rows(db, name, stem, exports, recipes, terms, *, origin_name=None):
    rows = []
    for (grade, label), refinement in zip(TIER.items(), REFINEMENTS, strict=True):
        game = stem+refinement
        en, zh = exports[game]
        require(en['name']==name and not en['codexSecret'] and not zh['codexSecret'] and
                en['relicRewards']==zh['relicRewards'],game)
        expected = {}
        for reward in en['relicRewards']:
            path = reward['rewardName'].replace('/Lotus/StoreItems/','/Lotus/',1)
            target = recipes.get(path,{}).get('resultType',path)
            name_en, name_zh = terms[target]
            if path in recipes:
                name_en += ' Blueprint'
                name_zh += ' 蓝图'
            quantity = reward['itemCount']
            raw = f'{quantity}X {name_en}' if quantity>1 else name_en
            require(raw not in expected and quantity>0,(name,raw))
            expected[raw] = dict(display=name_zh,rewardGame=path,quantity=quantity,
                                 rarity=reward['rarity'],stageLabel=label)
        pool = reward_rows(db,f'{origin_name or name} ({grade})','Relics')
        require(len(pool)==6 and len(expected)==6 and
                {row['reward'] for row in pool}==expected.keys() and
                all(row['gate'] is None and not row['stage'] for row in pool),game)
        rows.extend(dict(row,**expected[row['reward']]) for row in pool)
    return rows


def extend(db, entries, register, bridge):
    guide = 'prime-legends'
    sources = [UPDATE, UPDATE_ZH, OFFICIAL, DE]
    exports = {k:(e,z) for k,e,z in paired('ExportRelicArcane') if k.startswith(PROJECTION)}
    recipes = {k:e for k,e,_ in paired('ExportRecipes')}
    terms = {key:(en,zh) for key,en,zh in db.execute('select id,en,zh from terms')}
    register(guide,dict(en='Prime Legends',zh='Prime 传奇',type='指南',
        summary='Prime 传奇为十套老 Prime 战甲提供长期获取途径。到佩里塔刷遗物，或找卡图拉斯特兑换，然后在对应纪元的裂缝或全能裂缝开启。',
        reading=dict(sources=[*sources,HOTFIX],steps=[
            ['十套战甲','Ash、Ember、Frost、Loki、Mag、Mesa、Nova、Nyx、Rhino、Volt 的 Prime 版。点开对应战甲可查四张蓝图。'],
            ['遗物怎么获取','公开掉落表内，这 22 枚遗物分别来自佩里塔五个任务节点的结算。另可在世界播种器绿洲向卡图拉斯特用裂刃部落声望兑换。'],
            ['从遗物取得部件','可选对应纪元的虚空裂缝，也可以进入全能裂缝。收集 10 个反应物后按所装备遗物的精炼档结算。'],
            ['其它渠道','瓦奇娅提供可用御品阿耶精华购买的组合包和配件。Nyx Prime 的航道星舰途径和 Volt Prime 的 Baro Ki’Teer 轮换仍单列。'],
            ['同号遗物','古纪 V20 仍是 Prime 传奇遗物，可以在佩里塔刷取。前纪 V20 是另一个遗物，45.0.2 起由前纪 V21 接替掉落。'],
        ])),['Prime传奇遗物','佩里塔遗物','Prime 传奇怎么刷','Prime Legends Relics'])
    owner_rewards = defaultdict(list)
    acquisition_rows = 0
    for code, suffix in RELICS.items():
        stem = PROJECTION+suffix
        game = stem+'Bronze'
        en, zh = exports[game]
        name = code+' Relic'
        require(en['name']==name and {exports[stem+grade][1]['name'] for grade in REFINEMENTS}=={zh['name']},game)
        key = digest(game.encode())[:16]
        records = db.execute('select section,origin,stage,gate,percent,block,pos from rewards '
                             "where reward=? and section!='Relics' order by block,pos",(name,)).fetchall()
        require(len(records) in (1,3) and len({row[1] for row in records})==1 and
                all(section=='Missions' and origin in MISSIONS and gate is None
                    for section,origin,_,gate,*_ in records),name+' acquisition')
        drops = []
        for section,origin,stage,gate,percent,block,pos in records:
            node = entries[MISSIONS[origin]]
            drops.append(dict(section=section,origin=origin,stage=stage,gate=gate,percent=percent,block=block,pos=pos,
                              reward=name,rewardGame=game,quantity=1,
                              display='佩里塔 · '+node['details']['node']+' · '+node['zh'],
                              stageLabel=stage.removeprefix('Rotation ')+' 轮' if stage else '任务结算'))
        acquisition_rows += len(drops)
        rewards = opening_rows(db,name,stem,exports,recipes,terms)
        steps = [['兑换','到世界播种器绿洲找卡图拉斯特，用裂刃部落声望兑换。以该遗物当前的货单查集团等级。']]
        evidence = list(sources)
        rank = SHOP_RANKS.get(code)
        if rank is not None:
            steps[0][1] = f'卡图拉斯特货单实录标为裂刃部落 {rank} 级，每份 7,500 声望。'
            evidence.append(SHOP)
        elif code=='Axi F6':
            steps[0][1] = '卡图拉斯特货单实录显示每份 7,500 声望。购买前请在游戏内货单核对所需集团等级。'
            evidence.append(SHOP)
        if code in CORRECTIONS:
            path, tip = CORRECTIONS[code]
            require(sum(row['rewardGame']==path for row in rewards)==4,path)
            steps.append(['版本修正',tip])
            evidence.append(HOTFIX)
        register(key,dict(en=name,zh=zh['name'],game=game,type='遗物',source='ExportRelicArcane',
                          summary='佩里塔任务结算或卡图拉斯特兑换。先查取得遗物的任务，再看对应精炼档的开启奖励。',
                          reading=dict(sources=evidence,steps=steps,drops=[*drops,*rewards])),
                 [code,code+'遗物',zh['name'].removesuffix(' 遗物'),*[stem+grade for grade in REFINEMENTS]])
        for row in rewards:
            if row['stageLabel']==TIER['Intact']:
                owner_rewards[row['rewardGame']].append((key,zh['name'],row))
        for target in (guide, 'catulast', MISSIONS[drops[0]['origin']]):
            bridge(key,target)
            bridge(target,key)
        if code=='Lith V20':
            bridge(key,'meso-change')
    require(acquisition_rows==46,'Prime Legends mission source count changed')
    for key, name in FRAMES.items():
        card=entries[key]
        require(card['en']==name and card['type']=='战甲' and 'reading' not in card,name)
        main, = [(rid,recipe) for rid,recipe in recipes.items() if recipe['resultType']==card['game']
                 and not (recipe['codexSecret'] or recipe['secretIngredients'])]
        ingredients={row['ItemType'] for row in main[1]['ingredients']}
        blueprints=[main[0],*[rid for rid,recipe in recipes.items()
                              if recipe['resultType'] in ingredients and rid in owner_rewards]]
        require(len(blueprints)==4,name+' blueprint links')
        rows = []
        for blueprint in blueprints:
            relic, label, row = owner_rewards[blueprint][0]
            require(len(owner_rewards[blueprint])==1,blueprint+' Prime Legends relic')
            rows.append(dict(row,display=row['display']+' · '+label))
            bridge(key,relic)
            bridge(relic,key)
        card['reading']=dict(sources=sources,drops=rows,steps=[
            ['Prime 传奇的四张蓝图','下方列出这套战甲在 Prime 传奇计划中的四件奖励和完整档概率。点遗物可查看其它精炼档及遗物获取方式。'],
        ])
        bridge(guide,key)
        bridge(key,guide)
    for target in ('catulast','perita','cleaving-glaive','meso-change'):
        bridge(guide,target)
        bridge(target,guide)
