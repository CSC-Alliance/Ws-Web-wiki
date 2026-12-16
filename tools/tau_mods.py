"""Join Tau Mod identities to reviewed DE enemy-pool rows."""
from collections import Counter,defaultdict
from atlas import digest,encode
from ingest import clean
from wiki import data,require


UPDATE='https://www.warframe.com/en/patch-notes/pc/45-0-0'
WEAKPOINT_UPDATE='https://www.warframe.com/en/patch-notes/pc/44-0-0'
RENAME='https://www.warframe.com/en/patch-notes/pc/45-0-2'
HOTFIX='https://www.warframe.com/en/patch-notes/pc/45-0-3'
DE='https://www.warframe.com/droptables'
CAUSTIC='tau-caustic-mods'
SENSATE='tau-sensate-mods'
WEAKPOINT='tau-weakpoint-mods'
FAMILIES={
    CAUSTIC:dict(zh='佩里塔腐蚀 Mod',en='Tau Caustic Mods',region='perita',
        summary='可在卵石沙暴生存存放拉沙利碎石引出污沼派精英，或在硅石工程师防御寻找污沼派绑架者。三种敌人的 Mod 池均列出这七张卡。',
        steps=[
            ['卵石 · 沙暴生存','存放沙暴掀出的拉沙利碎石，引出污沼派精英。45.0.3 修复珍稀标本拾取未计数、导致精英出现较少的问题。'],
            ['硅石 · 工程师防御','护送工程师时注意针对工程师的污沼派绑架者。'],
            ['核对旧攻略用名','七张腐蚀 Mod 的英文名在 PC 45.0.2 更改。用旧英文名也能打开当前卡片。'],
        ],aliases=['Tau 腐蚀 Mod','腐蚀系列 Mod','Caustic Mods','Caustic Mod 获取']),
    SENSATE:dict(zh='Tau 伤害 Mod',en='Tau Sensate Mods',region='fornax',
        summary='感知系列通过熔城任务及赏金中的特定溺亡帮敌人获取。先选装备类型对应的卡，再查看其掉落来源。',
        steps=[
            ['熔城入口','从 Tau 星图进入熔城任务，或从据点接赏金。感知系列属于相应敌人的击杀掉落。'],
            ['组合伤害条件','使用自带物理伤害的武器，同时装备 Tau 伤害 Mod 和对应的冲击、穿刺或切割 Mod。基础物理伤害本身不计作第二张 Mod。'],
        ],
        aliases=['感知系列','感知 Mod','Sensate Mods','Tau 伤害卡']),
    WEAKPOINT:dict(zh='Tau 弱点 Mod',en='Tau Weak Point Mods',region='fornax',
        summary='按装备与效果选择卡片。需要敌人已可接受怜悯之击的效果，只在满足这个条件时生效。',
        steps=[
            ['获取渠道','查看每张卡列出的敌人。原表中的 Alliance Clotholyst 与溺亡帮线轴使分别记录，前者的具体出场未核对。'],
            ['弱点条件','弱点也可以位于头部以外。更新 44 起，DE 逐步把部分原有爆头条件改为弱点条件。使用配装时以每件装备当前的触发说明为准。'],
        ],
        aliases=['Tau 弱点伤害 Mod','熔城弱点 Mod','弱点系列 Mod','Tau Weakpoint Mods'])
}


def review(db,entries,upgrades):
    registry=data('tau-mods.json')
    mods=registry['mods']
    require(Counter(m['family'] for m in mods)==dict.fromkeys(FAMILIES,7),'Tau Mod roster')
    require(registry['dropDate']==data('baseline.json')['de_date'],'Tau Mod drop snapshot')
    names=[m['en'] for m in mods]
    marks=','.join('?' for _ in names)
    rows=db.execute('''select reward,section,origin,stage,gate,percent,block,pos from rewards
               where reward in ('''+marks+') order by block,pos',names).fetchall()
    identity=sorted((r[:6] for r in rows),key=encode)
    require(digest(encode(identity))==registry['dropSha256'],'review changed Tau Mod drop rows')
    drops=defaultdict(list)
    origins=registry['origins']
    require({r[2] for r in rows}==set(origins),'Tau Mod source roster')
    for en,section,origin,stage,gate,percent,block,pos in rows:
        source=origins[origin]
        unit=entries.get(source) if source else None
        require(not source or unit and unit['en']==origin and unit['type']=='敌人',origin)
        display=unit['zh'] if unit else origin+' · 出场未核对'
        drops[en].append(dict(section=section,origin=origin,display=display,stage=stage,gate=gate,
                              percent=percent,block=block,pos=pos,entry=source))

    family_links=defaultdict(list)
    mods_with_sources=[]
    for mod in mods:
        game=mod['game']
        en,zh=upgrades[game]
        key=digest(game.encode())[:16]
        card=entries[key]
        require((en['name'],zh['name'],en['compatName'],en['fusionLimit'])==
                (mod['en'],mod['zh'],mod['slot'],mod['maxRank']) and zh['fusionLimit']==mod['maxRank'],game)
        require(card['game']==game and card['type']=='Mod' and card['en']==mod['en'],key)
        stats=[en['levelStats'][-1]['stats'],zh['levelStats'][-1]['stats']]
        require(digest(encode(stats))==mod['maxStats'],'review changed Tau Mod effects: '+game)
        family=mod['family']
        sources=[UPDATE,RENAME,HOTFIX,DE] if family==CAUSTIC else [UPDATE,DE]
        selected=drops[mod['en']]
        known=list(dict.fromkeys(r['entry'] for r in selected if r['entry']))
        require(known,mod['en'])
        steps=[]
        aliases=[game,mod['zh']+'怎么获得',mod['zh']+'掉落']
        if prior:=mod.get('previousEn'):
            require(family==CAUSTIC,game)
            aliases.append(prior)
            steps.append(['旧英文名',prior+'，PC 45.0.2 更名。'])
        if any(not r['entry'] for r in selected):
            steps.append(['出场范围','Alliance Clotholyst 按 DE 原表单列。具体出场待核对。'])
        effects='；'.join(clean(t).rstrip('。') for t in stats[1])
        card['summary']='满级 '+effects+'。'
        card['reading']=dict(sources=sources,steps=steps,drops=selected)
        family_links[family].append(key)
        mods_with_sources.append((key,aliases,[family,*known]))
    guides=[]
    for family, info in FAMILIES.items():
        sources=[UPDATE,RENAME,HOTFIX,DE] if family==CAUSTIC else [UPDATE,DE]
        if family==WEAKPOINT:
            sources.append(WEAKPOINT_UPDATE)
        guides.append((family,dict(zh=info['zh'],en=info['en'],type='指南',
            summary=info['summary'],links=[*family_links[family],info['region']],
            reading=dict(sources=sources,steps=info['steps'])),info['aliases'],info['region']))
    return mods_with_sources,guides
