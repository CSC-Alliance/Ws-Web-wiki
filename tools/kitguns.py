"""Join Kitgun part identities to their documented blueprint offers."""
import re
from atlas import digest, paired
from release import encode
from wiki import data, require

WIKI = 'https://wiki.warframe.com/w/Kitgun'
ZUUD = 'https://wiki.warframe.com/w/Rude_Zuud#Offerings'
FATHER = 'https://wiki.warframe.com/w/Father'
DE_PRIMARY = 'https://www.warframe.com/zh-hans/news/o-protocolo-deadlock'
DE_INFESTED = 'https://www.warframe.com/en/patch-notes/switch/29-5-5'
SLOTS = {'Barrel': '枪膛', 'Barrels': '枪膛', 'Clip': '填弹器', 'Clips': '填弹器',
         'Handle': '握把', 'Handles': '握把'}
SLOT_ORDER = ('枪膛', '握把', '填弹器')

# The pinned vendor module omits three primary grips. The current vendor
# documentation includes all four, including the existing Steadyslam row.
PRIMARY_OFFERS = {'Brash': (1, 1000), 'Shrewd': (1, 1000),
                  'Steadyslam': (2, 2000), 'Tremor': (2, 2000)}


def extend(db, entries, load, register, bridge):
    vendors = load('Vendors-data')['Vendors']
    lock = data('modules.json')
    vendor_revision = (f"https://github.com/{lock['repo']}/blob/{lock['revision']}"
                       "/json/Module-Vendors-data.json")
    exports = data('sources.lock.json')
    export_sources = [exports[f'ExportWeapons_{lang}.json']['url'] for lang in ('en', 'zh')]
    recipe_sources = [exports[f'ExportRecipes_{lang}.json']['url'] for lang in ('en', 'zh')]
    resource_sources = [exports[f'ExportResources_{lang}.json']['url'] for lang in ('en', 'zh')]
    resources = {game: (en, zh) for game, en, zh in paired('ExportResources')}
    recipes = {}
    for recipe_game, en_recipe, zh_recipe in paired('ExportRecipes'):
        require(en_recipe == zh_recipe, 'recipe drift ' + recipe_game)
        recipes.setdefault(en_recipe['resultType'], []).append(en_recipe)
    shops = {'Rude Zuud': ('kitgun-fortuna', '福尔图娜', '索拉里斯联盟', ZUUD),
             'Father': ('kitgun-deimos', '殁世幽都', '英择谛', FATHER)}
    offers = {key: [] for key in shops}
    material_games = set()
    for game, en, zh in paired('ExportWeapons'):
        path = game.split('/')
        if 'InfKitGun' in path:
            family = 'InfKitGun'
            merchant = 'Father'
        elif 'SUModularPrimarySet1' in path:
            family = 'SUModularPrimarySet1'
            merchant = 'Rude Zuud'
        elif 'SUModularSecondarySet1' in path:
            family = 'SUModularSecondarySet1'
            merchant = 'Rude Zuud'
        else:
            continue
        slot = SLOTS[path[path.index(family) + 1]]
        key = digest(game.encode())[:16]
        card = entries[key]
        name, label = en['name'], zh['name']
        require((card['game'], card['en'], card['zh']) == (game, name, label)
                and 'reading' not in card, game)
        recipe, = recipes[game]
        require(not recipe['codexSecret'] and not recipe['secretIngredients']
                and recipe['num'] == 1, 'Kitgun blueprint ' + game)
        blueprint_game = recipe['uniqueName']
        blueprint_id = digest(blueprint_game.encode())[:16]
        materials = []
        for ingredient in recipe['ingredients']:
            material_game = ingredient['ItemType']
            count = ingredient['ItemCount']
            require(type(count) is int and count > 0, blueprint_game)
            material_en, material_zh = resources[material_game]
            material_id = digest(material_game.encode())[:16]
            material_card = entries[material_id]
            require((material_card['game'], material_card['en'], material_card['zh']) ==
                    (material_game, material_en['name'], material_zh['name']), material_game)
            materials.append(dict(entry=material_id, game=material_game, en=material_en['name'],
                                  zh=material_zh['name'], quantity=count))
            material_games.add(material_game)
        shop, region, syndicate, page = shops[merchant]
        vendor = vendors[merchant]
        require(vendor['Currency'] == 'Standing', merchant)
        if name in PRIMARY_OFFERS:
            require(family == 'SUModularPrimarySet1' and slot == '握把', game)
            rank, price = PRIMARY_OFFERS[name]
            if name == 'Steadyslam':
                row, = (r for r in vendor['Offerings'] if isinstance(r, dict)
                        and r['1'] == 'Steadyslam Blueprint')
                require((row['2'], row['3'], row['4'], row['Prereq']) ==
                        ('Blueprint', price, 1, rank), 'Steadyslam vendor')
            source = ZUUD
        else:
            row, = (r for r in vendor['Offerings'] if isinstance(r, dict)
                    and r['1'] == name + ' Blueprint')
            require((row['2'], row['4']) == ('Blueprint', 1), game)
            rank, price = row['Prereq'], row['3']
            source = vendor_revision
        offer = dict(item=key, en=name, zh=label, category=slot, merchant=shop,
                     location=region, currency=syndicate+'声望', price=price, rank=rank,
                     quantity=1, product='blueprint', source=source,
                     blueprint=blueprint_id, blueprintGame=blueprint_game)
        if name in PRIMARY_OFFERS and name != 'Steadyslam':
            offer['referenceNote'] = '现行英文 Wiki 商人货单列出该项，项目固定模块未列出这件握把。'
            offer['conflictingSource'] = vendor_revision
        steps = [['获取蓝图', f'前往{region}找 {merchant}。{syndicate}达到 {rank} 级后，'
                               f'可用 {price:,} 声望购买 1 张蓝图。'],
                 ['制作与组装', '先在铸造厂制作部件，再与另外两类已制成的部件一起组装。']]
        if name in PRIMARY_OFFERS and name != 'Steadyslam':
            steps.append(['资料差异', offer['referenceNote'] + '建议查看游戏内商店。'])
        if slot == '握把':
            primary = (family == 'SUModularPrimarySet1' or
                       'InfPrimaryHandle' in path)
            offer['weaponSlot'] = 'primary' if primary else 'secondary'
            steps.insert(0, ['适用武器', '用于组装主要武器。' if primary else '用于组装次要武器。'])
        card['summary'] = f'{label}是组合枪{slot}。在{region}找 {merchant}，使用{syndicate}声望购买蓝图。'
        card['reading'] = dict(sources=list(dict.fromkeys([page, source, WIKI, *export_sources])),
                               exchange=offer, steps=steps)
        # Preserve existing exported attributes for existing API consumers.
        offers[merchant].append(offer)
        build_steps = steps + [
            ['制作费用', f"{recipe['buildPrice']:,} 现金，耗时 {recipe['buildTime'] // 60} 分钟。"],
            ['制作材料', '、'.join(f"{m['zh']} ×{m['quantity']:,}" for m in materials)+'。'],
        ]
        require(recipe['buildTime'] % 60 == 0, blueprint_game)
        register(blueprint_id, dict(en=name+' Blueprint', zh=label+'蓝图', type='蓝图',
            game=blueprint_game,
            summary=f'{label}的部件蓝图。在{region}找 {merchant}，使用{syndicate}声望购买。',
            reading=dict(sources=list(dict.fromkeys([page,source,*recipe_sources,*resource_sources])),
                exchange=offer, result=dict(item=key,game=game,quantity=recipe['num']),
                construction=dict(credits=recipe['buildPrice'],seconds=recipe['buildTime'],
                                  materials=materials),
                steps=build_steps)), [])
        bridge(key, blueprint_id)
        bridge(blueprint_id, key)
        for material in materials:
            bridge(blueprint_id, material['entry'])
        yield key, [label + '怎么获得']

    require({m: len(rows) for m, rows in offers.items()} == {'Rude Zuud': 28, 'Father': 8},
            'Kitgun blueprint stock')
    for merchant, (shop, region, syndicate, page) in shops.items():
        rows = sorted(offers[merchant],
                      key=lambda r: (SLOT_ORDER.index(r['category']), r['rank'], r['en']))
        register(shop, dict(en=merchant+' Kitgun Blueprints', zh=region+'组合枪蓝图', type='指南',
            summary=f'在{region}找 {merchant}，用{syndicate}声望购买组合枪部件蓝图。',
            reading=dict(offers=rows, sources=[page, vendor_revision, WIKI],
                steps=[[category, '；'.join(f"{r['zh']} · {r['rank']} 级 · {r['price']:,} 声望"
                                           for r in rows if r['category']==category)+'。']
                       for category in SLOT_ORDER])), [merchant+'组合枪', region+'组合枪货单'])
        for row in rows:
            bridge(shop, row['item'])
            bridge(row['item'], shop)
            bridge(shop, row['blueprint'])
            bridge(row['blueprint'], shop)
    register('kitgun', dict(en='Kitgun', zh='组合枪', type='指南',
        summary='选一件枪膛、一件握把和一件填弹器。福尔图娜及殁世幽都的部件可混搭，握把决定成品是主要还是次要武器。',
        reading=dict(sources=[WIKI, DE_PRIMARY, DE_INFESTED, ZUUD, FATHER],
            assembly=dict(credits=4000, slots=list(SLOT_ORDER)),
            steps=[['买蓝图', '福尔图娜找 Rude Zuud，用索拉里斯联盟声望。殁世幽都找 Father，用英择谛声望。'],
                   ['制作并组装', '在铸造厂制成部件，再去商人处试搭。确认三件部件，支付 4,000 现金组装。'],
                   ['主要与次要', '看握把所属的武器栏位。枪膛决定射击方式，填弹器影响暴击、触发、弹匣或装填。'],
                   ['镀金与段位', '成品升到 30 级后可查看商人的镀金服务。镀金会重置武器等级。段位经验按枪膛记录，同款枪膛的主要和次要版本共用进度。'],
                   ['赋能', '镀金后的组合枪可装配 Pax 或残差系列组合枪赋能，也可使用对应武器栏位的常规赋能。']])),
        ['Kit_gun', '怎么做组合枪', '组合枪怎么组装', '组合枪怎么镀金', '组合枪填弹器'])
    for shop, *_ in shops.values():
        bridge('kitgun', shop)
        bridge(shop, 'kitgun')

    refiners = {'Smokefinger': ('福尔图娜', '索拉里斯联盟'),
                'Old Man Suumbaat': ('希图斯', 'Ostron'),
                'Otak': ('殁世幽都', '英择谛')}
    refined_count = 0
    for game in sorted(material_games):
        found = recipes.get(game, [])
        if not found:
            continue
        recipe, = found
        require(not recipe['codexSecret'] and not recipe['secretIngredients']
                and not recipe['consumeOnUse'] and recipe['num'] > 0
                and recipe['buildTime'] % 60 == 0, 'refined material ' + game)
        target_id = digest(game.encode())[:16]
        target = entries[target_id]
        matches = []
        expected = (target['en'] + ' x' + str(recipe['num']) + ' Blueprint').casefold()
        for merchant in refiners:
            require(vendors[merchant]['Currency'] == 'Standing', merchant)
            matches.extend((merchant, row) for row in vendors[merchant]['Offerings']
                           if isinstance(row, dict) and row['1'].casefold() == expected)
        (merchant, vendor_row), = matches
        require((vendor_row['2'], vendor_row['4']) == ('Blueprint', 1), game)
        region, faction = refiners[merchant]
        blueprint_game = recipe['uniqueName']
        blueprint_id = digest(blueprint_game.encode())[:16]
        inputs = []
        for part in recipe['ingredients']:
            material_game = part['ItemType']
            quantity = part['ItemCount']
            require(type(quantity) is int and quantity > 0, blueprint_game)
            material_en, material_zh = resources[material_game]
            material_id = digest(material_game.encode())[:16]
            material_card = entries[material_id]
            require((material_card['game'], material_card['en'], material_card['zh']) ==
                    (material_game, material_en['name'], material_zh['name']), material_game)
            inputs.append(dict(entry=material_id, game=material_game, en=material_en['name'],
                               zh=material_zh['name'], quantity=quantity))
        source_list = [vendor_revision, *recipe_sources, *resource_sources]
        acquisition = f"在{region}找 {merchant}，{faction}达到 {vendor_row['Prereq']} 级后，用 {vendor_row['3']:,} 声望购买可重复使用的蓝图。"
        steps = [['获取蓝图', acquisition],
                 ['每次制作', f"产出 {recipe['num']} 个，需 {recipe['buildPrice']:,} 现金，耗时 {recipe['buildTime'] // 60} 分钟。"],
                 ['制作材料', '、'.join(f"{i['zh']} ×{i['quantity']:,}" for i in inputs)+'。']]
        construction = dict(credits=recipe['buildPrice'], seconds=recipe['buildTime'],
                            quantity=recipe['num'], reusable=True, materials=inputs)
        require('reading' not in target, game)
        target['summary'] = f"{target['zh']}使用可重复蓝图制作，每次产出 {recipe['num']} 个。蓝图可在{region}向 {merchant} 购买。"
        target['reading'] = dict(sources=source_list, steps=steps,
                                 blueprint=blueprint_id, construction=construction)
        register(blueprint_id, dict(en=target['en']+' Blueprint', zh=target['zh']+'蓝图',
            type='蓝图', game=blueprint_game,
            summary=f"{target['zh']}的可重复使用蓝图。{acquisition}",
            reading=dict(sources=source_list, steps=steps,
                         result=dict(item=target_id, game=game, quantity=recipe['num']),
                         construction=construction)), [])
        bridge(target_id, blueprint_id)
        bridge(blueprint_id, target_id)
        for ingredient in inputs:
            bridge(target_id, ingredient['entry'])
            bridge(blueprint_id, ingredient['entry'])
        refined_count += 1
    require(refined_count == 20, 'Kitgun refined material coverage')

    fish_notes = data('kitgun-fish-sources.json')
    require(len(fish_notes) == 20 and len({n['game'] for n in fish_notes}) == 20,
            'Kitgun fish sources')
    for note in fish_notes:
        game = note['game']
        require(game in material_games, game)
        en, zh = resources[game]
        require((en['name'], zh['name']) == (note['en'], note['zh'])
                and digest(en['description'].encode()) == note['enDescriptionSha256']
                and digest(zh['description'].encode()) == note['zhDescriptionSha256'], game)
        key = digest(game.encode())[:16]
        target = entries[key]
        require(target['game'] == game and 'reading' not in target, game)
        require(note['steps'] and all(len(step) == 2 and all(step) for step in note['steps']), game)
        require(note['steps'][0][0] in ('拆解伺服鱼', '切割鱼类'), game)
        if note['steps'][0][0] == '拆解伺服鱼':
            target['summary'] = '可在福尔图娜找操盘手拆解指定伺服鱼获得。'
        else:
            target['summary'] = '可在殁世幽都找女儿切割指定鱼类获得。'
        target['reading'] = dict(sources=resource_sources, steps=note['steps'])

    wild_notes = data('kitgun-wild-sources.json')
    require(len(wild_notes) == 12 and len({n['game'] for n in wild_notes}) == 12,
            'Kitgun wild sources')
    stages = {'Stage 1': '第 1 阶段',
              'Stage 2, Stage 3 of 4, and Stage 3 of 5': '第 2 阶段、四阶段或五阶段任务的第 3 阶段',
              'Stage 4 of 5': '五阶段任务的第 4 阶段',
              'Final Stage': '最终阶段'}
    origins = {'Level 30 - 40 Isolation Vault': '魔胎之境 · 隔离库赏金 30–40 级',
               'Level 30 - 40 Arcana Isolation Vault': '魔胎之境 · 奥秘隔离库赏金 30–40 级'}
    for note in wild_notes:
        game = note['game']
        require(game in material_games, game)
        en, zh = resources[game]
        require((en['name'], zh['name']) == (note['en'], note['zh'])
                and digest(en['description'].encode()) == note['enDescriptionSha256']
                and digest(zh['description'].encode()) == note['zhDescriptionSha256'], game)
        rows = db.execute("select section,origin,stage,gate,reward,percent,block,pos from rewards "
                          "where (reward=? or reward glob ?) and section in (?,?) order by block,pos",
                          (note['en'], '*X '+note['en'], 'Orb Vallis Bounty Rewards',
                           'Cambion Drift Bounty Rewards')).fetchall()
        require(len(rows) == note['bountyRowCount']
                and digest(encode(rows)) == note['bountyRowsSha256'], game+' bounty rows')
        drops = []
        for section, origin, stage, gate, reward, percent, block, pos in rows:
            match = re.fullmatch(r'(?:(\d+)X )?(.+)', reward)
            require(match and match[2] == note['en'] and gate is None, reward)
            stage_match = re.fullmatch(r'Rotation ([ABC]) · (.+)', stage)
            require(stage_match and stage_match[2] in stages, stage)
            label = origins.get(origin)
            if label is None:
                area = '奥布山谷' if section == 'Orb Vallis Bounty Rewards' else '魔胎之境'
                origin_match = re.fullmatch(r'Level (\d+) - (\d+) (?:Orb Vallis|Cambion Drift) Bounty', origin)
                require(origin_match, origin)
                label = f'{area} · 赏金 {origin_match[1]}–{origin_match[2]} 级'
            drops.append(dict(section=section, origin=origin, stage=stage, gate=gate,
                              reward=reward, quantity=int(match[1] or 1), percent=percent,
                              block=block, pos=pos, display=label,
                              stageLabel=f"轮换 {stage_match[1]} · {stages[stage_match[2]]}"))
        key = digest(game.encode())[:16]
        target = entries[key]
        require(target['game'] == game and 'reading' not in target, game)
        sources = [*resource_sources, 'https://www.warframe.com/droptables']
        if note['wiki']:
            sources.append(note['wiki'])
        target['summary'] = note['summary']
        steps = list(note['steps'])
        if drops:
            sources.append('https://wiki.warframe.com/w/Mission_Rewards')
            steps.append(['赏金奖励池', '此处 A、B、C 是随赏金周期更换的奖励池，不是完成阶段后依次推进的轮次。通常每 150 分钟更换，请以游戏内当前赏金列表为准。'])
        target['reading'] = dict(sources=sources, steps=steps, drops=drops)
