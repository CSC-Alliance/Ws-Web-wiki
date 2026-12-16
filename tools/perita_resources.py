"""Reviewed Perita medallions, with DE mission and defeated-enemy rows kept separate."""
from collections import defaultdict
from atlas import digest,encode,paired
from wiki import require


UPDATE='https://www.warframe.com/en/patch-notes/pc/45-0-0'
UPDATE_ZH='https://forums.warframe.com/topic/1534725/'
HOTFIX_2='https://www.warframe.com/en/patch-notes/pc/45-0-2'
HOTFIX='https://www.warframe.com/en/patch-notes/pc/45-0-3'
DE='https://www.warframe.com/droptables'
BASE='/Lotus/Types/Gameplay/TauHighMoon/Pickups/HMSyndicateMedallion'
GUIDE='perita-specimens'
RANK_VIDEO='https://www.youtube.com/watch?v=Um56Kd0k1EA&t=8s'
SPECIMENS=(
    ('A','Coleoptera Lashalus','拉沙利鞘翅虫',500),
    ('B','Coprophage Feaster','食粪饕客',1000),
    ('C','Blattodea Skitter','蜚蠊疾行者',2000),
    ('D','Mantodea Imperatrix','螳螂女皇',2500),
    ('E','Apexis Gouger','顶级开膛手',2500),
    ('F','Vespidae Lashalus','拉沙利胡蜂',5000),
)
MISSIONS={
    'Perita/Olivine (Exterminate)':'olivine',
    'Perita/Ooid (Survival)':'sandstorm',
    'Perita/Coral  (Defense)':'harvest',
    'Perita/Silica (Mobile Defense)':'engineer',
    'Perita/Basalt (Convoy)':'convoy',
    'Perita/Garnet (Assassination)':'garnet',
}
ENEMIES={'Ancient Thumper':'远古重击者','Sandstorm Commander':'Sandstorm Commander'}
THUMPER_STEEL='从 PC 45.0.2 起，钢铁之路击败远古重击者，固定掉 1 份拉沙利胡蜂。'
THUMPER='远古重击者的击杀奖励包含 1 份标本。PC 45.0.2 已调整击杀奖励；未标难度的掉落表仍仅列蜚蠊疾行者和螳螂女皇，各占池内 50%。普通难度的当前品种和概率仍需实机确认。石榴石任务结算另列。'
TURN_IN='带回世界播种器绿洲，交给卡图拉斯特换取裂刃部落声望。部分标本也用于提升集团等级。'


def drops(db,entries):
    rewards=[en for _,en,_,_ in SPECIMENS]
    rows=db.execute("""select reward,section,origin,stage,gate,percent,block,pos from rewards
            where reward in (?,?,?,?,?,?) order by block,pos""",rewards).fetchall()
    identity=sorted((r[:6] for r in rows),key=encode)
    require(digest(encode(identity))=='019ef4abcbd8461dcabdfaf7ab2a86e61cad421e11d119acf36ba7c29cade8fe',
            'review changed Perita specimen drop rows')
    order={n:i for i,n in enumerate([*MISSIONS,*ENEMIES])}
    result=defaultdict(list)
    for en,section,origin,stage,gate,percent,block,pos in sorted(rows,key=lambda r:order[r[2]]):
        if section=='Missions':
            topic=entries[MISSIONS[origin]]
            display=topic['details']['node']+' · '+topic['zh']
        else:
            display=ENEMIES[origin]
        result[en].append(dict(section=section,origin=origin,display=display,
                               stage=stage,gate=gate,percent=percent,block=block,pos=pos))
    return result


def cards(db,entries):
    result=drops(db,entries)
    sources=[UPDATE_ZH,UPDATE,DE]
    keys=[]
    for variant,en,zh,standing in SPECIMENS:
        game=BASE+variant
        identities={r[0]:(r[1],r[2]) for r in db.execute('select id,en,zh from terms where en=?',(en,))}
        expected={game:(en,zh)}
        if variant=='A':
            expected[BASE+'Base']=(en,zh)
        require(identities==expected,game)
        key=digest(game.encode())[:16]
        keys.append(key)
        refs=[GUIDE,*dict.fromkeys(MISSIONS[r['origin']] for r in result[en] if r['section']=='Missions')]
        steps=[['声望兑换',TURN_IN]]
        if variant in 'ABCD':
            steps.append(['远古重击者',THUMPER])
            steps.append(['钢铁之路',THUMPER_STEEL])
        elif variant=='F':
            refs.append('garnet')
            steps.insert(0,['钢铁之路固定掉落',THUMPER_STEEL])
        yield (key,dict(zh=zh,en=en,game=game,type='集团奖章',source='ExportResources',links=refs,
                   summary=f'每份可向卡图拉斯特兑换 {standing:,} 裂刃部落声望。下方列出 DE 原表中可定位的获取记录。',
                   reading=dict(sources=[*sources,HOTFIX_2] if variant!='E' else sources,
                                steps=steps,standing=standing,drops=result[en])),
               [game,zh+'怎么获得',zh+'哪里刷',zh+'声望'])
    yield GUIDE,dict(zh='佩里塔珍稀标本',en='Perita Rare Specimens',type='指南',
        summary='完成《Tau》后，在佩里塔收集六种珍稀标本，带到世界播种器绿洲交给卡图拉斯特换声望。',
        links=[*keys,'perita','sandstorm','garnet','unit-b267f8d0c4386809','b24bb7558e8f056b'],
        reading=dict(sources=[*sources,HOTFIX_2,HOTFIX],steps=[
            ['寻找标本','在佩里塔任务中留意发蓝光的幼虫。硅石任务在各个中继装置附近有标记区域。拾取后完成任务并撤离。'],
            ['沙暴生存','拾取并存放拉沙利碎石，加快卵石的任务进度并引出污沼派精英。45.0.3 已修复拾到标本却未计数的问题。'],
            ['石榴石刺杀',THUMPER],
            ['钢铁之路',THUMPER_STEEL],
            ['其他敌人','英文更新公告也提到污沼派重骑兵可掉落标本。当前 DE 表未列该敌人的标本品种和概率。'],
            ['声望兑换',TURN_IN],
            ['阿耶精华','卡图拉斯特另用提纯拉沙利兑换每周组合包，三档分别含 5、10 和 15 个阿耶精华。所需提纯拉沙利以当期兑换界面为准。'],
        ])),['珍稀标本','稀有标本','Rare Specimens']


def dazannah_cards(entries,register,bridge):
    faction='sump-dazannah'
    chief='chief-neressh'
    sources=[UPDATE_ZH,UPDATE]
    register(faction,dict(en='Sump Dazannah',zh='污沼派达扎纳',type='阵营',
        summary='佩里塔的敌对派系。扫描其中 30% 的单位后，可在幻影装置使用「达扎纳战斗部队」。',
        reading=dict(sources=sources,steps=[
            ['出现地点','在 Tau 星图的佩里塔任务中遭遇。下方单位按资料所列阵营关联，具体出场以各自词条与任务为准。'],
            ['练习与测试','在任务中扫描敌人。完成相应扫描后，可在资料库查看资料，并在幻影装置生成已解锁的敌人。'],
        ])),['达扎纳战斗部队','污沼派','佩里塔敌人派系','Dazannah Battlegroup'])
    units=[key for key,card in entries.items() if card.get('details',{}).get('faction')=='Sump Dazannah']
    require(units,'Perita Sump Dazannah members')
    for key in ['perita',*units]:
        bridge(faction,key)
        bridge(key,faction)

    family='/Lotus/Upgrades/Skins/Dax/SumpDax'
    expected={
        'Archgun':'Dazannah Archgun Skin',
        'Bow':'Dazannah Bow Skin',
        'Hammer':'Dazannah Hammer Skin',
        'Katana':'Dazannah Nikana Skin',
        'Kunai':'Dazannah Kunai Skin',
        'LeverRifle':'Dazannah Lever Rifle Skin',
        'MageStaff':'Dazannah Staff Skin',
        'TeshinGlaive':'Dazannah Glaive Skin',
    }
    games={family+part+'Skin':label for part,label in expected.items()}
    exported={game:(en,zh) for game,en,zh in paired('ExportCustoms') if game in games
              and not en.get('codexSecret') and not zh.get('codexSecret')}
    require(exported.keys()==games.keys(),'Chief Neressh Dazannah skin roster')
    for game,label in games.items():
        en,zh=exported[game]
        require(en['name']==label,game)
        key=digest(game.encode())[:16]
        steps=[['从哪兑换','到佩里塔的世界播种器绿洲，向奈雷诗酋长花裂刃部落声望兑换。商品会随集团等级解锁，费用和等级以游戏商店面板为准。']]
        if game in {family+'ArchgunSkin',family+'TeshinGlaiveSkin'}:
            steps.append(['晋升备选','晋升裂刃部落 5 级时，这件外观也曾出现在可选奖励中。每次晋升只能从当次选项领取一件，具体以晋升面板为准。'])
        reading=dict(sources=[*sources,RANK_VIDEO] if len(steps)>1 else sources,steps=steps)
        if key in entries:
            require(entries[key].get('game')==game and 'reading' not in entries[key],game)
            entries[key]['reading']=reading
        else:
            register(key,dict(en=label,zh=zh['name'],type='外观',game=game,source='ExportCustoms',
                summary='在佩里塔世界播种器绿洲找奈雷诗酋长，用裂刃部落声望兑换。',
                reading=reading),[game])
        bridge(chief,key)
        bridge(key,chief)


def standing_cards(entries,register,bridge):
    sources=[UPDATE_ZH,UPDATE]
    syndicate='cleaving-glaive'
    oasis='world-seeder-oasis'
    catulast='catulast'
    chief='chief-neressh'
    bits='tau-bits'
    lashali='b24bb7558e8f056b'
    specimens=[digest((BASE+variant).encode())[:16] for variant,_,_,_ in SPECIMENS]
    require(all(entries[key]['zh']==stem[2] for key,stem in zip(specimens,SPECIMENS,strict=True)),
            'Cleaving Glaive tribute specimen identity')
    require(entries[lashali]['zh']=='提纯拉沙利','Cleaving Glaive tribute lashali identity')
    register(syndicate,dict(zh='裂刃部落',en='Cleaving Glaive',type='集团',
        summary='完成《Tau》及佩里塔歼灭，即可前往世界播种器绿洲。向卡图拉斯特交珍稀标本换声望，再找奈雷诗酋长晋升。',
        reading=dict(sources=[*sources,RANK_VIDEO],steps=[
            ['获取声望','六种标本每份可换 500 至 5,000 声望。要晋升时，先留下该等级所需的标本。'],
            ['晋升 5 级','4 级声望达到 99,000 后，向奈雷诗酋长交付六种珍稀标本各 1 份、75 份提纯拉沙利和 200,000 位元币，晋升为「裂刃部落之友」。'],
            ['这一档的标本','、'.join(entries[key]['zh'] for key in specimens)+'。可打开下方单个标本查看获取途径。'],
            ['晋升后','可向奈雷诗酋长领取本次晋升的可选奖励，另可查看两名商人的新商品。'],
        ])),['裂刃部落声望','裂刃部落怎么升级','Cleaving Glaive Standing','Glaive-Friend',
              '裂刃部落之友','裂刃部落 5 级','佩里塔 集团'])
    register(oasis,dict(zh='世界播种器绿洲',en='World-Seeder Oasis',type='地图',
        summary='世界播种器绿洲是佩里塔的枢纽。可在这里找卡图拉斯特交标本或兑换，也可向奈雷诗酋长晋升。',
        reading=dict(sources=sources,steps=[
            ['怎么去','先完成《Tau》解锁佩里塔，再完成佩里塔歼灭任务开放绿洲。解锁后可走佩里塔星图，也可从行动基地的集团终端前往。'],
            ['两位商人','找卡图拉斯特交付标本或兑换赋能等商品，找奈雷诗酋长查看集团进度和服饰。'],
        ])),['World Seeder Oasis','佩里塔枢纽','佩里塔绿洲'])
    register(catulast,dict(zh='卡图拉斯特',en='Catulast',type='商人',
        summary='在佩里塔的世界播种器绿洲。可以交付珍稀标本换裂刃部落声望，或兑换赋能、遗物和称号。',
        reading=dict(sources=sources,steps=[
            ['标本','向他交付六种珍稀标本可获声望。保留晋升需要的标本，再兑换其余份数。'],
            ['声望商品','可用裂刃部落声望兑换佩里塔赋能、Prime 传奇遗物及「佩里塔昆虫学家」。商品随集团等级解锁。'],
            ['每周阿耶精华','另用提纯拉沙利兑换阿耶精华。官方公告列出 5、10、15 个的三种组合包。'],
        ])),['卡图拉斯特商店','Catulast Shop','佩里塔 阿耶精华','提纯拉沙利 换阿耶精华'])
    register(chief,dict(zh='奈雷诗酋长',en='Chief Neressh',type='商人',
        summary='在世界播种器绿洲管理裂刃部落晋升，也提供外观、装饰与 Captura 场景。',
        reading=dict(sources=[*sources,RANK_VIDEO],steps=[
            ['集团晋升','攒满当前等级的声望后，在酋长处提交所需贡品。五级贡品与所需标本见裂刃部落词条。'],
            ['五级奖励画面','晋升录像展示达扎纳曲翼枪械外观与达扎纳战刃外观二选一。'],
        ])),['奈雷诗','Neressh','Chief Neressh Shop','佩里塔 晋升'])
    register(bits,dict(zh='位元币',en='Bits',type='机制',
        summary='位元币是在熔城和佩里塔显示的现金名称，共用同一余额。熔城的筹码和裂刃部落的声望各有独立用途。',
        reading=dict(sources=sources,steps=[
            ['在哪里显示','进入熔城或佩里塔时，现金余额以位元币显示。'],
            ['在哪里用','位元币用于需要现金的 Tau 支出，例如向奈雷诗酋长交付裂刃部落晋升贡品。'],
        ])),['Tau Bits','位元币是什么','现金 位元币'])

    arcane_names={'Arcane Excision','Arcane Glacier','Arcane Rapport','Primary Darkshot'}
    arcanes=[key for key,card in entries.items() if card.get('en') in arcane_names and card['type']=='赋能']
    require({entries[key]['en'] for key in arcanes}==arcane_names,'Catulast official arcane names')
    for source,targets in (
        (syndicate,[GUIDE,*specimens,lashali,chief,bits]),
        (oasis,['perita',catulast,chief,syndicate]),
        (catulast,[GUIDE,syndicate,lashali,*arcanes]),
        (bits,['perita','fornax','0a057f9edba6574e']),
    ):
        for target in targets:
            bridge(source,target)
            bridge(target,source)

    dazannah_cards(entries,register,bridge)
