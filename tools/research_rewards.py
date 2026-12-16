"""Separate research milestones, crafted items, recipe drops and dated vendor offers."""
from atlas import digest, encode, paired
from stage_defense import reward_rows
from wiki import data, require


DE = 'https://www.warframe.com/droptables'
PC = 'https://www.warframe.com/en/patch-notes/pc/'
TEMPORAL_ZH = 'https://forums.warframe.com/topic/1443074/'
DEEP_ZH = 'https://forums.warframe.com/topic/1391567/'
CALENDAR_ZH = 'https://forums.warframe.com/topic/1425833/'
BARO_ZH = 'https://www.warframe.com/zh-hans/patch-notes/pc/39-0-0'
DESCENDIA_ZH = 'https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0'
PLAGUE_STAR = 'https://forums.warframe.com/topic/1522892-operation-plague-star-returns-2026-concluded/'
DYNAMIC = 'Dynamic Location Rewards'
ADD = 'Additional Item Drops by Source'
FORMA = '/Lotus/Types/Items/MiscItems/FormaAura'
RECIPE = '/Lotus/Types/Recipes/Components/FormaAuraBlueprint'
PIX = '/Lotus/Types/Items/MiscItems/1999ConquestBucks'
VOSFOR = '/Lotus/Types/Items/MiscItems/DistillPoints'
GOLD_CHANGE = PC+'38-5-2'
POINT_RESTORE = PC+'44-0-3'

TIERS = (
    ('Silver', '白银', (5, 10)),
    ('Gold', '黄金', (20, 31)),
    ('Legendary', '钻石', (34,)),
)
RESEARCH_PINS = {
    'Temporal Archimedea': (
        '48ed110b94a0c5426e902d25b4926dca0216a42db723c7ead7460a403f48f834',
        'a9916aa1d2bebc20a34e1cd8910281d29851029147b7ff076993f50c9f177ecb',
        '3f028fd4fdde9e02f67912c45210f7f1d03268b1ece32a185f13038810f80e24',
    ),
    'Deep Archimedea': (
        'a5cec6dc4cfae196a9624b57925f79ff72c07688da611f612aab322c7ae550dd',
        '1cdd3cedb10a70f89453ae0b4faf76db5d7b1e057949a44270e7d914a70f4949',
        'dcf1ffea918002fd2e528739b8462db40b7e00284c42d2cddf344adc534ba2a1',
    ),
}
SHARDS = dict(zip(('Crimson', 'Azure', 'Amber', 'Emerald', 'Topaz', 'Violet'),
                  ('深红', '蔚蓝', '琥珀', '翡翠', '黄玉', '紫晶')))
BARO_LABELS = {
    '2X Forma': ('成品 Forma', 2), '10X Aya': ('阿耶精华', 10),
    'Orokin Catalyst Blueprint': ('奥罗金催化剂蓝图', 1),
    'Orokin Reactor Blueprint': ('奥罗金反应堆蓝图', 1),
    'Exilus Warframe Adapter': ('战甲特殊功能槽连接器', 1),
    'Exilus Weapon Adapter': ('武器特殊功能槽连接器', 1),
    'Credit Booster': ('24 小时现金加成', 1), 'Resource Booster': ('24 小时资源数量加成', 1),
    'Resource Drop Chance Booster': ('24 小时资源掉落几率加成', 1),
    'Affinity Booster': ('24 小时经验加成', 1), 'Mod Drop Chance Booster': ('24 小时 Mod 掉落几率加成', 1),
    '10X Universal Medallions': ('万用勋章', 10), 'Omni Forma': ('全能 Forma 成品', 1),
    '1000X Ducats': ('杜卡德金币', 1000), '15000 Endo': ('内融核心', 15000),
    '35000X Kuva': ('赤毒', 35000), 'Legendary Core': ('传奇核心', 1),
}


def pinned_pool(db, origin, section, fingerprint):
    rows = reward_rows(db, origin, section)
    values = [(r['stage'], r['reward'], r['gate'], r['percent']) for r in rows]
    require(digest(encode(values)) == fingerprint, origin+' reward pool changed')
    return rows


def extend(db, entries, load, register, bridge):
    lock = data('sources.lock.json')
    exports = [lock['ExportResources_'+lang+'.json']['url'] for lang in ('en','zh')]
    recipes = [lock['ExportRecipes_'+lang+'.json']['url'] for lang in ('en','zh')]
    arcane_ids = {
        'Arcane Escapist': 'arcane-c82d67eff92e71e8',
        'Arcane Hot Shot': 'arcane-b41b75d96ed2d0c4',
        'Arcane Universal Fallout': 'arcane-5414315aabacf237',
        'Melee Duplicate': 'arcane-219c55980ee7024c',
        'Melee Crescendo': 'arcane-5f0063724fb2f13b',
    }
    labels = {}
    for name,key in arcane_ids.items():
        require(entries[key]['en']==name,name)
        labels[name] = entries[key]['zh']
    for name,zh in SHARDS.items():
        labels[name+' Archon Shard'] = zh+'执刑官源力石'
        labels['Tauforged '+name+' Archon Shard'] = 'Tau 融造'+zh+'执刑官源力石'

    resource_names = {FORMA:('Omni Forma','全能 Forma'), PIX:('Pix Chip','贴纸芯片'),
                      VOSFOR:('Vosfor','荧尘'),
                      '/Lotus/Types/Items/MiscItems/ValenceAdapter':('Elemental Vice','元素恶癖')}
    # DE announces this Forma as a public reward despite the inherited Codex hide flag.
    verified = {key:(en['name'],zh['name']) for key,en,zh in paired('ExportResources')
                if key in resource_names and (key==FORMA or not (en['codexSecret'] or zh['codexSecret']))}
    require(verified==resource_names,'research resource identities')
    labels.update({'Elemental Vice':'元素恶癖','Melee Arcane Adapter':'近战武器赋能槽连接器',
                   'Omni Forma':'全能 Forma 成品','Omni Forma Blueprint':'全能 Forma 蓝图',
                   'Orokin Catalyst Blueprint':'奥罗金催化剂蓝图','Orokin Reactor Blueprint':'奥罗金反应堆蓝图',
                   'Eidolon Lens Blueprint':'夜灵晶体蓝图'})
    forma,bp,pix,vosfor = (digest(key.encode())[:16] for key in (FORMA,RECIPE,PIX,VOSFOR))
    kaya = load('Vendors-data')['Vendors']['Kaya']
    vosfor_offers = [r for r in kaya['Offerings'] if isinstance(r,dict) and r.get('1')=='Vosfor']
    require(kaya['Currency']=='Pix Chip' and
            vosfor_offers==[{'1':'Vosfor','2':'Resource','3':6,'4':200,'Prereq':5}],'Kaya Vosfor offer')
    kaya_source = 'https://wiki.warframe.com/w/Module:Vendors/data'
    research_cards = (
        ('temporal-archimedea','Temporal Archimedea','时光科研',PC+'38-5-0',TEMPORAL_ZH,pix,6,9,
         '完成《六人组》，在集团达到 5 级（披萨派对）后，到霍瓦尼亚中央商场找卡娅·维拉斯科。',
         [['15 点','领取一个易撕贴纸包。'],
          ['全能 Forma','白银池给蓝图；黄金和钻石池给成品。PC 38.5.2 更改了后两档的奖励形态。'],
          ['首通声望','PC 38.5.6 起，每周首次完成发放 15,000 六人组声望。']],
         [GOLD_CHANGE,PC+'38-5-6'],['Elite Temporal Archimedea','精英时光科研','时光科研 钻石奖励'],
         [forma,bp,'1999-calendar',*[arcane_ids[name] for name in
                                    ('Arcane Escapist','Arcane Hot Shot','Arcane Universal Fallout')]]),
        ('deep-archimedea','Deep Archimedea','深层科研',PC+'35-5-3',DEEP_ZH,vosfor,20,50,
         '完成《墙中低语》，科维兽达到 5 级后，到解剖圣所二层找殁世械灵。若入口仍锁定，英文 Wiki 另列先完成一次衰退室任务。',
         [['15 点','领取 3 个英择谛灯笼。'],
          ['奖池内容','可查基础源力石、Tau 融造源力石、两款近战赋能和近战赋能槽连接器。']],
         ['https://wiki.warframe.com/w/Deep_Archimedea'],['Elite Deep Archimedea','精英深层科研','深层科研 钻石奖励'],
         [arcane_ids['Melee Duplicate'],arcane_ids['Melee Crescendo']]),
    )
    temporal_rows = []
    for key,en,zh,primary,localized,currency,at28,at37,entry,extra_steps,extra_sources,aliases,links in research_cards:
        reward_rows_all = []
        for (tier,tier_label,points),pin in zip(TIERS,RESEARCH_PINS[en],strict=True):
            origin = f'{en} {tier} Rewards'
            for row in pinned_pool(db,origin,DYNAMIC,pin):
                reward_rows_all.append(dict(row,display=labels[row['reward']],stageLabel=tier_label,
                                            researchPoints=list(points)))
        currency_label = '贴纸芯片' if currency==pix else '荧尘'
        summary = ('连续完成三场任务。白银池可抽全能 Forma 蓝图，黄金和钻石池可抽成品。精英模式的钻石门槛为 34 点。'
                   if currency==pix else '连续完成三场任务。精英模式在 34 点抽取钻石奖励，28 和 37 点分别领取两档荧尘。')
        register(key,dict(en=en,zh=zh,type='任务',
            summary=summary,
            reading=dict(sources=[primary,localized,POINT_RESTORE,DE,*extra_sources],drops=reward_rows_all,
                         eliteUnlockPoints=25,
                         guaranteed=[dict(item=currency,points=28,quantity=at28),
                                     dict(item=currency,points=37,quantity=at37)],steps=[
                ['入口',entry],
                ['当周搜寻脉冲','开启当周入口消耗 2 个搜寻脉冲，与另一项科研及衰退室共用。可重试，每个奖励档位每周领一次。'],
                ['研究点数','白银在 5、10 点，黄金在 20、31 点，钻石在 34 点。同一局按达到的档位结算，跨局点数不累加。'],
                ['精英与资源',f'普通一次打到 25 点后永久解锁精英。精英 28 点档给 {at28} 个{currency_label}，37 点档给 {at37} 个。'],
                ['版本变化','PC 44.0.3 恢复了 34 点钻石和 37 点资源的门槛。每项有效个人参数每场额外计 1 点。'],
                *extra_steps,
            ]),links=[currency,*links]),aliases)
        if currency==pix:
            temporal_rows = reward_rows_all

    register('1999-calendar',dict(en='1999 Calendar',zh='1999 日历',type='机制',
        summary='从石榴 2 代电脑打开 1999 日历，依次完成霍瓦尼亚待办事项并领取日历礼物。礼物按当前日历随机生成。',
        reading=dict(sources=[PC+'38-0-0',CALENDAR_ZH,PC+'38-5-0',TEMPORAL_ZH],steps=[
            ['推进待办','优先做日历高亮的待办事项。进任务后可以在暂停菜单的「挑战」查看待办进度。'],
            ['领取奖励','选择礼盒标记。每月有两个奖励位置，实际可选货品查看本季日历。'],
            ['每周换季','北京时间每周一 08:00 换季，未完成的待办进度不带到下一季。'],
            ['全能 Forma 蓝图','PC 38.5 将旧光环 Forma 货品改为全能 Forma 蓝图，并调整到稀有池。公告未给出精确概率。'],
        ]),links=[bp,'temporal-archimedea']),['1999年历','1999 年历','霍瓦尼亚日历','1999 日历全能 Forma'])

    baro_rows = pinned_pool(db,'Void Surplus',ADD,
                             'b7635cdad82681caa65f25ae898ea2e33343a5210c195dd4dc30ce472f371778')
    for row in baro_rows:
        row['display'],row['quantity'] = BARO_LABELS[row['reward']]
    register('void-surplus',dict(en='Void Surplus',zh='虚空余货',type='宝箱',
        summary='Baro Ki’Teer 每次来访时可用 50,000 现金购买一个虚空余货。箱内全能 Forma 成品的单箱概率为 2.50%。',
        reading=dict(sources=[BARO_ZH,DE],drops=baro_rows,steps=[
            ['费用和限额','到 Baro 当次所在中继站购买，每次造访限购 1 箱。'],
            ['箱内奖励','打开后抽一项常规奖励。Ki’Teer 尊荣头环使用额外机会，概率口径独立。'],
        ]),links=[forma,'forma']),['Baro 虚空余货','Baro Void Surplus','虚空余货掉落'])

    descent = pinned_pool(db,'The Descendia: Rare Rewards (Steel Path)',DYNAMIC,
                           'c38bf882957f6cf300243ab8126b02b0be783be5f392799cc1d8c0a1ba77d825')
    for row in descent:
        row.update(display=labels[row['reward']],stageLabel='钢铁之路 · 第 21 层')
    register('descendia-steel-final',dict(en='The Descendia Steel Path Final Rewards',zh='沉沦之地钢铁之路终层',type='任务',
        summary='从深溯池进入钢铁之路沉沦之地，通关第 21 层炼狱后抽取终层稀有奖励。全能 Forma 蓝图的原表单次概率为 19.36%。',
        reading=dict(sources=[DESCENDIA_ZH,PC+'41-0-0',DE],drops=descent,steps=[
            ['奖励范围','以下为钢铁之路终层稀有池。普通难度、沿途奖励与任务蓝图各有独立规则。'],
            ['轮换', '普通与钢铁之路奖励分别按周重置，北京时间每周一 08:00。'],
        ]),links=[bp]),['沉沦之地','The Descendia','沉沦之地全能 Forma','沉沦之地 钢铁之路 21'])

    arbitration = entries['mission-arbitrations']
    arbitration['reading']['sources'].append(BARO_ZH)
    arbitration['reading']['steps'].insert(0,['仲裁解锁','到冥王星的阋神星接合点，完成「装备一个专精晶体」任务。'])
    arbitration_bp = [r for r in reward_rows(db,'Arbitrations',DYNAMIC) if r['reward']=='Omni Forma Blueprint']
    require([(r['stage'],r['percent'],r['gate']) for r in arbitration_bp]==
            [('Rotation A','1.00',None),('Rotation B','2.00',None),('Rotation C','4.50',None)],'Arbitrations Omni Forma')
    for row in arbitration_bp:
        row.update(display=labels[row['reward']],stageLabel={'Rotation A':'A 轮','Rotation B':'B 轮','Rotation C':'C 轮'}[row['stage']])
    arbitration['reading']['drops'] = arbitration_bp
    raw_chest, = [r for r in entries['icebind-crested-chest']['reading']['drops'] if r['reward']=='Omni Forma']
    require((raw_chest['stage'],raw_chest['percent'])==('Rotation A','10.00'),'Crested chest Omni Forma')
    raw_chest['display'] = labels['Omni Forma']
    source_labels = {
        'Temporal Archimedea Silver Rewards':'时光科研',
        'Temporal Archimedea Gold Rewards':'时光科研',
        'Temporal Archimedea Legendary Rewards':'时光科研',
        'Arbitrations':'仲裁',
        'The Descendia: Rare Rewards (Steel Path)':'沉沦之地',
        'The Icebind: Crested Frozen Chests':'凝寒冰冠宝箱',
        'Void Surplus':'虚空余货',
    }
    acquisition_rows = [*temporal_rows,*arbitration_bp,*descent,raw_chest,*baro_rows]
    built_drops = [dict(r,display=source_labels[r['origin']]) for r in acquisition_rows if r['reward']=='Omni Forma']
    blueprint_drops = [dict(r,display=source_labels[r['origin']]) for r in acquisition_rows if r['reward']=='Omni Forma Blueprint']
    require((len(built_drops),len(blueprint_drops))==(4,5),'Omni Forma distinct rewards')
    register(forma,dict(en='Omni Forma',zh='全能 Forma',type='材料',game=FORMA,source='ExportResources',
        summary='用全能 Forma 将一个 Mod 槽改为通用极性，Umbra 极性除外。时光科研黄金、钻石奖池可直接抽到成品。',
        reading=dict(sources=[DE,PC+'38-5-0',GOLD_CHANGE,BARO_ZH,PC+'44-1-0',
                              'https://wiki.warframe.com/w/Omni_Forma',PLAGUE_STAR,*exports],drops=built_drops,steps=[
            ['成品入口','时光科研黄金、钻石、凝寒冰冠宝箱额外奖励，以及 Baro 的虚空余货。各概率对应一次独立开奖。'],
            ['直接购买','可在游戏内商店购买成品。Tau 的娜塔喀萨也曾上架成品，材料和限额见有日期的货单实录。'],
            ['制造','先取得全能 Forma 蓝图，再去铸造厂。普通 Forma 与全能 Forma 使用不同配方。'],
            ['历史活动','2026 年的瘟疫之星曾提供成品，每位玩家限购 1 个。该活动已结束。'],
            ['旧称','PC 38.5 将光环 Forma 改名为全能 Forma。旧攻略里出现的光环 Forma 需看当时的来源版本。'],
        ]),links=[bp,'temporal-archimedea','icebind-crested-chest','void-surplus']),
        [FORMA,'全能 Forma 成品','Omni Forma Built','光环 Forma','Aura Forma','全能 Forma 怎么获得'])
    left,right = next((x,y) for key,x,y in paired('ExportRecipes') if key==RECIPE)
    require(left==right and not left['codexSecret'] and
            (left['resultType'],left['buildPrice'],left['buildTime'],left['num'])==(FORMA,100000,86400,1),
            'Omni Forma recipe output')
    ingredients = [(i['ItemType'],i['ItemCount']) for i in left['ingredients']]
    require(ingredients==[('/Lotus/Types/Items/MiscItems/Forma',4),('/Lotus/Types/Items/MiscItems/ArgonCrystal',1),
                          ('/Lotus/Types/Items/MiscItems/Alertium',10)],'Omni Forma recipe inputs')
    register(bp,dict(en='Omni Forma Blueprint',zh='全能 Forma 蓝图',type='蓝图',game=RECIPE,source='ExportRecipes',
        summary='可从仲裁轮次、时光科研白银池、钢铁之路沉沦之地终层取得，也可能出现在 1999 日历。取得蓝图后需铸造。',
        reading=dict(sources=[DE,PC+'38-5-0',GOLD_CHANGE,DESCENDIA_ZH,*recipes],drops=blueprint_drops,steps=[
            ['日历领取','查看 1999 日历的礼盒。此来源无精确公开掉率。'],
            ['铸造','消耗 4 个普通 Forma、1 个氩结晶、10 个泥炭萃取物及 100,000 现金。耗时 24 小时，产出 1 个全能 Forma。'],
        ]),links=[forma,'mission-arbitrations','temporal-archimedea','descendia-steel-final','1999-calendar','forma']),
        [RECIPE,'全能 Forma 蓝图哪里刷','光环 Forma 蓝图','Aura Forma Blueprint'])

    register(pix,dict(en='Pix Chip',zh='贴纸芯片',type='材料',game=PIX,source='ExportResources',
        summary='精英时光科研的 28 点和 37 点档分别给 6 个、9 个贴纸芯片。重复的易撕贴纸也是来源。',
        reading=dict(sources=[TEMPORAL_ZH,POINT_RESTORE,kaya_source,*exports],steps=[
            ['用途','到霍瓦尼亚中央商场找卡娅·维拉斯科，可兑换易撕贴纸包等商品。'],
            ['兑换荧尘','六人组 5 级可用 6 个贴纸芯片兑换 200 荧尘。价格对照锁定的商人资料。'],
        ]),links=['temporal-archimedea',vosfor]),[PIX,'贴纸芯片怎么刷','卡娅贴纸','Peely Pix Chips'])
    frozen, = [r for r in entries['icebind-frozen-chest']['reading']['drops'] if r['reward']=='200X Vosfor']
    require(frozen['quantity']==200,'Icebind Vosfor bundle')
    register(vosfor,dict(en='Vosfor',zh='荧尘',type='材料',game=VOSFOR,source='ExportResources',
        summary='在解剖圣所找洛德，将多余赋能分解成荧尘，再兑换赋能组合包。精英深层科研的 28、37 点档也各有荧尘奖励。',
        reading=dict(sources=[DEEP_ZH,POINT_RESTORE,'https://www.warframe.com/zh-hans/news/warframe8',
                              kaya_source,'https://wiki.warframe.com/w/Vosfor',CALENDAR_ZH,DE,*exports],
            drops=[dict(frozen,display='冰封羁绊 · 外围冰封宝箱')],steps=[
                ['精英深层科研','28 点档给 20 个，37 点档给 50 个。按达成的档位领取。'],
                ['卡娅的商店','六人组 5 级可用 6 个贴纸芯片换 200 荧尘。按固定商人记录核对。'],
                ['霍瓦尼亚对战','在韦尔沃德区和韦尔沃德下城区的对战中可取得荧尘，结算随入口、难度和胜负变化。'],
                ['日历礼物','英文 Wiki 记载 1999 日历的礼物选项可能提供 200 荧尘，实际选项以当前日历为准。'],
                ['娜塔喀萨','在商人货单实录中可见 5 份、每份 200 的限购礼包。日期和兑换材料可点入对应货单查看。'],
            ]),links=['deep-archimedea','icebind-frozen-chest','natahgasa',pix,'1999-calendar']),
        [VOSFOR,'赋能分解','荧尘怎么刷','荧尘兑换'])

    for key in [*(r[0] for r in research_cards),'1999-calendar','void-surplus','descendia-steel-final',
                forma,bp,pix,vosfor]:
        for target in entries[key]['links']:
            bridge(target,key)
    bridge('temporal-archimedea','deep-archimedea')
    bridge('deep-archimedea','temporal-archimedea')
    bridge('natahgasa',forma)
    bridge(forma,'natahgasa')
