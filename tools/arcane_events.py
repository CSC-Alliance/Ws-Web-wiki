"""Historical event shops kept separate from live drops and permanent vendors."""
from collections import Counter, defaultdict

from atlas import digest, paired
from wiki import data, require

SCARLET = 'scarlet-spear'
ORPHIX = 'orphix-venom'
GARGOYLE = 'gargoyles-cry'
BELLY = 'belly-of-the-beast'

SCARLET_NEWS = 'https://www.warframe.com/zh-hans/news/operatsiya-aloe-kope-ru'
SCARLET_PC = 'https://www.warframe.com/en/patch-notes/pc/27-3-0'
SCARLET_END = 'https://forums.warframe.com/topic/1181437-scarlet-spear-1-week-later-top-items/'
ORPHIX_NEWS = 'https://www.warframe.com/zh-hans/news/operacao-veneno-orphixiano'
ORPHIX_PC = 'https://www.warframe.com/en/news/operation-orphix-venom'
GARGOYLE_NEWS = 'https://www.warframe.com/zh-hans/news/operation-gargoyles-cry'
GARGOYLE_F = 'https://forums.warframe.com/topic/1375452-operation-gargoyles-cry-has-concluded/'
GARGOYLE_WIKI = 'https://wiki.warframe.com/w/Operation%3A_Gargoyle%27s_Cry#Grotesque_Splinters_Rewards'
GARGOYLE_GUIDE = 'https://progametalk.com/warframes/operation-gargoyles-cry-event/'
BELLY_WIKI = 'https://wiki.warframe.com/w/Operation%3A_Belly_of_the_Beast'
BELLY_REPRICE = 'https://www.reddit.com/r/Warframe/comments/1ijasjj/operation_belly_of_the_beast_returns_live_now/'
BELLY_FIRST = 'https://forums.warframe.com/topic/1405885/'
BELLY_SECOND = 'https://www.warframe.com/en/news/operation-belly-of-the-beast'
BELLY_THIRD = 'https://www.warframe.com/zh-hans/news/torna-loperazione-belly-of-the-beast'
BELLY_SHOP_2026 = 'https://warplantool.com/activities/belly-of-the-beast'

CURRENCIES = {
    SCARLET: ('/Lotus/Types/Items/Events/OperationsCredits', 'Scarlet Credits', '猩红代币'),
    ORPHIX: ('/Lotus/Types/Items/MiscItems/MechSurvivalEventCreds', 'Phasic Cells', '相位电池'),
    GARGOYLE: ('/Lotus/Types/Gameplay/EntratiLab/Resources/EntratiEventOctopedeItem',
               'Grotesque Splinter', '怪异碎片'),
    BELLY: ('/Lotus/Types/Gameplay/JadeShadows/Resources/AscensionEventResourceItem',
            'Volatile Motes', '不稳定微粒'),
}

GARGOYLE_BANDS = {
    3: ('Tempo', 'Consequence', 'Momentum', 'Ice', 'Nullifier', 'Warmth'),
    5: ('Resistance', 'Healing', 'Deflection', 'Victory', 'Strike', 'Awakening', 'Guardian',
        'Phantasm', 'Eruption', 'Agility', 'Acceleration', 'Trickery', 'Velocity'),
    6: ('Precision', 'Pulse', 'Ultimatum', 'Aegis', 'Arachne', 'Rage', 'Fury', 'Avenger'),
    12: ('Energize', 'Grace', 'Barrier'),
}
GARGOYLE_PRICES = {'Arcane '+name: price for price, names in GARGOYLE_BANDS.items() for name in names}
BELLY_FIRST_PRICES = {2: 1, 4: 3, 6: 5, 30: 46}

WINDOWS = {
    SCARLET: [dict(year=2020, startDate='2020-03-24', endDate='2020-04-28', platform='PC')],
    ORPHIX: [dict(year=2020, startDate='2020-12-18', endTime='2021-01-18T19:00:00Z', platform='PC')],
    GARGOYLE: [dict(year=2023, startDate='2023-12-18', endTime='2024-01-15T19:00:00Z',
                    shopEndDate='2024-02-15')],
    BELLY: [dict(year=2024, startDate='2024-06-18', endTime='2024-07-18T17:00:00Z'),
            dict(year=2025, startDate='2025-02-06', endTime='2025-03-03T19:00:00Z'),
            dict(year=2026, startDate='2026-05-04', endTime='2026-06-01T18:00:00Z')],
}

TEXT = {
    SCARLET: ('Scarlet Spear', '猩红之矛', 'Little Duck',
              '2020 年 PC 档期已结束。当时完成地面强袭或骨螺战舰突袭，可到猩红之矛舰队中继站找 Little Duck 兑换。',
              [['PC 档期','2020 年 3 月 24 日至 4 月 28 日，结束日为 DE 延期后的日期。'],
               ['兑换地点','进入地球轨道的猩红之矛舰队中继站，向 Little Duck 交付猩红代币。']]),
    ORPHIX: ('Orphix Venom', '奥影之毒', '父亲',
             '2020 年 PC 档期已结束。当时在行动任务取得相位电池后，可回火卫二殁世幽都找父亲兑换。',
             [['PC 档期','2020 年 12 月 18 日至 2021 年 1 月 18 日（美东时间）。'],
              ['活动商店','装备或借用殁世机甲参加行动；在火卫二殁世幽都向父亲交付相位电池。'],
              ['现在怎么获取','常驻奥影任务和这期活动的商店各有自己的获取规则。查赋能详情可查看常驻来源。']]),
    GARGOYLE: ("Gargoyle's Cry", '合成兽像的悲鸣', '合成兽像',
               '活动和商店均已结束。当时前往火卫二 Effervo 刺杀取得怪异碎片，再到氏族道场的兽像兑换。',
               [['任务与兑换期限','任务从 2023 年 12 月 18 日开放，到 2024 年 1 月 15 日美东时间 14:00 结束。商店延至 2 月 15 日关闭。'],
                ['活动掉落','活动时击败 Effervo 的首领，普通难度可得 1–3 个怪异碎片，钢铁之路可得 3–5 个。'],
                ['道场兑换','向氏族道场的合成兽像交付怪异碎片。诅咒用于氏族捐献，走单独的奖励规则。'],
                ['价格出处','赋能·复原和赋能·抗毒在两份活动货单上均标 5 个怪异碎片，两张英文 Wiki 物品页则标 3 个。这里按活动货单记录。']]),
    BELLY: ('Belly of the Beast', '兽之腹', 'Ordis',
            '2024 至 2026 年的三期活动均已结束。活动开放时，在天王星布鲁图斯的行动版扬升或活动警报获取不稳定微粒，到水星 Larunda 中继站找 Ordis。',
            [['活动档期','2024：6 月 18 日至 7 月 18 日。2025：2 月 6 日至 3 月 3 日。2026：5 月 4 日至 6 月 1 日。日期按美东时间。'],
             ['兑换与限购','每种赋能每位玩家限购 42 份。三种传说赋能通过氏族商店兑换。'],
             ['常规扬升','漂泊者营地的 Ordis 使用残存微粒。平时获取 Jade 和扬升赋能请查扬升指南。']]),
}


def vendor_prices(vendors, shop, event, groups):
    record = vendors[shop]
    currency = CURRENCIES[event][1]
    require(record['Currency'] == currency, shop)
    pairs = [(n, price[currency] if isinstance(price, dict) else price)
             for n, category, price, *_ in record['Offerings'] if category == 'Arcane']
    result = dict(pairs)
    require(len(pairs) == len(result) == 30 and Counter(result.values()) == groups, shop)
    return result


def extend(entries, load, register, bridge):
    vendors = load('Vendors-data')['Vendors']
    scarlet = vendor_prices(vendors, 'Scarlet Spear', SCARLET, {1000:6, 1500:13, 2000:8, 4000:3})
    orphix = vendor_prices(vendors, 'Orphix Venom', ORPHIX, {200:6, 300:13, 400:8, 800:3})
    belly = vendor_prices(vendors, 'Belly of the Beast', BELLY, {2:9, 4:10, 6:8, 30:3})
    require(scarlet.keys() == orphix.keys() == GARGOYLE_PRICES.keys() == belly.keys(), 'event stock identities')
    archives = {
        SCARLET: [(2020, scarlet)], ORPHIX: [(2020, orphix)], GARGOYLE: [(2023, GARGOYLE_PRICES)],
        BELLY: [(2024, {name: BELLY_FIRST_PRICES[price] for name, price in belly.items()}),
                (2025, belly), (2026, belly)],
    }
    module = data('modules.json')
    vendor_link = ('https://github.com/'+module['repo']+'/blob/'+module['revision']
                   +'/json/Module-Vendors-data.json')
    event_sources = {
        SCARLET: [SCARLET_NEWS, SCARLET_PC, SCARLET_END, vendor_link],
        ORPHIX: [ORPHIX_NEWS, ORPHIX_PC, vendor_link],
        GARGOYLE: [GARGOYLE_NEWS, GARGOYLE_F, GARGOYLE_F+'page/7/', GARGOYLE_WIKI, GARGOYLE_GUIDE,
                   'https://wiki.warframe.com/w/Arcane_Healing#History',
                   'https://wiki.warframe.com/w/Arcane_Resistance#History'],
        BELLY: [BELLY_FIRST, BELLY_SECOND, BELLY_THIRD, BELLY_WIKI, BELLY_REPRICE,
                BELLY_SHOP_2026, vendor_link],
    }
    price_sources = {
        2020: {SCARLET: [vendor_link], ORPHIX: [vendor_link]},
        2023: {GARGOYLE: [GARGOYLE_WIKI, GARGOYLE_GUIDE]},
        2024: {BELLY: [BELLY_REPRICE]},
        2025: {BELLY: [BELLY_REPRICE, vendor_link]},
        2026: {BELLY: [BELLY_SHOP_2026, BELLY_THIRD]},
    }
    arcane_ids = {card['en']: key for key, card in entries.items()
                  if card.get('game') and card['type'] == '赋能' and card['en'] in scarlet}
    require(arcane_ids.keys() == scarlet.keys() and arcane_ids['Arcane Energize'] == 'energize',
            'arcane stable identity')
    resources = {path:(en,zh) for path,en,zh in paired('ExportResources')
                 if path in {spec[0] for spec in CURRENCIES.values()}}
    lock = data('sources.lock.json')
    verified_names = [lock[f'ExportResources_{lang}.json']['url'] for lang in ('en','zh')]

    for event, (path, currency_en, currency_zh) in CURRENCIES.items():
        english, name, merchant, summary, intro = TEXT[event]
        entry_id = digest(path.encode())[:16]
        en, zh = resources[path]
        require((en['name'], zh['name']) == (currency_en, currency_zh)
                and not any(r.get('codexSecret') for r in (en, zh)), path)
        sources = event_sources[event]
        title = f'行动代号：{name}'
        if entry_id not in entries:
            register(entry_id, dict(en=currency_en, zh=currency_zh, game=path, type='材料',
                source='ExportResources', summary=f'《{title}》的活动货币。'+summary,
                reading=dict(sources=[*verified_names,*sources], steps=intro)), [path,currency_zh+'怎么获得'])
        else:
            require(entries[entry_id]['game'] == path and event == BELLY, path)
        steps = intro.copy()
        offers = []
        for year, prices in archives[event]:
            names_by_price = defaultdict(list)
            for item_name, price in sorted(prices.items()):
                item_id = arcane_ids[item_name]
                item = entries[item_id]
                names_by_price[price].append(item['zh'])
                proof = price_sources[year][event]
                offer = dict(event=event, item=item_id, currency=entry_id, year=year,
                             price=price, quantity=1, status='historical', source=proof[0])
                if event == BELLY:
                    offer.update(limit=42, clan=price in (30, 46))
                offers.append(offer)
                reading = item.setdefault('reading', {})
                reading.setdefault('archiveOffers', []).append(offer)
                cites = reading.setdefault('sources', [])
                for url in proof:
                    if url not in cites:
                        cites.append(url)
            if year == 2024 or year == 2025:
                continue
            for price, names in sorted(names_by_price.items()):
                heading = ('2026 · ' if event == BELLY else '')+f'{price:,} {currency_zh} / 份'
                steps.append([heading,'、'.join(names)])
        if event == BELLY:
            steps.insert(1, ['首期与复刻价格','按同一批赋能从低价到高价排列。2024 年每份 1、3、5、46 个微粒；2025 和 2026 年每份 2、4、6、30 个。'])
        register(event, dict(en='Operation: '+english, zh=name, type='活动', summary=summary,
            reading=dict(sources=sources, seasons=WINDOWS[event], steps=steps, offers=offers),
            links=[entry_id,*[arcane_ids[n] for n in sorted(scarlet)]]),
            [title,english,currency_zh+'兑换',name+'赋能',merchant+' '+name])
        bridge(entry_id,event)
        for item_name, item_id in arcane_ids.items():
            bridge(item_id,event)
            price_label = ' / '.join(f'{year}：{prices[item_name]:,}' for year,prices in archives[event])
            if event == BELLY:
                price_label += '。每种限购 42 份'+('，需氏族商店' if belly[item_name] == 30 else '')
            if event == GARGOYLE and item_name in ('Arcane Healing','Arcane Resistance'):
                price_label += '（活动货单记录为 5，英文 Wiki 物品页标 3）'
            entries[item_id]['reading'].setdefault('steps', []).append(
                [f'历史活动 · {name}', f'{currency_zh} / 份，{price_label}。档期已结束。'])
    bridge(BELLY,'ascension')
    bridge('ascension',BELLY)
