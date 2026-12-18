"""Build reviewed Arcane cards from the pinned bilingual export."""
from atlas import digest, encode, paired
from wiki import data, require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/45-0-0'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/45-0-3'
HOTFIX4 = 'https://www.warframe.com/en/patch-notes/pc/45-0-4'
HOTFIX5 = 'https://www.warframe.com/en/patch-notes/pc/45-0-5'
CHIPFLIP_PSA = 'https://forums.warframe.com/topic/1538614/'
DE = 'https://www.warframe.com/droptables'
HELAMEK_PANEL = 'https://www.youtube.com/watch?v=KymEjZkfEzA&t=56s'
VENDORS = 'https://wiki.warframe.com/w/Module:Vendors/data'
PLAGUE_STAR = 'https://www.warframe.com/zh-hans/news/2026-zh-hans-9'
STANDING_SHOPS = {
    'The Quills': ('希图斯的夜羽商人 Onkko', '夜羽'),
    'Vox Solaris': ('福尔图娜的 Little Duck', '索拉里斯之声'),
    'Hok': ('希图斯的 Hok', 'Ostron'),
    'Rude Zuud': ('福尔图娜的 Rude Zuud', '索拉里斯联盟'),
}
VENDOR_SLOTS = {'Amp': '增幅器', 'Operator': '指挥官', 'Kitgun': '组合枪', 'Zaw': 'Zaw'}
HOKRA = {'Zef': 'A', 'Sten': 'B', 'Skoth': 'C', 'Ruuv': 'D', 'Vekk': 'E'}
HOKRA_AGENT = '/Lotus/Types/Enemies/TauFornax/Sentients/TscEsoptrolyst/TscEsoptrolystAgent'
HOKRA_ORIGINS = {f'Hokra-{name} (Level 0 - 100)': HOKRA_AGENT + suffix
                 for name, suffix in HOKRA.items()}

ROUTES = {
    'fornax': (
        '每次完成熔城钢铁之路赏金，固定额外获得 1 个钢铁精华，以及赋能·转化、近战·灾祸、次要·英勇、霰弹·逆转中的一种。',
        ('bounties', 'steel-tau', 'helamek'),
        set(),
    ),
    'perita': (
        '可在玄武岩护送车队、珊瑚石收割、卵石沙暴生存的 A、B、C 池及石榴石刺杀获得。卡图拉斯特也提供声望兑换。',
        ('convoy', 'harvest', 'sandstorm', 'garnet'),
        {'Perita/Basalt (Convoy)', 'Perita/Coral  (Defense)',
         'Perita/Ooid (Survival)', 'Perita/Garnet (Assassination)'},
    ),
    'hokra': (
        '在熔城或佩里塔的钢铁之路任务中，击败前来追捕的任一霍克拉兄弟。下表概率按实际击败一次计算。',
        ('steel-tau', 'hokra-brothers'),
        HOKRA_ORIGINS.keys(),
    ),
}


def validated(note, exported):
    game = note['game']
    en, zh = exported[game]
    require((en['name'], zh['name']) == (note['en'], note['zh']), game)
    ranks = [row['levelStats'] for row in (en, zh)]
    rank_count = note.get('ranks', 6)
    require(rank_count in (4, 6) and len(ranks[0]) == len(ranks[1]) == rank_count and
            digest(encode(ranks)) == note['sha256'], game + ' effect review')
    revive_en = any('+1 Arcane Revive' in stat for stat in ranks[0][-1]['stats'])
    revive_zh = any('赋能复活次数 +1' in stat for stat in ranks[1][-1]['stats'])
    require(revive_en == revive_zh, game + ' revival review')
    return game, revive_en


def entry(note, game, revive, sources, steps):
    if revive:
        steps.append(['满级附带效果', '赋能复活次数 +1。'])
    if note['slot'] in ('主要武器', '次要武器'):
        slot = '上' if note['slot']=='主要武器' else '下'
        steps.append(['曲翼枪械',f'安装曲翼枪械赋能槽连接器后，可将此赋能装入曲翼枪械的{slot}槽。'])
        sources=[*sources,'https://www.warframe.com/en/patch-notes/pc/40-0-0']
    return 'arcane-' + digest(game.encode())[:16], dict(
        en=note['en'], zh=note['zh'], game=game, source='ExportRelicArcane',
        type='赋能', variant=note['slot'], summary=note['summary'],
        reading=dict(sources=sources, steps=steps))


def chipflip_ranks(note, reading, exported):
    facts = note['rankEvidence']
    version, thresholds = facts['version'], facts['pellets']
    bonus, duration = facts['percent'], facts['seconds']
    require(version == '45.0.4' and len(thresholds) == 6 and thresholds[-1] == 3
            and all(type(n) is int and n > 0 for n in thresholds)
            and thresholds == sorted(set(thresholds), reverse=True)
            and (bonus, duration) == (150, 5), note['game'] + ' rank review')
    en, zh = (facts['exports'][language] for language in ('en', 'zh'))
    lock=data('sources.lock.json')
    for language, spec, record in (('en', en, exported[note['game']][0]),
                                   ('zh', zh, exported[note['game']][1])):
        pinned=lock['ExportRelicArcane_'+language+'.json']
        require(spec['url']==pinned['url'] and spec['sha256']==pinned['sha256']
                and digest(encode(record['levelStats']))==spec['levelStatsSha256'],
                note['game'] + ' rank source')
    reading['effectRanks'] = dict(version=version, levels=[
        dict(rank=rank, weakPoint=dict(pellets=pellets, criticalChancePercent=bonus, seconds=duration),
             nonWeakPoint=dict(pellets=pellets, criticalDamagePercent=bonus, seconds=duration))
        for rank,pellets in enumerate(thresholds)
    ], source=en['url'], maxRankSource=HOTFIX4)
    reading['sources'].extend((en['url'], zh['url']))
    per_rank = '、'.join(f'{rank} 级 {pellets} 颗' for rank,pellets in enumerate(thresholds))
    reading['steps'].insert(1, ['各等级触发门槛', per_rank+'。两项效果在同等级所需弹丸数相同。'])
    reading['steps'].append(['双语资料核对', '当前锁定的国际服简中与英文导出均列出这两项暴击效果；不同等级所需命中弹丸数一致。'])


def vendor_route(note, vendors, definitions):
    name = note['en']
    binding = note['offer']
    merchant = binding['vendor']
    item = definitions[name]
    require(item['InternalName'] == note['game'] and item['MaxRank'] + 1 == note['ranks']
            and VENDOR_SLOTS[item['Type']] == note['slot'], name + ' vendor identity')
    shop = vendors[merchant]
    offers = [row for row in shop['Offerings']
              if isinstance(row, dict) and row.get('1') == name and row.get('2') == 'Arcane']
    require(len(offers) == 1, name + ' unique vendor offer')
    offer = offers[0]
    rank = offer['Prereq']
    require(offer['4'] == 1 and str(rank) in shop['Ranks']
            and not offer.get('Timer') and
            digest(encode([shop['Currency'], shop['Ranks'][str(rank)], offer])) == binding['sha256'],
            name + ' vendor price and rank')
    if merchant == 'Operational Supply':
        require(set(shop['Currency']) == {'Standing', 'Credits'}
                and set(offer['3']) == {'Standing', 'Credits'} and PLAGUE_STAR in note['sources'],
                name + ' event offer')
        standing, credits = offer['3']['Standing'], offer['3']['Credits']
        return ['历史活动',
                f'2026 年《行动代号：瘟疫之星》期间可向希图斯的娜卡兑换。'
                f'行动补给 {rank} 级后，每份 {standing:,} 行动补给声望与 {credits:,} 现金。'
                '该期活动已于 2026 年 9 月 23 日结束。']
    require(shop['Currency'] == 'Standing' and type(offer['3']) is int, name + ' standing offer')
    location, faction = STANDING_SHOPS[merchant]
    return ['声望兑换', f'在{location}处兑换。{faction}等级须达到 {rank} 级，每份 {offer["3"]:,} 声望。']


def hokra_guide(db, entries, register, bridge, arcanes, zh_update):
    enemies = {}
    for origin, game in HOKRA_ORIGINS.items():
        key = 'unit-' + digest(game.encode())[:16]
        card = entries[key]
        require(card['en'] == origin.removesuffix(' (Level 0 - 100)')
                and game in card['details']['alias'], origin)
        card['tip'] = dict(title='Tau 钢铁之路追捕者', url=RELEASE,
            text='在熔城和佩里塔的钢铁之路追捕玩家。击败后可得 2 个钢铁精华及 1 款赋能。')
        enemies[origin] = card
    names = {row['en']: (key, row) for key, row, _, links in arcanes if 'hokra-brothers' in links}
    require(len(names) == 5, 'Hokra pool membership')
    by_name = {name: [] for name in names}
    for origin, enemy in enemies.items():
        pool = db.execute(
            "select section,stage,gate,reward,percent,block,pos from rewards "
            "where origin=? and section='Mod Drops by Source' order by block,pos", (origin,)).fetchall()
        essence = db.execute(
            "select section,stage,gate,reward,percent from rewards "
            "where origin=? and section='Resource Drops by Source'", (enemy['en'],)).fetchall()
        require(len(essence) == 1 and essence[0] == (
            'Resource Drops by Source', '', 'Resource Drop Chance: 100.00%', 'Steel Essence', '100.00'), origin)
        require(len(pool) == len(names) and {r[3] for r in pool} == names.keys()
                and {r[1:3] for r in pool} == {('', 'Mod Drop Chance: 100.00%')}
                and {r[4] for r in pool} == {'20.00'} and len({r[5] for r in pool}) == 1, origin)
        for section, stage, gate, reward, percent, block, pos in pool:
            by_name[reward].append(dict(section=section, origin=origin, stage=stage, gate=gate,
                reward=reward, rewardGame=names[reward][1]['game'], percent=percent,
                display=enemy['zh'], block=block, pos=pos))
    guide = 'hokra-brothers'
    sources = [RELEASE, zh_update, DE]
    register(guide, dict(en='Hokra Brothers', zh='霍克拉兄弟', type='敌人',
        summary='在熔城和佩里塔的钢铁之路任务中追捕玩家。击败任一兄弟可得 2 个钢铁精华和 1 款赋能。',
        reading=dict(sources=sources, steps=[
            ['出现条件','切换至 Tau 钢铁之路后进入任务。霍克拉兄弟在 Tau 担任追捕者，对应始源星系的追随者。'],
            ['单次击杀奖励','五位兄弟共用同一奖励池。击败任一兄弟必得一款赋能，单次击杀获得指定赋能的概率为 20%。点开下方赋能可查看五条原表记录。'],
            ['钢铁赏金奖励','完成熔城钢铁赏金会额外给 1 个钢铁精华，并从赏金专属的四款赋能中抽取一款。'],
        ])), ['霍克拉兄弟掉落','Tau追随者','Tau钢铁之路刷赋能','Hokra drops'])
    for name, (key, row) in names.items():
        reading = row['reading']
        reading['drops'] = by_name[name]
        reading['sources'] = list(dict.fromkeys([*reading['sources'], zh_update]))
        bridge(guide,key)
    for target in ('steel-tau', 'fornax', 'perita', *(e['id'] for e in enemies.values())):
        bridge(guide,target)
        bridge(target,guide)


def cards(db, load):
    exported = {game: (en, zh) for game, en, zh in paired('ExportRelicArcane')}
    for note in data('tau-arcanes.json'):
        game, revive = validated(note, exported)
        route, links, origins = ROUTES[note['region']]
        if origins:
            observed = {row[0] for row in db.execute(
                'select distinct origin from rewards where reward=?', (note['en'],))}
            require(observed == origins, game + ' acquisition review')
        steps = [*note['steps'], ['获取途径', route]]
        sources = [RELEASE] + ([DE] if origins else [])
        if note['region']=='fornax':
            steps.append(['声望兑换','在熔城的长者锈园找 Helamek，用熔城联盟声望兑换。'])
            sources.append(HELAMEK_PANEL)
        if note['notes']:
            sources.append(HOTFIX)
            links += ('tau-fixes',)
        if 'chipflip' in note['notes']:
            sources.extend([CHIPFLIP_PSA,HOTFIX4])
            links += ('tau-hotfix-45-0-4',)
        key, row = entry(note, game, revive, sources, steps)
        if 'chipflip' in note['notes']:
            chipflip_ranks(note, row['reading'], exported)
        yield key, row, note['aliases'], links
    for note in data('reviewed-arcanes.json'):
        game, revive = validated(note, exported)
        rows = db.execute(
            'select section,origin,stage,gate,percent,block,pos from rewards '
            'where reward=? order by section,block,pos', (note['en'],)).fetchall()
        require(rows and digest(encode(rows)) == note['dropsSha256'], game + ' acquisition review')
        key, row = entry(note, game, revive, note['sources'], list(note['steps']))
        yield key, row, note['aliases'], note['links']
    vendors = load('Vendors-data')['Vendors']
    definitions = load('Arcane-data')['Arcanes']
    for note in data('vendor-arcanes.json'):
        game, revive = validated(note, exported)
        require(not db.execute('select 1 from rewards where reward=? limit 1', (note['en'],)).fetchone(),
                game + ' new drop route needs review')
        route = vendor_route(note, vendors, definitions)
        key, row = entry(note, game, revive, [*note['sources'], VENDORS], [route, *note['steps']])
        yield key, row, note['aliases'], note['links']
