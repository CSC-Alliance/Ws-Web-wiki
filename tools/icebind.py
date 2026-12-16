"""Keep the Icebind completion reward distinct from either chest's rolls."""
import re
from collections import Counter

from atlas import digest, paired
from stage_defense import reward_rows
from wiki import data, require

UPDATE = 'https://www.warframe.com/en/patch-notes/pc/44-1-0'
ZH = 'https://forums.warframe.com/topic/1527306-%E3%80%8Anarin-%E7%9A%84%E5%86%B0%E5%88%83%E3%80%8B%EF%BC%9A%E5%86%B0%E5%B0%81%E7%BE%81%E7%BB%8A%EF%BC%9A%E6%9B%B4%E6%96%B0-4410/'
HOTFIX = 'https://www.warframe.com/en/patch-notes/pc/44-1-1'
COMPENSATION = 'https://www.warframe.com/en/patch-notes/pc/44-1-3'
DE = 'https://www.warframe.com/droptables'
WIKI = 'https://wiki.warframe.com/w/The_Icebind#Rewards'
SECTION = 'Dynamic Location Rewards'
GAME = '/Lotus/Types/Items/MiscItems/RivenSplicer'
TRANSMUTER = '/Lotus/Types/Gameplay/Eidolon/Resources/SentientSecretItem'
LABELS = {
    'Riven Transmuter': '裂罅转换器',
    'Veiled Riven Cipher': '裂罅破解器',
    'Omni Forma': '全能 Forma',
    'Forma Bundle': 'Forma 组合包',
    'Forma': 'Forma',
    'Melee Riven Mod': '近战裂罅 Mod',
    'Pistol Riven Mod': '手枪裂罅 Mod',
    'Rifle Riven Mod': '步枪裂罅 Mod',
    'Shotgun Riven Mod': '霰弹枪裂罅 Mod',
    'Archgun Riven Mod': '曲翼枪械裂罅 Mod',
    'Companion Weapon Riven Mod': '同伴武器裂罅 Mod',
    'Azure Archon Shard': '蔚蓝执刑官源力石',
    'Crimson Archon Shard': '深红执刑官源力石',
    'Amber Archon Shard': '琥珀执刑官源力石',
    '3 Day Affinity Booster': '3 天经验值加成',
    '3 Day Resource Drop Chance Booster': '3 天资源掉落几率加成',
    '3 Day Resource Booster': '3 天资源数量加成',
    '3 Day Credit Booster': '3 天现金加成',
}
UNITS = {'Kuva': '赤毒', 'Vosfor': '荧尘'}
COMMON = ['原表 A／B 栏', '每开一个对应宝箱，A 栏是额外奖励，B 栏是赤毒。下方保留 DE 的分栏和单行概率；无需在任务里打到 A 轮或 B 轮。']


def extend(db, entries, load, register, bridge):
    mission, crested, frozen = 'icebind', 'icebind-crested-chest', 'icebind-frozen-chest'
    splicer = digest(GAME.encode())[:16]
    resources = {key: (x, y) for key, x, y in paired('ExportResources') if key in (GAME, TRANSMUTER)}
    en, zh = resources[GAME]
    require((en['name'], zh['name']) == ('Riven Splicer', '裂罅熔接器') and
            not (en['codexSecret'] or zh['codexSecret']) and
            'The Icebind on Yuvan Peak' in en['description'] and
            '青春峰顶的冰封羁绊' in zh['description'], GAME)
    sources = [UPDATE, ZH, DE]
    lock = data('sources.lock.json')
    register(mission, dict(en='The Icebind', zh='冰封羁绊', type='任务',
        summary='从青春峰顶的中枢梅丽卡处敲响冰珠铃。成功完成任务可保底取得 1 个裂罅熔接器，可选支线另外解锁外围宝箱。',
        reading=dict(sources=[*sources, HOTFIX, WIKI], steps=[
            ['解锁', '先完成《扎里曼的天使》和《墙中低语》，并解锁精英时光科研或精英深层科研中的任意一个。解锁即可。'],
            ['领铃与入场', '到青春峰顶的冰柱领取冰珠铃，再向中枢梅丽卡选择「敲响冰珠铃」。每周刷新 3 颗，最多可持有 6 颗。'],
            ['选择场次', '小队投票决定任务和调整值。自己的冰珠铃还决定个人羁绊。PC 44.1.1 起，主机可以开始计时，或由 3 名玩家完成投票后自动开始。'],
            ['支线与钥匙', '每局有 3 个可选小队支线。每完成一项可取得 1 把冰封钥匙；启动后若挑战失败，整局失败。只取熔接器时可以略过支线。'],
            ['领取保底', '成功后进入梅丽卡的冰川实验室。用凝寒冰冠钥匙开中央宝箱，再按标记撤离。有冰封钥匙时，可另外开外围的冰封宝箱。'],
        ])), ['Icebind', '青春峰顶', 'Yuvan Peak', '冰珠铃', 'Cryobell', '冰封羁绊怎么解锁'])
    register(splicer, dict(en=en['name'], zh=zh['name'], game=GAME, source='ExportResources', type='材料',
        summary='成功完成冰封羁绊，每局保底 1 个。进入梅丽卡的冰川实验室后，开中央凝寒冰冠宝箱再撤离。',
        reading=dict(sources=[*sources, WIKI, lock['ExportResources_en.json']['url'],
                              lock['ExportResources_zh.json']['url'], COMPENSATION], steps=[
            ['支线可选', '保底对应任务成功。支线发放冰封钥匙，用于另外开启外围宝箱。'],
            ['用途', '在 Mod 工作台打开裂罅熔接，按该张裂罅 Mod 可用的组合选择属性。'],
            ['历史补偿', 'PC 44.1.3 另有一次性收件箱补偿。资格为热修前已安装过裂罅熔接器，奖励为 1 个熔接器和 100,000 赤毒。'],
        ])), [GAME, '裂罅熔接器怎么获得', '裂罅熔接器哪里刷', '裂罅熔接器怎么刷'])
    chest_specs = [
        (crested, 'Crested Frozen Chests', '凝寒冰冠宝箱', '凝寒冰冠钥匙',
         '成功完成任务后取得的凝寒冰冠钥匙，可开启冰川实验室中央的宝箱。', [7500, 17500, 100000]),
        (frozen, 'Frozen Chests', '冰封宝箱', '冰封钥匙',
         '用小队支线发放的冰封钥匙开启冰川实验室外围宝箱。每个宝箱单独开奖。', [1750, 3500, 7500]),
    ]
    linked = {
        'Melee Riven Mod': '4b57e83b2f4b3340',
        'Pistol Riven Mod': '7b29cc6bdf5f0971',
        'Rifle Riven Mod': '0bcf614e11b4c717',
        'Shotgun Riven Mod': '2263a29f3593b628',
        'Archgun Riven Mod': 'f69169dd3517217c',
        'Companion Weapon Riven Mod': '2e9c91da231562c5',
    }
    require(all((entries[key]['en'], entries[key]['zh']) == (name, LABELS[name])
                for name, key in linked.items()), 'Icebind Riven identities')
    for key, name, label, alias, summary, amounts in chest_specs:
        origin = 'The Icebind: '+name
        rows = reward_rows(db, origin, SECTION)
        require(Counter(r['stage'] for r in rows) == {'Rotation A': 13, 'Rotation B': 3}
                and len({r['block'] for r in rows}) == 1 and all(r['gate'] is None for r in rows), origin)
        require([r['reward'] for r in rows if r['stage'] == 'Rotation B'] ==
                [f'{amount}X Kuva' for amount in amounts], origin)
        for row in rows:
            row['stageLabel'] = '额外奖励' if row['stage'] == 'Rotation A' else '赤毒奖励'
            reward = row['reward']
            if reward in LABELS:
                row['display'] = LABELS[reward]
            else:
                sized = re.fullmatch(r'([1-9][0-9]*)X (Kuva|Vosfor)', reward)
                require(sized is not None, reward)
                row['quantity'] = int(sized[1])
                row['display'] = UNITS[sized[2]]
        register(key, dict(en=name, zh=label, type='宝箱', summary=summary,
            reading=dict(sources=sources, steps=[COMMON], drops=rows)), [alias, label+'掉落', origin])
        for target in (mission, splicer, *[linked[r['reward']] for r in rows if r['reward'] in linked]):
            bridge(key, target)
            bridge(target, key)
    en, zh = resources[TRANSMUTER]
    require((en['name'], zh['name']) == ('Riven Transmuter', '裂罅转换器')
            and not (en['codexSecret'] or zh['codexSecret']), TRANSMUTER)
    vendors = load('Vendors-data')['Vendors']
    palladino, dante = vendors['Palladino'], vendors['Research Dante']
    require(palladino['Currency'] == 'Riven Sliver' and
            [row for row in palladino['Offerings'] if isinstance(row, dict) and row.get('1') == en['name']]
            == [{'1':en['name'], '2':'Item', '3':10, '4':1, 'Timer':604800}], 'Palladino price')
    require(dante['Currency'] == 'Vessel Capillaries' and
            [row for row in dante['Offerings'] if isinstance(row, list) and row[0] == en['name']]
            == [[en['name'], 'Resource', 180, 1]], 'Research Dante price')
    transmuter = digest(TRANSMUTER.encode())[:16]
    draw, = [row for row in entries[crested]['reading']['drops'] if row['reward'] == en['name']]
    require(draw['stage'] == 'Rotation A' and draw['percent'] == '5.00', 'Crested chest transmuter')
    register(transmuter, dict(en=en['name'], zh=zh['name'], game=TRANSMUTER,
        source='ExportResources', type='材料',
        summary='消耗 1 个裂罅转换器与 4 张裂罅 Mod，换取 1 张尚未揭示的裂罅 Mod。可在钢铁守望兑换，也可从凝寒冰冠宝箱抽取。',
        reading=dict(sources=[DE, 'https://www.warframe.com/en/patch-notes/pc/42-0-0',
                              'https://www.warframe.com/en/patch-notes/pc/35-5-0',
                              'https://wiki.warframe.com/w/Riven_Transmuter',
                              'https://wiki.warframe.com/w/Module:Vendors/data'], steps=[
            ['钢铁守望', '完成《Harrow 的枷锁》后，从地球进入钢铁守望。Palladino 每个收 10 个裂罅碎块，每周限购 3 个。'],
            ['解剖圣所', '在洛德的研究 Dante 商店兑换，每个需 180 个承载体毛细血管。'],
            ['夜灵平野', '英文 Wiki 记载，夜间成功捕获夜灵水力使可获得 2 个。单纯击杀无法取得这项奖励。'],
            ['凝寒冰冠宝箱', '成功完成冰封羁绊后开中央宝箱，额外奖励栏中有 5.00% 的单次概率。'],
            ['如何转换', '新裂罅的类别会来自投入的四张之一。四张同类别时，新卡仍是同类别。想给同一张卡合并属性，请查裂罅熔接器。'],
        ], drops=[dict(draw, display='凝寒冰冠宝箱 · 裂罅转换器')])),
        [TRANSMUTER, '裂罅转换器怎么获得', '裂罅转换器哪里刷', '裂罅转换器怎么刷'])
    for left, right in ((mission, splicer), (mission, 'riven-mods'), (splicer, 'riven-mods'),
                        (transmuter, crested), (transmuter, 'riven-mods'), (transmuter, splicer)):
        bridge(left, right)
        bridge(right, left)
