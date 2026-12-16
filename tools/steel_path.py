"""Current Steel Path gates, fixed reward conditions and verified Teshin offers."""
from atlas import digest, paired
from stage_defense import reward_rows
from wiki import data, require

DE = 'https://www.warframe.com/droptables'
STAR_CHART = 'https://www.warframe.com/zh-hans/news/the-star-chart-zh-hans'
ACCESS = 'https://www.warframe.com/en/patch-notes/pc/38-5-3'
CHECKLIST = 'https://www.warframe.com/zh-hans/patch-notes/pc/39-1-0'
DEEPMINES = 'https://www.warframe.com/en/patch-notes/pc/41-0-0'
DUVIRI_ZH = 'https://www.warframe.com/zh-hans/news/intro-au-paradoxe-duviri'
TAU = 'https://www.warframe.com/en/patch-notes/pc/45-0-0'
ACOLYTE = 'https://forums.warframe.com/topic/1236257-update-295-deimos-arcana/'
INCNUMBER = 'https://www.warframe.com/en/patch-notes/pc/35-5-0'
INCPRICE = 'https://www.warframe.com/en/patch-notes/pc/30-5-0'
RAIL_RELEASE = 'https://www.warframe.com/en/patch-notes/pc/43-0-0'
RAIL = 'https://www.warframe.com/en/patch-notes/pc/43-0-6'
FISSURE = 'https://www.warframe.com/en/patch-notes/pc/32-0-0'
SHOP_CAP = 'https://www.warframe.com/en/patch-notes/pc/32-3-0'
PATH_WIKI = 'https://wiki.warframe.com/w/The_Steel_Path'
ESSENCE_WIKI = 'https://wiki.warframe.com/w/Steel_Essence'
VENDORS = 'https://wiki.warframe.com/w/Module:Vendors/data'
ESSENCE = '/Lotus/Types/Items/MiscItems/SteelEssence'
CIPHER = '/Lotus/Types/Items/MiscItems/RivenIdentifier'
ACOLYTES = ('Angst','Malice','Mania','Misery','Torment','Violence')
HOKRA = ('Hokra-Zef','Hokra-Vekk','Hokra-Skoth','Hokra-Ruuv','Hokra-Sten')
DUVIRI = ('1f2cb12c5cac934d','162edd3bca80f782','5b1d81140ec05db9')

# Use offer type and ID where the pinned catalog exposes one. A bundle has a
# vendor identity of its own and is not a loose relic or an ordinary blueprint.
OFFERS = {
    'Veiled Riven Cipher': ('Item','裂罅破解器',20,1,1,CIPHER),
    'Kuva': ('Resource','赤毒',15,10000,25,'/Lotus/Types/Items/MiscItems/Kuva'),
    'Relic Pack': ('Item','遗物组合包',15,1,25,None),
    'Primary Arcane Adapter': ('Item','主要武器赋能槽连接器',15,1,None,None),
    'Secondary Arcane Adapter': ('Item','次要武器赋能槽连接器',15,1,None,None),
    'Stance Forma Blueprint': ('Blueprint','架式 Forma 蓝图',10,1,None,None),
    'Counterbalance': ('Mod','制衡',35,1,None,'/Lotus/Upgrades/Mods/Shotgun/WeaponRecoilReductionMod'),
}


def teshin_offers(load, essence):
    vendor = load('Vendors-data')['Vendors']['The Steel Path Honors']
    require(vendor['Currency']=='Steel Essence','Teshin shop currency')
    rows = {r.get('1') if isinstance(r,dict) else r[0]:r for r in vendor['Offerings']}
    require(len(rows)==len(vendor['Offerings']),'Teshin shop duplicate')
    offers = []
    steps = []
    for en,(category,zh,price,count,weekly,game) in OFFERS.items():
        row = rows[en]
        if isinstance(row, dict):
            require(row['Timer']==604800 and weekly==1,en)
            actual = (row['2'], row['3'], row['4'])
        else:
            actual = (row[1], row[2], row[3] if len(row)==4 else 1)
        require(actual==(category,price,count),en+' price or quantity')
        out = dict(en=en,zh=zh,currency=essence,price=price,quantity=count,source=VENDORS)
        if game:
            out['game']=game
        cap = ''
        if weekly is not None:
            out.update(limit=weekly,period='weekly',limitSource=SHOP_CAP if weekly==25 else INCPRICE)
            cap = f'，每周限购 {weekly} 份'
        if en == 'Relic Pack':
            out['relicsPerPack']=3
        offers.append(out)
        amount = f'每份 {count:,} 个，' if count!=1 else ('每包 3 枚，' if en=='Relic Pack' else '')
        steps.append([zh,f'{amount}需 {price} 个钢铁精华{cap}。'])
    return offers,steps


def extend(db, entries, load, register, bridge):
    lock = data('sources.lock.json')
    sources = [lock[f'ExportResources_{lang}.json']['url'] for lang in ('en','zh')]
    minerals = {key:(en,zh) for key,en,zh in paired('ExportResources') if key in (ESSENCE, CIPHER)}
    essence = digest(ESSENCE.encode())[:16]
    cipher = digest(CIPHER.encode())[:16]
    for path,label in ((ESSENCE,'钢铁精华'),(CIPHER,'裂罅破解器')):
        require(minerals[path][1]['name']==label and
                not any(r.get('codexSecret') for r in minerals[path]),path)
    require(entries['72cf3052a04e9965']['game']==OFFERS['Counterbalance'][-1]
            and entries['0096642b501ba648']['game']==OFFERS['Kuva'][-1], 'Teshin stable offer identities')
    for key, node in zip(DUVIRI,('SolNode236','SolNode237','SolNode238'),strict=True):
        require(entries[key]['game']==node,node)

    register('steel-path',dict(en='The Steel Path',zh='钢铁之路',type='指南',
        summary='完成《新纪之战》前的所需始源星图节点，然后到中继站找 Teshin 解锁。从导航右侧切换难度。还缺哪些任务、段位和星球，优先查看 Teshin 的提示。',
        reading=dict(sources=[STAR_CHART,ACCESS,CHECKLIST,DEEPMINES,DUVIRI_ZH,PATH_WIKI,TAU,RAIL_RELEASE],steps=[
            ['查还缺什么','在任意中继站与 Teshin 对话，选择「钢铁之路？」。他每次列出最多 3 颗尚有未完成节点的星球，并提示缺少的系列任务与精通段位。'],
            ['始源星图的前置','完成《新纪之战》前的所需普通星图节点。扎里曼、阿尔布雷希特的实验室、霍瓦尼亚及深矿赏金无需为了这一步全部打完。'],
            ['双衍王境','先解锁始源星系的钢铁之路，再完成《双衍悖论》，以及普通难度的双衍历程、孤独纪事和无尽回廊。'],
            ['Tau 星系','始源钢铁之路解锁后，已推进《Tau》到可访问的地区也可切换。佩里塔按顺序开图，熔城赏金在接取面板里另选难度。'],
            ['航道星舰','先解锁始源钢铁之路，然后完成要挑战的航道星舰节点的普通难度，即可在该节点选择钢铁之路。'],
            ['怎么开启新节点','常规钢铁星图沿相邻节点逐个推进。完成一场钢铁之路每日警报也可解锁对应节点。'],
        ]),links=['steel-incursions','steel-railjack','steel-tau','teshin-steel-shop',essence,*DUVIRI]),
        ['Steel Path','SP','怎么解锁钢铁之路','钢铁之路怎么开','Teshin 钢铁之路','双衍钢铁之路怎么解锁'])
    register('steel-incursions',dict(en='Steel Path Incursions',zh='钢铁之路侵袭',type='任务',
        summary='星图切到钢铁之路，在右上角警报页接取。每场完成可得 5 个钢铁精华，并可解锁该节点。',
        reading=dict(sources=[ACOLYTE,INCPRICE,INCNUMBER,TAU,PATH_WIKI],
            completion=dict(item=essence,quantity=5,source=INCPRICE,unlocksNode=True),
            steps=[['在哪接取','切到钢铁之路后打开星图右上角的世界状态窗口，在警报里查找。出现 Tau 警报时，到 Tau 导航查看。'],
                   ['如何结算','每场完成固定给 5 个钢铁精华。途中击败追随者或霍克拉兄弟的拾取奖励独立结算。'],
                   ['额外警报','更新 35.5 增加了扎里曼或阿尔布雷希特实验室的专属轮换。能接取哪些任务以当前星图为准。']]),
        links=['steel-path','steel-tau',essence]),['Steel Path Incursion','钢铁之路每日警报','钢铁之路每日','钢铁警报'])

    drops = []
    for origin in (*ACOLYTES,*HOKRA):
        row, = [r for r in reward_rows(db,origin,'Resource Drops by Source') if r['reward']=='Steel Essence']
        require((row['gate'],row['percent'],row['stage'])==('Resource Drop Chance: 100.00%','100.00',''), origin)
        drops.append(dict(row,rewardGame=ESSENCE,quantity=2,
                          display=origin,stageLabel='击败后拾取'))
    quantities = (
        ('incursion',5,INCPRICE,'steel-incursions'),
        ('railjack-completion',2,RAIL,'steel-railjack'),
        ('own-relic-opened',1,FISSURE,'tau-fissure'),
        ('fornax-bounty-completion',1,TAU,'steel-tau'),
    )
    register(essence,dict(en='Steel Essence',zh='钢铁精华',type='材料',game=ESSENCE,source='ExportResources',
        summary='可从钢铁之路每日警报、追随者、霍克拉兄弟以及指定任务结算获得。在中继站找 Teshin 兑换。',
        reading=dict(sources=[DE,*sources,ACOLYTE,INCPRICE,RAIL,FISSURE,TAU,ESSENCE_WIKI],drops=drops,
            fixedRewards=[dict(kind=k,quantity=v,source=url,route=route) for k,v,url,route in quantities],
            steps=[['每日警报','每场完成给 5 个。在星图右上角查看当天警报。'],
                   ['途中击败','始源系追随者、Tau 霍克拉兄弟每次击败掉落 2 个，需要拾取。下表逐一列出 DE 原表来源。'],
                   ['航道星舰','PC 43.0.6 起，钢铁航道星舰成功结算固定给 2 个。该热修移除了卓越者掉落钢铁精华的途径。'],
                   ['裂缝与赏金','钢铁裂缝成功开启自己的遗物给 1 个。熔城钢铁之路赏金每场成功结算另给 1 个。'],
                   ['用在哪里','去中继站找 Teshin。赤毒、遗物包和裂罅破解器各有自己的每周限购。']]),
        links=['teshin-steel-shop','steel-incursions','steel-railjack','steel-tau','steel-path','hokra-brothers','tau-fissure']),
        [ESSENCE,'钢精','钢铁精华怎么刷','钢铁精华哪里换'])

    register('steel-railjack',dict(en='Steel Path Railjack',zh='航道星舰钢铁之路',type='指南',
        summary='先解锁始源钢铁之路，并完成目标航道星舰节点的普通难度。完成钢铁难度任务后固定获得 2 个钢铁精华。',
        reading=dict(sources=[RAIL,RAIL_RELEASE],completion=dict(item=essence,quantity=2,source=RAIL),
            trophy=dict(item=essence,quantity=50,source=RAIL_RELEASE,once=True),
            steps=[['节点解锁','普通难度按节点完成。相应的钢铁难度入口会出现在航道星舰星图。'],
                   ['单场奖励','自 43.0.6 起，钢铁精华随任务结算发放。首发时的卓越者掉落规则已被移除。'],
                   ['星图奖杯','达成航道星舰钢铁之路全图可获得一座奖杯和 50 个钢铁精华。自由飞行、宿敌最终对决、忍力和维纳的任务不计入。'],
                   ['任务强化','航道星舰任务的敌人等级加成是 +50。常规钢铁星图的 Mod 掉落几率加成不会应用到该模式。']]),
        links=['steel-path',essence,'pontis-tower']),
        ['钢铁航道星舰','钢铁之路航道星舰','航道星舰钢铁精华','航道星舰钢铁奖杯'])

    offers, steps = teshin_offers(load,essence)
    steps.extend([['每周轮换','额外的一件轮换商品可在当周购买一次，例如轮值时用 150 个钢铁精华购买 Umbra Forma 蓝图。实际轮值看 Teshin 商店。']])
    register('teshin-steel-shop',dict(en='The Steel Path Honors',zh='Teshin 钢铁之路商店',type='商人',
        summary='可在任意中继站向 Teshin 兑换。常驻商品和每周轮换商品分别查看。',
        reading=dict(sources=[ACOLYTE,INCPRICE,SHOP_CAP,ESSENCE_WIKI,VENDORS],offers=offers,steps=steps),
        links=[essence,cipher,'0096642b501ba648','72cf3052a04e9965','steel-path']),
        ['Teshin 商店','钢铁之路商店','Teshin Steel Path Honors','钢精兑换','钢铁精华商店'])
    register(cipher,dict(en='Veiled Riven Cipher',zh='裂罅破解器',type='道具',game=CIPHER,source='ExportResources',
        summary='可直接揭开一张未揭开的裂罅 Mod。Teshin 的钢铁之路商店每周可用 20 个钢铁精华换一个。',
        reading=dict(sources=[*sources,INCPRICE,VENDORS],exchange=dict(currency=essence,merchant='teshin-steel-shop',
            price=20,quantity=1,period='weekly',limit=1,source=VENDORS),
            steps=[['怎么使用','在 Mod 界面选中尚未揭开的裂罅 Mod，再使用裂罅破解器跳过挑战。'],
                   ['钢铁之路商店','到中继站找 Teshin 查看当前每周兑换。另可在钢铁守望找 Palladino。']]),
        links=['teshin-steel-shop','palladino',essence]),[CIPHER,'裂罅直接揭开','裂罅破解'])
    for target in (*DUVIRI,'steel-tau'):
        bridge(target,'steel-path')
    for target in ('steel-tau','hokra-brothers','tau-fissure'):
        bridge(target,essence)
    bridge('pontis-tower','steel-railjack')
    for target in ('palladino','0096642b501ba648','72cf3052a04e9965'):
        bridge(target,'teshin-steel-shop' if target!='palladino' else cipher)
