"""Publish the 49 titles explicitly listed in DE's Old Peace announcement."""
from atlas import digest
from wiki import data, require

EN = 'https://www.warframe.com/en/patch-notes/pc/41-0-0'
ZH = 'https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0'
COMMUNITY = 'https://wiki.warframe.com/w/Honoria#Purchase_from_La_Cath%C3%A9drale'
ROATHE = 'roathe-honoria'
FOCUS = 'focus-honoria'
TRAINING = ['Naramon','Zenurik','Madurai','Unairu','Vazarin']


def extend(entries, load, register, bridge):
    titles = load('Honorias-data')
    lock = data('modules.json')
    module_url = ('https://github.com/'+lock['repo']+'/blob/'+lock['revision']
                  +'/json/Module-Honorias-data.json')
    raw = load('Vendors-data')['Vendors']['Roathe']['Offerings']
    offers = {r[0]:r for r in raw if r[1]=='Honoria'}
    rows = data('honoria-old-peace.json')
    require(len(rows)==49 and len({r['game'] for r in rows})==49
            and [r['school'] for r in rows if 'school' in r]==TRAINING, 'Old Peace announcement inventory')
    grouped = {ROATHE:[],FOCUS:[]}
    for r in rows:
        title = titles[r['moduleName']]
        game = r['game']
        require(title['InternalName']==game and title['Introduced']=='41'
                and r['id']=='honoria-old-peace-'+digest(game.encode())[:16],r['en'])
        position = title['Position'].lower()
        official = r['officialPosition']
        require({position,official}<={'prefix','suffix'},r['en'])
        zh, en, key = r['zh'],r['en'],r['id']
        if 'school' in r:
            merchant = FOCUS
            only, = r['costs']
            require(title['Tags']==['Focus'] and title['Price']=={'Focus':'5,000,000'}
                    and only['quantity']==5000000 and only['en']=='Focus',en)
            acquisition = f'将 {r["school"]} 学派的非 Tau 节点全部升满后，在该学派的代表商店兑换。'
        else:
            merchant = ROATHE
            name, category, prices, quantity = offers[r['vendorName']]
            require(category=='Honoria' and quantity==1 and 'Roathe' in title['Tags']
                    and {c['vendorKey']:c['quantity'] for c in r['costs']}==prices,en)
            acquisition = '完成《旧日和平》后，到解剖圣所的大教堂找罗瑟，在荣誉称号商店兑换。'
        items = []
        links = [merchant,'honoria']
        for c in r['costs']:
            item = {k:v for k,v in c.items() if k!='vendorKey'}
            if game_id:=c.get('game'):
                public_id = digest(game_id.encode())[:16]
                if public_id in entries:
                    require(entries[public_id]['game']==game_id,game_id)
                    item['id']=public_id
                    links.append(public_id)
            items.append(item)
        price_label = '、'.join(f'{c["zh"]} ×{c["quantity"]:,}' for c in items)
        steps = [['兑换位置',acquisition],['所需材料',price_label]]
        if position == official:
            placement = dict(position=official,source=EN)
            steps.append(['显示位置','在玩家昵称之前显示。' if official=='prefix' else '在玩家昵称之后显示。'])
        else:
            placement = dict(status='source-conflict',announcement=official,module=position,
                             announcementSource=EN,referenceSource=module_url)
            steps.append(['显示位置','英文公告与公开模块给出的昵称位置不同，请按游戏内预览确认。'])
        if 'reconciliation' in r:
            steps.append(['资料附注',r['reconciliation']])
        exchange = dict(item=key,merchant=merchant,costs=items,source=EN,quantity=1)
        grouped[merchant].append(exchange)
        register(key,dict(zh=zh,en=en,type='荣誉称号',game=game,summary=f'{acquisition} 需要 {price_label}。',
            reading=dict(sources=[EN,ZH,COMMUNITY,module_url,*r.get('extraSources',[])],
                         exchange=exchange,titlePlacement=placement,steps=steps),
            links=links),[game,en+' Honoria',zh+'称号'])

    register(ROATHE,dict(en='Roathe’s Honoria',zh='罗瑟的荣誉称号商店',type='商人',
        summary='完成《旧日和平》后，在解剖圣所的大教堂找罗瑟。这里可按名称查询更新 41 公告列出的 44 个称号及其兑换材料。',
        reading=dict(sources=[EN,ZH,COMMUNITY],offers=grouped[ROATHE],steps=[
            ['在哪里购买','在大教堂与罗瑟对话，选择浏览荣誉称号。购买前可以查看它和昵称的组合。'],
            ['现金称号','「大手笔」需 100,000 现金，「一掷千金」需 1,000,000，「挥金如土」需 2,500,000。'],
            ['多种材料','「热情守护」需要两种水晶碎片，「打不死的」需要四种巨兽资源，各项数量在词条内列明。'],
        ]),links=['honoria',FOCUS,'descendia-steel-final',*[r['item'] for r in grouped[ROATHE]]]),
        ["Roathe's Honoria",'罗瑟称号','大教堂荣誉称号','罗瑟荣誉称号兑换'])
    register(FOCUS,dict(en='Focus School Honoria',zh='专精学派荣誉称号',type='指南',
        summary='五个专精学派各提供一个先锋称号，每个称号需花费该学派的 500 万专精。',
        reading=dict(sources=[EN,ZH],offers=grouped[FOCUS],steps=[
            ['如何购买','将目标学派的非 Tau 节点全部升满，再打开该学派的代表商店。五个先锋称号各自使用对应学派专精。'],
            ['装备与移除','在暂停菜单打开个人档案，再进入荣誉称号。选择相应称号预览，也可选择「无」。'],
        ]),links=['honoria',ROATHE,*[r['item'] for r in grouped[FOCUS]]]),
        ['专精先锋','专精称号','专精学派代表商店','Focus School titles'])
    bridge('honoria',ROATHE)
    bridge('honoria',FOCUS)
    bridge('honoria-clarion-of-hope',ROATHE)
    bridge(ROATHE,'honoria-clarion-of-hope')
    for rec in [*grouped[ROATHE],*grouped[FOCUS]]:
        for cost in rec['costs']:
            if cost.get('id') in ('678257de492a86d0','0096642b501ba648','6a574a95110ec2e1'):
                bridge(cost['id'],rec['item'])
