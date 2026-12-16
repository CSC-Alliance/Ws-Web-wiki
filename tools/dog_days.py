"""Bind distinct Redeemer skins to their verified seasonal exchange."""
from atlas import digest, encode, paired
from wiki import data, require


NEWS = 'https://www.warframe.com/zh-hans/news/dog-days-2026'
ANNOUNCEMENT = 'https://forums.warframe.com/topic/1518944/'
PRICES = 'https://forums.warframe.com/topic/1465469/?do=findComment&comment=13366682'
REPLAY_RULE = 'https://www.warframe.com/en/news/kanikuly-2024'
WIKI = 'https://wiki.warframe.com/w/Dog_Days'
PEARL = '/Lotus/Types/Items/MiscItems/WaterFightBucks'
EVENT = 'dog-days'
REDEEMER = '9fc3eb744a7b3687'
REDEEMER_PRIME = '7dacec830af12868'
PEARL_REWARDS = ((25,10),(50,20),(75,30),(100,30))
SKINS = (
    ('/Lotus/Upgrades/Skins/Weapons/Redeemer/RedeemerRelayWaterSkin',
     'Redeemer Abysso Skin','救赎者 深渊外观','4b8d84d99a6a6633a60cb382d79c42922e55d16982803aea4c945e4ed519610c',
     '救赎者的深海主题外观。','https://wiki.warframe.com/w/Redeemer_Abysso_Skin',200),
    ('/Lotus/Upgrades/Skins/Weapons/Redeemer/RedeemerRelayFireSkin',
     'Redeemer Pyrus Skin','救赎者 烈焰外观','08f7972641c236f0ccea5d3bba0730a9f3193eec67dd5b7c92a58c0e8d9f305b',
     '救赎者的火焰主题外观。','https://wiki.warframe.com/w/Redeemer_Pyrus_Skin',450),
)
SEASON_2026 = {'year':2026,'startDate':'2026-08-04','endTime':'2026-09-08T15:00:00Z'}


def extend(entries, register, bridge):
    lock = data('sources.lock.json')
    cosmetics_sources = [lock[f'ExportCustoms_{lang}.json']['url'] for lang in ('en','zh')]
    material_sources = [lock[f'ExportResources_{lang}.json']['url'] for lang in ('en','zh')]
    skins = {path:(e,z) for path,e,z in paired('ExportCustoms') if path in {s[0] for s in SKINS}}
    pearl = digest(PEARL.encode())[:16]
    pearl_en,pearl_zh = next((en,zh) for path,en,zh in paired('ExportResources') if path==PEARL)
    require((pearl_en['name'],pearl_zh['name'])==('Nakak Pearls','娜卡珍珠')
            and not (pearl_en['codexSecret'] or pearl_zh['codexSecret']),PEARL)
    require(entries[REDEEMER]['en']=='Redeemer' and entries[REDEEMER_PRIME]['en']=='Redeemer Prime','Redeemer versions')

    offers = []
    for path,en,zh,fingerprint,intro,reference,old_price in SKINS:
        original,locale = skins[path]
        require((original['name'],locale['name'])==(en,zh) and
                not (original['codexSecret'] or locale['codexSecret']) and
                digest(encode([original['description'],locale['description']]))==fingerprint,path)
        key = digest(path.encode())[:16]
        offer = dict(item=key,currency=pearl,price=225,year=2026,source=WIKI)
        offers.append(offer)
        register(key,dict(en=en,zh=zh,type='外观',game=path,source='ExportCustoms',
            summary=intro+'2026 年三伏天期间，可到希图斯的娜卡处用 225 颗娜卡珍珠兑换。该期活动已结束。',
            reading=dict(sources=[*cosmetics_sources,NEWS,ANNOUNCEMENT,PRICES,WIKI,reference],
                exchange=offer,steps=[
                    ['兑换地点','活动开放时，在希图斯找娜卡，查看「海滩玩具」货单。未来复刻以当期公告和货单为准。'],
                    ['已核对价格',f'DE 在 2025 年将此款价格从 {old_price} 调整为 225 颗。英文 Wiki 的 2026 年活动货单也记录为 225 颗。'],
                    ['适用武器','供救赎者及救赎者 Prime 使用。'],
                ]),links=[EVENT,pearl,REDEEMER,REDEEMER_PRIME]),[path])

    prices = '救赎者深渊和烈焰外观各需 225 颗娜卡珍珠。两款可分别查询。'
    rewards = [dict(mission=mission,first=first,repeat=repeat)
               for mission,(first,repeat) in enumerate(PEARL_REWARDS,1)]
    steps = [
        ['2026 档期','8 月 4 日开始，北京时间 9 月 8 日 23:00 结束。此处保留该期规则。'],
        ['如何进入','完成《Vor 的战利品》并解锁希图斯，在星图的活动页签选择三伏天任务。'],
        ['首次完成','警报 1 至 4 依次发放 25、50、75、100 颗基础珍珠。警报 4 的击杀奖励另计。'],
        ['重复完成','警报 1 至 4 的基础数依次为 10、20、30、30 颗。警报 4 重刷的每次个人击杀另得 2 颗，每次助攻另得 1 颗。'],
        ['周末附加警报','2026 年公告列出的五期「愤怒的浮具」各发 175 颗和 50,000 现金，属于另一套限时星图警报。'],
        ['娜卡的海滩玩具',prices],
    ]
    reward_sources = [NEWS,ANNOUNCEMENT,REPLAY_RULE,PRICES,WIKI]
    register(EVENT,dict(en='Dog Days',zh='三伏天',type='活动',
        summary='在星图活动任务取得娜卡珍珠，再去希图斯找娜卡兑换外观。2026 年活动已结束，可回查当期任务和货单。',
        reading=dict(sources=reward_sources,season=SEASON_2026,pearls=rewards,
                     replayBonus=dict(mission=4,kill=2,assist=1),offers=offers,steps=steps),
        links=[pearl,*[o['item'] for o in offers]]),
        ['三伏天活动','Dog Days 2026','夏日水枪活动','愤怒的浮具','娜卡的海滩玩具'])
    register(pearl,dict(en=pearl_en['name'],zh=pearl_zh['name'],game=PEARL,type='材料',source='ExportResources',
        summary='三伏天活动货币，在希图斯的娜卡处换取活动装饰。详细产量与可兑换物品按活动年份查看。',
        reading=dict(sources=[*material_sources,*reward_sources],season=SEASON_2026,steps=[
            ['从哪里得','2026 年四个活动警报和「愤怒的浮具」都曾发放娜卡珍珠。首通、重刷和助攻分别结算。'],
            ['使用',prices],
        ]),links=[EVENT,*[o['item'] for o in offers]]),
        [PEARL,'Nakak Pearl','娜卡珍珠怎么获得','三伏天珍珠'])
    for offer in offers:
        for key in (REDEEMER,REDEEMER_PRIME):
            bridge(key,offer['item'])
