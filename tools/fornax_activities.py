"""Fornax investigations, Nightwalk rewards and the local Ante effects."""
from atlas import digest,paired
from tau_weapons import UPDATE,ZH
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


def extend(entries,register,bridge):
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
    entries['nightwalk']['reading']=dict(sources=[*OFFICIAL,FIX3],scenes=scenes,steps=[
        ['组队与难度','夜游没有公开匹配或钢铁之路难度。想和朋友同行，可以先组队再选择目的地。'],
        ['物品到账','完成夜游后，沿途拿到的材料和波陶奖章会入库。拾取波陶牌奖章时，小队成员可以共享。'],
        ['线报进度',CASE_PERSON],
        ['首次抵达','收件箱奖励按终点区分。'+'、'.join(h+'对应'+entries[key]['zh'] for h,key in scenes)+'。'],
    ])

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

    register('natahgasa',dict(en='Natahgasa',zh='娜塔喀萨',type='商人',
        summary='熔城联盟达到 5 级（传奇人物）后，从 Tau 星图前往娜塔喀萨处。她收取熔城和佩里塔的资源。',
        reading=dict(sources=OFFICIAL,steps=[
            ['常驻位置','商人在 Tau 星图中可见。完成《Tau》并提升熔城联盟等级后可前往。'],
            ['可以兑换什么','公告列有赤毒等常驻物品。当前库存和各项价格以店内面板为准。'],
            ['旧行动货币','《纪元行动：奔赴 Tau 星系》剩余的月华脯可在仓库卖为现金。现行兑换使用两地资源。'],
        ])),['Nataghasa','娜塔喀萨商店','Tau 赤毒商人','熔城联盟 5 级商人'])
    for key,other in [
        ('fornax','nightwalk'),('fornax','fornax-ante'),('informer','nightwalk'),
        ('informer','fornax-ante'),('informer','fornax-standing'),
        ('nightwalk','fornax-standing'),('natahgasa','fornax-standing'),('natahgasa','tau'),
    ]:
        bridge(key,other)
        bridge(other,key)
