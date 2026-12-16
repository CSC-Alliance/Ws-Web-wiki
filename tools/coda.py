"""Bind Eleanor's Coda weapon offers to the current bilingual game identities."""
from atlas import digest, paired
from wiki import require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/38-5-0'
ZH = 'https://forums.warframe.com/topic/1443074/'
EXTRA = 'https://www.warframe.com/en/patch-notes/pc/38-5-7'
QUICK_FIX = 'https://www.warframe.com/en/patch-notes/pc/38-5-2'
CODA_WIKI = 'https://wiki.warframe.com/w/Technocyte_Coda'
QUICK = '3e82150f31dde168'
QUICK_NOTE = '装备快速修正并成功对二重对决使用正确杀毒 Mod 后，有 10% 几率额外掉落 1 个活体心肌细胞。'
BUBONICO = 'https://www.warframe.com/en/patch-notes/pc/42-0-0'
MATERIAL = '/Lotus/Types/Items/MiscItems/CodaWeaponBucks'
BATCHES = {
    'A': {
        'fc6b5e3e63fc312b': 'Coda Catabolyst',
        'eda9bfa56a2b5ad9': 'Coda Hema',
        'd83db3cb183f7501': 'Coda Motovore',
        'f96b19fd2740911d': 'Coda Mire',
        '9603c6b1e9dceb92': 'Coda Pox',
        'b0976a87f9bc2bf4': 'Coda Sporothrix',
        '5efb171272f07f36': 'Dual Coda Torxica',
    },
    'B': {
        '90c0e7071815e691': 'Coda Bassocyst',
        '354ba9ee4a7e5ca8': 'Coda Bubonico',
        '171c39f067001c0f': 'Coda Caustacyst',
        '73fbceca3a807e38': 'Coda Hirudo',
        '44d3400c0d5b24d9': 'Coda Pathocyst',
        '72028210ad92a706': 'Coda Synapse',
        '674ee708287b319e': 'Coda Tysis',
    },
}
ANTIVIRUS = {
    'Byteryte': '7c446a8a01e61ee9',
    'Worm Away': '6fb03533c9dc5500',
    'Trojan Tracker': 'c04fa917d3ca088a',
    'Keep-Clean': '05f8d296e153f851',
    'Drive-Duster': '0d1b0aefa5d95712',
    'Soft Safe': '48a35b46266a201c',
    'Anti-V': 'e131427a799dc1cf',
    'Computer Cop': '0e473c973912f770',
}
BOUNTY_SECTION = 'Hex Bounty Rewards'
BOUNTY_ORIGIN = 'Level  115 - 120 WF1999 Bounty'
DROP_TABLE = 'https://www.warframe.com/droptables'
COST = 10
MASTERY = 17
PURCHASE = f'到霍瓦尼亚中央商场找埃莉诺，花 {COST} 个活体心肌细胞兑换，需精通段位 {MASTERY}。'
ROTATION = '商店常规每 4 天在北京时间 08:00 切换批次。每轮每种武器限购一把，效价加成随轮换重新生成。以游戏面板显示的当前货单为准。'
RANKING = '每次使用 Forma 将等级上限提高 2 级，最多提高 5 次，升至 40 级。'


def add_antivirus_bounty(db, entries, register, bridge, adversary):
    key = 'coda-antivirus-bounty'
    rows = list(db.execute(
        'select stage,reward,percent,block,pos from rewards where section=? and origin=? order by block,pos',
        (BOUNTY_SECTION,BOUNTY_ORIGIN)))
    require(len(rows) == len(ANTIVIRUS) and
            {(stage,reward,rate) for stage,reward,rate,_,_ in rows} ==
            {('Final stage',reward,'12.50') for reward in ANTIVIRUS} and
            len({block for _,_,_,block,_ in rows}) == 1, 'Antivirus final-stage reward pool')
    drops = []
    for stage,reward,rate,block,pos in rows:
        mod_id = ANTIVIRUS[reward]
        card = entries[mod_id]
        require(card['en'].casefold() == reward.casefold() and 'reading' not in card, mod_id)
        drop = dict(origin=BOUNTY_ORIGIN,section=BOUNTY_SECTION,stage=stage,reward=reward,percent=rate,
                    block=block,pos=pos,display=card['zh'])
        drops.append(drop)
        card['reading'] = dict(sources=[RELEASE,ZH,DROP_TABLE],steps=[
            ['赏金获取','到霍瓦尼亚中央商场的赏金看板接取防病毒科腐者赏金。以下概率对应杀毒 Mod 奖池的最终阶段。'],
            ['用途','用于在二重对决时给科技细胞终幕者查杀。对上正确的杀毒 Mod 即可，槽位顺序不限。'],
        ],drops=[dict(drop,display='防病毒科腐者赏金 · 最终阶段')])
    register(key,dict(en='Antivirus Bounty',zh='防病毒科腐者赏金',type='任务',
        summary='霍瓦尼亚赏金看板的专门赏金。最终阶段的杀毒 Mod 奖池共 8 张，每张 12.50%。',
        reading=dict(sources=[RELEASE,ZH,DROP_TABLE],drops=drops,steps=[
            ['接取地点','在霍瓦尼亚中央商场车库的赏金看板选择专门的防病毒科腐者赏金。'],
            ['如何看掉落','DE 在六人组赏金表的 115–120 级、最终阶段列出这八张杀毒 Mod。歼灭完成和储藏箱在原表另列奖池，以下概率只用于赏金最终阶段。'],
        ])),['杀毒 Mod 获取','科腐者防病毒赏金','Techrot Antivirus Bounty'])
    bridge(key,adversary)
    bridge(adversary,key)
    for mod_id in ANTIVIRUS.values():
        bridge(key,mod_id)
        bridge(mod_id,key)


def extend(db, entries, load, register, bridge):
    adversary, shop, resource = 'technocyte-coda', 'coda-weapons', digest(MATERIAL.encode())[:16]
    weapons = BATCHES['A'] | BATCHES['B']
    require(len(weapons) == sum(map(len, BATCHES.values())), 'Coda weapon rotation overlap')
    expected_games = {entries[key]['game']:key for key in weapons}
    verified = {game:(en,zh) for game,en,zh in paired('ExportWeapons') if game in expected_games}
    require(verified.keys() == expected_games.keys(), 'Coda public weapon IDs')
    for game,key in expected_games.items():
        en,zh = verified[game]
        card = entries[key]
        require((en['name'], zh['name']) == (weapons[key],card['zh']) and card['en'] == weapons[key]
                and en['masteryReq'] == zh['masteryReq'] == MASTERY and not en.get('codexSecret')
                and not zh.get('codexSecret') and 'reading' not in card, key)

    vendor = load('Vendors-data')['Vendors']['Eleanor']
    offered = [row for row in vendor['Offerings'] if isinstance(row,dict) and row.get('2') == 'Weapon']
    require(len(offered) == len(weapons) and {row['1'] for row in offered} == set(weapons.values())
            and all(row['3'] == {'Live Heartcell':COST} and row['4'] == 1 for row in offered), 'Eleanor offers')
    (en,zh), = [(en['name'],zh['name']) for game,en,zh in paired('ExportResources')
                if game == MATERIAL and not en.get('codexSecret') and not zh.get('codexSecret')]
    require((en,zh) == ('Live Heartcell','活体心肌细胞'), MATERIAL)
    sources = [RELEASE,ZH]
    register(adversary,dict(en='Technocyte Coda',zh='科技细胞终幕者',type='机制',
        summary='先完成《六人组》，在霍瓦尼亚激活终幕者。查杀进度达到 100% 后，到地球比邻星域打最终对决。',
        reading=dict(sources=[*sources,CODA_WIKI,EXTRA],steps=[
            ['激活条件','同一时间只能有一名活跃对手。没有赤毒玄骸或帕尔沃斯的姐妹等活跃对手时，可在霍瓦尼亚的歼灭、地狱净化或传承种收割击败科腐者，取得磁带并在标记终端上传。'],
            ['查杀进度','清理受感染的节点，每次可增加 5% 查杀进度，最多到 95%。要到 100%，还要在二重对决中用正确的杀毒 Mod 注入。只需装中一张正确的杀毒 Mod，槽位顺序不限。效价 Mod 可加速查杀。'],
            ['杀毒 Mod','可从霍瓦尼亚赏金面板的防病毒科腐者赏金取得。该赏金由独立入口发放，不计六人组成员好感度。'],
            ['最终对决','查杀达到 100% 后，打开航道星舰导航，在地球比邻星域进入终幕者对决。选择消灭可领取基础活体心肌细胞，再到埃莉诺处兑换武器。'],
        ])),['终幕者怎么打','科腐者终幕者','Technocyte Coda Showdown'])
    add_antivirus_bounty(db,entries,register,bridge,adversary)

    steps = [['轮换规则',ROTATION]]
    for batch,group in BATCHES.items():
        steps.append([f'{batch} 批 · {len(group)} 把','、'.join(entries[key]['zh'] for key in group)+'。'])
    steps.append(['超限升级',RANKING])
    register(shop,dict(en='Coda Weapons',zh='终幕武器',type='指南',
        summary=(f'到霍瓦尼亚中央商场找埃莉诺，每把 {COST} 个活体心肌细胞，需精通段位 {MASTERY}。'
                 f'A 批 {len(BATCHES["A"])} 把，B 批 {len(BATCHES["B"])} 把。'),
        reading=dict(sources=[*sources,BUBONICO],steps=steps)),
        ['埃莉诺','Eleanor','Eleanor Nightingale','终幕武器兑换','埃莉诺终幕武器','Coda Weapon Rotation'])

    register(resource,dict(en=en,zh=zh,game=MATERIAL,source='ExportResources',type='材料',
        summary='消灭自己的科技细胞终幕者，基础奖励为 10–15 个活体心肌细胞。可在埃莉诺处兑换终幕武器。',
        reading=dict(sources=[*sources,QUICK_FIX,EXTRA],steps=[
            ['基础奖励','最终对决选择消灭自己的终幕者，可获 10–15 个。感化自己的终幕者没有这份基础奖励。'],
            ['联机额外奖励','每击败一名队友的科技细胞终幕者可额外获得 1 个。四人各自击败自己的终幕者时，每人至多从三位队友处额外获得 3 个。感化或消灭自己的终幕者均可领取这份联机奖励。'],
            ['快速修正',QUICK_NOTE],
            ['使用',PURCHASE],
        ])),[MATERIAL,'Live Heartcells','活体心肌细胞怎么刷'])
    quick = entries[QUICK]
    require(quick['en'] == 'Quick Correct' and 'reading' not in quick, QUICK)
    quick['reading'] = dict(sources=[*sources,QUICK_FIX],steps=[['额外奖励',QUICK_NOTE]])
    bridge(QUICK,resource)
    bridge(resource,QUICK)

    for batch,group in BATCHES.items():
        for key in group:
            card = entries[key]
            card['reading'] = dict(steps=[
                ['从哪兑换',f'{PURCHASE} 这把武器属于 {batch} 批。'],
                ['轮换',ROTATION],
                ['超限升级',RANKING],
            ],sources=[*sources,BUBONICO] if key == '354ba9ee4a7e5ca8' else sources)
            bridge(key,shop)
            bridge(key,resource)
            bridge(shop,key)
    for first,second in [(adversary,resource),(adversary,shop),(shop,resource)]:
        bridge(first,second)
        bridge(second,first)
