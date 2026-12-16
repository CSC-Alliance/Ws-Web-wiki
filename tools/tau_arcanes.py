"""Build reviewed Arcane cards from the pinned bilingual export."""
from atlas import digest, encode, paired
from wiki import data, require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/45-0-0'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/45-0-3'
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
        '在 Tau 钢铁之路任务中遭遇霍克拉兄弟并击败他们时，有机会获得。敌人的掉落记录不能用来估算每场任务的出场率。',
        ('steel-tau',),
        {f'Hokra-{name} (Level 0 - 100)' for name in ('Ruuv', 'Skoth', 'Sten', 'Vekk', 'Zef')},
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
            sources.append(CHIPFLIP_PSA)
        key, row = entry(note, game, revive, sources, steps)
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
