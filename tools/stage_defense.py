"""Bind Stage Defense equipment, enemy drops and the separate Heartstrings shop."""
from atlas import digest, paired
from wiki import require

RELEASE = 'https://www.warframe.com/en/patch-notes/pc/38-5-0'
ZH = 'https://forums.warframe.com/topic/1443074/'
BOOSTER_FIX = 'https://www.warframe.com/en/patch-notes/pc/38-5-1'
BOUNTY_FIX = 'https://www.warframe.com/en/patch-notes/pc/38-5-6'
SHOP_VIDEO = 'https://www.youtube.com/watch?v=AnkkzHkAClM&t=92s'
SHOP_WIKI = 'https://wiki.warframe.com/w/Flare'
DROP_SOURCE = 'https://www.warframe.com/droptables'
NODE = 'be5ddb4235dd06e3'
TEMPLE = 'c3d2feb7aecb9895'
RIOT = '6f7d41c42cb50f5c'
MISSION = 'Höllvania/Solstice Square (Defense)'
SCREAMER = 'Scaldra Screamer'
RESOURCE = '/Lotus/Types/Gameplay/1999Wf/Resources/1999ResourceDefense'
BLUEPRINTS = {
    'Temple Blueprint': ('Temple 主蓝图', 195),
    'Temple Neuroptics Blueprint': ('Temple 头部神经光元蓝图', 65),
    'Temple Chassis Blueprint': ('Temple 机体蓝图', 65),
    'Temple Systems Blueprint': ('Temple 系统蓝图', 65),
    'Riot-848 Blueprint': ('暴乱-848 主蓝图', 120),
    'Riot-848 Barrel Blueprint': ('暴乱-848 枪管蓝图', 60),
    'Riot-848 Receiver Blueprint': ('暴乱-848 枪机蓝图', 60),
    'Riot-848 Stock Blueprint': ('暴乱-848 枪托蓝图', 60),
}
ARCANES = {
    'Arcane Truculence': 'arcane-6a619c18f4189ac1',
    'Melee Doughty': 'arcane-188a6c9c383cea15',
    'Arcane Bellicose': 'arcane-525115aed73a9e69',
    'Arcane Camisado': 'arcane-9a22b4b62eb6a2e5',
    'Secondary Enervate': 'arcane-4355e3b990c7f4e5',
    'Primary Crux': 'arcane-a66207fdfd327240',
    'Arcane Impetus': 'arcane-0262299394b8a786',
    'Arcane Crepuscular': 'arcane-f32618140359fa93',
}


def reward_rows(db, origin, section):
    return [dict(origin=origin, section=section, stage=stage, gate=gate, reward=reward,
                 percent=rate, block=block, pos=pos)
            for stage,gate,reward,rate,block,pos in db.execute(
                'select stage,gate,reward,percent,block,pos from rewards '
                'where origin=? and section=? order by block,pos', (origin,section))]


def extend(db, entries, load, register, bridge):
    mission, shop, enemy = 'stage-defense', 'flare-memorabilia', 'scaldra-screamer'
    currency = digest(RESOURCE.encode())[:16]
    require(entries[NODE]['game']=='SolNode858' and entries[NODE]['zh']=='至日广场', NODE)
    require(entries[TEMPLE]['en']=='Temple' and entries[RIOT]['en']=='Riot-848'
            and 'reading' not in entries[RIOT], 'Stage Defense equipment')
    (en,zh), = [(en['name'],zh['name']) for key,en,zh in paired('ExportResources')
                if key==RESOURCE and not (en.get('codexSecret') or zh.get('codexSecret'))]
    require((en,zh)==('Beating Heartstrings','律动心弦'), RESOURCE)

    vendor = load('Vendors-data')['Vendors']['Flare']
    offers = [(o['1'],o['3']) for o in vendor['Offerings']
              if isinstance(o,dict) and o.get('2')=='Blueprint' and o.get('4')==1 and o.get('1') in BLUEPRINTS]
    require(vendor['Currency']==en and len(offers)==len(BLUEPRINTS)
            and dict(offers)=={name:cost for name,(_,cost) in BLUEPRINTS.items()}, 'Flare blueprint prices')

    rows = [r for r in reward_rows(db, MISSION, 'Missions') if r['reward'] in BLUEPRINTS]
    rates = {'Rotation A':'0.97','Rotation B':'1.98','Rotation C':'4.23'}
    require(len(rows)==24 and {(r['stage'],r['percent'],r['reward'],r['gate']) for r in rows}==
            {(stage,rate,name,None) for name in BLUEPRINTS for stage,rate in rates.items()}, MISSION)
    for r in rows:
        r['display'] = BLUEPRINTS[r['reward']][0]
    sources = [RELEASE,ZH,DROP_SOURCE]
    register(mission,dict(en='Stage Defense',zh='舞台防御',type='任务',
        summary='在霍瓦尼亚的至日广场保护弗莱尔和丽兹。每 3 波结算一次，按 A、A、B、C 循环，第 12 波完成后首次结算 C 轮。',
        reading=dict(sources=[*sources,BOUNTY_FIX],drops=rows,steps=[
            ['解锁与进入','完成《六人组》，将集团升至 4 级（新鲜出炉）。在石榴 2 代电脑打开行路通并选择至日广场。'],
            ['奖励轮次','前四次结算对应第 3、6、9、12 波。以舞台防御赏金进入时，还要完成面板要求的额外目标。'],
            ['蓝图与律动心弦','下列原表行是 Temple 和暴乱-848 的蓝图奖励。轮次结算还会获得律动心弦，可找弗莱尔兑换缺件。'],
            ['尖啸者','每轮最后一波注意炽蛇军尖啸者。击败它有独立的赋能掉落，概率见敌人词条。'],
        ])),['舞台防御 C 轮','至日广场 C 轮','Solstice Square Defense','Stage Defense Rotation C','Temple 去哪里刷'])

    register(shop,dict(en='Flare Varleon',zh='弗莱尔',type='商人',
        summary='六人组达到 4 级（新鲜出炉）后，到霍瓦尼亚中央商场老圆桌酒吧后方的舞台找弗莱尔兑换。',
        reading=dict(sources=[RELEASE,ZH,SHOP_WIKI,SHOP_VIDEO],steps=[
            ['Temple','主蓝图 195 个律动心弦，头部神经光元、机体、系统各 65 个。四张全换共 390 个。'],
            ['暴乱-848','主蓝图 120 个律动心弦，枪管、枪机、枪托各 60 个。四张全换共 300 个。'],
        ])),['Flare','Flare Memorabilia','弗莱尔的纪念品店','弗莱尔兑换','Temple 兑换价格'])
    register(currency,dict(en=en,zh=zh,game=RESOURCE,source='ExportResources',type='材料',
        summary='在至日广场完成任意一轮舞台防御可取得律动心弦。用它在霍瓦尼亚中央商场兑换 Temple 和暴乱-848 的蓝图。',
        reading=dict(sources=[RELEASE,ZH,BOOSTER_FIX],steps=[
            ['取得','舞台防御每 3 波结算一轮，撤离时领取。实际数量以该局结算为准。资源数量加成不会放大轮次发放。'],
            ['使用','找弗莱尔兑换所缺的主蓝图或部件，也可查看纪念品。'],
        ])),[RESOURCE,'律动心弦怎么刷','律动心弦兑换'])
    enemy_rows = reward_rows(db, SCREAMER,'Mod Drops by Source')
    require(len(enemy_rows)==8 and {(r['reward'],r['gate'],r['percent'],r['stage']) for r in enemy_rows}==
            {(name,'Mod Drop Chance: 100.00%','12.50','') for name in ARCANES}, SCREAMER)
    for r in enemy_rows:
        key = ARCANES[r['reward']]
        card = entries[key]
        require(card['en']==r['reward'] and DROP_SOURCE in card['reading']['sources'], key)
        drops = card['reading'].setdefault('drops',[])
        r['display'] = card['zh']
        require(not any(d['origin']==SCREAMER for d in drops),key)
        drops.append(dict(r,display='炽蛇军尖啸者 · 至日广场'))
    register(enemy,dict(en=SCREAMER,zh='炽蛇军尖啸者',type='敌人',
        summary='在至日广场舞台防御的轮次末波出现。抢在它引爆前击杀，可从自己的掉落池获得一种赋能。',
        reading=dict(sources=sources,drops=enemy_rows,steps=[
            ['掉落条件','击败尖啸者后进入赋能掉落池，DE 原表表头为 100%。池内八种赋能各 12.50%。'],
        ])),['尖啸者赋能','舞台防御 尖啸者','至日广场赋能'])
    entries[RIOT]['reading'] = dict(sources=[*sources,SHOP_WIKI],drops=[
        dict(r) for r in rows if r['reward'].startswith('Riot-848 ')
    ],steps=[['轮次奖励','在至日广场按 A、A、B、C 循环结算。主蓝图与三个部件都在三种轮次奖池中。'],
             ['兑换蓝图','在六人组 4 级后到弗莱尔处，主蓝图 120 个律动心弦，枪管、枪机、枪托各 60 个。']])
    for a,b in [(mission,key) for key in (NODE,TEMPLE,RIOT,shop,currency,enemy)] + [
        (shop,currency),(shop,TEMPLE),(shop,RIOT),*((enemy,key) for key in ARCANES.values()),
    ]:
        bridge(a,b)
        bridge(b,a)
