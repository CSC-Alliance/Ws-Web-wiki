"""Reviewed max-rank effects, independent of historical markup and module descriptions."""
import json
from atlas import digest
from wiki import data, require


# Immutable order of stats in the two locked exports. Never infer a stat from
# a percentage or a mod name, even when a patch note uses the wrong label.
LABELS = {
    'impact': ('<DT_IMPACT_COLOR>Impact', '<DT_IMPACT_COLOR>冲击伤害', '冲击伤害'),
    'puncture': ('<DT_PUNCTURE_COLOR>Puncture', '<DT_PUNCTURE_COLOR>穿刺伤害', '穿刺伤害'),
    'slash': ('<DT_SLASH_COLOR>Slash', '<DT_SLASH_COLOR>切割伤害', '切割伤害'),
    'base': ('Damage', '伤害', '伤害'),
    'melee': ('Melee Damage', '近战伤害', '近战伤害'),
    'status': ('Status Chance', '触发几率', '触发几率'),
    'duration': ('Status Duration', '触发时间', '触发时间'),
    'rate': ('Fire Rate', '射速', '射速'),
    'armor': ('Armor', '护甲', '护甲'),
    'energy': ('Energy Max', '最大能量', '最大能量'),
    'health': ('Health', '生命值', '生命值'),
    'shield': ('Shield Capacity', '护盾容量', '护盾容量'),
}
TAU = {
    'impact150': [('impact', 150)],
    'impactDamage': [('impact', 180), ('base', 60)],
    'impactMelee': [('impact', 180), ('melee', 60)],
    'impactStatus': [('impact', 120), ('status', 60)],
    'puncture150': [('puncture', 150)],
    'punctureStack': [('puncture', 180), ('stacks', 1)],
    'firePuncture': [('rate', 60), ('puncture', 90)],
    'punctureStatus': [('puncture', 120), ('status', 60)],
    'slashPuncture': [('slash', 90), ('puncture', 110)],
    'slash150': [('slash', 150)],
    'slashDuration': [('slash', 180), ('duration', 45)],
    'slashStatus': [('slash', 120), ('status', 60)],
    'meleeSlash': [('melee', 90), ('slash', 60)],
}
DEFENCE = {s: [(s, 100)] for s in ('armor', 'shield', 'health', 'energy')}
DEFENCE['companionArmor'] = [('armor', 250)]
# These localizations omit or change a condition. Pin both raw strings and
# use independent PC patch notes to disambiguate timings, multipliers and caps.
SPECIAL = {
    'spores': ('37-0-0', '85a19e3d4e0c75a831c6ba5e008b1e0f781824ebda4fb104090801198928c476',
               '孢子云停留 10 秒。接触孢子后，毒素伤害提高 100%，这项加成持续 15 秒。'),
    'maggot': ('37-0-0', 'b6ae6160a5b3d5f77fccb622075518fb6714fde6356fb1df2e8dac3bc2f9cf4d',
               '蛆虫爆炸时，除自身伤害外，还会造成相当于附着期间所吸收伤害 100% 的额外伤害。若宿主在蛆虫仍附着时死亡，伤害再乘以 1.4。'),
    'kavats': ('35-5-0', '596603bd2e7adf35da018cdc46dd71640a53de734b9def2dbb7cf3cc4bcc49e1',
               '「圣甲虫群」通常最多同时维持 3 只沙土库娃。装备「枯竭诅咒」后，上限增加 2 只，达到 5 只。'),
}


# Reviewed local text for cases in which a missing qualifier changes the effect.
# Keep the full two-language rank sequence pinned, including original order.
RANKS = {
    '/Lotus/Upgrades/Mods/PvPMods/Melee/MeleeAutoTargetBonus': (
        '53eadd581088e451050a7c38a5dace40b0ede34a9229f32fc1ea2fef37f20d80',
        [f'+{speed}% 攻击速度 · -{energy}% 能量恢复率' for speed, energy in
         [(5, 12.5), (10, 25), (15, 37.5), (20, 50)]]),
    # DE's paired public-export text understates critical damage; the Wiki's
    # rank table and DE's 31.1 announcement agree at max rank. Fail closed if
    # either export changes; this override is for the local reader only.
    '/Lotus/Powersuits/Frost/FrostPassiveAugmentCard': (
        '22b62e2a899d3f8ae4b8ac9d444e1585db32c6a34c9a1781d60ca48456279b99',
        [f'被动强化：Frost 攻击被冻住的敌人时获得 +{bonus}% 暴击几率和 +{bonus}% 暴击伤害。'
         for bonus in (130, 150, 175, 200)]),
    '/Lotus/Upgrades/Mods/Warframe/Beginner/AvatarTimeLimitIncreaseModBeginner': (
        '15ae2b6b53668006f7593db7756c9bbae6898affb3dc8418672dc0804ab5dca5',
        [f'入侵时间延长 {seconds} 秒。' for seconds in (0.5, 1, 1.5, 2)]),
    '/Lotus/Types/Friendly/Pets/CreaturePets/CreaturePrecepts/InfestedPredatorBuffSporesPrecept': (
        'a4ada2d0524dea8a74b24e27d7291c69d762449e786937ac09845bc2719fbcfc',
        [f'孢子云存在 10 秒。接触后毒素伤害提高 {bonus}%，持续 15 秒。'
         for bonus in (25, 50, 75, 100)]),
    '/Lotus/Types/Friendly/Pets/CreaturePets/CreaturePrecepts/InfestedPredatorMaggotSummonerPrecept': (
        'e766baf43eb09d7a79c8d424b85ecf00045b8e2776d02fb0e76dfd9a0e15b1fe',
        [f'每 {delay} 秒吐出一条蛆虫，附着于最近的敌人，吸引 {reach} 米内的火力。'
         f'蛆虫死亡后在 {radius} 米内爆炸，附加相当于所吸收伤害 {bonus}% 的病毒伤害。'
         '若宿主在附着期间死亡，伤害再提高 40%。'
         for delay, reach, radius, bonus in [(30, 10, 2.5, 25), (25, 20, 5, 50), (20, 30, 7.5, 75), (15, 40, 10, 100)]]),
    '/Lotus/Powersuits/Sandman/SandmanBlastAugmentCard': (
        'be99c6aede97e1322e36773d2647f56e141b6afe9ed67b98e44154c2e409a098',
        [f'以处决击杀致盲的敌人时，有 {chance}% 几率召唤一只传播「圣甲虫群」的沙土库娃。'
         '沙土库娃的数量上限增加 2 只。' for chance in (35, 50, 70, 100)]),
    '/Lotus/Powersuits/Tengu/TenguDisablePassiveMod': (
        '333749c5f383b027959bca90cb32518c0c5033b3eda479391315fb18f0009915',
        [f'取消 Zephyr 在空中受到的低重力效果。技能强度提高 {bonus}%。'
         for bonus in (3, 5, 8, 10, 13, 15)]),
    '/Lotus/Upgrades/Mods/Antiques/Ghostwalk': (
        '90a9b571bb46019c70b58f8b4e9587bb9c0e5d6f439ac76f5a9099577ba2ac19',
        [f'虚空模式效率提高 {efficiency}%。每装备一张 Naramon 学派 Mod，虚空模式下的移动速度提高 5%。'
         for efficiency in (5, 10, 15, 20, 25, 30)]),
    '/Lotus/Types/Friendly/Pets/MoaPets/MoaPetPrecept/MoaChargePrecept': (
        'f08eb48d90e667349c0dfe0254ead3f138647ed790b9537aa9f98a03428535ae',
        [f'过载护盾增加 {shield}。跃向 {reach} 米内的一名敌人，造成 {impact} 点冲击伤害，'
         f'击倒 {radius} 米内的其他敌人并重置过载护盾。'
         for shield, reach, impact, radius in [(500, 5, 5, 2.5), (1000, 6, 10, 3), (1500, 7, 15, 3.5),
                                               (2000, 8, 20, 4), (2500, 9, 25, 4.5), (3000, 10, 30, 5)]]),
}

RANK_EVIDENCE = {
    '/Lotus/Upgrades/Mods/PvPMods/Melee/MeleeAutoTargetBonus': {
        'note': '等级数值参考英文 Wiki 历史表；0–2 级能量恢复率与游戏导出不同，尚未实机复测。',
        'links': [
            ['英文 Wiki · 固定修订', 'https://wiki.warframe.com/w/Martial_Fury?oldid=2587865#Stats'],
        ],
    },
    '/Lotus/Powersuits/Frost/FrostPassiveAugmentCard': {
        'note': '等级数值参考英文 Wiki 历史表；满级与 DE 31.1 公告一致。',
        'links': [
            ['英文 Wiki · 固定修订', 'https://wiki.warframe.com/w/Biting_Frost?oldid=2729803#Stats'],
            ['DE 31.1 公告', 'https://www.warframe.com/en/news/update-311-echoes-of-war'],
        ],
    },
}


def reviewed_ranks(game, en, zh):
    sha, values = RANKS[game]
    snapshot = json.dumps([en, zh], ensure_ascii=False, separators=(',', ':')).encode()
    require(len(en) == len(zh) == len(values) and digest(snapshot) == sha, 'review ranks ' + game)
    return values


def effect(key, amount):
    if key == 'stacks':
        return (f'Increase max stacks of <DT_PUNCTURE_COLOR>Puncture Status by +{amount}',
                f'<DT_PUNCTURE_COLOR>穿刺异常状态的最高叠加层数增加 +{amount}',
                f'穿刺异常状态的叠加上限增加 {amount} 层')
    en, zh, label = LABELS[key]
    return f'+{amount}% {en}', f'+{amount}% {zh}', f'{label}提高 {amount}%'


def tip(game, rule, en, zh, patches):
    name, label, owner, rank, kind = rule
    for record, expected in ((en, name), (zh, label)):
        require(record['uniqueName'] == game and record['name'] == expected and not record.get('codexSecret')
                and record['fusionLimit'] == rank and len(record['levelStats']) == rank + 1, name)
    require(zh['compatName'] == owner, name)
    stats = [item['levelStats'][rank]['stats'] for item in (en, zh)]
    if kind in SPECIAL:
        version, sha, text = SPECIAL[kind]
        require(digest(json.dumps(stats, ensure_ascii=False, separators=(',', ':')).encode()) == sha, name)
    else:
        version, effects = ('45-0-0', TAU[kind]) if kind in TAU else ('34-0-0', DEFENCE[kind])
        fields = [effect(key, amount) for key, amount in effects]
        require(stats == [[f[i] for f in fields] for i in (0, 1)], name)
        text = '，'.join(f[2] for f in fields) + '。'
        if kind == 'punctureStack':
            text += '更新公告将这项伤害写成了冲击。这里采用中英文游戏导出一致标注的穿刺。'
    url = patches['notes'][version]['url']
    require(url == 'https://www.warframe.com/en/patch-notes/pc/' + version, name)
    return dict(title=f'{owner} · 满级效果（{rank} 级）', text=text, url=url)


def export_tip(game, rule, en, zh):
    name, label, owner_en, owner, rank, text, fingerprint = rule
    for row, expected, compat in ((en, name, owner_en), (zh, label, owner)):
        require(row['uniqueName'] == game and row['name'] == expected and row['compatName'] == compat
                and not row.get('codexSecret') and row['fusionLimit'] == rank
                and len(row['levelStats']) == rank + 1, game)
    stats = [row['levelStats'][rank]['stats'] for row in (en, zh)]
    # Lock the reviewed wording together with its subject and both ordered source fields.
    bundle = [game, *rule[:-1], stats]
    require(digest(json.dumps(bundle, ensure_ascii=False, separators=(',', ':')).encode()) == fingerprint,
            'review effect ' + game)
    url = data('sources.lock.json')['ExportUpgrades_en.json']['url']
    require(url.startswith('https://content.warframe.com/PublicExport/Manifest/ExportUpgrades_en.json!'), game)
    subtitle = f'满级效果（{rank} 级）' if rank else '固定效果'
    return dict(title=f'{owner} · {subtitle}', text=text, url=url)


def annotate(book, exports):
    plans = data('mod-notes.json')
    direct = data('mod-effects.json')
    require(not plans.keys() & direct.keys(), 'duplicate mod note')
    matches = {}
    for entry in book['entries'].values():
        key = entry.get('game')
        if key in plans or key in direct:
            require(entry.get('source') == 'ExportUpgrades' and key not in matches and 'tip' not in entry, key)
            matches[key] = entry
    require(matches.keys() == plans.keys() | direct.keys(), 'missing mod note card')
    for key, card in matches.items():
        rule = direct[key] if key in direct else plans[key]
        rank = rule[4] if key in direct else rule[3]
        require([card['en'], card['zh']] == rule[:2] and card['attributes']['maxRank'] == rank, key)
        if key in direct:
            card['tip'] = export_tip(key, rule, *exports[key])
        else:
            card['tip'] = tip(key, rule, *exports[key], book['patches'])
