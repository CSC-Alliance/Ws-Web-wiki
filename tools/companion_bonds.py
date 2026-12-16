"""Link the original Bond Mod family to reviewed shop records and card effects."""
from atlas import digest
from wiki import require

PATCH='https://www.warframe.com/en/patch-notes/pc/34-0-0'
VENDORS='https://wiki.warframe.com/w/Module:Vendors/data'
MODS='https://wiki.warframe.com/w/Bond_Mods'
BASE='/Lotus/Types/Sentinels/SentinelPrecepts/VoidBond/'
GROUPS=(
    ('Master Teasonai','希图斯','Ostron',(
        ('TandemTactics','Tandem Bond'),('PredatoryResponse','Covert Bond'),
        ('PreyDrive','Mystic Bond'),('MutualNourishment','Restorative Bond'),
        ('CompoundingLaceration','Manifold Bond'),
    )),
    ('The Business','福尔图娜','索拉里斯联盟',(
        ('Copilot','Aerial Bond'),('VoidVinculum','Astral Bond'),('EximusHunter','Momentous Bond'),
        ('AlacrityField','Reinforced Bond'),('TenaciousPartner','Tenacious Bond'),
    )),
    ('Son','殁世幽都','英择谛',(
        ('VoidClone','Duplex Bond'),('BondedExaltation','Seismic Bond'),
        ('BoneSplitter','Vicious Bond'),('Proliferation','Contagious Bond'),
    )),
)


def extend(entries,load,register,bridge):
    sources=[PATCH,VENDORS,MODS]
    key='companion-bond-mods'
    steps=[]
    register(key,dict(en='Companion Bond Mods',zh='同伴连结 Mod',type='机制',
        summary='14 张同伴连结 Mod 分布在希图斯、福尔图娜和殁世幽都。对应集团达到 3 级后，每张可用 20,000 声望兑换。',
        reading=dict(sources=sources,steps=steps)),
        ['连结mod','同伴连结卡','宠物连结mod','同伴连结在哪买','连结mod在哪买'])
    vendors=load('Vendors-data')['Vendors']
    for vendor,place,faction,items in GROUPS:
        shop=vendors[vendor]
        require(shop['Currency']=='Standing' and '3' in shop['Ranks'],vendor)
        names=[]
        for part,name in items:
            game=BASE+part
            target=digest(game.encode())[:16]
            card=entries[target]
            require((card['game'],card['en'],card['type'])==(game,name,'Mod') and
                    'reading' not in card,name)
            matching=[row for row in shop['Offerings']
                      if isinstance(row,dict) and row.get('1')==name and row.get('2')=='Mod']
            require(len(matching)==1,name+' offer')
            offer=matching[0]
            require((offer['3'],offer['4'],offer['Prereq'])==(20000,1,3) and not offer.get('Timer'),name)
            steps_for_mod=[['声望兑换',f'前往{place}找动物保护商人 {vendor}。{faction}达到 3 级后，每张 20,000 声望。']]
            evidence=[VENDORS,MODS]
            if name=='Manifold Bond':
                steps_for_mod.append(['按商店货单查找','当前记录为希图斯的 Master Teasonai。更新 34 首发公告把这张卡列在殁世幽都一组。'])
                evidence=[*evidence,PATCH,'https://wiki.warframe.com/w/Manifold_Bond']
            if name=='Contagious Bond':
                steps_for_mod.append(['层数与伤害','100 层限制只计这张卡扩散到该目标的异常。DE 34.0.7 公告另说明，满级传播持续伤害异常时，每跳继承原异常每跳伤害的 50%。'])
                evidence.extend(['https://www.warframe.com/en/patch-notes/pc/34-0-7',
                                 'https://www.warframe.com/en/patch-notes/pc/35-0-0'])
            card['reading']=dict(sources=evidence,steps=steps_for_mod)
            names.append(card['zh'])
            bridge(target,key)
            bridge(key,target)
        steps.append([place,f'{vendor} · {faction} 3 级。'+'、'.join(names)+'。'])
    bridge(key,'brysko')
    bridge('brysko',key)
