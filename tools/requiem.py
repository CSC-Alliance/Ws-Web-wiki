"""Bind current Requiem rewards to separate mission, relic and vendor evidence."""
from decimal import Decimal

from atlas import digest, paired
from prime_legends import opening_rows, PROJECTION, REFINEMENTS
from stage_defense import reward_rows
from wiki import data, require

DE = 'https://www.warframe.com/droptables'
UPDATE = 'https://www.warframe.com/en/patch-notes/pc/42-0-0'
TAU = 'https://www.warframe.com/en/patch-notes/pc/45-0-0'
ZH = 'https://www.warframe.com/zh-hans/news/devstream-193'
LICH = 'https://www.warframe.com/zh-hans/news/lich-sistemi-nedir'
SISTERS = 'https://www.warframe.com/en/patch-notes/pc/30-5-0'
SIPHON = 'https://wiki.warframe.com/w/Kuva_Siphon#Rewards'
FISSURES = 'https://wiki.warframe.com/w/Void_Relic#Requiem_Relics'
ETERNA_WIKI = 'https://wiki.warframe.com/w/Requiem_Eterna'
SHOP = 'https://wiki.warframe.com/w/Palladino#Wares'
ULTIMATUM_WIKI = 'https://wiki.warframe.com/w/Requiem_Ultimatum'
PREFIX = PROJECTION+'T5VoidProjectionImmortal'
ETERNA = PREFIX+'OmniA'
ULTIMATUM = '/Lotus/Types/Restoratives/Consumable/NemesisBait'
SLIVER = '/Lotus/Types/Items/MiscItems/RivenFragment'
MODS = {'Fass', 'Jahu', 'Khra', 'Lohk', 'Netra', 'Ris', 'Vome', 'Xata'}


def extend(db, load, register, bridge):
    exports = {k:(en,zh) for k,en,zh in paired('ExportRelicArcane') if k.startswith(PREFIX)}
    terms = {key:(en,zh) for key,en,zh in db.execute('select id,en,zh from terms')}
    recipes = {k:e for k,e,_ in paired('ExportRecipes')}
    lock = data('sources.lock.json')
    def sources(category):
        return [lock[f'{category}_{lang}.json']['url'] for lang in ('en','zh')]
    vendor = load('Vendors-data')['Vendors']['Palladino']
    require(vendor['Currency']=='Riven Sliver' and terms[SLIVER]==('Riven Sliver','裂罅碎块'), 'Palladino currency')

    def exchange(name, item, category, cap):
        row, = [r for r in vendor['Offerings'] if isinstance(r,dict) and r.get('1')==name]
        require((row['2'],row['3'],row['4'],row['Timer'],row.get('Limit',1))
                == (category,10,1,604800,cap), name)
        return dict(item=item,currency=digest(SLIVER.encode())[:16],price=10,quantity=1,
                    period='weekly',limit=cap,merchant='palladino',source=SHOP)

    relic_id = digest(ETERNA.encode())[:16]
    ultimatum_id = digest(ULTIMATUM.encode())[:16]
    vendor_offers = []
    old_relics = []
    for numeral,suffix in zip(('I','II','III','IV'),'ABCD',strict=True):
        stem = PREFIX+suffix
        game = stem+'Bronze'
        en, zh = exports[game]
        title = f'Requiem {numeral} Relic'
        key = digest(game.encode())[:16]
        require((en['name'],zh['name'])==(title,f'安魂 {numeral} 遗物'),game)
        rows = opening_rows(db,title,stem,exports,recipes,terms,origin_name=f'Requiem {numeral.capitalize()} Relic')
        require(not db.execute("select 1 from rewards where reward=? and section!='Relics' limit 1",(title,)).fetchone(),
                title+' acquisition changed')
        offer = exchange(title,key,'Relic',10)
        vendor_offers.append(offer)
        old_relics.append(key)
        register(key,dict(en=title,zh=zh['name'],game=game,type='遗物',source='ExportRelicArcane',
            summary='更新 42 后改在钢铁守望购买。向 Palladino 交 10 个裂罅碎块，每种旧遗物每周限购 10 枚。',
            reading=dict(sources=[UPDATE,ZH,SHOP,DE,*sources('ExportRelicArcane')],drops=rows,exchange=offer,
                steps=[['当前获取','完成《Harrow 的枷锁》后，在地球钢铁守望找 Palladino。赤毒洪潮与虹吸器任务现在发放安魂永恒遗物。'],
                       ['旧遗物怎么开','已有和购入的旧遗物都可在安魂裂缝开启，仍有完整、优良、无暇、光辉四种精炼档。']]),
            links=[relic_id,'palladino']),[f'Requiem {numeral}',f'安魂{numeral}',*[stem+rank for rank in REFINEMENTS]])

    en, zh = exports[ETERNA]
    require((en['name'],zh['name'])==('Requiem Eterna Relic','安魂 永恒 遗物') and
            en['relicRewards']==zh['relicRewards'] and not en['codexSecret'] and not zh['codexSecret'], ETERNA)
    expected = {}
    for r in en['relicRewards']:
        path = r['rewardName'].replace('/Lotus/StoreItems/','/Lotus/',1)
        name, label = terms[path]
        require(r['itemCount']==1 and r['rarity']=='COMMON',path)
        expected[name] = (path,label)
    require(len(en['relicRewards'])==8 and expected.keys()==MODS, ETERNA+' reward identities')

    actual = reward_rows(db,'Requiem Eterna Relic (Intact)','Relics')
    require(len(actual)==8 and {r['reward'] for r in actual}==MODS and
            {r['percent'] for r in actual}=={'9.50'} and all(r['gate'] is None and not r['stage'] for r in actual),
            ETERNA+' opening data changed')
    raw_rows = [dict(r,rewardGame=expected[r['reward']][0],display=expected[r['reward']][1],quantity=1,
                     stageLabel='原表完整档') for r in actual]
    raw_total = sum(Decimal(r['percent']) for r in raw_rows)
    require(raw_total==Decimal('76.00'), ETERNA+' opening reconciliation')
    missions = (('Kuva Siphon','赤毒虹吸器','50.00'), ('Kuva Flood','赤毒洪潮','100.00'))
    acquisition = []
    for origin,label,chance in missions:
        row, = [r for r in reward_rows(db,origin,'Dynamic Location Rewards') if r['reward']==en['name']]
        require(row['percent']==chance and not row['stage'] and row['gate'] is None,origin)
        acquisition.append(dict(row,display=label+' · 任务结算',rewardGame=ETERNA,quantity=1))
    register(relic_id,dict(en=en['name'],zh=zh['name'],game=ETERNA,type='遗物',source='ExportRelicArcane',
        summary='完成赤毒虹吸器任务有 50% 几率取得，赤毒洪潮任务结算必得。在赤毒要塞的安魂裂缝开启，可获得八种基础安魂 Mod 之一。',
        reading=dict(sources=[DE,UPDATE,ZH,FISSURES,ETERNA_WIKI,SIPHON,*sources('ExportRelicArcane')],
            drops=acquisition,
            openingPool=dict(refinable=False,weighting='equal',source=UPDATE,rawSource=DE,
                             rawTotalPercent=str(raw_total),rawRows=raw_rows,status='raw-total-incomplete'),
            steps=[['怎么获得','完成《内战》并到达段位 5 后，从星图警报找赤毒虹吸器或赤毒洪潮。遗物随任务结算，收集赤毒是额外目标。'],
                   ['其他获取途径','英文 Wiki 记载，单次击败玄骸奴仆或姐妹的猎犬有 5% 几率掉落。也可向其他玩家交易，游戏内商城另有 6 枚装组合包。'],
                   ['在哪开启','在赤毒要塞选择安魂裂缝。永恒遗物不能用虚空光体精炼，全能裂缝也无法开启它。'],
                   ['开启奖励','DE 更新 42 说明为八种安魂 Mod 等权。包括 Fass、Jahu、Khra、Lohk、Netra、Ris、Vome、Xata。'],
                   ['掉落表附注','公开原表的八项各为 9.50%，合计只有 76.00%。现阶段显示公告的等权规则，等待完整表或实机结算样本核对精确比例。'],
                   ['旧安魂遗物','I 至 IV 已转入 Palladino 商店，仍按各自原有精炼档开启。']]),
        links=['kuva-siphon','palladino',*old_relics,ultimatum_id]),
        [ETERNA,'安魂永恒遗物','永恒安魂遗物','Requiem Eterna','安魂遗物','安魂遗物怎么刷'])

    gear_en, gear_zh = next((en,zh) for path,en,zh in paired('ExportGear') if path==ULTIMATUM)
    require((gear_en['name'],gear_zh['name'])==('Requiem Ultimatum','安魂通牒') and
            not gear_en.get('codexSecret') and not gear_zh.get('codexSecret'),ULTIMATUM)
    offer = exchange(gear_en['name'],ultimatum_id,'Item',1)
    vendor_offers.append(offer)
    register(ultimatum_id,dict(en=gear_en['name'],zh=gear_zh['name'],type='道具',game=ULTIMATUM,source='ExportGear',
        summary='在对手控制的节点使用一次，召出当前的赤毒玄骸或帕尔沃斯的姐妹。可通过最终处置奖励或 Palladino 每周兑换获得。',
        reading=dict(sources=[*sources('ExportGear'),SISTERS,UPDATE,SHOP,ULTIMATUM_WIKI],
            exchange=offer,steps=[
                ['最终处置奖励','消灭或感化自己的赤毒玄骸、帕尔沃斯的姐妹时，个人有 25% 几率获得一份。'],
                ['每周兑换','在钢铁守望找 Palladino，用 10 个裂罅碎块换一份，每周限购一份。'],
                ['使用条件','先装入消耗品轮盘，再进入对手控制的节点使用。适用于赤毒玄骸及帕尔沃斯的姐妹。'],
            ]),links=['palladino',relic_id]),[ULTIMATUM,'安魂通牒怎么刷','怎么召唤玄骸'])

    register('palladino',dict(en='Palladino',zh='Palladino',type='商人',
        summary='完成《Harrow 的枷锁》后，到地球钢铁守望找 Palladino。可用裂罅碎块兑换旧安魂遗物和安魂通牒。',
        reading=dict(sources=[ZH,UPDATE,SHOP],offers=vendor_offers,
            steps=[['旧安魂遗物','安魂 I、II、III、IV 遗物各需 10 个裂罅碎块。每种每周限购 10 枚。'],
                   ['安魂通牒','每份 10 个裂罅碎块，每周限购一份。']]),
        links=[*old_relics,ultimatum_id,relic_id]),['帕拉迪诺','钢铁守望','Iron Wake','裂罅碎块兑换','Palladino 安魂遗物'])
    register('kuva-siphon',dict(en='Kuva Siphon',zh='赤毒虹吸器',type='任务',
        summary='完成《内战》后，在星图的警报中查找轮换中的赤毒虹吸器与赤毒洪潮。任务结算发放遗物，拦截赤毒云则可取得赤毒。',
        reading=dict(sources=[DE,LICH,SIPHON,UPDATE,TAU],drops=acquisition,
            harvest=dict(version='45.0.0',source=TAU,siphon=[1100,1400],flood=[2000,2800]),
            steps=[['安魂永恒遗物','赤毒虹吸器任务结算有 50% 几率给一枚。赤毒洪潮任务结算给一枚。'],
                   ['Tau 后的赤毒产量','成功收集后，赤毒虹吸器发放 1,100–1,400，赤毒洪潮发放 2,000–2,800。赤毒生存每个成功守住的转化维生装置另为 500。'],
                   ['赤毒与任务奖励','想收集赤毒可以处理中途出现的虹吸器。只刷遗物时，完成任务目标并撤离即可。']]),
        links=[relic_id,'0096642b501ba648']),['赤毒洪潮','Kuva Flood','赤毒虹吸器刷遗物','赤毒任务'])
    bridge('0096642b501ba648','kuva-siphon')
    # Keep the exchange currency directly dereferenceable by third-party readers.
    sliver = digest(SLIVER.encode())[:16]
    register(sliver,dict(en='Riven Sliver',zh='裂罅碎块',type='材料',game=SLIVER,source='ExportResources',
        summary='完成《Harrow 的枷锁》后，在地球钢铁守望向 Palladino 兑换。旧安魂 I 至 IV 遗物和符合条件的卓越者都是裂罅碎块的来源。',
        reading=dict(sources=[DE,ZH,SHOP,*sources('ExportResources')]),links=['palladino',*old_relics]),
        [SLIVER,'裂罅碎块怎么用','裂罅碎块商店'])
    bridge('palladino',sliver)
