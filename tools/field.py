"""Player-facing quick answers, scoped to stable export IDs and separate mission entries."""
from collections import defaultdict
from atlas import digest,paired
from editor import normalize
from wiki import data,require

ZH41='https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0'
EN41='https://www.warframe.com/en/patch-notes/pc/41-0-0'
MARIE='marie-leroux'
MARIE_SHOP='https://wiki.warframe.com/w/Marie#Browse_Items'
ARTIFACT_WIKI='https://wiki.warframe.com/w/Tektolyst_Artifact'
ARTIFACTS=[
    ('Madurai','Thara','狂勇','弓','向空中射箭，在目标区域持续落下爆炸箭雨。'),
    ('Naramon','Vexoric','断命','巨剑','挥剑发出能量波，命中敌人可增加近战连击。'),
    ('Unairu','Cogron','克戎','战锤','挥锤击地，发出向外扩散的冲击波。'),
    ('Vazarin','Nidri','义决','法杖','插下法杖生成漩涡。敌人受到伤害时，其中一部分也会波及漩涡内的其他敌人。'),
    ('Zenurik','Lorak','落书','魔典','射出贯穿敌人的光束。敌人在命中后的限定时间内被击杀时，会掉落能量球。')]
MECHANICS='https://wiki.warframe.com/w/The_Perita_Rebellion#Rewards'
DE='https://www.warframe.com/droptables'
CAPACITY='https://www.warframe.com/en/news/rukovodstvo-po-modam'
BASE='https://wiki.warframe.com/w/Module:'
RECALL=[
    ('Hunhullus','英魂统使','Lyroic Bridge','抒情桥','Hunhullus'),
    ('Dactolyst','指节使','Ren Hypercore','人格超核','Dactolyst'),
    ('Vanguard','先锋','Ascaris Prime','蛔虫 Prime','Primes')]
GUILTY='8dc25a1fa585cef9'
GUILTY_WIKI='https://wiki.warframe.com/w/The_Guilty#Rewards'
SKILL_HOTFIX={
    '/Lotus/Powersuits/Brysko/Abilities/BryskoHoundAbility':
        '围剿分摊的伤害不再被敌人的护甲重复减免。此项在 45.0.3 改为类似群体诅咒的结算方式。',
    '/Lotus/Powersuits/Ranger/Abilities/RangerQuiverAbility':
        '45.0.3 恢复更新 45 前的操作。使用月神狩弓时，按次要开火可直接发射选中的战术箭袋箭矢。',
    '/Lotus/Powersuits/Mag/Abilities/BulletAttractorAbility':
        '45.0.3 暂时恢复多数弹体在磁吸力场中更新前的交互。只能命中敌人一次的弹体会更快衰减。',
}
TAU_KNOWN='https://forums.warframe.com/topic/1534579-known-issues-tau/'
TAU_ISSUES={
    'skill-1ddee58212a9d3bf': (
        '/Lotus/Powersuits/PaxDuviricus/Abilities/PaxTeleportAbility','Wrathful Advance',TAU_KNOWN,
        '佩里塔任务中，暴怒突进有时会把目标位置误判为受阻，导致施放失败。这是佩里塔场景相关的已知问题。'),
    'yareli': (
        '/Lotus/Powersuits/Yareli/Yareli','Yareli',TAU_KNOWN,
        '在 Tau 中，Yareli 的落地动作被打断时可能卡住。此问题涉及落地状态。'),
}
NOTES={
    'forma':('极化卡槽','在军械库的升级界面选择极化，先对照常用 Mod 的极性。普通 Forma 改变槽位极性，匹配时可减少容量消耗。',CAPACITY,['极化','Forma 怎么用','怎么改极性']),
    '0131dd654f158b41':('用于武器','奥罗金催化剂使武器的 Mod 容量翻倍。需要改变某个槽位的极性时，另查 Forma。',CAPACITY,['武器扩容','武器怎么扩容','蓝土豆']),
    '2841cfd806cc3f88':('用于战甲和同伴等装备','奥罗金反应堆使战甲、同伴、曲翼、殁世机甲、K 式悬浮板等装备的 Mod 容量翻倍。',CAPACITY,['战甲扩容','战甲怎么扩容','金土豆']),
    '9a7f26f348a1e7ec':('不带遗物也能收集','进入虚空裂缝并拾取 10 个反应物，即使没有装备遗物也能获得虚空光体。未装备遗物时不能选择遗物奖励。','https://wiki.warframe.com/w/Void_Traces#Acquisition',['怎么刷虚空光体','不带遗物','无遗物刷光体'])}


def extend(book,db,load,lock,labels):
    entries=book['entries']
    index=book['index']
    def register(k,c,aliases):
        require(k not in entries,k)
        entries[k]=dict(c,id=k,path='#entry/'+k)
        for n in [k,c['zh'],c['en'],*aliases]:
            norm=normalize(n)
            if norm and k not in index.setdefault(norm,[]):
                index[norm].append(k)
    def bridge(k,target):
        require(target in entries,target)
        if target not in entries[k].setdefault('links',[]):
            entries[k]['links'].append(target)
    for k,(title,note,url,aliases) in NOTES.items():
        entries[k]['tip']=dict(title=title,text=note,url=url)
        for n in aliases:
            if k not in index.setdefault(normalize(n),[]):
                index[normalize(n)].append(k)
    for k in ('0131dd654f158b41','2841cfd806cc3f88'):
        bridge(k,'forma')
        bridge('forma',k)
    ore = '0c63ca0f8dc1f67e'
    require(entries[ore]['game'] == '/Lotus/Types/Items/MiscItems/Cryotic'
            and entries[ore]['zh'] == '永冻晶矿' and entries[ore]['en'] == 'Cryotic', 'Cryotic identity')
    entries[ore]['tip'] = dict(title='挖掘任务',
        text='普通挖掘中，完成一台挖掘机的基础产出为 100 个永冻晶矿。中途被毁也会按已完成的进度获得矿物。',
        url='https://wiki.warframe.com/w/Excavation?oldid=2758682#Mechanics')
    for alias in ('永冻晶矿怎么刷', '永冻晶矿哪里刷', '永冻晶矿获取', '永冻晶矿掉落', '永冻晶矿挖掘'):
        require(normalize(alias) not in index, alias)
        index[normalize(alias)] = [ore]
    for left, right in ((ore, 'guide-534729'), ('guide-180619', 'fornax-survival')):
        bridge(left, right)
        bridge(right, left)
    entries['guide-180619']['tip'] = dict(title='安保速通装置生效时',
        text='生存裂缝里的反应物掉落数量翻倍。双衍王境生存、霍尔瓦尼亚地狱净化和阿尔布雷希特实验室生存不使用这套装置。',
        url=book['patches']['notes']['42-0-0']['url'])
    for k in ('guide-1014636','guide-1014641'):
        bridge('9a7f26f348a1e7ec',k)

    skills=defaultdict(list)
    mods={r['game']:k for k,r in entries.items() if r.get('source')=='ExportUpgrades'}
    from mod_notes import annotate
    upgrades={key:(x,y) for key,x,y in paired('ExportUpgrades')}
    annotate(book,upgrades)
    from tau_mods import review as tau_mod_sources
    tau_mods,tau_guides=tau_mod_sources(db,entries,upgrades)
    for key,card,aliases,region in tau_guides:
        register(key,card,aliases)
        bridge(region,key)
    for key,aliases,related in tau_mods:
        for word in aliases:
            require(index.setdefault(normalize(word),[key])==[key],word)
        for target in related:
            bridge(key,target)
            bridge(target,key)
    for target in ('tau-caustic-mods','tau-sensate-mods','tau-weakpoint-mods','tau-support-mods','tau-fixes'):
        bridge(target,'tau-hotfix-45-0-4')
        bridge('tau-hotfix-45-0-4',target)
    aerofolis='unit-1f80e961d005124c'
    require(entries[aerofolis]['en']=='Drowner Aerofolis',aerofolis)
    entries[aerofolis]['tip']=dict(title='PC 45.0.4 出场线索',
        url=book['patches']['notes']['45-0-4']['url'],
        text='DE 说明溺亡帮空飞翼偏好万生巢 90-BF 附近。确切出场点和出场率仍看任务。')
    from tau_mods import UPDATE as TAU_UPDATE
    tau_zh='https://forums.warframe.com/topic/1534725/'
    tau_damage_sources=[TAU_UPDATE,tau_zh]
    claws=mods['/Lotus/Upgrades/Mods/Sentinel/Kubrow/KubrowTauMod']
    damage_notes=data('tau-damage.json')
    for note in damage_notes:
        register(note['id'],dict(zh=note['zh'],en=note['en'],type='机制',summary=note['summary'],
            reading=dict(sources=tau_damage_sources,steps=note['steps'])),note['aliases'])
    for note in damage_notes:
        key=note['id']
        targets=[*note['links'],claws]
        if physical:=note.get('physical'):
            suffix,en_name,zh_name,en_type,zh_type=physical
            game='/Lotus/Upgrades/Mods/Sentinel/Kubrow/BeastWeapon/'+suffix
            en,zh=upgrades[game]
            require((en['name'],zh['name'])==(en_name,zh_name)
                and en['levelStats'][-1]['stats'][-1].endswith('>'+en_type+' Damage')
                and zh['levelStats'][-1]['stats'][-1].endswith('>'+zh_type+'伤害'),game)
            targets.append(mods[game])
        for target in targets:
            bridge(key,target)
            bridge(target,key)
    caliber=mods['/Lotus/Upgrades/Mods/Rifle/WeaponEventPunctureDamageMod']
    piercing_caveat='目前游戏导出写的是穿刺异常上限 +1。PC 45.0.0 将穿骨上限 +1 列为后续改动，至已核对的 45.0.4 未见生效公告。'
    entries[caliber]['reading']=dict(sources=tau_damage_sources,steps=[['穿骨层数',piercing_caveat]])
    entries['tau-marrow']['reading']['steps'].append(['穿甲口径',piercing_caveat])
    bridge(caliber,'tau-marrow')
    bridge('tau-marrow',caliber)
    from tau_weapons import extend as extend_tau_weapons
    extend_tau_weapons(db,entries,register,bridge)
    from fornax_resources import extend as extend_fornax_resources
    for alias,key in extend_fornax_resources(db,entries,register,bridge):
        require(index.setdefault(normalize(alias),[key])==[key],alias)
    from fornax_activities import extend as extend_fornax_activities
    extend_fornax_activities(entries,register,bridge)
    bridge(aerofolis,'manifold-90-bf')
    bridge('manifold-90-bf',aerofolis)
    effects=defaultdict(list)
    for gid,(x,y) in upgrades.items():
        if gid in mods and x.get('levelStats'):
            line=x['levelStats'][0].get('stats') or ['']
            effects[x['name'],x.get('compatName'),line[0].split(':')[0].casefold()].append(mods[gid])
    frames={r['game']:k for k,r in entries.items() if r.get('type')=='战甲' and r.get('attributes',{}).get('abilityIds')}
    for id,en,zh in paired('ExportWarframes'):
        if id not in frames or en.get('codexSecret') or zh.get('codexSecret'):
            continue
        owner=frames[id]
        for i,(x,y) in enumerate(zip(en['abilities'],zh['abilities'],strict=True),1):
            gid=x['abilityUniqueName']
            require(gid==y['abilityUniqueName']==entries[owner]['attributes']['abilityIds'][i-1],'slot '+gid)
            skills[gid].append((owner,i,x['abilityName'],y['abilityName']))
    source=defaultdict(list)
    for name,r in load('Ability-data')['Ability'].items():
        source[r.get('InternalName')].append((name,r))
    mod_source=load('Mods-data')['Mods']
    issues=[]
    for gid,rows in sorted(skills.items()):
        owners=[i[0] for i in rows]
        slot,en,zh=rows[0][1:]
        require(all(t[1:]==(slot,en,zh) for t in rows),gid)
        uid='skill-'+digest(gid.encode())[:16]
        names=[entries[o]['zh'] for o in owners]
        aliases=[gid,en.replace('’',"'")]
        for o in owners:
            for name in (entries[o]['en'],entries[o]['zh']):
                aliases.extend([name+str(slot)+'技能',name+'技能'+str(slot),name+zh,name+en])
        extra=[]
        by_effect=[]
        verified=False
        if len(source[gid])==1:
            ref,r=source[gid][0]
            if (r.get('Powersuit') in [entries[o]['en'] for o in owners] and r.get('Key')==slot
                and ref.replace('’',"'")==en.replace('’',"'")):
                verified=True
                for m in r.get('Augments',[]):
                    mr=mod_source.get(m,{})
                    target=mods.get(mr.get('InternalName'))
                    # If the module has a stale ID or lacks a flag, require independent DE
                    # evidence from the exact English effect prefix, mod name and frame.
                    prefix=(en+' Augment').casefold()
                    matches=effects.get((m,r['Powersuit'],prefix),[])
                    if (not target or mr.get('IsAbilityAugment') is None) and len(matches)==1 and (
                            mr.get('Description','').split(':')[0].casefold()==prefix
                            and mr.get('Type')==r['Powersuit'] and mr.get('Name')==m
                            and (not target or target==matches[0])):
                        extra.append(matches[0])
                        by_effect.append(matches[0])
                    elif (target and mr.get('IsAbilityAugment') is True and
                        mr.get('Type')==r['Powersuit'] and entries[target]['en']==mr.get('Name')==m):
                        if target not in extra:
                            extra.append(target)
                    else:
                        issues.append([gid,'augment',m])
        if not verified:
            issues.append([gid,'identity'])
        skill=dict(slot=slot,owners=owners,augments=extra,matched=verified,byEffect=by_effect)
        summary='、'.join(names)+' 的第 '+str(slot)+' 个技能。'
        if extra:
            summary+='已关联强化 Mod：'+'、'.join(entries[k]['zh'] for k in extra)+'。'
        register(uid,dict(zh=zh,en=en,game=gid,source='Ability',type='技能',summary=summary,
            skill=skill,links=owners+extra),aliases)
        for m in extra:
            bridge(m,uid)
        for owner in owners:
            entries[owner].setdefault('skillSlots',{})[str(slot)]=uid
    book['skillSource']={k:lock['selected'][k] for k in ('Ability-data','Mods-data')}
    register('tauron-strike',dict(en='Tauron Strike',zh='Tauron 打击',type='机制',
        summary='在佩里塔叛乱里可试用所选学派的 Tauron 打击。想带到其他任务中，需要取得该学派的工匠使文物。',
        links=['perita-rebellion'],reading=dict(sources=[ZH41],steps=[
        ['永久解锁','完成《旧日和平》后，以漂泊者进入解剖圣所的大教堂。先解锁专精学派，再向玛丽购买对应的工匠使文物。'],
        ['击杀与专精晶体','不装晶体也能通过击杀充能，共享经验范围内的队友击杀也算。各等级晶体提供相同的 10% 充能速率加成。'],
        ['拾取专精球','每个专精球立即补充 20% 充能，并在 45 秒内加快击杀充能。达到每日专精上限后，蓝色专精球仍可充能。'],
        ['头目战例外','佩里塔叛乱的最终决战可自动充能一次。若入场时已满，施放后不会再获得这次自动充能。']])),
        ['工匠使文物','Tektolyst Artifact','Tauron 充能','Tauron 打击怎么充能','专精球','Tauron 打击怎么解锁'])
    paths=[]
    for boss,cn,material,name,_ in RECALL:
        origin='Dark Refractory, Deimos/Recall: '+boss+' (The Perita Rebellion)'
        pools=defaultdict(list)
        for stage,reward,pct,block,pos in db.execute("""select stage,reward,percent,block,pos from rewards
                where origin=? and section='Missions' order by block,pos""",(origin,)):
            pools[stage.removeprefix('Rotation ')].append([labels.get(reward,[reward])[0],reward,pct,block,pos])
        require(set(pools)==set('ABC') and len(pools['B'])==1 and pools['B'][0][1:3]==[material,'100.00'],origin)
        pools['B'][0][0]=name
        paths.append(dict(key=boss,zh=cn,origin=origin,pools=pools))
    register('perita-rebellion',dict(en='The Perita Rebellion',zh='佩里塔叛乱',type='任务',
        summary='从深溯池选择回忆。每完成 1 次遭遇战结算 B 池，每满 3 次额外结算 A 池，完成任务结算 C 池。',
        links=['tauron-strike','perita'],reading=dict(sources=[ZH41,DE,MECHANICS],paths=paths,steps=[
        ['进入任务','在导航中打开深溯池。完成《旧日和平》或使用任务预览后可进入。预览不解锁系列任务专属商人。'],
        ['12 分钟战场','选择回忆决定 B 池材料。计时结束后进入最终决战，完成任务才获得 C 池奖励。'],
        ['奖励示例','若完成 6 次遭遇战并通关，共结算 6 次 B 池、2 次 A 池、1 次 C 池。这里只计算任务奖励池。']])),
        ['佩里塔叛乱 C 轮','佩里塔叛乱怎么打','深溯池 佩里塔','佩里塔叛乱奖励','The Perita Rebellion C','佩里塔叛乱 B 轮','佩里塔叛乱 A 轮'])
    bridge('perita','perita-rebellion')
    resources={key:(en['name'],zh['name']) for key,en,zh in paired('ExportResources')}
    vendor=load('Vendors-data')['Vendors']['Marie']
    prices={tuple(row) for row in vendor['Offerings']}
    require(vendor['Currency']==[entry[2] for entry in RECALL]
            and prices=={(entry[1],'Antique',150,1) for entry in ARTIFACTS},'Marie artifact offerings')
    artifact_keys=['artifact-'+entry[1].lower() for entry in ARTIFACTS]
    supply_ids=['930a4da3bcfa00f0','00f69b076e1d8fa6','885462c3072f883c']
    register(MARIE,dict(zh='玛丽·勒鲁',en='Marie Leroux',type='商人',
        summary='完成《旧日和平》后，以漂泊者进入解剖圣所的大教堂。玛丽出售五学派的工匠使文物，也用佩里塔叛乱材料兑换每日轮换商品。',
        links=[*artifact_keys,'tauron-strike','perita-rebellion',*supply_ids],reading=dict(sources=[ZH41,EN41,MARIE_SHOP],steps=[
        ['购买工匠使文物','先解锁对应专精学派。每件需要抒情桥、人格超核、蛔虫 Prime 各 150 份。'],
        ['轮换商店','每日 00:00 UTC（北京时间 08:00）刷新。可用名盘、荣誉勋章和军功勋章兑换轮换的工匠使文物 Mod、赋能及材料。'],
        ['回忆材料包','英文 Wiki 记录每日从三种回忆材料中轮换一种，每包 15 份，所需材料从上述三种中取两种。资源包每日限购，当日品种及花费以游戏面板为准。'],
    ])),['玛丽','玛丽商店','玛丽轮换','玛丽兑换','工匠使文物在哪买','Marie','Marie shop'])
    for key,(school,en,zh,form,effect) in zip(artifact_keys,ARTIFACTS,strict=True):
        register(key,dict(zh=zh,en=en,type='工匠使文物',
            summary=school+' 学派的工匠使文物（'+form+'）。解锁学派后，可在大教堂向玛丽购买，启用该学派的 Tauron 打击。',
            links=[MARIE,'tauron-strike'],reading=dict(sources=[ZH41,EN41,ARTIFACT_WIKI],steps=[
                ['购买材料','抒情桥、人格超核、蛔虫 Prime 各 150 份。'],
                ['购买前提','完成《旧日和平》并解锁 '+school+' 学派，再以漂泊者前往解剖圣所的大教堂。'],
                ['装备与试用','取得后激活对应学派即可装备。佩里塔叛乱内可先试用所选学派的 Tauron 打击。'],
                ['打击方式',effect],
            ])),[zh+'怎么获得',zh+'怎么解锁',school+' 工匠使文物',school+' Tauron 打击'])
        bridge('tauron-strike',key)
    bridge('tauron-strike',MARIE)
    bridge('perita-rebellion',MARIE)
    for key,quantity in zip(supply_ids,[150,60,25],strict=True):
        resource=entries[key]
        require(resources.get(resource['game'])==(resource['en'],resource['zh']),key)
        drops=[]
        for path in paths:
            row,=[r for r in path['pools']['A'] if r[1]==str(quantity)+'X '+resource['en']]
            _,_,percent,block,pos=row
            drops.append(dict(section='Missions',origin=path['origin'],display='回忆：'+path['zh'],
                              stage='Rotation A',gate=None,percent=percent,block=block,pos=pos,quantity=quantity))
        resource['reading']=dict(sources=[ZH41,MARIE_SHOP,DE],drops=drops,steps=[
            ['任务获取','在深溯池的佩里塔叛乱击败敌人、开容器或完成遭遇战。普通回忆每累计完成 3 次遭遇战，还会结算一次 A 池。'],
            ['兑换用途','在大教堂向玛丽兑换轮换的 Mod、赋能及材料。当日搭配及费用查看商店。'],
        ])
        bridge(key,MARIE)
        bridge(key,'perita-rebellion')
    guilty=entries[GUILTY]
    require((guilty['game'],guilty['en'],guilty['zh'])==('SolNode257','The Guilty','有罪之人'),GUILTY)
    guilty_origin='Dark Refractory, Deimos/The Guilty (The Perita Rebellion)'
    (guilty_reward,percent,block,pos),=db.execute("""select reward,percent,block,pos from rewards
        where origin=? and section='Missions' and stage='Rotation B'""",(guilty_origin,))
    require((guilty_reward,percent)==('Lyroic Bridge','100.00'),guilty_origin)
    guilty['summary']='有罪之人是佩里塔叛乱的首领连战。解锁后从深溯池进入佩里塔叛乱，勾选「有罪之人」。'
    guilty['reading']=dict(sources=[book['patches']['notes']['42-0-0']['url'],GUILTY_WIKI,DE],steps=[
        ['重复通关','英文 Wiki 记录通关获得 10 份抒情桥与 1 个随机工匠使文物赋能。'],
        ['首次通关','英文 Wiki 将导师 Ayatan 登陆艇饰物及称号列为首通奖励。'],
        ['奖励表口径','DE 原表列有该入口的 A、B、C 池。英文攻略按首领连战通关描述奖励，不能据原表推断普通回忆的遭遇战结算也适用。'],
    ],separateSourceRows=[dict(section='Missions',origin=guilty_origin,display='有罪之人 · 抒情桥',
        stage='Rotation B',gate=None,percent=percent,block=block,pos=pos,reward=guilty_reward)],
        separateSourceRowsNote='这条 100.00% 是 DE 表中「有罪之人」连战入口的 Rotation B 记录；它不代表普通回忆遭遇战的奖励。普通回忆奖励按上方对应流程单独查看。')
    bridge(GUILTY,'perita-rebellion')
    bridge('perita-rebellion',GUILTY)
    for (boss,cn,material,name,suffix),path in zip(RECALL,paths,strict=True):
        game='/Lotus/Types/Gameplay/Tau/Resources/TwelveBossResource'+suffix+'Item'
        require(resources.get(game)==(material,name),game)
        key=digest(game.encode())[:16]
        _,_,percent,block,pos=path['pools']['B'][0]
        steps=[['普通回忆','进入「回忆：'+cn+'」。每完成一次遭遇战获得 1 份，击败该入口的最终首领另得 10 份。'],
               ['系列任务','完成《旧日和平》后，收件箱奖励含 75 份。'],
               ['钢铁之路','普通回忆里的受控 Prime 战甲也有机会掉落 2 份。该掉落可出现在其他回忆入口，最终先锋战不计入这条。'],
               ['购买与用途','工匠使文物获取组合包含三种回忆材料各 150 份，限购一次。向玛丽购买任一学派的工匠使文物需三种各 150 份。材料也用于升级 Tauron 专精节点。']]
        steps.insert(2,['玛丽轮换','大教堂每日 00:00 UTC 刷新。轮到该材料时可兑换 15 份，具体花费以当日面板为准。'])
        links=['perita-rebellion','tauron-strike',MARIE]
        sources=[ZH41,MECHANICS,DE,MARIE_SHOP]
        if boss=='Hunhullus':
            steps.insert(2,['有罪之人','还可通过该首领连战的通关奖励获得 10 份。'])
            links.append(GUILTY)
            sources.append(GUILTY_WIKI)
        register(key,dict(zh=name,en=material,game=game,source='ExportResources',type='材料',
            summary='在佩里塔叛乱选择「回忆：'+cn+'」。完成遭遇战和击败最终首领均可获得。',links=links,
            reading=dict(sources=sources,steps=steps,drops=[dict(section='Missions',origin=path['origin'],
                display='回忆：'+cn,stage='Rotation B',gate=None,percent=percent,block=block,pos=pos)])),
            [game,name+'怎么获得',name+'怎么刷',name+'哪里刷'])
        for target in links:
            bridge(target,key)
    from tau_arcanes import CHIPFLIP_PSA, HOTFIX, HOTFIX4, HOTFIX5, cards as arcane_cards
    for game, summary in SKILL_HOTFIX.items():
        key='skill-'+digest(game.encode())[:16]
        require(entries[key]['game']==game, game)
        entries[key]['tip']=dict(title='PC 热修 45.0.3',text=summary,url=HOTFIX)
        bridge(key,'tau-fixes')
        bridge('tau-fixes',key)
    evasive='c477f70b49517d3a'
    require((entries[evasive]['game'],entries[evasive]['en'])==
            ('/Lotus/Upgrades/Mods/Warframe/AvatarParkourArmorRegenMod','Evasive Recovery'),evasive)
    evasive_reading=entries[evasive].setdefault('reading',dict(sources=[],steps=[]))
    evasive_reading['sources']=list(dict.fromkeys([*evasive_reading['sources'],HOTFIX5]))
    evasive_reading['steps'].append(['PC 45.0.5 修复',
        'DE 修复了不同跑酷动作各自叠加回避恢复层数的问题。现在所有跑酷动作共用层数，恢复效果回到每秒最多 30 点生命值。'])
    for target in ('tau-fixes','tau-hotfix-45-0-5'):
        bridge(evasive,target)
        bridge(target,evasive)
    toxic='skill-402c237f74d241df'
    require(entries[toxic]['game']=='/Lotus/Powersuits/Saryn/Abilities/WeaponPoisonAbility',toxic)
    entries[toxic]['tip']=dict(title='PC 热修 45.0.4',url=HOTFIX4,
        text='45.0.4 回退全局异常递归改动，修复了剧毒鞭笞受该改动影响的问题。')
    bridge(toxic,'tau-hotfix-45-0-4')
    bridge('tau-hotfix-45-0-4',toxic)
    for key,(game,name,url,message) in TAU_ISSUES.items():
        card=entries[key]
        require((card['game'],card['en'])==(game,name),game)
        title='PC 45.0.3 已知问题'
        if card['type']=='Mod':
            reading=card.setdefault('reading',dict(sources=[],steps=[]))
            reading['sources']=[*reading['sources'],url]
            reading['steps'].append([title,message])
        else:
            require('tip' not in card,game)
            card['tip']=dict(title=title,text=message,url=url)
        bridge(key,'tau-fixes')
        bridge('tau-fixes',key)
    damage=entries['tau-damage']['reading']
    damage['sources']=[*damage['sources'],TAU_KNOWN]
    damage['steps'].append(['PC 45.0.3 已知问题',
        '联机时，非房主每次射击只能触发一次 Tau 或 Tau 组合异常。DE 将此条列为需要代码修复。'])
    bridge('tau-damage','tau-fixes')
    bridge('tau-fixes','tau-damage')
    lashali='b24bb7558e8f056b'
    require(entries[lashali]['game']=='/Lotus/Types/Gameplay/TauPerita/Resources/TauPeritaResourceUncommon',lashali)
    entries[lashali]['tip']=dict(title='石榴石刺杀 · 固定获取',url=HOTFIX,
        text='击败远古重击者后，普通难度固定掉落 5 份提纯拉沙利，钢铁之路固定掉落 10 份。与任务随机结算分开。')
    key=normalize('提纯拉沙利 固定获取')
    require(key not in index,key)
    index[key]=[lashali]
    bridge(lashali,'garnet')
    bridge('garnet',lashali)
    from perita_resources import GUIDE,MISSIONS,cards as perita_cards
    for key,card,aliases in perita_cards(db,entries):
        register(key,card,aliases)
    for target in dict.fromkeys([*entries[GUIDE]['links'],*MISSIONS.values()]):
        bridge(target,GUIDE)
    for note in data('mission-notes.json'):
        key=note['id']
        for origin in note['origins']:
            stages=db.execute('select distinct stage from rewards where section=? and origin=?',
                              (note['section'],origin))
            require({v for v, in stages}=={'Rotation A','Rotation B','Rotation C'},origin)
        register(key,dict(zh=note['zh'],en=note['en'],type='任务',summary=note['summary'],
            reading=dict(sources=note['sources'],steps=note['steps'])),note['aliases'])
        for target in note['links']:
            bridge(key,target)
            bridge(target,key)
    arcanes = list(arcane_cards(db, load))
    for key, card, aliases, _ in arcanes:
        register(key,card,aliases)
    from tau_arcanes import hokra_guide
    hokra_guide(db,entries,register,bridge,arcanes,tau_zh)
    for key, _, _, links in arcanes:
        for target in links:
            bridge(key,target)
            bridge(target,key)
    arsenal_patch='https://www.warframe.com/en/patch-notes/pc/44-1-3'
    arsenal_zh='https://forums.warframe.com/topic/1529800-%E3%80%8Anarin-%E7%9A%84%E5%86%B0%E5%88%83%E3%80%8B%EF%BC%9A%E5%86%B0%E5%B0%81%E7%BE%81%E7%BB%8A%EF%BC%9A%E7%83%AD%E4%BF%AE-4413/'
    register('riven-mods',dict(en='Riven Mods',zh='裂罅 Mod',type='机制',
        summary='PC 44.1.3 移除了按武器区分的裂罅倾向性。属性可出现的数值范围统一采用相当于旧版 1.2 倾向性的倍率。',
        reading=dict(sources=[arsenal_patch,arsenal_zh,'https://www.warframe.com/en/patch-notes/pc/44-0-0',
                              'https://www.warframe.com/en/patch-notes/pc/44-1-0'],steps=[
            ['武器倾向性','旧攻略里的武器倾向性只适用于对应历史版本。以绝路 Prime 和哈帕克为例，原来的 0.7 和 1.55 都改用统一倍率。比较卡面时仍须分别看词条和数值。'],
            ['属性锁定','每次可锁定一项属性。加锁和解锁本身免费，带锁循环消耗双倍赤毒，并保留正、负属性各自的数量。关闭循环界面后，需要重新加锁。'],
            ['裂罅熔接','熔接使用裂罅熔接器，把两个指定属性换成一个熔接属性和一个随机属性。保留熔接属性本身无需支付双倍循环费用；若另外使用属性锁定，该次循环仍需双倍赤毒。'],
        ])),['裂罅','紫卡倾向性','裂罅倾向性','裂罅倾向性取消','裂罅属性锁定','裂罅熔接','Riven Disposition'])
    register('ammo-efficiency',dict(en='Ammo Efficiency',zh='弹药效率',type='机制',
        summary='PC 44.1.3 起，多个来源叠加的弹药效率最高为 75%，增幅器和殁世机甲也适用。明确授予无限弹药的效果按各自条件生效。',
        reading=dict(sources=[arsenal_patch,arsenal_zh],steps=[
            ['弹药效率上限','达到 75% 时，DE 以每 4 发消耗 1 发说明其效果。增加更多弹药效率也无法把这个比例降至零。'],
            ['增幅器与腰射','永恒·流转满级时，虚空弹射后为增幅器提供 75% 弹药效率，持续 8 秒。AX-52 的 75% 弹药效率只适用于腰射。'],
            ['无限弹药','虚空裂缝中开启遗物后的对应武器增益可以提供无限弹药。赋能·枪炮满级时，用手枪弱点击杀有 60% 几率获得 12 秒无限弹药。头脑风暴和头颅射击满级时，爆头有 40% 几率获得 2 秒无限弹药。'],
        ])),['弹药效率上限','无限弹药','增幅器弹药效率','裂罅弹药效率','infinite ammo'])
    arsenal_links={
        'riven-mods': {
            '1ea479c379fcbfd8':'Rubico Prime','c600486d27d6b4a5':'Harpak',
            '0bcf614e11b4c717':'Rifle Riven Mod','2263a29f3593b628':'Shotgun Riven Mod',
            '7b29cc6bdf5f0971':'Pistol Riven Mod','4b57e83b2f4b3340':'Melee Riven Mod',
            '1063768031f1cefe':'Kitgun Riven Mod','b0bdb764a1e36ad6':'Zaw Riven Mod',
            '2e9c91da231562c5':'Companion Weapon Riven Mod','f69169dd3517217c':'Archgun Riven Mod',
            'ammo-efficiency':'Ammo Efficiency',
        },
        'ammo-efficiency': {
            '7ebc7ac6cc13a935':'AX-52','arcane-5126ae6bc6050391':'Arcane Pistoleer',
            'arcane-9fc046977fba9774':'Eternal Logistics','adf7834ab1b50306':'Astral Bond',
            '4d1947a607aaa025':'Brain Storm','e4bdafd168afc903':'Skull Shots',
        },
    }
    for guide,targets in arsenal_links.items():
        for target,name in targets.items():
            require(entries[target]['en']==name,name)
            bridge(guide,target)
            bridge(target,guide)

    from icebind import extend as extend_icebind
    extend_icebind(db,entries,load,register,bridge)
    for key,name in [('cbca7dca558b50b5','Riven Splicer'),('0096642b501ba648','Kuva')]:
        require(entries[key]['en']==name,name)
        bridge('natahgasa',key)
        bridge(key,'natahgasa')

    acid='2ae77ea734588cda'
    detonation_mods={
        acid:'Acid Shells',
        '8c9ddd38527599e3':'Amalgam Furax Body Count',
        'ce83f9cbcbd92102':'Vulcan Blitz',
        'b29e4c69ff5a0c72':'Explosive Demise',
        '710e018563107982':'Combustion Beam',
        '8af1ea48f6fa9a59':'Thermagnetic Shells',
        '650ae3a42d5ee535':'Entropy Detonation',
    }
    register('status-recursion',dict(en='Status Recursion and Death Explosions',zh='异常状态连锁与死亡爆炸',type='机制',
        summary='元素弹药触发死亡爆炸、异常伤害继续触发异常，是两次不同热修处理的联动。酸性弹药当前卡面爆炸半径为 10 米。',
        reading=dict(sources=[arsenal_patch,HOTFIX,CHIPFLIP_PSA,HOTFIX4],steps=[
            ['PC 44.1.3 · 元素弹药','公告所列七张 Mod 仍受元素弹药伤害和异常加成。由此生成的异常无法再触发同一死亡爆炸。酸性弹药半径从 15 米缩至 10 米。'],
            ['PC 45.0.3 · 异常状态','此版把爆炸异常已有的递归限制推广到所有触发几率效果。异常伤害自行继续触发异常的连锁受到限制。'],
            ['PC 45.0.4 · 回退','DE 已回退 45.0.3 的全局递归调整，剧毒鞭笞与近战·侵染受到该改动影响的问题已修复。霰弹·逆转单独重做。'],
        ])),['异常状态递归','酸性弹药递归','酸性弹药回退','元素弹药连爆','霰弹逆转重做'])
    for key,name in detonation_mods.items():
        require(entries[key]['en']==name and entries[key]['type']=='Mod',name)
        bridge(key,'status-recursion')
        bridge('status-recursion',key)
    entries[acid]['reading']=dict(sources=[arsenal_patch],steps=[
        ['版本差异','PC 44.1.3 调整为 10 米半径。元素弹药仍可提供伤害与异常加成，其异常触发的死亡爆炸不会继续引发同样的爆炸。'],
    ])
    for target in ('tau-fixes','tau-hotfix-45-0-4','arcane-b71d5ce1c084fc8f','arcane-dc07407eccbb9ce9',
                   'skill-402c237f74d241df','skill-a17977c0448cddc9','61244846cd43f5c6'):
        bridge(target,'status-recursion')
        bridge('status-recursion',target)

    from companion_bonds import extend as extend_companion_bonds
    extend_companion_bonds(entries,load,register,bridge)
    from ascension import extend as extend_ascension
    extend_ascension(db,entries,labels,register,bridge)
    from constellations import extend as extend_constellations
    extend_constellations(db,entries,register,bridge)
    from hex_bounties import extend as extend_hex_bounties
    extend_hex_bounties(db,entries,load,register,bridge)
    from stage_defense import extend as extend_stage_defense
    extend_stage_defense(db,entries,load,register,bridge)
    from coda import extend as extend_coda
    extend_coda(db,entries,load,register,bridge)
    from perita_resources import standing_cards
    standing_cards(entries,register,bridge)
    from prime_legends import extend as extend_prime_legends
    extend_prime_legends(db,entries,register,bridge)
    from requiem import extend as extend_requiem
    extend_requiem(db,load,register,bridge)
    from research_rewards import extend as extend_research_rewards
    extend_research_rewards(db,entries,load,register,bridge)
    from dog_days import extend as extend_dog_days
    extend_dog_days(entries,register,bridge)
    from arcane_events import extend as extend_arcane_events
    extend_arcane_events(entries,load,register,bridge)
    fissure_rule='https://www.warframe.com/en/patch-notes/pc/35-5-0'
    entries['tau-fissure']['reading']=dict(sources=[fissure_rule,tau_zh,HOTFIX,
        'https://www.warframe.com/en/patch-notes/pc/32-0-0'],steps=[
        ['钢铁之路奖励','在钢铁裂缝中成功开启自己的遗物，每开启一枚会额外获得 1 个钢铁精华。'],
        ['可选遗物','队友可选择不同纪元的遗物。全能裂缝支持古纪、前纪、中纪、后纪，安魂遗物走安魂裂缝。'],
        ['护送车队','PC 45.0.3 修复反应物不足时车队全能裂缝可能卡住的问题。开启仍需集齐 10 个反应物。'],
    ])
    for target in ('prime-legends','fornax-survival','fornax-cascade','harvest','convoy','steel-tau'):
        bridge('tau-fissure',target)
        bridge(target,'tau-fissure')
    from steel_path import extend as extend_steel_path
    extend_steel_path(db,entries,load,register,bridge)
    catalyzing,dragon_key='5492a5db0ed94200','317bc29f463009a6'
    require(entries[catalyzing]['zh']=='催化护盾' and entries[dragon_key]['zh']=='腐朽龙钥',
            'shield gate equipment identity')
    shield_release=book['patches']['notes']['34-0-0']['url']
    register('shield-gating',dict(en='Shield Gating',zh='护盾保险',type='机制',
        summary='战甲护盾被打空时，护盾保险会挡住该次命中溢出的伤害，并短暂无敌。常规持续时间取决于破盾前实际剩余的护盾。',
        reading=dict(sources=[shield_release,'https://www.warframe.com/zh-hans/news/devstream-173-overview',
                              entries[catalyzing]['tip']['url']],steps=[
            ['常规护盾','最低 0.33 秒。破盾前有至少 1,150 点护盾时，达到 2.5 秒上限。护盾只回了一部分时，用实际剩余护盾判断。'],
            ['催化护盾','满级时最大护盾变为原来的 20%。从满护盾被打空时提供 1.33 秒；破盾前未回满时，持续时间在 0.33 至 1.33 秒之间。'],
            ['腐朽龙钥','装备腐朽龙钥时，护盾保险的持续时间上限是 0.33 秒。'],
        ])),['护盾门','战甲护盾门','护盾保险时长','催化护盾怎么用','腐朽龙钥 护盾保险','shield gate'])
    for target in (catalyzing,dragon_key):
        bridge('shield-gating',target)
        bridge(target,'shield-gating')
    honoria = data('honoria.json')
    for note in honoria:
        sources = [ZH41, EN41, *tau_damage_sources] if note['id'] == 'honoria' else tau_damage_sources
        register(note['id'], dict(zh=note['zh'], en=note['en'], type=note['type'], summary=note['summary'],
                                  reading=dict(sources=[*sources,*note.get('evidence',[])], steps=note['steps'])), note['aliases'])
    for note in honoria:
        for target in note['links']:
            bridge(note['id'], target)
            bridge(target, note['id'])
    from honoria_old_peace import extend as extend_honoria_old_peace
    extend_honoria_old_peace(entries,load,register,bridge)
    from kitguns import extend as extend_kitguns
    for key, aliases in extend_kitguns(db,entries,load,register,bridge):
        for alias in aliases:
            matches = index.setdefault(normalize(alias), [])
            if key not in matches:
                matches.append(key)
    return issues
