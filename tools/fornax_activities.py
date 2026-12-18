"""Fornax travel, activities, investigations and local Ante effects."""
from atlas import digest,paired
from fornax_resources import BASE as RESOURCE_BASE
from tau_arcanes import HELAMEK_PANEL, HOTFIX4, HOTFIX5
from tau_weapons import DE,UPDATE,ZH
from wiki import data,require


FIX2='https://www.warframe.com/en/patch-notes/pc/45-0-2'
FIX3='https://www.warframe.com/en/patch-notes/pc/45-0-3'
CASE_HUB='https://games.gg/warframe/guides/how-to-earn-fornax-alliance-syndicate-standing/'
OFFICIAL=[UPDATE,ZH]
INVESTIGATION=[*OFFICIAL,FIX3,CASE_HUB]
ANTE_SOURCES=[*OFFICIAL,FIX2]
ANTE_SCOPE='升级只适用于熔城任务和赏金。已选择的三个据点升级可以同时生效。每项挑战的两项升级可以在前注界面切换。'
CASE_TIMING='先找案发据点的报纸。当记事本提示夜游时，到对应据点一端查看小地图标记和提示音。报纸按顺序出现。'
CASE_PERSON='PC 45.0.3 起，线索只登记给拾取的玩家。组队夜游时可同行找位置，需各自拾取线索。'


TAU_QUEST_BOUNTY='https://www.youtube.com/watch?v=_7IpaY1gHTo&t=585s'
RUSTGARDEN_PANEL='https://media.itemlevel.net/wp-content/uploads/2026/12/10124235/05-warframe-brysko-mantanimax-chassis-reward.jpg'
BOUNTY_HUBS=(
    ('lastbloom-lounge','Lastbloom Lounge','终绽休息室','拉琳德（Larynde）',
     'Brysko Neuroptics Blueprint',('fornax-cascade','mayhem','fornax-survival','twins')),
    ('manifold-90-bf','Manifold 90-BF','万生巢 90-BF','伊基利斯特（Ikkilyst）',
     'Brysko Systems Blueprint',('fornax-spy','racket','mayhem','fornax-survival')),
    ('elder-rustgarden','Elder Rustgarden','长者锈园','Mantanimax',
     'Brysko Chassis Blueprint',('fornax-spy','racket','twins','fornax-cascade')),
)


def bounty_hubs(entries,register,bridge):
    parts={location:(label,en) for label,location,en,_ in entries['bounties']['details']['parts']}
    for key,en,zh,giver,blueprint,modes in BOUNTY_HUBS:
        part,reward=parts[zh]
        require(blueprint==reward,zh+' bounty blueprint')
        mode_names='、'.join(entries[mode]['zh'] for mode in modes)
        sources=[*OFFICIAL,DE]
        if key=='elder-rustgarden':
            sources.extend([FIX3,RUSTGARDEN_PANEL])
        register(key,dict(en=en,zh=zh,type='地点',
            summary=f'到{zh}找{giver}接取赏金，可取得 Brysko {part}蓝图。先看接取面板的难度、档位和奖励预览。',
            reading=dict(sources=sources,steps=[
                ['怎么接取',f'完成《Tau》后，从星图前往{zh}，与{giver}互动。在赏金面板切换普通或钢铁之路。'],
                ['可接模式',mode_names+'。当期可接任务以面板为准。'],
                ['怎么结算','完成任务目标和追加赏金目标后才可撤离。部件奖励按接取的据点核对，任务结束时可以抵达另一个据点。'],
                ['看档位和掉率','从下方进入熔城赏金，展开本据点的蓝图。表中沿用 DE 原表等级，接取时以奖励预览核对。'],
            ])),[zh+'赏金',en+' Bounties',giver.split('（')[0]])
        for target in ('fornax','bounties','brysko',*modes):
            bridge(key,target)
            bridge(target,key)

    register('helamek',dict(en='Helamek',zh='Helamek',type='商人',
        summary='在熔城的长者锈园找 Helamek，可用熔城联盟声望兑换四种熔城赋能。',
        reading=dict(sources=[*OFFICIAL,HELAMEK_PANEL],steps=[
            ['商人位置','完成《Tau》后前往长者锈园，在据点里找 Helamek。'],
            ['可兑换赋能','赋能·转化、近战·灾祸、次要·英勇、霰弹·逆转。购买时可在货单查看所需声望和集团等级。'],
            ['另一个获取途径','每次完成任一熔城钢铁之路赏金，固定额外获得 1 个钢铁精华和上述四种赋能中的一种。'],
        ])),['Helamek商店','长者锈园赋能','熔城赋能商人','熔城赋能兑换'])
    for target in ('elder-rustgarden','fornax-standing','steel-tau'):
        bridge('helamek',target)
        bridge(target,'helamek')


def extend(entries,register,bridge):
    bounty_hubs(entries,register,bridge)
    entries['tau-start']['reading']=dict(sources=[FIX2,FIX3,HOTFIX4,TAU_QUEST_BOUNTY],steps=[
        ['PC 45.0.4 星图切换','在始源星系或 Tau 的导航界面使用星图切换按钮。行动基地快捷导航仍打开上一次访问的星图。'],
        ['剧情要筹码时','在终绽休息室参加波陶牌局，可以继续赚取筹码。PC 45.0.2 已限制剧情里的部分商人，避免提前花掉所需筹码。'],
        ['剧情里的赏金','系列任务内也有赏金。完成《Tau》后，再从常驻据点的接取面板选择难度，并按奖励预览找 Brysko 部件。'],
    ])
    bridge('tau-start','tau-hotfix-45-0-4')
    bridge('tau-hotfix-45-0-4','tau-start')
    bridge('tau-start','bounties')
    bridge('bounties','tau-start')
    book=data('fornax-activities.json')
    resources={game:(en,zh) for game,en,zh in paired('ExportResources') if '/TauFornax/' in game}
    lock=data('sources.lock.json')
    export_sources=[lock['ExportResources_'+lang+'.json']['url'] for lang in ('en','zh')]

    def award(target,spec,kind,text):
        game,en,zh=spec
        original,locale=resources[game]
        require((original['name'],locale['name'])==(en,zh)
                and not original['codexSecret'] and not locale['codexSecret'],game)
        key=digest(game.encode())[:16]
        register(key,dict(en=en,zh=zh,game=game,type=kind,source='ExportResources',summary=text,
            reading=dict(sources=[*OFFICIAL,*export_sources],steps=[]),links=[target]),[game])
        bridge(target,key)
        return key

    register('nightwalk',dict(en='Fornax Nightwalk',zh='熔城夜游',type='机制',
        summary='与据点出口的 Sentient 猎犬莱卡互动，选择一个目的地，徒步穿过熔城。夜游采用第一人称视角，没有战斗。'),
        ['夜游','Fornax Nightwalks','夜游怎么开','熔城夜游奖励','熔城线索夜游'])
    scenes=[]
    for hub,game,en,zh in book['scenes']:
        goal='首次完成以'+hub+'为终点的夜游，场景通过收件箱领取。'
        scenes.append([hub,award('nightwalk',[game,en,zh],'Captura 场景',goal)])
    entries['nightwalk']['reading']=dict(sources=[*OFFICIAL,FIX3,HOTFIX5],scenes=scenes,steps=[
        ['组队与难度','夜游没有公开匹配或钢铁之路难度。想和朋友同行，可以先组队再选择目的地。'],
        ['物品到账','完成夜游后，沿途拿到的材料和波陶奖章会入库。拾取波陶牌奖章时，小队成员可以共享。'],
        ['PC 45.0.5','修复通过夜游在据点间切换后，后续任务中的黑雨未触发的问题。'],
        ['线报进度',CASE_PERSON],
        ['首次抵达','收件箱奖励按终点区分。'+'、'.join(h+'对应'+entries[key]['zh'] for h,key in scenes)+'。'],
    ])
    bridge('nightwalk','tau-hotfix-45-0-5')
    bridge('tau-hotfix-45-0-5','nightwalk')

    suspects=[]
    for case in book['cases']:
        key=case['id']
        game,en,zh=case['reward']
        original,locale=resources[game]
        reward_case=en.removesuffix(' Newspaper Display').casefold().removeprefix('the ')
        require(reward_case in original['description'].replace('’',"'").casefold()
                and '奖励' in locale['description'],game)
        clues=case['clues']
        summary='前往'+case['hub']+'调查'+case['topic']+'，找齐 '+str(clues)+' 张线索报纸后才可以指认。'
        register(key,dict(en=case['en'],zh=case['zh'],type='案件',summary=summary,
            reading=dict(sources=INVESTIGATION,clues=clues,hub=case['hub'],steps=[
                ['搜集线索',CASE_TIMING],
                ['组队调查',CASE_PERSON],
                ['奖励','指认正确后可取得'+zh+'。指认错误后，等下一次北京时间 08:00 重置再试。'],
            ])),[case['hub']+'线报',*case['aliases']])
        reward=award(key,[game,en,zh],'装饰','侦破《熔城线报》的「'+case['zh']+'」后取得。')
        entries[key]['reading']['reward']=reward
        for other in ('informer','nightwalk'):
            bridge(key,other)
            bridge(other,key)
        suspects.append([key,clues])
    entries['informer']['reading']=dict(sources=INVESTIGATION,cases=suspects,steps=[
        ['线报入口','在任一熔城据点找报童，选择《熔城线报》。熔城联盟的 3 级称号为「头条」。'],
        ['三个案件','、'.join(entries[key]['zh']+' '+str(clues)+' 张线索' for key,clues in suspects)+'。'],
        ['报纸在哪里',CASE_TIMING],
        ['指认与重试','集齐该案报纸后，在记事本选择「解决」。指认错误后需等每日 00:00 UTC（北京时间 08:00）重置。'],
        ['热修变动',CASE_PERSON+'完成所有案件后，涉及拉琳德关系变化的选项会先弹出确认。'],
    ])

    register('fornax-ante',dict(en='The Fornax Ante',zh='熔城前注',type='机制',
        summary='完成《Tau》后可从熔城报童打开前注，查看三个据点各 5 项挑战及地区增益。',
        reading=dict(sources=ANTE_SOURCES,steps=[
            ['查进度','各据点的报童都能打开三个据点的前注。在任务里可从暂停菜单「挑战」进入「熔城挑战」。'],
            ['选择升级',ANTE_SCOPE],
            ['最终升级','一个据点的 5 项挑战全部完成后，可解锁该据点第 6 项升级。终绽增强撕裂，万生巢增强穿骨，长者锈园增强束缚。'],
        ])),['熔城挑战','Fornax Ante','前注怎么开','熔城前注升级'])
    for hub in book['ante']:
        key=hub['id']
        challenges=hub['challenges']
        final_name,effect=hub['final']
        require(len(challenges)==5 and all(len(row)==3 for row in challenges),key)
        steps=[[f'挑战 {i}',condition+'。'+option_a+' '+option_b]
               for i,(condition,option_a,option_b) in enumerate(challenges,1)]
        steps.append([final_name,effect])
        if note:=hub.get('note'):
            steps.append(['热修说明',note])
        register(key,dict(en=hub['en'],zh=hub['zh'],type='机制',
            summary='完成本据点的五项前注挑战后解锁「'+final_name+'」。各项升级只在熔城任务和赏金生效。',
            reading=dict(sources=ANTE_SOURCES,challenges=challenges,final=hub['final'],steps=steps)),hub['aliases'])
        damage=hub['damage']
        entries[damage]['reading']['steps'].append(['熔城前注',final_name+'。'+effect])
        for other in (damage,'fornax-ante'):
            bridge(key,other)
            bridge(other,key)

    shop=book['natahgasa']
    steps=[
        ['常驻位置','完成《Tau》，在熔城联盟达到 5 级后，从 Tau 星图前往娜塔喀萨处。'],
        ['货单日期',f"{shop['published']} 发布的国际服实录。价格与库存以你打开的商店面板为准。"],
        ['每周货品','实录里的下列七项每周各限购 1 份。'],
    ]
    offers=[]
    for group in ('weekly','perCustomer'):
        if group=='perCustomer':
            steps.append(['限购礼包','实录标明每位玩家各限购 1 份，商品未标明何时重置。'])
        for en,zh,second,*details in shop[group]:
            *bundle,costs=details
            offer=dict(en=en,zh=zh,limit=1,limitType=group,
                       source=f"{shop['video']}&t={second}s",costs=costs)
            description=' + '.join(f'{quantity:,} {entries[key]["zh"]}' for key,quantity in costs)
            if bundle:
                packs,per_pack=bundle
                offer.update(packs=packs,unitsPerPack=per_pack,totalUnits=packs*per_pack)
                description=f'{packs} 份 × {per_pack:,}，共 {packs*per_pack:,}。兑换需 '+description
            steps.append([zh,description+'。'])
            offers.append(offer)
    steps.append(['旧行动货币','《纪元行动：奔赴 Tau 星系》剩余的月华脯可在仓库卖为现金。现行兑换使用熔城和佩里塔资源。'])
    register('natahgasa',dict(en='Natahgasa',zh='娜塔喀萨',type='商人',
        summary='熔城联盟达到 5 级（传奇人物）后，从 Tau 星图前往娜塔喀萨处。她收取熔城和佩里塔的资源。',
        reading=dict(sources=[*OFFICIAL,offers[0]['source']],
                     steps=steps,offers=offers,offerVideoPublished=shop['published'])),
        ['Nataghasa','娜塔喀萨商店','Tau 赤毒商人','熔城联盟 5 级商人'])
    materials=dict.fromkeys(key for offer in offers for key,_ in offer['costs'])
    for key in materials:
        bridge('natahgasa',key)
        bridge(key,'natahgasa')
    chips_game=RESOURCE_BASE+'ResourceChips'
    chips=digest(chips_game.encode())[:16]
    require(entries[chips]['game']==chips_game and entries[chips]['zh']=='筹码',chips)
    for activity in book['activities']:
        key=activity['id']
        steps=activity['steps']
        patched=any(label=='PC 45.0.4' for label,_ in steps)
        patched5=any(label=='PC 45.0.5' for label,_ in steps)
        sources=[*OFFICIAL,FIX3]
        targets=['fornax',chips,*activity['links']]
        if patched:
            sources.append(HOTFIX4)
            targets.append('tau-hotfix-45-0-4')
        if patched5:
            sources.append(HOTFIX5)
            targets.append('tau-hotfix-45-0-5')
        register(key,dict(en=activity['en'],zh=activity['zh'],type='机制',summary=activity['summary'],
            reading=dict(sources=sources,steps=steps)),activity['aliases'])
        for target in targets:
            bridge(key,target)
            bridge(target,key)
    for key,other in [
        ('fornax','nightwalk'),('fornax','fornax-ante'),('informer','nightwalk'),
        ('informer','fornax-ante'),('informer','fornax-standing'),
        ('nightwalk','fornax-standing'),('natahgasa','fornax-standing'),('natahgasa','tau'),
    ]:
        bridge(key,other)
        bridge(other,key)
