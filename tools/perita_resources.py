"""Reviewed Perita medallions, with DE mission and defeated-enemy rows kept separate."""
from collections import defaultdict
from atlas import digest,encode
from wiki import require


UPDATE='https://www.warframe.com/en/patch-notes/pc/45-0-0'
UPDATE_ZH='https://forums.warframe.com/topic/1534725/'
HOTFIX_2='https://www.warframe.com/en/patch-notes/pc/45-0-2'
HOTFIX='https://www.warframe.com/en/patch-notes/pc/45-0-3'
DE='https://www.warframe.com/droptables'
BASE='/Lotus/Types/Gameplay/TauHighMoon/Pickups/HMSyndicateMedallion'
GUIDE='perita-specimens'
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
        ])),['珍稀标本','稀有标本','裂刃部落声望','裂刃部落怎么升级','卡图拉斯特',
             'Rare Specimens','Cleaving Glaive Standing','Catulast','佩里塔 阿耶精华','提纯拉沙利 换阿耶精华']
