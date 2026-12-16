"""Build reviewed Tau Arcane cards from the pinned bilingual export."""
from atlas import digest, encode, paired
from wiki import data, require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/45-0-0'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/45-0-3'
CHIPFLIP_PSA = 'https://forums.warframe.com/topic/1538614/'
DE = 'https://www.warframe.com/droptables'

ROUTES = {
    'fornax': (
        '熔城钢铁之路赏金会额外给出四种新赋能中的一个。也可到长者锈园用熔城联盟声望兑换。',
        ('bounties', 'steel-tau'),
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


def cards(db):
    exported = {game: (en, zh) for game, en, zh in paired('ExportRelicArcane')}
    for note in data('tau-arcanes.json'):
        game = note['game']
        en, zh = exported[game]
        require((en['name'], zh['name']) == (note['en'], note['zh']), game)
        ranks = [row['levelStats'] for row in (en, zh)]
        require(len(ranks[0]) == len(ranks[1]) == 6 and
                digest(encode(ranks)) == note['sha256'], game + ' effect review')
        route, links, origins = ROUTES[note['region']]
        if origins:
            observed = {row[0] for row in db.execute(
                'select distinct origin from rewards where reward=?', (en['name'],))}
            require(observed == origins, game + ' acquisition review')
        steps = [*note['steps'], ['获取途径', route]]
        sources = [RELEASE] + ([DE] if origins else [])
        if note['notes']:
            sources.append(HOTFIX)
            links += ('tau-fixes',)
        if 'chipflip' in note['notes']:
            sources.append(CHIPFLIP_PSA)
        key = 'arcane-' + digest(game.encode())[:16]
        yield key, dict(
            en=en['name'], zh=zh['name'], game=game, source='ExportRelicArcane',
            type='赋能', variant=note['slot'], summary=note['summary'],
            reading=dict(sources=sources, steps=steps)), note['aliases'], links
