import json
from pathlib import Path
import os
import sqlite3
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
from concordance import closed,risk,suggest
from desk import SCHEMA
from atlas import paired
from unified import Query
from watch import localized_digest


class Field(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=Query(ROOT)

    def test_kitgun_parts_keep_slot_vendor_and_source_conflict(self):
        q=self.q
        guide=q.get('kitgun')
        self.assertEqual(guide['reading']['assembly']['slots'],['枪膛','握把','填弹器'])
        fortuna=q.get('kitgun-fortuna')['reading']['offers']
        deimos=q.get('kitgun-deimos')['reading']['offers']
        self.assertEqual((len(fortuna),len(deimos)),(28,8))
        rows={r['en']:r for r in fortuna+deimos}
        self.assertEqual((rows['Catchmoon']['category'],rows['Catchmoon']['price']),('枪膛',500))
        self.assertEqual((rows['Steadyslam']['weaponSlot'],rows['Steadyslam']['rank'],
                          rows['Steadyslam']['price']),('primary',2,2000))
        self.assertIn('conflictingSource',rows['Brash'])
        self.assertEqual((rows['Palmaris']['weaponSlot'],rows['Ulnaris']['weaponSlot']),
                         ('primary','secondary'))
        self.assertEqual((rows['Vermisplicer']['merchant'],rows['Vermisplicer']['price']),
                         ('kitgun-deimos',500))
        self.assertEqual(rows['Splat']['category'],'填弹器')
        self.assertEqual(q.get(rows['Catchmoon']['item'])['attributes']['category'],'Pistols')
        for row in fortuna+deimos:
            item=q.get(row['item'])
            self.assertEqual(item['reading']['exchange'],row)
            self.assertIn(row['merchant'],item['links'])
            blueprint=q.get(row['blueprint'])
            self.assertEqual((blueprint['type'],blueprint['game']),('蓝图',row['blueprintGame']))
            self.assertEqual(blueprint['reading']['result']['game'],item['game'])
            self.assertEqual(blueprint['reading']['result']['item'],item['id'])
            self.assertIn(blueprint['id'],item['links'])
            construction=blueprint['reading']['construction']
            self.assertEqual((construction['credits'],construction['seconds']),(5000,3600))
            self.assertEqual(len(construction['materials']),4)
            for material in construction['materials']:
                target=q.get(material['entry'])
                self.assertEqual((target['game'],target['en'],target['zh']),
                                 (material['game'],material['en'],material['zh']))
                self.assertIn(target['id'],blueprint['links'])
        catchmoon=q.resolve('捕月蓝图')
        self.assertEqual(catchmoon['ids'],[rows['Catchmoon']['blueprint']])
        self.assertNotEqual(catchmoon['ids'][0],rows['Catchmoon']['item'])
        self.assertEqual(q.resolve('Sporelacer Blueprint')['ids'],[rows['Sporelacer']['blueprint']])
        materials=q.get(catchmoon['ids'][0])['reading']['construction']['materials']
        self.assertEqual([(m['zh'],m['quantity']) for m in materials],
                         [('心肌菌孢子',15),('铁镍合金',20),('洗涤者艾脑',10),('合金板',1700)])

    @unittest.skipUnless(os.getenv('FULL')=='1','local locked exports')
    def test_kitgun_recipe_materials_match_locked_export(self):
        recipes={key:en for key,en,zh in paired('ExportRecipes') if en==zh}
        resources={key:(en['name'],zh['name']) for key,en,zh in paired('ExportResources')}
        count=0
        for shop in ('kitgun-fortuna','kitgun-deimos'):
            for offer in self.q.get(shop)['reading']['offers']:
                blueprint=self.q.get(offer['blueprint'])
                recipe=recipes[blueprint['game']]
                actual=blueprint['reading']['construction']
                self.assertEqual((actual['credits'],actual['seconds']),
                                 (recipe['buildPrice'],recipe['buildTime']))
                self.assertEqual([(m['game'],m['quantity'],m['en'],m['zh']) for m in actual['materials']],
                    [(m['ItemType'],m['ItemCount'],*resources[m['ItemType']])
                     for m in recipe['ingredients']])
                count+=1
        self.assertEqual(count,36)

    def test_kitgun_refined_materials_have_blueprint_and_output(self):
        refined=set()
        for shop in ('kitgun-fortuna','kitgun-deimos'):
            for offer in self.q.get(shop)['reading']['offers']:
                recipe=self.q.get(offer['blueprint'])['reading']['construction']
                for material in recipe['materials']:
                    entry=self.q.get(material['entry'])
                    if 'blueprint' not in entry.get('reading',{}):
                        continue
                    refined.add(entry['id'])
                    bp=self.q.get(entry['reading']['blueprint'])
                    self.assertEqual(bp['reading']['result']['game'],entry['game'])
                    self.assertEqual(bp['reading']['result']['item'],entry['id'])
                    self.assertTrue(bp['reading']['construction']['reusable'])
                    self.assertIn(bp['id'],entry['links'])
                    for ingredient in bp['reading']['construction']['materials']:
                        target=self.q.get(ingredient['entry'])
                        self.assertEqual((target['game'],target['en'],target['zh']),
                                         (ingredient['game'],ingredient['en'],ingredient['zh']))
        self.assertEqual(len(refined),20)
        alloy=self.q.get(self.q.resolve('铁镍合金')['ids'][0])
        info=alloy['reading']['construction']
        self.assertEqual((info['quantity'],info['credits'],info['seconds']),(20,1000,60))
        self.assertEqual([(m['zh'],m['quantity']) for m in info['materials']],
                         [('铁镍矿',20),('回收金属',500),('生物质',100)])

    @unittest.skipUnless(os.getenv('FULL')=='1' and os.getenv('MODULES')=='1',
                         'local locked exports and vendor modules')
    def test_kitgun_refined_recipes_match_locked_sources(self):
        from companion import load_module
        recipes={key:en for key,en,zh in paired('ExportRecipes') if en==zh}
        resources={key:(en['name'],zh['name']) for key,en,zh in paired('ExportResources')}
        vendors=load_module('Vendors-data')['Vendors']
        checked=set()
        for shop in ('kitgun-fortuna','kitgun-deimos'):
            for offer in self.q.get(shop)['reading']['offers']:
                materials=self.q.get(offer['blueprint'])['reading']['construction']['materials']
                for material in materials:
                    entry=self.q.get(material['entry'])
                    if 'blueprint' not in entry.get('reading',{}) or entry['id'] in checked:
                        continue
                    checked.add(entry['id'])
                    bp=self.q.get(entry['reading']['blueprint'])
                    recipe=recipes[bp['game']]
                    actual=bp['reading']['construction']
                    self.assertEqual((recipe['resultType'],recipe['num'],recipe['consumeOnUse'],
                                      recipe['buildPrice'],recipe['buildTime']),
                                     (entry['game'],actual['quantity'],False,actual['credits'],actual['seconds']))
                    self.assertEqual([(m['game'],m['quantity'],m['en'],m['zh']) for m in actual['materials']],
                        [(m['ItemType'],m['ItemCount'],*resources[m['ItemType']])
                         for m in recipe['ingredients']])
                    name=(entry['en']+' x'+str(recipe['num'])+' Blueprint').casefold()
                    matching=[(vendor,row) for vendor in ('Smokefinger','Old Man Suumbaat','Otak')
                              for row in vendors[vendor]['Offerings']
                              if isinstance(row,dict) and row['1'].casefold()==name]
                    self.assertEqual(len(matching),1)
                    vendor,row=matching[0]
                    text=dict(bp['reading']['steps'])['获取蓝图']
                    self.assertIn(vendor,text)
                    self.assertIn(f"{row['3']:,}",text)
                    self.assertIn(str(row['Prereq'])+' 级',text)
        self.assertEqual(len(checked),20)

    def test_kitgun_fish_material_sources(self):
        import json
        notes=json.loads((ROOT/'data/kitgun-fish-sources.json').read_text('utf8'))
        self.assertEqual(len(notes),20)
        self.assertEqual(len({n['game'] for n in notes}),20)
        for note in notes:
            key=self.q.resolve(note['zh'])['ids'][0]
            card=self.q.get(key)
            self.assertEqual((card['game'],card['en'],card['zh']),
                             (note['game'],note['en'],note['zh']))
            self.assertEqual(card['reading']['steps'],note['steps'])
            self.assertEqual(len(card['reading']['sources']),2)
        scrubber=self.q.get(self.q.resolve('洗涤者艾脑')['ids'][0])
        self.assertIn('洞穴',dict(scrubber['reading']['steps'])['拆解伺服鱼'])
        self.assertIn('资源储藏箱',dict(scrubber['reading']['steps'])['其他途径'])
        tromyzon=self.q.get(self.q.resolve('多目鳗熵离子体')['ids'][0])
        self.assertIn('池塘鱼点',dict(tromyzon['reading']['steps'])['拆解伺服鱼'])
        self.assertIn('剥削者圆蛛',dict(tromyzon['reading']['steps'])['其他途径'])

    @unittest.skipUnless(os.getenv('FULL')=='1','local locked exports')
    def test_kitgun_fish_source_description_fingerprints(self):
        import json
        from hashlib import sha256
        notes=json.loads((ROOT/'data/kitgun-fish-sources.json').read_text('utf8'))
        resources={key:(en,zh) for key,en,zh in paired('ExportResources')}
        for note in notes:
            en,zh=resources[note['game']]
            self.assertEqual((en['name'],zh['name']),(note['en'],note['zh']))
            self.assertEqual(sha256(en['description'].encode()).hexdigest(),note['enDescriptionSha256'])
            self.assertEqual(sha256(zh['description'].encode()).hexdigest(),note['zhDescriptionSha256'])

    def test_kitgun_wild_material_sources_and_bounty_rows(self):
        import json
        notes=json.loads((ROOT/'data/kitgun-wild-sources.json').read_text('utf8'))
        self.assertEqual(len(notes),12)
        self.assertEqual(len({n['game'] for n in notes}),12)
        self.assertEqual(sum(n['bountyRowCount'] for n in notes),75)
        for note in notes:
            card=self.q.get(self.q.resolve(note['zh'])['ids'][0])
            self.assertEqual((card['game'],card['en'],card['zh']),
                             (note['game'],note['en'],note['zh']))
            self.assertEqual(len(card['reading']['drops']),note['bountyRowCount'])
            self.assertTrue(all(r['section'] in ('Orb Vallis Bounty Rewards','Cambion Drift Bounty Rewards')
                                for r in card['reading']['drops']))
            explanations=[s for s in card['reading']['steps'] if s[0]=='赏金奖励池']
            self.assertEqual(len(explanations),int(bool(note['bountyRowCount'])))
            if explanations:
                self.assertIn('不是完成阶段后依次推进',explanations[0][1])
                self.assertIn('https://wiki.warframe.com/w/Mission_Rewards',card['reading']['sources'])
        scintillant=self.q.get(self.q.resolve('闪烁体')['ids'][0])
        rows=scintillant['reading']['drops']
        self.assertEqual(len(rows),24)
        self.assertIn(('Level 15 - 25 Cambion Drift Bounty','Rotation A · Stage 1',1,'18.42'),
                      [(r['origin'],r['stage'],r['quantity'],r['percent']) for r in rows])
        self.assertIn(('Level 30 - 40 Arcana Isolation Vault','Rotation C · Final Stage',3,'4.00'),
                      [(r['origin'],r['stage'],r['quantity'],r['percent']) for r in rows])
        self.assertIn('奥秘隔离库',next(r['display'] for r in rows if r['origin'].endswith('Arcana Isolation Vault')))
        self.assertIn('挖掘',self.q.get(self.q.resolve('永冻晶矿')['ids'][0])['tip']['title'])
        tepa=self.q.get(self.q.resolve('缇帕瘤')['ids'][0])['reading']
        self.assertTrue(any('洞穴' in s[1] for s in tepa['steps']))
        self.assertIn('https://warframe.fandom.com/wiki/Tepa_Nodule',tepa['sources'])
        gorgaricus=self.q.get(self.q.resolve('葛嘉里菌孢子')['ids'][0])['reading']
        self.assertTrue(any(s[0]=='资源容器' for s in gorgaricus['steps']))
        self.assertIn('https://wiki.warframe.com/w/Gorgaricus_Spore',gorgaricus['sources'])

    @unittest.skipUnless(os.getenv('FULL')=='1','local locked exports and drop table')
    def test_kitgun_wild_sources_match_locked_input(self):
        import json
        from hashlib import sha256
        from release import encode
        notes=json.loads((ROOT/'data/kitgun-wild-sources.json').read_text('utf8'))
        resources={key:(en,zh) for key,en,zh in paired('ExportResources')}
        with sqlite3.connect((ROOT/'.local/wiki.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            for note in notes:
                en,zh=resources[note['game']]
                self.assertEqual((en['name'],zh['name']),(note['en'],note['zh']))
                self.assertEqual(sha256(en['description'].encode()).hexdigest(),note['enDescriptionSha256'])
                self.assertEqual(sha256(zh['description'].encode()).hexdigest(),note['zhDescriptionSha256'])
                rows=db.execute("select section,origin,stage,gate,reward,percent,block,pos from rewards "
                                "where (reward=? or reward glob ?) and section in (?,?) order by block,pos",
                                (note['en'],'*X '+note['en'],'Orb Vallis Bounty Rewards',
                                 'Cambion Drift Bounty Rewards')).fetchall()
                self.assertEqual(len(rows),note['bountyRowCount'])
                self.assertEqual(sha256(encode(rows)).hexdigest(),note['bountyRowsSha256'])

    def test_steel_path_unlocks_separate_rewards_and_teshin_limits(self):
        q=self.q
        path=q.get(q.resolve('怎么解锁钢铁之路')['ids'][0])
        self.assertEqual(path['id'],'steel-path')
        steps=dict(path['reading']['steps'])
        self.assertIn('最多 3 颗',steps['查还缺什么'])
        self.assertIn('深矿赏金无需',steps['始源星图的前置'])
        self.assertIn('普通难度的双衍历程、孤独纪事和无尽回廊',steps['双衍王境'])
        self.assertIn('要挑战的航道星舰节点',steps['航道星舰'])
        essence=q.get(q.resolve('钢铁精华')['ids'][0])
        self.assertEqual(essence['game'],'/Lotus/Types/Items/MiscItems/SteelEssence')
        rows=essence['reading']['drops']
        self.assertEqual(len(rows),11)
        self.assertEqual({(r['section'],r['quantity'],r['percent']) for r in rows},
                         {('Resource Drops by Source',2,'100.00')})
        self.assertEqual(sum(r['origin'].startswith('Hokra-') for r in rows),5)
        self.assertEqual({r['kind']:r['quantity'] for r in essence['reading']['fixedRewards']},
                         {'incursion':5,'railjack-completion':2,'own-relic-opened':1,'fornax-bounty-completion':1})
        incursion=q.get('steel-incursions')['reading']['completion']
        self.assertEqual((incursion['quantity'],incursion['unlocksNode']),(5,True))
        rail=q.get('steel-railjack')['reading']
        self.assertEqual((rail['completion']['quantity'],rail['trophy']['quantity']),(2,50))
        completion_step=dict(rail['steps'])['单场奖励']
        self.assertIn('随任务结算发放',completion_step)
        self.assertIn('卓越者掉落规则已被移除',completion_step)
        shop=q.get('teshin-steel-shop')
        offers={r['en']:r for r in shop['reading']['offers']}
        self.assertEqual({r['currency'] for r in offers.values()},{essence['id']})
        self.assertEqual((offers['Kuva']['price'],offers['Kuva']['quantity'],offers['Kuva']['limit']),(15,10000,25))
        self.assertEqual((offers['Relic Pack']['price'],offers['Relic Pack']['relicsPerPack'],
                          offers['Relic Pack']['limit']),(15,3,25))
        self.assertEqual((offers['Veiled Riven Cipher']['price'],offers['Veiled Riven Cipher']['limit']),(20,1))
        self.assertEqual(offers['Counterbalance']['price'],35)

    def test_old_peace_honoria_keeps_names_and_multi_material_costs(self):
        q=self.q
        roathe=q.get('roathe-honoria')
        focus=q.get('focus-honoria')
        self.assertEqual((len(roathe['reading']['offers']),len(focus['reading']['offers'])),(44,5))
        all_offers=roathe['reading']['offers']+focus['reading']['offers']
        items=[q.get(r['item']) for r in all_offers]
        self.assertEqual(len({r['game'] for r in items}),49)
        self.assertEqual(sum(r['reading']['titlePlacement'].get('status')=='source-conflict' for r in items),5)
        for r in all_offers:
            self.assertEqual(q.get(r['item'])['reading']['exchange'],r)
            self.assertIn(r['item'],q.get(r['merchant'])['links'])
        for zh,en,price in (('大手笔','Big Spender',100000),('一掷千金','Bigger Spender',1000000),
                            ('挥金如土','Biggest Spender',2500000)):
            key,=q.resolve(zh)['ids']
            self.assertEqual(q.get(key)['en'],en)
            self.assertEqual(q.get(key)['reading']['exchange']['costs'],
                             [dict(en='Credits',zh='现金',quantity=price)])
        matriarch=q.get(q.resolve('女家主')['ids'][0])
        patriarch=q.get(q.resolve('男家主')['ids'][0])
        self.assertEqual((matriarch['en'],patriarch['en']),('Matriarch','Patriarch'))
        self.assertEqual(patriarch['reading']['exchange']['costs'][0]['quantity'],75)
        self.assertIn('EntratiFragmentUncommonA',patriarch['reading']['exchange']['costs'][0]['game'])
        pair=q.get(q.resolve('热情守护')['ids'][0])['reading']['exchange']['costs']
        self.assertEqual({(r['zh'],r['quantity']) for r in pair},{('贝里克水晶碎片',200),('拉尼娅水晶碎片',200)})
        hydra=q.get(q.resolve('打不死的')['ids'][0])['reading']['exchange']['costs']
        self.assertEqual({(r['zh'],r['quantity']) for r in hydra},
                         {('脉动节瘤',50),('感染触肢',50),('几丁质外壳',50),('胆囊块',50)})
        knight=q.get(q.resolve('钢铁战士')['ids'][0])['reading']['exchange']['costs'][0]
        self.assertEqual((knight['id'],knight['quantity']),('678257de492a86d0',200))
        self.assertFalse(q.resolve('Blood in the Sand')['ids'])

    def test_historical_arcane_shops_bind_each_currency_and_keep_drops_separate(self):
        q=self.q
        expected={
            'scarlet-spear': ('猩红代币',{2020:4000}),
            'orphix-venom': ('相位电池',{2020:800}),
            'gargoyles-cry': ('怪异碎片',{2023:12}),
            'belly-of-the-beast': ('不稳定微粒',{2024:46,2025:30,2026:30}),
        }
        for event,(currency,price_by_year) in expected.items():
            with self.subTest(event=event):
                guide=q.get(event)
                reading=guide['reading']
                offers=reading['offers']
                self.assertEqual({season['year'] for season in reading['seasons']},set(price_by_year))
                self.assertEqual(len(offers),30*len(price_by_year))
                self.assertEqual(len({(o['item'],o['year']) for o in offers}),len(offers))
                self.assertEqual({(o['event'],o['status'],o['quantity']) for o in offers},
                                 {(event,'historical',1)})
                for o in offers:
                    self.assertEqual(q.get(o['currency'])['zh'],currency)
                    self.assertIn(o,q.get(o['item'])['reading']['archiveOffers'])
                    self.assertIn(o['item'],guide['links'])
                    self.assertIn(event,q.get(o['item'])['links'])
                    self.assertIn(o['source'],reading['sources'])
                featured=[o for o in offers if o['item']=='energize']
                self.assertEqual({o['year']:o['price'] for o in featured},price_by_year)
                if event=='belly-of-the-beast':
                    self.assertEqual({(o['limit'],o['clan']) for o in featured},{(42,True)})
                    regular=[o for o in offers if o['item']=='arcane-b5ed7ff58847f0d5']
                    self.assertEqual({o['year']:o['price'] for o in regular},{2024:1,2025:2,2026:2})
                    self.assertEqual({(o['limit'],o['clan']) for o in regular},{(42,False)})
        gargoyle=q.get('gargoyles-cry')['reading']
        self.assertEqual(gargoyle['seasons'][0]['endTime'],'2024-01-15T19:00:00Z')
        self.assertEqual(gargoyle['seasons'][0]['shopEndDate'],'2024-02-15')
        for name in ('Arcane Healing','Arcane Resistance'):
            entry=q.get(q.resolve(name)['ids'][0])
            row,=[o for o in entry['reading']['archiveOffers'] if o['event']=='gargoyles-cry']
            self.assertEqual(row['price'],5)
            self.assertIn('物品页标 3',dict(entry['reading']['steps'])['历史活动 · 合成兽像的悲鸣'])
        self.assertIn('ascension',q.get('belly-of-the-beast')['links'])
        self.assertNotIn('drops',q.get('belly-of-the-beast')['reading'])

    def test_requiem_current_drops_opening_conflict_and_legacy_exchange(self):
        q=self.q
        key,=q.resolve('安魂永恒遗物')['ids']
        card=q.get(key)
        self.assertEqual(card['en'],'Requiem Eterna Relic')
        self.assertEqual(q.resolve('Requiem Eterna')['ids'],[key])
        reading=card['reading']
        self.assertEqual({(r['origin'],r['percent'],r['quantity']) for r in reading['drops']},
                         {('Kuva Siphon','50.00',1),('Kuva Flood','100.00',1)})
        self.assertTrue(all(r['section']=='Dynamic Location Rewards' and not r['stage'] for r in reading['drops']))
        opening=reading['openingPool']
        self.assertFalse(opening['refinable'])
        self.assertEqual((opening['weighting'],opening['rawTotalPercent'],opening['status']),
                         ('equal','76.00','raw-total-incomplete'))
        self.assertEqual({r['reward'] for r in opening['rawRows']},
                         {'Fass','Jahu','Khra','Lohk','Netra','Ris','Vome','Xata'})
        self.assertEqual({r['percent'] for r in opening['rawRows']},{'9.50'})
        offers=q.get('palladino')['reading']['offers']
        self.assertEqual(len(offers),5)
        for roman in ('I','II','III','IV'):
            with self.subTest(roman=roman):
                item_id,=q.resolve(f'安魂 {roman} 遗物')['ids']
                legacy=q.get(item_id)['reading']
                self.assertEqual(len(legacy['drops']),24)
                self.assertEqual({r['section'] for r in legacy['drops']},{'Relics'})
                self.assertEqual({r['stageLabel'] for r in legacy['drops']},{'完整','优良','无暇','光辉'})
                self.assertIn(legacy['exchange'],offers)
                self.assertEqual((legacy['exchange']['price'],legacy['exchange']['limit']),(10,10))
        ultimatum=q.get(q.resolve('安魂通牒')['ids'][0])
        self.assertIn(ultimatum['reading']['exchange'],offers)
        self.assertEqual(ultimatum['reading']['exchange']['limit'],1)
        self.assertEqual({q.get(o['currency'])['zh'] for o in offers},{'裂罅碎块'})
        siphon=q.get('kuva-siphon')['reading']
        self.assertEqual(siphon['drops'],reading['drops'])
        self.assertEqual(siphon['harvest'],dict(version='45.0.0',
            source='https://www.warframe.com/en/patch-notes/pc/45-0-0',siphon=[1100,1400],flood=[2000,2800]))

    def test_coda_exchange_separates_drop_currency_bonus_and_batch(self):
        q=self.q
        shop=q.get(q.resolve('埃莉诺终幕武器')['ids'][0])
        self.assertEqual(shop['id'],'coda-weapons')
        self.assertIn('每把 10 个活体心肌细胞',shop['summary'])
        self.assertIn('精通段位 17',shop['summary'])
        steps=dict(shop['reading']['steps'])
        self.assertEqual((len(steps['A 批 · 7 把'].split('、')),len(steps['B 批 · 7 把'].split('、'))),(7,7))
        self.assertNotIn('横痃重炮',steps['A 批 · 7 把'])
        self.assertIn('横痃重炮',steps['B 批 · 7 把'])
        self.assertIn('终幕·血肢',steps['A 批 · 7 把'])
        weapons=[q.get(key) for key in shop['links'] if q.get(key).get('source')=='ExportWeapons']
        self.assertEqual(len(weapons),14)
        for item in weapons:
            with self.subTest(item=item['id']):
                route=dict(item['reading']['steps'])['从哪兑换']
                batch='A' if item['zh'] in steps['A 批 · 7 把'] else 'B'
                self.assertIn(batch+' 批',route)
                self.assertIn('需精通段位 17', route)
                self.assertNotIn('drops',item['reading'])
        currency=q.get(q.resolve('Live Heartcell')['ids'][0])
        currency_steps=dict(currency['reading']['steps'])
        self.assertIn('10–15 个',currency_steps['基础奖励'])
        self.assertIn('每击败一名队友',currency_steps['联机额外奖励'])
        self.assertIn('38-5-7',currency['reading']['sources'][-1])
        self.assertIn('10% 几率',currency_steps['快速修正'])
        self.assertNotIn('25%',currency_steps['快速修正'])
        coda_steps=dict(q.get('technocyte-coda')['reading']['steps'])
        self.assertIn('最多到 95%',coda_steps['查杀进度'])
        self.assertIn('要到 100%',coda_steps['查杀进度'])

    def test_antivirus_mods_keep_the_bounty_final_stage(self):
        q=self.q
        search=q.resolve('防病毒科腐者赏金')
        self.assertEqual(search['ids'],['coda-antivirus-bounty'])
        bounty=q.get(search['ids'][0])
        drops=bounty['reading']['drops']
        self.assertEqual(len(drops),8)
        self.assertEqual(len({row['block'] for row in drops}),1)
        self.assertEqual({(row['section'],row['stage'],row['percent']) for row in drops},
                         {('Hex Bounty Rewards','Final stage','12.50')})
        for row in drops:
            mod=q.get(q.resolve(row['display'])['ids'][0])
            origin,=mod['reading']['drops']
            self.assertEqual((origin['origin'],origin['block'],origin['pos']),
                             (row['origin'],row['block'],row['pos']))

    def test_perita_skins_use_chief_and_faction_uses_stable_enemy_links(self):
        q=self.q
        skin=q.get(q.resolve('达扎纳杠杆式步枪外观')['ids'][0])
        self.assertEqual(skin['game'],'/Lotus/Upgrades/Skins/Dax/SumpDaxLeverRifleSkin')
        self.assertIn('chief-neressh',skin['links'])
        self.assertNotIn('catulast',skin['links'])
        chief=q.get('chief-neressh')
        self.assertEqual(sum(q.get(key).get('source')=='ExportCustoms' for key in chief['links']),8)
        faction=q.get(q.resolve('污沼派达扎纳')['ids'][0])
        self.assertIn('30%',faction['summary'])
        units=[q.get(key) for key in faction['links'] if key.startswith('unit-')]
        self.assertGreaterEqual(len(units),16)
        self.assertTrue(all(unit['details']['faction']==faction['en'] for unit in units))
        self.assertIn('sump-dazannah',q.get('perita')['links'])

    def test_uranus_proxima_outposts_keep_talents_and_pools_separate(self):
        q=self.q
        self.assertEqual(q.resolve('天王星比邻星域')['ids'], ['pontis-tower'])
        for en,zh,key,resource,weapon,excluded,ally in (
            ('The Kuva Wytch','赤毒女巫号','kuva-wytch','翠绿天赋','Pride','Wrath','忍力'),
            ("Scoria's Angel",'火山石天使号','scorias-angel','猩红天赋','Wrath','Pride','维纳'),
        ):
            with self.subTest(zh=zh):
                self.assertEqual(q.resolve(zh)['ids'], [key])
                card=q.get(key)
                self.assertIn('协助'+ally,card['summary'])
                self.assertIn(resource,card['summary'])
                normal=[r for r in card['reading']['drops'] if not r['origin'].endswith(' Extra')]
                extra=[r for r in card['reading']['drops'] if r['origin'].endswith(' Extra')]
                self.assertEqual((len(normal),len(extra)), (6,4))
                self.assertEqual({r['percent'] for r in normal}, {'14.29'})
                self.assertEqual({r['percent'] for r in extra}, {'25.00'})
                self.assertTrue(all(excluded not in r['reward'] for r in normal))
                tentative,=card['reading']['separateSourceRows']
                self.assertEqual(tentative['reward'],'Sirius & Orion Blueprint')
                self.assertEqual(tentative['origin'],'Uranus/'+en+' (Skirmish)')
                self.assertIn('14.29%',card['reading']['separateSourceRowsNote'])
                self.assertIn('PC Update 43',card['reading']['separateSourceRowsNote'])
                self.assertIn('主蓝图',card['reading']['separateSourceRowsNote'])
                self.assertIn('部件掉落',card['reading']['separateSourceRowsNote'])
                self.assertNotIn('仍须核实',' '.join(text for _,text in card['reading']['steps']))
                arm=q.get(q.resolve(weapon)['ids'][0])
                self.assertTrue(all(r['origin']==tentative['origin'] for r in arm['reading']['drops']))
                token=q.get(q.resolve(resource)['ids'][0])
                self.assertIn(zh,token['summary'])
                self.assertIn(key,token['links'])
        self.assertEqual(len(q.get('arcane-1c2b7dd8f74da0c5')['reading']['drops']),2)

    def test_pontis_shop_prices_and_outpost_secrets(self):
        q=self.q
        vendor='pontis-hunhow'
        self.assertEqual(q.resolve('Hunhow')['ids'], [vendor])
        self.assertEqual(q.resolve('Sirius & Orion 兑换价格')['ids'], [vendor])
        shop=q.get(vendor)
        self.assertIn('全部兑换需要 270 个天赋',dict(shop['reading']['steps'])['首次制作'])
        self.assertIn('四张合计 545 个',dict(shop['reading']['steps'])['首次制作'])
        foundry=q.book['foundry']
        frame,=q.resolve('Sirius & Orion Blueprint')['ids']
        self.assertIn(vendor,q.get(frame)['links'])
        for part,cost in zip(foundry['frames'][frame],(275,90,90,90),strict=True):
            route,=[foundry['rules'][r] for r in part['routes'] if foundry['rules'][r]['kind']=='exchange']
            self.assertIn(f'{cost} 个翠绿天赋或 {cost} 个猩红天赋',route['value'])
            self.assertIn('完成《Jade 之影：众星》后',route['value'])
            self.assertEqual(route['source'],'https://wiki.warframe.com/w/Sirius_%26_Orion?oldid=2795770#Acquisition')
        for key,query,skin,mechanic,other in (
            ('kuva-wytch','嗜血头环','GarudaBloodCrown','5 台控制台','scorias-angel'),
            ('scorias-angel','凯圣头环','ProtoAshCrown','7 个绿色全息目标','kuva-wytch'),
        ):
            identity,=q.resolve(query)['ids']
            card=q.get(identity)
            self.assertEqual(card['game'],'/Lotus/Upgrades/Skins/Crowns/'+skin)
            self.assertIn(mechanic,dict(card['reading']['steps'])['开门'])
            self.assertNotIn('drops',card['reading'])
            self.assertIn(identity,q.get(key)['links'])
            self.assertNotIn(identity,q.get(other)['links'])
            self.assertIn(key,card['links'])

    def test_stage_defense_rewards_screamer_drops_and_flare_prices(self):
        q=self.q
        self.assertEqual(q.resolve('至日广场 C 轮')['ids'], ['stage-defense'])
        self.assertEqual(q.resolve('Solstice Square')['ids'], ['be5ddb4235dd06e3'])
        stage=q.get('stage-defense')
        self.assertIn('第 12 波完成后首次结算 C 轮',stage['summary'])
        rows=stage['reading']['drops']
        self.assertEqual(len(rows),24)
        for rotation,rate in zip('ABC',('0.97','1.98','4.23'),strict=True):
            group=[r for r in rows if r['stage']=='Rotation '+rotation]
            self.assertEqual(len({r['reward'] for r in group}),8)
            self.assertEqual({(r['percent'],r['origin'],r['gate']) for r in group},
                             {(rate,'Höllvania/Solstice Square (Defense)',None)})
            self.assertIn('Riot-848 Blueprint',{r['reward'] for r in group})
        screamer=q.get('scaldra-screamer')
        self.assertEqual(len(screamer['reading']['drops']),8)
        for row in screamer['reading']['drops']:
            self.assertEqual((row['section'],row['gate'],row['percent']),
                             ('Mod Drops by Source','Mod Drop Chance: 100.00%','12.50'))
            key,=q.resolve(row['reward'])['ids']
            arcane=q.get(key)
            self.assertIn('scaldra-screamer',arcane['links'])
            linked,=[drop for drop in arcane['reading']['drops'] if drop['origin']=='Scaldra Screamer']
            self.assertEqual((linked['gate'],linked['percent']),(row['gate'],row['percent']))
        currency=q.get(q.resolve('律动心弦')['ids'][0])
        self.assertEqual(currency['game'],'/Lotus/Types/Gameplay/1999Wf/Resources/1999ResourceDefense')
        self.assertIn('flare-memorabilia',currency['links'])
        weapon=q.get(q.resolve('Riot-848')['ids'][0])
        self.assertEqual(len(weapon['reading']['drops']),12)
        foundry=q.book['foundry']
        temple,=q.resolve('Temple 主蓝图')['ids']
        for part,cost in zip(foundry['frames'][temple],(195,65,65,65),strict=True):
            rule,=[foundry['rules'][r] for r in part['routes']]
            self.assertIn(f'{cost} 个律动心弦（六人组 4 级）',rule['value'])
            self.assertEqual([r['percent'] for r in part['drops']],['0.97','1.98','4.23'])

    def test_ascension_keeps_completion_encounter_and_event_apart(self):
        q=self.q
        self.assertEqual(q.resolve('Brutus')['ids'], ['ascension'])
        self.assertEqual(q.resolve('天王星 布鲁图斯')['ids'], ['ascension'])
        guide=q.get('ascension')
        pool=guide['reading']['drops']
        self.assertEqual(len(pool),15)
        self.assertEqual(len({r['reward'] for r in pool}),15)
        self.assertNotIn('Jade Blueprint', {r['reward'] for r in pool})
        self.assertEqual(sum(r['percent']=='4.63' for r in pool),6)
        self.assertTrue(all(r['section']=='Missions' and r['gate'] is None for r in pool))
        mote,operation='3a8ef5bbb6c1ef7e','922ac616777fac10'
        self.assertEqual(q.resolve('Arcane Fortifier')['ids'], ['arcane-c87086651abe7182'])
        self.assertEqual(q.resolve('Vestigial Mote')['ids'], [mote])
        self.assertEqual(q.resolve('Volatile Mote')['ids'], [operation])
        self.assertIn('钢铁之路任务结算量为 16–18 个', dict(q.get(mote)['reading']['steps'])['任务完成'])
        self.assertIn('活动开放时', q.get(operation)['summary'])
        self.assertIn('兽之腹', q.get(operation)['summary'])
        arcane_ids=[key for key in guide['links'] if key.startswith('arcane-')]
        self.assertEqual(len(arcane_ids),5)
        for key in arcane_ids:
            card=q.get(key)
            rows=card['reading']['drops']
            self.assertEqual({(r['gate'],r['percent']) for r in rows},
                             {('Mod Drop Chance: 33.00%','20.00'),('Mod Drop Chance: 100.00%','20.00')})
            self.assertTrue(all(r['reward']==card['en'] and r['section']=='Mod Drops by Source' for r in rows))
            self.assertIn('ascension',card['links'])
        for name in ('和谐','歌颂','晚祷'):
            card=q.get(q.resolve(name)['ids'][0])
            row,=card['reading']['drops']
            self.assertEqual((row['section'],row['gate'],row['percent']), ('Missions',None,'4.63'))

    def test_shield_gate_distinguishes_partial_refill_and_key(self):
        q=self.q
        self.assertEqual(q.resolve('护盾门')['ids'], ['shield-gating'])
        card=q.get('shield-gating')
        cases=dict(card['reading']['steps'])
        self.assertIn('实际剩余护盾', cases['常规护盾'])
        self.assertIn('1,150 点护盾时，达到 2.5 秒上限', cases['常规护盾'])
        self.assertIn('满护盾被打空时提供 1.33 秒', cases['催化护盾'])
        self.assertIn('未回满时', cases['催化护盾'])
        self.assertIn('上限是 0.33 秒', cases['腐朽龙钥'])
        self.assertEqual(card['reading']['sources'][0], 'https://www.warframe.com/en/patch-notes/pc/34-0-0')
        for gear in ('催化护盾','腐朽龙钥'):
            key,=q.resolve(gear)['ids']
            self.assertIn(key, card['links'])
            self.assertIn('shield-gating', q.get(key)['links'])

    def test_tau_honoria_routes(self):
        q=self.q
        guide=q.get('honoria')
        self.assertEqual(q.resolve('Tau 荣誉称号')['ids'], [guide['id']])
        self.assertIn('个人档案', guide['summary'])
        routes={
            'honoria-laryndes-front-row': ('拉琳德的前排贵宾', '塔卡塔玛', '终绽休息室', '熔城联盟声望'),
            'honoria-last-frame-of-fornax': ('熔城的最后一个战甲', '塔卡塔玛', '终绽休息室', '熔城联盟声望'),
            'honoria-clocked-in': ('打卡了', '维亚坦', '万生巢 90-BF', '熔城联盟声望'),
            'honoria-perita-entomologist': ('佩里塔昆虫学家', '卡图拉斯特', '世界播种器绿洲', '裂刃部落声望'),
            'honoria-seven-crimes': ('七宗罪', '制作或购买', 'Kullervo Prime'),
            'honoria-make-your-own-fate': ('掌握自己的命运', '福尔图娜', '小鸭子的异域商品'),
            'honoria-clarion-of-hope': ('希望的号角', '罗瑟', '解剖圣所的大教堂'),
        }
        self.assertEqual({item for item in guide['links'] if item.startswith('honoria-')}, set(routes))
        for card_id,(zh,*terms) in routes.items():
            with self.subTest(card_id=card_id):
                card=q.get(card_id)
                self.assertEqual((card['zh'],card['type']), (zh,'荣誉称号'))
                self.assertEqual(q.resolve(zh)['ids'], [card_id])
                self.assertIn('honoria', card['links'])
                self.assertTrue(all(term in card['summary'] for term in terms))
                self.assertEqual(card['reading']['sources'][:2], ['https://www.warframe.com/en/patch-notes/pc/45-0-0',
                                                                'https://forums.warframe.com/topic/1534725/'])
                if card_id in ('honoria-laryndes-front-row','honoria-last-frame-of-fornax'):
                    self.assertIn('5 级（传奇人物），需 50,000 声望',dict(card['reading']['steps'])['兑换条件'])
                    self.assertEqual(card['reading']['sources'][2:],['https://www.youtube.com/watch?v=7AwFtkoJ6iM&t=133s'])
                else:
                    self.assertEqual(len(card['reading']['sources']),2)
                self.assertNotIn('drops', card['reading'])
        self.assertEqual(q.resolve("Perita's Entomologist")['ids'], ['honoria-perita-entomologist'])
        self.assertNotIn('honoria-perita-entomologist', q.get('fornax-standing')['links'])

    def test_cleaving_glaive_rank_five_tribute(self):
        q=self.q
        card=q.get('cleaving-glaive')
        self.assertEqual(q.resolve('裂刃部落 5 级')['ids'], [card['id']])
        steps=dict(card['reading']['steps'])
        self.assertIn('4 级声望达到 99,000 后', steps['晋升 5 级'])
        self.assertIn('六种珍稀标本各 1 份、75 份提纯拉沙利和 200,000 位元币', steps['晋升 5 级'])
        self.assertIn('https://www.youtube.com/watch?v=Um56Kd0k1EA&t=8s', card['reading']['sources'])
        specimens=('拉沙利鞘翅虫','食粪饕客','蜚蠊疾行者','螳螂女皇','顶级开膛手','拉沙利胡蜂')
        for name in specimens:
            self.assertIn(name, steps['这一档的标本'])
            specimen,=q.resolve(name)['ids']
            self.assertIn(specimen, card['links'])
            self.assertIn(card['id'], q.get(specimen)['links'])
        for query, identity in (
            ('Catulast','catulast'),
            ('佩里塔 阿耶精华','catulast'),
            ('珍稀标本','perita-specimens'),
            ('Bits','tau-bits'),
        ):
            self.assertEqual(q.resolve(query)['ids'], [identity])
        oasis=q.get('world-seeder-oasis')
        self.assertIn('完成佩里塔歼灭任务开放绿洲', dict(oasis['reading']['steps'])['怎么去'])
        merchant=q.get('catulast')
        self.assertIn('5、10、15 个', dict(merchant['reading']['steps'])['每周阿耶精华'])
        self.assertEqual(
            {q.get(key)['en'] for key in merchant['links'] if q.get(key)['type']=='赋能'},
            {'Arcane Excision','Arcane Glacier','Arcane Rapport','Primary Darkshot'},
        )
        self.assertIn('honoria-perita-entomologist', merchant['links'])
        self.assertIn('0a057f9edba6574e', q.get('tau-bits')['links'])

    def test_slots(self):
        q=self.q
        frames=[v for v in q.book['entries'].values() if 'skillSlots' in v]
        self.assertEqual(len(frames),119)
        found={}
        for f in frames:
            for i,name in enumerate(f['attributes']['abilityIds'],1):
                item=q.skill(f['id'],i)
                self.assertEqual((item['game'],item['skill']['slot']),(name,i))
                self.assertIn(f['id'],item['skill']['owners'])
                found[name]=item
        self.assertEqual(len(found),268)
        self.assertEqual(sum(len(v['skill']['augments']) for v in found.values()),204)
        self.assertEqual(sum(len(v['skill']['byEffect']) for v in found.values()),9)
        for item in found.values():
            if not item['skill']['matched']:
                self.assertFalse(item['skill']['augments'])
            for k in item['skill']['augments']:
                self.assertIn(item['id'],q.get(k)['links'])
        self.assertEqual(q.skill('loki',1)['en'],'Decoy')
        self.assertIsNone(q.skill('forma',1))
        self.assertRaises(ValueError,q.skill,'loki',True)
        self.assertEqual(q.resolve('Brysko 1 技能')['ids'],[q.skill('brysko',1)['id']])

    def test_pool(self):
        for boss,reward in zip(['Hunhullus','Dactolyst','Vanguard'],['Lyroic Bridge','Ren Hypercore','Ascaris Prime']):
            for stage,count in zip('ABC',[30,1,5]):
                result=self.q.recall(boss,stage)
                self.assertIn('Recall: '+boss+' (',result['origin'])
                self.assertEqual(len(result['rows']),count)
                self.assertTrue(result['path'].endswith('recall='+boss+'&pool='+stage))
                if stage=='B':
                    self.assertEqual(result['rows'][0][1:3],[reward,'100.00'])
        self.assertRaises(ValueError,self.q.recall,'Unknown','A')
        self.assertRaises(ValueError,self.q.recall,'Vanguard','Extra')

    def test_perita_rotation_schedule_is_not_aabc(self):
        card=self.q.get('perita-rebellion')
        self.assertEqual(card['summary'],
            '从深溯池选择回忆。每完成 1 次遭遇战结算 B 池，每满 3 次额外结算 A 池，完成任务结算 C 池。')
        self.assertEqual(dict(card['reading']['steps'])['奖励示例'],
            '若完成 6 次遭遇战并通关，共结算 6 次 B 池、2 次 A 池、1 次 C 池。这里只计算任务奖励池。')
        self.assertEqual(card['reading']['sources'],[
            'https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0',
            'https://www.warframe.com/droptables',
            'https://wiki.warframe.com/w/The_Perita_Rebellion#Rewards',
        ])
        self.assertEqual(len(card['reading']['paths']),3)
        for path in card['reading']['paths']:
            with self.subTest(recall=path['key']):
                self.assertEqual(set(path['pools']),set('ABC'))
                self.assertEqual(len(path['pools']['B']),1)
                self.assertEqual(path['pools']['B'][0][2],'100.00')

    def test_mission_entries(self):
        examples=(
            ('异化区 C 轮','mission-alchemy','第 4 个坩埚'),
            ('仲裁挖掘','mission-arbitrations','第 5 轮'),
            ('Harrow 系统 叛逃','mission-defection','2 支小队'),
            ('墓垒 镜像防御','mission-mirror-defense','每端完成一次'),
            ('扎里曼 虚空覆涌 C 轮','mission-zariman-cascade','4 台'),
        )
        for query,key,answer in examples:
            with self.subTest(query=query):
                self.assertEqual(self.q.resolve(query)['ids'],[key])
                card=self.q.get(key)
                self.assertIn(answer,card['summary'])
                self.assertIn('https://www.warframe.com/droptables',card['reading']['sources'])
                self.assertTrue(all(key in self.q.get(k)['links'] for k in card['links']))
        self.assertEqual(set(self.q.resolve('虚空覆涌')['ids']),
                         {'f11b4c0914a6cc3d','mission-zariman-cascade'})

    def test_recall_materials_have_distinct_reward_sources(self):
        q=self.q
        cases=(('抒情桥','Lyroic Bridge','Hunhullus','Hunhullus'),
               ('人格超核','Ren Hypercore','Dactolyst','Dactolyst'),
               ('蛔虫 Prime','Ascaris Prime','Vanguard','Primes'))
        guilty,=q.resolve('有罪之人')['ids']
        for zh,en,boss,suffix in cases:
            with self.subTest(zh=zh):
                key,=q.resolve(zh+'怎么刷')['ids']
                card=q.get(key)
                self.assertEqual(q.resolve(en)['ids'],[key])
                self.assertEqual(q.resolve(card['game'])['ids'],[key])
                self.assertTrue(card['game'].endswith('TwelveBossResource'+suffix+'Item'))
                reading=card['reading']
                row,=reading['drops']
                pool=q.recall(boss,'B')
                self.assertEqual((row['origin'],row['stage'],row['percent'],row['block'],row['pos']),
                    (pool['origin'],'Rotation B',*pool['rows'][0][2:]))
                self.assertIn('75 份',dict(reading['steps'])['系列任务'])
                self.assertEqual(guilty in card['links'],boss=='Hunhullus')
                self.assertIn(key,q.get('perita-rebellion')['links'])
        card=q.get(guilty)
        self.assertEqual(card['game'],'SolNode257')
        notes=dict(card['reading']['steps'])
        self.assertIn('10 份抒情桥',notes['重复通关'])
        self.assertNotIn('Ayatan',notes['重复通关'])
        self.assertIn('Ayatan',notes['首次通关'])
        row,=card['reading']['separateSourceRows']
        self.assertIn('/The Guilty ',row['origin'])
        self.assertEqual((row['reward'],row['stage'],row['percent']),('Lyroic Bridge','Rotation B','100.00'))
        self.assertIn('不代表普通回忆遭遇战',card['reading']['separateSourceRowsNote'])

    def test_every_independent_official_table_row_has_an_explanation(self):
        for key,card in self.q.book['entries'].items():
            reading=card.get('reading') or {}
            if reading.get('separateSourceRows'):
                with self.subTest(key=key):
                    self.assertTrue(reading.get('separateSourceRowsNote','').strip())

    def test_marie_permanent_artifacts_and_rotating_materials(self):
        q=self.q
        vendor,=q.resolve('玛丽轮换')['ids']
        self.assertEqual(vendor,'marie-leroux')
        steps=dict(q.get(vendor)['reading']['steps'])
        self.assertIn('00:00 UTC（北京时间 08:00）',steps['轮换商店'])
        self.assertIn('轮换一种，每包 15 份',steps['回忆材料包'])
        self.assertIn('以游戏面板为准',steps['回忆材料包'])
        cases=[('Madurai','Thara','狂勇'),('Naramon','Vexoric','断命'),('Unairu','Cogron','克戎'),
               ('Vazarin','Nidri','义决'),('Zenurik','Lorak','落书')]
        for school,en,zh in cases:
            with self.subTest(school=school):
                key,=q.resolve(school+' 工匠使文物')['ids']
                card=q.get(key)
                self.assertEqual((card['zh'],card['en']),(zh,en))
                self.assertEqual(q.resolve(en)['ids'],[key])
                self.assertIn('各 150 份',dict(card['reading']['steps'])['购买材料'])
                self.assertEqual(card['links'],[vendor,'tauron-strike'])
                self.assertIn(key,q.get(vendor)['links'])
        for name,quantity in [('名盘',150),('荣誉勋章',60),('军功勋章',25)]:
            key,=q.resolve(name)['ids']
            rows=q.get(key)['reading']['drops']
            self.assertEqual(len(rows),3)
            self.assertEqual({(r['quantity'],r['percent'],r['stage']) for r in rows},{(quantity,'3.00','Rotation A')})
            self.assertEqual(len({r['origin'] for r in rows}),3)

    def test_companion_bond_routes_and_effects(self):
        q=self.q
        key,=q.resolve('同伴连结在哪买')['ids']
        self.assertEqual(key,'companion-bond-mods')
        guide=q.get(key)
        cards=[q.get(target) for target in guide['links'] if q.get(target)['type']=='Mod']
        self.assertEqual(len(cards),14)
        groups={'希图斯':5,'福尔图娜':5,'殁世幽都':4}
        for place,count in groups.items():
            self.assertEqual(sum(place in dict(c['reading']['steps'])['声望兑换'] for c in cards),count)
        for card in cards:
            self.assertIn('20,000 声望',dict(card['reading']['steps'])['声望兑换'])
            self.assertIn(key,card['links'])
        manifold=q.get(q.resolve('多种连结')['ids'][0])
        self.assertIn('机器',manifold['tip']['title'])
        self.assertIn('希图斯',dict(manifold['reading']['steps'])['声望兑换'])
        self.assertIn('首发公告',dict(manifold['reading']['steps'])['按商店货单查找'])
        aerial=q.get(q.resolve('空中连结')['ids'][0])
        self.assertIn('冰冻异常触发几率最高 35%',aerial['tip']['text'])
        tenacious=q.get(q.resolve('坚韧连结')['ids'][0])
        self.assertIn('直接加上 1.2×',tenacious['tip']['text'])
        contagious=q.get(q.resolve('传染连结')['ids'][0])
        self.assertIn('50% 的异常层数',contagious['tip']['text'])
        self.assertIn('单个目标由传染连结获得的异常层数总上限为 100 层',contagious['tip']['text'])
        self.assertIn('每跳伤害的 50%',dict(contagious['reading']['steps'])['层数与伤害'])

    def test_fornax_chips_activity_rewards_keep_their_own_conditions(self):
        q=self.q
        chips=q.get(q.resolve('熔城筹码')['ids'][0])
        expected={
            '波陶怎么玩': ('portau', '对战庄家', '净得 10,000'),
            '环道驾驶': ('fornax-ringway','击毁敌车','500 筹码'),
            '三眼小丑筹码': ('three-eyed-jester','筹码头奖','25,000 筹码'),
        }
        for query,(key,label,value) in expected.items():
            with self.subTest(query=query):
                self.assertEqual(q.resolve(query)['ids'],[key])
                entry=q.get(key)
                self.assertIn(chips['id'],entry['links'])
                self.assertIn(key,chips['links'])
                reading=entry['reading']
                self.assertIn(value,dict(reading['steps'])[label])
                self.assertNotIn('drops',reading)
        portau=dict(q.get('portau')['reading']['steps'])
        self.assertIn('共 30,000 筹码，净得 15,000',portau['对战 Tenno'])
        self.assertIn('平局各自取回下注额',portau['对战 Tenno'])
        self.assertIn('相等得 7 分',portau['怎么得分'])
        ringway=dict(q.get('fornax-ringway')['reading']['steps'])
        self.assertIn('1,000 筹码',ringway['拾取筹码'])
        self.assertIn('抵达目的地后统一入账',ringway['抵达后入库'])
        jester=dict(q.get('three-eyed-jester')['reading']['steps'])
        self.assertIn('独立冷却 5 分钟',jester['怎么找到'])
        self.assertIn('拾取对全队共享',jester['筹码头奖'])
        self.assertIn('本次任务',jester['头奖武器'])

    def test_tau_fissures_and_hokra_rewards_have_distinct_conditions(self):
        q=self.q
        self.assertEqual(q.resolve('Tau全能裂缝')['ids'], ['tau-fissure'])
        self.assertEqual(q.resolve('Tau虚空裂缝')['ids'], ['tau-fissure'])
        fissure=q.get('tau-fissure')
        rules=dict(fissure['reading']['steps'])
        self.assertIn('古纪、前纪、中纪、后纪',rules['可选遗物'])
        self.assertIn('安魂遗物走安魂裂缝',rules['可选遗物'])
        self.assertIn('10 个反应物',rules['护送车队'])
        self.assertIn('自己的遗物',rules['钢铁之路奖励'])
        self.assertIn('1 个钢铁精华',rules['钢铁之路奖励'])
        for key in ('prime-legends','convoy','harvest','fornax-survival','fornax-cascade'):
            self.assertIn(key,fissure['links'])
            self.assertIn('tau-fissure',q.get(key)['links'])
        guide=q.get(q.resolve('霍克拉兄弟掉落')['ids'][0])
        self.assertEqual(guide['id'],'hokra-brothers')
        enemies={q.get(key)['en'] for key in guide['links'] if key.startswith('unit-')}
        self.assertEqual(len(enemies),5)
        steps=dict(guide['reading']['steps'])
        self.assertIn('2 个钢铁精华',guide['summary'])
        self.assertIn('1 个钢铁精华',steps['钢铁赏金奖励'])
        self.assertIn('单次击杀',steps['单次击杀奖励'])
        arcanes=[q.get(key) for key in guide['links'] if key.startswith('arcane-')]
        self.assertEqual(len(arcanes),5)
        for arcane in arcanes:
            with self.subTest(arcane=arcane['en']):
                rows=arcane['reading']['drops']
                self.assertEqual(len(rows),5)
                self.assertEqual({r['origin'].removesuffix(' (Level 0 - 100)') for r in rows},enemies)
                self.assertEqual({(r['section'],r['gate'],r['percent']) for r in rows},
                                 {('Mod Drops by Source','Mod Drop Chance: 100.00%','20.00')})
                self.assertEqual({r['rewardGame'] for r in rows},{arcane['game']})
                self.assertIn(guide['id'],arcane['links'])

    def test_prime_legends_keeps_acquisition_opening_and_same_number_relics_distinct(self):
        q=self.q
        guide=q.get('prime-legends')
        cards=[q.get(k) for k in guide['links']]
        relics=[c for c in cards if c.get('source')=='ExportRelicArcane']
        frames=[c for c in cards if c['type']=='战甲']
        self.assertEqual((len(relics),len(frames)),(22,10))
        acquisition=[]
        opened=[]
        for relic in relics:
            rows=relic['reading']['drops']
            mission=[r for r in rows if r['section']=='Missions']
            reward=[r for r in rows if r['section']=='Relics']
            self.assertEqual({r['stageLabel'] for r in reward},{'完整','优良','无暇','光辉'})
            self.assertTrue(all(len([r for r in reward if r['stageLabel']==grade])==6
                                for grade in ('完整','优良','无暇','光辉')))
            self.assertEqual({r['reward'] for r in mission},{relic['en']})
            self.assertTrue(all(r['origin'].startswith('Perita/') for r in mission))
            self.assertIn(relic['id'],q.resolve(relic['game'])['ids'])
            acquisition.extend(mission)
            opened.extend(reward)
        self.assertEqual((len(acquisition),len(opened)),(46,528))
        self.assertEqual(len({(r['block'],r['pos']) for r in opened}),528)
        for frame in frames:
            rows=frame['reading']['drops']
            self.assertEqual(len({r['rewardGame'] for r in rows}),4)
            self.assertEqual({r['stageLabel'] for r in rows},{'完整'})
        for name,blueprint,game in [
            ('Meso V19','Wyrm Prime Blueprint','/Lotus/Types/Recipes/SentinelRecipes/PrimeWyrmSentinelBlueprint'),
            ('Axi B13','Carrier Prime Blueprint','/Lotus/Types/Recipes/SentinelRecipes/PrimeCarrierSentinelBlueprint'),
        ]:
            key,=q.resolve(name)['ids']
            rows=q.get(key)['reading']['drops']
            selected=[r for r in rows if r['reward']==blueprint]
            self.assertEqual(len(selected),4)
            self.assertEqual({r['rewardGame'] for r in selected},{game})
            self.assertEqual({r['quantity'] for r in rows if r['reward']=='2X Forma Blueprint'},{2})
        lith,=q.resolve('古纪 V20')['ids']
        self.assertEqual(q.get(lith)['en'],'Lith V20 Relic')
        self.assertEqual(q.resolve('Meso V20')['ids'],['meso-change'])
        self.assertIn('meso-change',q.get(lith)['links'])
        self.assertIn('裂刃部落 3 级，每份 7,500 声望',
                      dict(q.get(q.resolve('Axi B13')['ids'][0])['reading']['steps'])['兑换'])
        self.assertNotIn('裂刃部落 3 级',
                         dict(q.get(q.resolve('Axi F6')['ids'][0])['reading']['steps'])['兑换'])

    def test_hex_bounties_distinguish_board_levels_from_de_pool_labels(self):
        q=self.q
        self.assertEqual(q.resolve('霍瓦尼亚赏金')['ids'],['hex-bounties'])
        self.assertEqual(q.resolve('阿米尔')['ids'],['amir-beckett'])
        guide=q.get('hex-bounties')
        rows=guide['reading']['drops']
        self.assertEqual(len(rows),5)
        self.assertEqual(len({(r['block'],r['pos']) for r in rows}),5)
        for row,(reward,raw,board,rate) in zip(rows,[
            ('Cyte-09 Chassis Blueprint','55 - 60','65–70','12.20'),
            ('Cyte-09 Neuroptics Blueprint','65 - 70','75–80','11.63'),
            ('Cyte-09 Systems Blueprint','75 - 80','85–90','13.33'),
            ('Vesper 77 Blueprint','85 - 90','95–100','3.70'),
            ('Reconifex Blueprint','95 - 100','105–110','3.92'),
        ],strict=True):
            self.assertEqual((row['reward'],row['origin'],row['percent'],row['stageLabel']),
                             (reward,'Level  '+raw+' WF1999 Bounty',rate,'最终阶段'))
            self.assertIn(board,row['display'])
        amir=dict(q.get('amir-beckett')['reading']['steps'])
        self.assertIn('每张 20,000 声望',amir['Cyte-09'])
        self.assertIn('4 级可换主蓝图，需 50,000 声望',amir['Cyte-09'])
        for key,rank,row in [('0136c923d72f828a',3,rows[3]),('ad08aef093aa2fe3',4,rows[4])]:
            weapon=q.get(key)
            self.assertEqual(weapon['reading']['drops'],[row])
            self.assertIn(f'达到 {rank} 级',dict(weapon['reading']['steps'])['声望兑换'])
            self.assertIn('hex-bounties',weapon['links'])

    def test_icebind_separates_completion_reward_and_both_chests(self):
        q=self.q
        for term,key in [('冰珠铃','icebind'),('Icebind','icebind'),
                         ('裂罅熔接器哪里刷','cbca7dca558b50b5'),
                         ('凝寒冰冠钥匙','icebind-crested-chest'),('Frozen Chests','icebind-frozen-chest')]:
            self.assertEqual(q.resolve(term)['ids'],[key])
        splicer=q.get('cbca7dca558b50b5')
        self.assertEqual(splicer['game'],'/Lotus/Types/Items/MiscItems/RivenSplicer')
        self.assertIn('每局保底 1 个',splicer['summary'])
        self.assertNotIn('drops',splicer['reading'])
        guide=q.get('icebind')
        self.assertIn('每周刷新 3 颗，最多可持有 6 颗',dict(guide['reading']['steps'])['领铃与入场'])
        self.assertIn('整局失败',dict(guide['reading']['steps'])['支线与钥匙'])
        self.assertIn('icebind',q.get('riven-mods')['links'])
        seen=set()
        for card,amounts,forma in [
            ('icebind-crested-chest',[(7500,'69.00'),(17500,'30.00'),(100000,'1.00')],('Forma Bundle','10.00')),
            ('icebind-frozen-chest',[(1750,'65.00'),(3500,'30.00'),(7500,'5.00')],('Forma','16.88')),
        ]:
            reading=q.get(card)['reading']
            self.assertIn('无需在任务里打到',dict(reading['steps'])['原表 A／B 栏'])
            rows=reading['drops']
            positions={(r['block'],r['pos']) for r in rows}
            self.assertEqual(len(positions),16)
            self.assertFalse(seen & positions)
            seen.update(positions)
            self.assertTrue(all(r['section']=='Dynamic Location Rewards' and r['gate'] is None for r in rows))
            self.assertEqual([(r['quantity'],r['percent']) for r in rows if r['stage']=='Rotation B'],amounts)
            rewards={(r['reward'],r['percent']) for r in rows if r['stage']=='Rotation A'}
            self.assertEqual(len(rewards),13)
            self.assertEqual({(r['stage'],r['stageLabel']) for r in rows},
                             {('Rotation A','额外奖励'),('Rotation B','赤毒奖励')})
            self.assertIn(forma,rewards)
            self.assertNotIn('Riven Splicer',{r['reward'] for r in rows})
        self.assertIn('icebind-crested-chest',q.get('f69169dd3517217c')['links'])
        self.assertNotIn('icebind-frozen-chest',q.get('f69169dd3517217c')['links'])
        transmuter,=q.resolve('裂罅转换器哪里刷')['ids']
        self.assertEqual(transmuter,'21254e850f779622')
        card=q.get(transmuter)
        price=dict(card['reading']['steps'])
        self.assertIn('10 个裂罅碎块，每周限购 3 个',price['钢铁守望'])
        self.assertIn('180 个承载体毛细血管',price['解剖圣所'])
        self.assertIn('捕获夜灵水力使可获得 2 个',price['夜灵平野'])
        draw,=card['reading']['drops']
        self.assertEqual((draw['origin'],draw['percent']),('The Icebind: Crested Frozen Chests','5.00'))
        self.assertIn(splicer['id'],card['links'])

    def test_riven_and_ammo_efficiency_keep_the_current_patch_scopes(self):
        q=self.q
        riven=q.get('riven-mods')
        efficiency=q.get('ammo-efficiency')
        for query,key in [('紫卡倾向性','riven-mods'),('Riven Disposition','riven-mods'),
                          ('无限弹药','ammo-efficiency'),('Ammo Efficiency','ammo-efficiency')]:
            self.assertEqual(q.resolve(query)['ids'],[key])
        for card in (riven,efficiency):
            self.assertIn('https://www.warframe.com/en/patch-notes/pc/44-1-3',card['reading']['sources'])
            for target in card['links']:
                self.assertIn(card['id'],q.get(target)['links'])
        self.assertIn('旧版 1.2',riven['summary'])
        riven_steps=dict(riven['reading']['steps'])
        self.assertIn('双倍赤毒',riven_steps['属性锁定'])
        self.assertIn('关闭循环界面后',riven_steps['属性锁定'])
        self.assertIn('另外使用属性锁定',riven_steps['裂罅熔接'])
        efficiency_steps=dict(efficiency['reading']['steps'])
        self.assertIn('75%',efficiency_steps['弹药效率上限'])
        self.assertIn('增幅器和殁世机甲',efficiency['summary'])
        self.assertIn('75% 弹药效率，持续 8 秒',efficiency_steps['增幅器与腰射'])
        self.assertIn('60% 几率获得 12 秒无限弹药',efficiency_steps['无限弹药'])
        for name in ('头脑风暴','头颅射击'):
            key,=q.resolve(name)['ids']
            self.assertIn(key,efficiency['links'])
            self.assertEqual(q.get(key)['tip']['text'],'爆头时有 40% 几率获得无限弹药，持续 2 秒。')

    def test_status_recursion_preserves_the_two_patch_scopes(self):
        q=self.q
        key,=q.resolve('酸性弹药回退')['ids']
        self.assertEqual(key,'status-recursion')
        mechanic=q.get(key)
        steps=dict(mechanic['reading']['steps'])
        self.assertIn('从 15 米缩至 10 米',steps['PC 44.1.3 · 元素弹药'])
        self.assertIn('推广到所有触发几率效果',steps['PC 45.0.3 · 异常状态'])
        self.assertIn('已回退 45.0.3',steps['PC 45.0.4 · 回退'])
        mods=[q.get(target) for target in mechanic['links'] if q.get(target)['type']=='Mod']
        self.assertEqual({card['en'] for card in mods},{
            'Acid Shells','Amalgam Furax Body Count','Vulcan Blitz','Explosive Demise',
            'Combustion Beam','Thermagnetic Shells','Entropy Detonation',
        })
        for card in mods:
            self.assertIn(key,card['links'])
            self.assertIn('满级效果',card['tip']['title'])
        acid=q.get(q.resolve('酸性弹药')['ids'][0])
        self.assertIn('10 米半径',acid['tip']['text'])
        self.assertIn('450 点腐蚀伤害',acid['tip']['text'])
        self.assertIn('最大生命值的 45%',acid['tip']['text'])
        self.assertNotIn('15 米',acid['tip']['text'])

    def test_tau_known_issues_stay_on_the_affected_entry(self):
        q=self.q
        bulletin=q.get('tau-fixes')
        lash=q.get(q.resolve('剧毒鞭笞')['ids'][0])
        self.assertEqual(lash['tip']['title'],'PC 热修 45.0.4')
        self.assertIn('修复',lash['tip']['text'])
        self.assertIn(lash['id'],q.get('tau-hotfix-45-0-4')['links'])
        for cn,en,condition in [
            ('暴怒突进','Wrathful Advance','佩里塔任务'),
            ('Yareli','Yareli','落地动作'),
        ]:
            with self.subTest(query=cn):
                key,=q.resolve(cn)['ids']
                card=q.get(key)
                self.assertEqual(card['en'],en)
                self.assertEqual(card['tip']['title'],'PC 45.0.3 已知问题')
                self.assertIn(condition,card['tip']['text'])
                self.assertTrue(card['tip']['url'].startswith('https://forums.warframe.com/topic/'))
                self.assertIn(key,bulletin['links'])
        mod=q.get(q.resolve('回避恢复')['ids'][0])
        evasive_steps=dict(mod['reading']['steps'])
        self.assertIn('共用层数',evasive_steps['PC 45.0.5 修复'])
        self.assertNotIn('刷新增益',' '.join(evasive_steps.values()))
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-5',mod['reading']['sources'])
        self.assertIn(mod['id'],bulletin['links'])
        self.assertIn(mod['id'],q.get('tau-hotfix-45-0-5')['links'])
        damage=q.get('tau-damage')
        self.assertIn('10 层时翻倍',damage['summary'])
        issue=dict(damage['reading']['steps'])['PC 45.0.3 已知问题']
        self.assertIn('非房主每次射击只能触发一次',issue)
        self.assertIn('tau-damage',bulletin['links'])
        self.assertNotIn('tip',q.get('tau-bind'))

    def test_tau_hotfix_45_0_5_facts_and_id_mapped_names(self):
        q=self.q
        self.assertEqual(q.resolve('Tau热修')['ids'],['tau-hotfix-45-0-5'])
        hotfix=q.get('tau-hotfix-45-0-5')['details']
        self.assertIn('A/B/C 轮次条件有改动',hotfix['note'])
        bounties=q.get('bounties')
        self.assertIn('Drown the Drowners',bounties['details']['note'])
        self.assertIn('tau-hotfix-45-0-5',bounties['links'])
        for key in ('fornax-ringway','nightwalk'):
            card=q.get(key)
            self.assertIn('PC 45.0.5',dict(card['reading']['steps']))
            self.assertIn('tau-hotfix-45-0-5',card['links'])
        distillate=q.get(q.resolve('嵌合蒸馏液')['ids'][0])
        self.assertIn('没有公布具体概率',dict(distillate['reading']['steps'])['PC 45.0.5'])
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-5',distillate['reading']['sources'])
        blueprint=q.get(q.resolve('Rain & Shine Right Gauntlet Blueprint')['ids'][0])
        self.assertIn('15,000 降至 5,000',dict(blueprint['reading']['steps'])['PC 45.0.5 声望价格'])
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-5',blueprint['reading']['sources'])

    def test_tau_hotfix_45_0_5_1_temporary_bounty_objective_removal(self):
        q=self.q
        self.assertEqual(q.resolve('45.0.5.1')['ids'],['tau-hotfix-45-0-5-1'])
        hotfix=q.get('tau-hotfix-45-0-5-1')
        self.assertEqual(hotfix['en'],'Hotfix 45.0.5.1')
        self.assertIn('击杀卓越者目标',hotfix['summary'])
        self.assertIn('视觉效果强度滑块设为 0',hotfix['details']['how'])
        self.assertIn('未给出目标恢复日期',hotfix['details']['note'])
        self.assertIn('未提及 Tau A/B/C 奖励轮次条件发生变化',hotfix['details']['note'])
        source='https://www.warframe.com/en/patch-notes/pc/45-0-5'
        self.assertIn(source,hotfix['details']['sources'])
        bounties=q.get('bounties')
        self.assertIn('PC 45.0.5.1',bounties['details']['note'])
        self.assertIn('tau-hotfix-45-0-5-1',bounties['links'])
        self.assertIn('tau-hotfix-45-0-5-1',q.get('fornax')['links'])

        expected={
            '/Lotus/Upgrades/Mods/Rifle/DualStat/CorrosiveFireRateRifleMod':'腐蚀感应',
            '/Lotus/Upgrades/Mods/Shotgun/DualStat/CorrosiveCritDamageShotgunMod':'腐蚀毁灭',
            '/Lotus/Upgrades/Mods/Pistol/DualStat/CorrosiveCritChancePistolMod':'腐蚀巧合',
            '/Lotus/Upgrades/Mods/Melee/DualStat/CorrosiveRangeMeleeMod':'腐蚀跨度',
            '/Lotus/Upgrades/Mods/Sentinel/Kubrow/DualStat/KubrowCorrosiveEventMeleeMod':'腐蚀嗜血',
            '/Lotus/Upgrades/Mods/Archwing/Melee/ArchwingEventCorrosiveMeleeDamageMeleeMod':'腐蚀威厉',
            '/Lotus/Upgrades/Mods/Archwing/Rifle/ArchwingEventCorrosiveAmmoMaxRifleMod':'腐蚀性弹鼓',
            '/Lotus/Upgrades/Mods/Rifle/WeaponTauDamageMod':'感知弹头',
            '/Lotus/Upgrades/Mods/Shotgun/WeaponTauDamageMod':'感知弹壳',
            '/Lotus/Upgrades/Mods/Sentinel/Kubrow/KubrowTauMod':'感知利爪',
            '/Lotus/Upgrades/Mods/Archwing/Melee/ArchwingWeaponTauDamageMod':'感知刃缘',
            '/Lotus/Upgrades/Mods/Pistol/WeaponPistolWeakpointDamageMod':'神准射手',
        }
        for game,name in expected.items():
            with self.subTest(game=game):
                key,=q.resolve(name)['ids']
                self.assertEqual(q.get(key)['game'],game)

    def test_tau_quest_chips_keep_quest_and_post_quest_bounties_distinct(self):
        q=self.q
        key,=q.resolve('Tau剧情筹码')['ids']
        self.assertEqual(key,'tau-start')
        card=q.get(key)
        steps=dict(card['reading']['steps'])
        self.assertIn('参加波陶牌局',steps['剧情要筹码时'])
        self.assertIn('完成《Tau》后，再从常驻据点',steps['剧情里的赏金'])
        self.assertIn('bounties',card['links'])
        bounties=q.get('bounties')
        self.assertIn(key,bounties['links'])
        self.assertTrue(all(len(rows)==4 for _,_,_,rows in bounties['details']['parts']))
        self.assertIn('PC 45.0.4 和 45.0.5 调整熔城敌人刷新',bounties['details']['note'])

    def test_fornax_bounty_hubs_and_standing_vendor(self):
        q=self.q
        modes={
            'lastbloom-lounge': {'fornax-cascade','mayhem','fornax-survival','twins'},
            'manifold-90-bf': {'fornax-spy','racket','mayhem','fornax-survival'},
            'elder-rustgarden': {'fornax-spy','racket','twins','fornax-cascade'},
        }
        hubs=[
            ('终绽休息室','lastbloom-lounge','头部神经光元'),
            ('万生巢90-BF','manifold-90-bf','系统'),
            ('长者锈园','elder-rustgarden','机体'),
        ]
        possible=set().union(*modes.values())
        for query,key,part in hubs:
            with self.subTest(hub=key):
                self.assertEqual(q.resolve(query)['ids'],[key])
                card=q.get(key)
                self.assertIn(f'Brysko {part}蓝图',card['summary'])
                self.assertEqual(set(card['links'])&possible,modes[key])
                self.assertIn(key,q.get('bounties')['links'])
                for mode in modes[key]:
                    self.assertIn(key,q.get(mode)['links'])
        vendor=q.get('helamek')
        self.assertEqual(q.resolve('长者锈园赋能')['ids'],[vendor['id']])
        arcanes=[q.get(target) for target in vendor['links'] if target.startswith('arcane-')]
        self.assertEqual({card['zh'] for card in arcanes},
                         {'赋能·转化','近战·灾祸','次要·英勇','霰弹·逆转'})
        for card in arcanes:
            steps=dict(card['reading']['steps'])
            self.assertIn('钢铁之路赏金',steps['获取途径'])
            self.assertIn('Helamek',steps['声望兑换'])
            self.assertTrue(any('KymEjZkfEzA&t=56s' in url for url in card['reading']['sources']))
            self.assertIn('helamek',card['links'])

    def test_tau_arcane_sources_and_hotfixes(self):
        from wiki import data
        notes=data('tau-arcanes.json')
        self.assertEqual(len(notes),13)
        self.assertEqual({n['region'] for n in notes},{'perita','fornax','hokra'})
        cards={}
        for note in notes:
            key,=self.q.resolve(note['zh'])['ids']
            card=self.q.get(key)
            cards[note['en']]=card
            self.assertEqual(self.q.resolve(note['en'])['ids'],[key])
            self.assertEqual((card['game'],card['type'],card['variant']),
                             (note['game'],'赋能',note['slot']))
            self.assertTrue(all(key in self.q.get(k)['links'] for k in card['links']))
        excision=cards['Arcane Excision']
        self.assertIn('每秒恢复最大生命值的 12%，持续 6 秒',excision['summary'])
        self.assertIn('技能切割伤害',excision['summary'])
        self.assertEqual(self.q.resolve('赋能·剔除')['ids'],[excision['id']])
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-3',excision['reading']['sources'])
        self.assertIn('https://forums.warframe.com/topic/1538614/',cards['Shotgun Chipflip']['reading']['sources'])
        self.assertNotIn('https://www.warframe.com/droptables',cards['Shotgun Chipflip']['reading']['sources'])
        chip=dict(cards['Shotgun Chipflip']['reading']['steps'])['PC 45.0.4 满级效果']
        self.assertIn('3 颗弹丸命中弱点，可获 +150% 暴击几率，持续 5 秒',chip)
        self.assertIn('3 颗弹丸命中非弱点，可获 +150% 暴击伤害，持续 5 秒',chip)
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-4',
                      cards['Shotgun Chipflip']['reading']['sources'])
        reading=cards['Shotgun Chipflip']['reading']
        effect=reading['effectRanks']
        self.assertEqual(effect['version'],'45.0.4')
        self.assertEqual(effect['maxRankSource'],'https://www.warframe.com/en/patch-notes/pc/45-0-4')
        self.assertIn('ExportRelicArcane_en.json!',effect['source'])
        self.assertIn(effect['source'],reading['sources'])
        self.assertEqual([r['rank'] for r in effect['levels']],list(range(6)))
        for level,pellets in zip(effect['levels'],(8,7,6,5,4,3)):
            self.assertEqual(level['weakPoint'],
                             dict(pellets=pellets,criticalChancePercent=150,seconds=5))
            self.assertEqual(level['nonWeakPoint'],
                             dict(pellets=pellets,criticalDamagePercent=150,seconds=5))
        self.assertIn('0 级 8 颗',dict(reading['steps'])['各等级触发门槛'])
        self.assertIn('当前锁定的国际服简中与英文导出',dict(reading['steps'])['双语资料核对'])
        self.assertEqual(len(self.q.get('garnet')['details']['pools']['single']),8)
        key,=self.q.resolve('Brysko 2 技能')['ids']
        self.assertIn('护甲重复减免',self.q.get(key)['tip']['text'])

    def test_perita_specimens(self):
        q=self.q
        key,=q.resolve('珍稀标本')['ids']
        self.assertEqual(key,'perita-specimens')
        self.assertEqual(q.resolve('裂刃部落声望')['ids'],['cleaving-glaive'])
        self.assertEqual(q.resolve('提纯拉沙利')['ids'],['b24bb7558e8f056b'])
        self.assertEqual(q.resolve('石榴石 提纯拉沙利')['ids'],['garnet'])
        expected=[
            ('拉沙利鞘翅虫',500,6),('食粪饕客',1000,6),('蜚蠊疾行者',2000,11),
            ('螳螂女皇',2500,11),('顶级开膛手',2500,3),('拉沙利胡蜂',5000,6),
        ]
        for variant,(name,standing,count) in zip('ABCDEF',expected,strict=True):
            with self.subTest(name=name):
                slug,=q.resolve(name)['ids']
                card=q.get(slug)
                self.assertTrue(card['game'].endswith('HMSyndicateMedallion'+variant))
                self.assertEqual(q.resolve(card['game'])['ids'],[slug])
                self.assertEqual((card['reading']['standing'],len(card['reading']['drops'])),(standing,count))
                self.assertIn(key,card['links'])
                self.assertIn(slug,q.get(key)['links'])
        slug,=q.resolve('Blattodea Skitter')['ids']
        rows=q.get(slug)['reading']['drops']
        boss,=[r for r in rows if r['origin']=='Ancient Thumper']
        mission,=[r for r in rows if r['origin']=='Perita/Garnet (Assassination)']
        self.assertEqual((boss['section'],boss['gate'],boss['percent']),
                         ('Mod Drops by Source','Mod Drop Chance: 100.00%','50.00'))
        self.assertEqual((mission['section'],mission['gate'],mission['percent']),('Missions',None,'12.50'))
        slug,=q.resolve('Vespidae Lashalus')['ids']
        self.assertEqual({(r['stage'],r['percent']) for r in q.get(slug)['reading']['drops']},
                         {('Rotation B','7.55'),('Rotation C','6.67')})
        vespidae=q.get(slug)['reading']
        self.assertIn('固定掉 1 份拉沙利胡蜂',dict(vespidae['steps'])['钢铁之路固定掉落'])
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-2',vespidae['sources'])
        garnet=q.get('garnet')['details']
        self.assertIn('钢铁之路固定给 10 份，并固定掉 1 份拉沙利胡蜂',garnet['note'])
        self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-2',garnet['sources'])
        self.assertIn(key,q.get('unit-b267f8d0c4386809')['links'])

    def test_reviewed_arcane_routes(self):
        from wiki import data
        notes=data('reviewed-arcanes.json')
        self.assertEqual(len(notes),120)
        self.assertEqual({n['en'] for n in notes if n.get('ranks') == 4},
                         {'Residual Boils','Residual Malodor','Residual Shock','Residual Viremia'})
        for note in notes:
            with self.subTest(arcane=note['en']):
                key,=self.q.resolve(note['en'])['ids']
                card=self.q.get(key)
                self.assertEqual(self.q.resolve(note['zh'])['ids'],[key])
                self.assertEqual((card['game'],card['variant']),(note['game'],note['slot']))
                self.assertIn('https://www.warframe.com/droptables',card['reading']['sources'])
        for name in ('无情','死首','熟练'):
            result=self.q.resolve(name+'赋能')
            self.assertEqual(result['status'],'choose')
            self.assertEqual({self.q.get(k)['variant'] for k in result['ids']},
                             {'主要武器','次要武器'})
        battery=self.q.get(self.q.resolve('赋能·电池')['ids'][0])
        steps=dict(battery['reading']['steps'])
        self.assertIn('33%',steps['两种难度'])
        self.assertIn('20%',steps['两种难度'])
        self.assertIn('漂泊者营地',steps['获取途径'])
        self.assertEqual(steps['满级附带效果'],'赋能复活次数 +1。')
        for term,name,status in (
            ('赋能抗火','Arcane Ice','火焰异常状态'),
            ('赋能抗冰','Arcane Warmth','冰冻异常状态'),
            ('赋能抗辐射','Arcane Healing','辐射异常状态'),
        ):
            key,=self.q.resolve(term)['ids']
            self.assertEqual(self.q.get(key)['en'],name)
            self.assertIn(status,self.q.get(key)['summary'])
        barrier=self.q.get(self.q.resolve('回满护盾赋能')['ids'][0])
        self.assertEqual(barrier['en'],'Arcane Barrier')
        self.assertIn('6 秒',barrier['summary'])
        self.assertIn('神盾',dict(barrier['reading']['steps'])['护盾效果'])
        irradiate=self.q.get(self.q.resolve('次要·照射')['ids'][0])
        self.assertIn('10 层辐射',irradiate['summary'])
        self.assertIn('7 米',irradiate['summary'])
        self.assertIn('180%',irradiate['summary'])
        for term in ('赋能·坚定','Arcane Steadfast','技能免耗赋能'):
            key,=self.q.resolve(term)['ids']
            steadfast=self.q.get(key)
            self.assertTrue(steadfast['game'].endswith('/NoCostCastChanceOnCast'))
            self.assertIn('5.28%',dict(steadfast['reading']['steps'])['获取途径'])
        shock=self.q.get(self.q.resolve('残差·电击')['ids'][0])
        self.assertIn('200 电击伤害',shock['summary'])
        self.assertNotIn('满级附带效果',dict(shock['reading']['steps']))
        self.assertEqual({self.q.get(k)['en'] for k in shock['links'] if k.startswith('arcane-')},
                         {'Theorem Infection','Theorem Contagion','Theorem Demulcent'})
        compression=self.q.get(self.q.resolve('主要·压缩')['ids'][0])
        self.assertIn('两节点均列本件 25%',dict(compression['reading']['steps'])['获取途径'])
        careen=self.q.get(self.q.resolve('近战·疾驰')['ids'][0])
        self.assertIn('同一种随机赋能的三份',dict(careen['reading']['steps'])['获取途径'])
        sharpshot=self.q.get(self.q.resolve('弓箭·利矢')['ids'][0])
        self.assertEqual(sharpshot['variant'],'弓箭')
        sharpshot_steps=dict(sharpshot['reading']['steps'])
        self.assertIn('钢铁之路',sharpshot_steps['静态地穴'])
        self.assertIn('2.78%',sharpshot_steps['静态地穴'])
        self.assertIn('7 个王令',sharpshot_steps['静态地穴'])
        self.assertIn('开局王令不计入',sharpshot_steps['静态地穴'])
        self.assertIn('第 2 档、第 8 档为 33.33%',sharpshot_steps['无尽回廊'])
        self.assertIn('20 苦栓',sharpshot_steps['轮换兑换'])
        outburst=self.q.get(self.q.resolve('手枪·连击')['ids'][0])
        self.assertEqual(outburst['en'],'Secondary Outburst')
        self.assertIn('第 11 档起的重复奖励为 9.09%',dict(outburst['reading']['steps'])['无尽回廊'])
        voltage=self.q.get(self.q.resolve('联结·电压')['ids'][0])
        voltage_steps=dict(voltage['reading']['steps'])
        self.assertIn('B 轮为 7.94%',voltage_steps['联结生存'])
        self.assertIn('普通分别为 4%、8%',voltage_steps['深矿赏金'])
        self.assertIn('钢铁之路分别为 8%、10%',voltage_steps['深矿赏金'])
        obstruct=self.q.get(self.q.resolve('主要·滞阻')['ids'][0])
        vor=dict(obstruct['reading']['steps'])['钢铁之路沃尔']
        self.assertIn('水星 Tolstoj 刺杀',vor)
        self.assertIn('8 件赋能中给 1 件',vor)
        self.assertNotIn('%',vor)

    def test_fornax_activities(self):
        q=self.q
        guide=q.get('informer')
        self.assertEqual(guide['reading']['cases'],[
            ['case-lastbloom',10],['case-hauler',10],['case-first-block',9]])
        self.assertIn('北京时间 08:00',dict(guide['reading']['steps'])['指认与重试'])
        for name,key,hub in [
            ('终绽谜案','case-lastbloom','终绽休息室'),
            ("The Hauler's Debt",'case-hauler','万生巢 90-BF'),
            ('初代缸体','case-first-block','长者锈园'),
        ]:
            self.assertEqual(q.resolve(name)['ids'],[key])
            case=q.get(key)
            self.assertEqual(case['reading']['hub'],hub)
            reward=q.get(case['reading']['reward'])
            self.assertIn(key,reward['links'])
            self.assertEqual(q.resolve(reward['game'])['ids'],[reward['id']])
            self.assertIn('夜游',dict(case['reading']['steps'])['搜集线索'])
        n=q.get('nightwalk')
        self.assertEqual(q.resolve('夜游')['ids'],['nightwalk'])
        self.assertEqual([(hub,q.get(k)['zh']) for hub,k in n['reading']['scenes']],[
            ('终绽休息室','新卡拉多西场景'),('万生巢 90-BF','园区场景'),('长者锈园','洛科达场景')])
        self.assertIn('小队成员可以共享',dict(n['reading']['steps'])['物品到账'])
        self.assertIn('只登记给拾取的玩家',dict(n['reading']['steps'])['线报进度'])
        for target,damage,field_effect in [
            ('ante-lastbloom','tau-rend','能量球的几率翻倍'),
            ('ante-manifold','tau-marrow','10% 几率，范围为 7 米'),
            ('ante-rustgarden','tau-bind','上限增加 2 层'),
        ]:
            a=q.get(target)
            self.assertEqual(len(a['reading']['challenges']),5)
            self.assertTrue(all(len(row)==3 for row in a['reading']['challenges']))
            self.assertIn(field_effect,a['reading']['final'][1])
            self.assertIn(field_effect,dict(q.get(damage)['reading']['steps'])['熔城前注'])
            self.assertIn(target,q.get(damage)['links'])
        self.assertIn('10 个熔城刺杀任务',q.get('ante-manifold')['reading']['challenges'][-1][0])
        self.assertEqual(q.resolve('Nataghasa')['ids'],['natahgasa'])
        self.assertIn('5 级（传奇人物）',q.get('natahgasa')['summary'])

    def test_natahgasa_observed_offers(self):
        q=self.q
        card=q.get('natahgasa')
        guide=card['reading']
        self.assertEqual(guide['offerVideoPublished'],'2026-12-16')
        self.assertEqual([(row['zh'],row['limitType'],row['limit'],
                          [(q.get(key)['zh'],amount) for key,amount in row['costs']])
                          for row in guide['offers']],[
            ('裂罅破解器','weekly',1,[('筹码',10000),('液压流体',40)]),
            ('裂罅熔接器','weekly',1,[('通用羊水',40),('Sentient 活化剂',500)]),
            ('全能 Forma','weekly',1,[('筹码',29740),('通用羊水',70)]),
            ('3 天 Mod 掉落几率加成','weekly',1,[('巢溺核心',250),('Sentient 活化剂',400)]),
            ('Archgun Arcane Adapter','weekly',1,[('巢溺核心',200),('提纯拉沙利',120)]),
            ('Tau 融造琥珀执刑官源力石','weekly',1,[('终绽图章',174),('巢溺核心',446)]),
            ('黄玉执刑官源力石','weekly',1,[('Sentient 活化剂',550),('液压流体',40)]),
            ('荧尘礼包','perCustomer',1,[('Sentient 活化剂',400),('筹码',10000)]),
            ('赤毒礼包','perCustomer',1,[('筹码',10000),('Sentient 活化剂',450)]),
        ])
        self.assertEqual([(row['packs'],row['unitsPerPack'],row['totalUnits'])
                          for row in guide['offers'][-2:]],[(5,200,1000),(5,20000,100000)])
        steps=dict(guide['steps'])
        self.assertIn('共 100,000',steps['赤毒礼包'])
        self.assertIn('未标明何时重置',steps['限购礼包'])
        for row in guide['offers']:
            self.assertIn('mFuSZDESQSI&t=',row['source'])
            for key,_ in row['costs']:
                self.assertIn(key,card['links'])
                self.assertIn('natahgasa',q.get(key)['links'])

    def test_research_weekly_thresholds_and_distinct_resource_rewards(self):
        from collections import Counter
        q=self.q
        cases=[
            ('时光科研','temporal-archimedea','贴纸芯片',6,9,(11,17,10)),
            ('精英深层科研','deep-archimedea','荧尘',20,50,(9,9,5)),
        ]
        for query,key,currency,at28,at37,pool_sizes in cases:
            self.assertEqual(q.resolve(query)['ids'],[key])
            resource,=q.resolve(currency)['ids']
            reading=q.get(key)['reading']
            self.assertEqual(reading['eliteUnlockPoints'],25)
            self.assertEqual(reading['guaranteed'],[
                {'item':resource,'points':28,'quantity':at28},
                {'item':resource,'points':37,'quantity':at37},
            ])
            self.assertEqual(Counter((row['stageLabel'],tuple(row['researchPoints'])) for row in reading['drops']),
                             dict(zip([('白银',(5,10)),('黄金',(20,31)),('钻石',(34,))],pool_sizes)))
            self.assertTrue(all(row['gate'] is None and row['stage']=='' for row in reading['drops']))
            self.assertIn('https://www.warframe.com/en/patch-notes/pc/44-0-3',reading['sources'])
            self.assertIn(key,q.get(resource)['links'])
        pix,=q.resolve('贴纸芯片')['ids']
        self.assertIn('6 个贴纸芯片兑换 200 荧尘',dict(q.get(pix)['reading']['steps'])['兑换荧尘'])

    def test_omni_forma_items_keep_built_blueprints_and_historical_offers_apart(self):
        q=self.q
        built,=q.resolve('全能 Forma')['ids']
        blueprint,=q.resolve('全能 Forma 蓝图')['ids']
        self.assertNotEqual(built,blueprint)
        self.assertEqual(q.resolve('Forma')['ids'],['forma'])
        self.assertEqual(q.resolve('光环 Forma')['ids'],[built])
        obj,recipe=q.get(built),q.get(blueprint)
        self.assertEqual(q.resolve(obj['game'])['ids'],[built])
        self.assertEqual(q.resolve(recipe['game'])['ids'],[blueprint])
        self.assertIn(blueprint,obj['links'])
        self.assertIn(built,recipe['links'])
        self.assertEqual([(r['origin'],r['stage'],r['reward'],r['percent']) for r in obj['reading']['drops']],[
            ('Temporal Archimedea Gold Rewards','','Omni Forma','7.09'),
            ('Temporal Archimedea Legendary Rewards','','Omni Forma','11.20'),
            ('The Icebind: Crested Frozen Chests','Rotation A','Omni Forma','10.00'),
            ('Void Surplus','','Omni Forma','2.50'),
        ])
        self.assertEqual([(r['origin'],r['stage'],r['reward'],r['percent']) for r in recipe['reading']['drops']],[
            ('Temporal Archimedea Silver Rewards','','Omni Forma Blueprint','3.65'),
            ('Arbitrations','Rotation A','Omni Forma Blueprint','1.00'),
            ('Arbitrations','Rotation B','Omni Forma Blueprint','2.00'),
            ('Arbitrations','Rotation C','Omni Forma Blueprint','4.50'),
            ('The Descendia: Rare Rewards (Steel Path)','','Omni Forma Blueprint','19.36'),
        ])
        self.assertIn('24 小时',dict(recipe['reading']['steps'])['铸造'])
        self.assertIn('已结束',dict(obj['reading']['steps'])['历史活动'])
        self.assertEqual(len(q.get('void-surplus')['reading']['drops']),17)
        self.assertEqual(len(q.get('descendia-steel-final')['reading']['drops']),7)
        ordinary,=[r for r in q.get('void-surplus')['reading']['drops'] if r['reward']=='2X Forma']
        self.assertEqual(ordinary['quantity'],2)
        self.assertEqual(ordinary['percent'],'10.00')

    def test_dog_days_distinguishes_redeemer_skins_and_replay_rewards(self):
        q=self.q
        event,=q.resolve('三伏天')['ids']
        pearl,=q.resolve('娜卡珍珠')['ids']
        deep,=q.resolve('救赎者 深渊外观')['ids']
        fire,=q.resolve('Redeemer Pyrus Skin')['ids']
        self.assertEqual(event,'dog-days')
        self.assertNotEqual(deep,fire)
        self.assertEqual(q.get(deep)['game'].rsplit('/',1)[-1],'RedeemerRelayWaterSkin')
        self.assertEqual(q.get(fire)['game'].rsplit('/',1)[-1],'RedeemerRelayFireSkin')
        reading=q.get(event)['reading']
        self.assertEqual(reading['season'],{'year':2026,'startDate':'2026-08-04','endTime':'2026-09-08T15:00:00Z'})
        self.assertEqual([(row['mission'],row['first'],row['repeat']) for row in reading['pearls']],
                         [(1,25,10),(2,50,20),(3,75,30),(4,100,30)])
        self.assertEqual(reading['replayBonus'],{'mission':4,'kill':2,'assist':1})
        for key,theme,old in [(deep,'深海',200),(fire,'火焰',450)]:
            card=q.get(key)
            self.assertIn(theme,card['summary'])
            self.assertIn('已结束',card['summary'])
            price=card['reading']['exchange']
            self.assertEqual((price['item'],price['currency'],price['price'],price['year']),(key,pearl,225,2026))
            self.assertIn(price,reading['offers'])
            self.assertIn(key,q.get('9fc3eb744a7b3687')['links'])
            self.assertIn(key,q.get('7dacec830af12868')['links'])
            self.assertIn(f'从 {old} 调整',dict(card['reading']['steps'])['已核对价格'])

    def test_fornax_resources_and_standing(self):
        from collections import Counter
        q=self.q
        names=('筹码','巢溺核心','嵌合蒸馏液','Sentient 活化剂','通用羊水','终绽图章','液压流体')
        tiers=[('小丑牌',500,0),(' J 牌',1000,3),(' Q 牌',1500,3),(' K 牌',2000,3),(' A 牌',3000,3)]
        count=0
        for suffix,standing,length in tiers:
            key,=q.resolve('熔城联盟'+suffix)['ids']
            c=q.get(key)
            self.assertEqual(q.resolve(c['game'])['ids'],[key])
            self.assertEqual(c['reading']['standing'],standing)
            self.assertIn(key,q.get('fornax-standing')['links'])
            self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-2',c['reading']['sources'])
            self.assertEqual(len(c['reading']['drops']),length)
            for r in c['reading']['drops']:
                self.assertEqual((r['section'],r['quantity'],r['stage']),('Tau Fornax Bounty Rewards',4,'Final stage'))
            count+=length
        for name in names:
            key,=q.resolve(name)['ids']
            c=q.get(key)
            count+=len(c['reading']['drops'])
            self.assertIn('fornax',c['links'])
        self.assertEqual(count,84)
        key,=q.resolve('一百万筹码')['ids']
        self.assertEqual(q.get(key)['zh'],'筹码')
        chip=q.get(key)['reading']
        result=Counter(r['section'] for r in chip['drops'])
        self.assertEqual(result,{'Missions':30,'Tau Fornax Bounty Rewards':24})
        self.assertFalse(any(r['quantity']==270000 for r in chip['drops']))
        self.assertEqual(len(chip['separateSourceRows']),6)
        self.assertTrue(all((r['quantity'],r['percent'])==(270000,'100.00') for r in chip['separateSourceRows']))
        row,=[r for r in chip['drops'] if r['entry']=='racket' and r['stage']=='Rotation C']
        self.assertEqual((row['quantity'],row['percent'],len(row['positions'])),(4000,'10.00',2))
        s=q.get(q.resolve('巢溺核心')['ids'][0])['reading']
        self.assertIn('熔城的秃鹫',dict(s['steps'])['敌人掉落'])
        self.assertEqual(s['drops'],[])

    def test_fornax_weapon_blueprints(self):
        from collections import Counter
        q=self.q
        count=positions=0
        for name,needed in [('万噩',(1,1,1)),('阴晴',(1,1)),('达博姆',(2,2))]:
            weapon,=q.resolve(name)['ids']
            plan=q.get(weapon)['reading']['blueprints']
            self.assertEqual(tuple(amount for _,amount in plan['parts']),needed)
            main,=q.resolve(name+'主蓝图')['ids']
            self.assertEqual(main,plan['main'])
            for key in [main,*(i for i,_ in plan['parts'])]:
                card=q.get(key)
                self.assertIn(weapon,card['links'])
                self.assertIn('https://www.warframe.com/droptables',card['reading']['sources'])
                rows=card['reading']['drops']
                count+=len(rows)
                positions+=sum(len(r['positions']) for r in rows)
                for row in rows:
                    self.assertEqual((row['section'],row['gate']),('Missions',None))
                    self.assertEqual(len(row['positions']),1 if row['origin'].startswith('Event:') else 2)
                    self.assertEqual(row['positions'][0],[row['block'],row['pos']])
                    self.assertEqual(bool(row['entry']),not row['origin'].startswith('Event:'))
        self.assertEqual((count,positions),(116,174))
        stock=q.get('stock')
        self.assertEqual(q.resolve('万噩枪托蓝图')['ids'],['stock'])
        self.assertNotEqual(q.resolve('万噩 枪托')['ids'],['stock'])
        rows=stock['reading']['drops']
        self.assertEqual(Counter((r['percent'],r['stage']) for r in rows if r['entry']=='racket'),
                         {('4.67','Rotation C'):1})
        event,=[r for r in rows if '(Racket)' in r['origin'] and not r['entry']]
        self.assertEqual((event['percent'],event['stage']),('4.70',''))

    def test_tau_damage_combinations(self):
        q=self.q
        guide=q.get('tau-damage')
        self.assertEqual(q.resolve('Tau 伤害')['ids'],['tau-damage'])
        self.assertEqual(q.resolve('Tau 伤害 Mod')['ids'],['tau-sensate-mods'])
        self.assertIn('每层相对提高 10%，10 层时翻倍',guide['summary'])
        base=dict(guide['reading']['steps'])
        self.assertIn('55%',base['几率示例'])
        self.assertIn('同时装备 Tau 伤害 Mod 和对应的物理伤害 Mod',base['组合条件'])
        self.assertIn('哈尔武和魔典没有基础物理伤害',base['配装例外'])
        for damage,query,claw,detail,value in (
            ('bind','冲击','蛮力调控','拉拽范围','5 米'),
            ('marrow','穿刺','伤残调控','转移比例','合计最多转移 80%'),
            ('rend','切割','精准调控','每层几率','20% 的生命球掉落几率、5% 的能量球掉落几率'),
        ):
            key='tau-'+damage
            self.assertEqual(q.resolve('Tau + '+query)['ids'],[key])
            card=q.get(key)
            steps=dict(card['reading']['steps'])
            self.assertIn(claw,steps['利爪配装'])
            self.assertIn(value,steps[detail])
            self.assertIn(key,guide['links'])
            self.assertIn('tau-damage',card['links'])
            self.assertIn('https://forums.warframe.com/topic/1534725/',card['reading']['sources'])
            self.assertIn(key,q.get(q.resolve(claw)['ids'][0])['links'])
        caliber=q.get(q.resolve('Piercing Caliber')['ids'][0])
        note=dict(caliber['reading']['steps'])['穿骨层数']
        self.assertIn('穿刺异常上限 +1',note)
        self.assertIn('穿骨上限 +1 列为后续改动',note)
        self.assertEqual(note,dict(q.get('tau-marrow')['reading']['steps'])['穿甲口径'])

    def test_tau_mod_acquisition(self):
        from wiki import data
        q=self.q
        mods=data('tau-mods.json')['mods']
        count=unlocated=0
        for record in mods:
            with self.subTest(name=record['en']):
                key,=q.resolve(record['en'])['ids']
                card=q.get(key)
                self.assertEqual(card['game'],record['game'])
                self.assertEqual(q.resolve(record['zh'])['ids'],[key])
                self.assertEqual(q.resolve(record['game'])['ids'],[key])
                self.assertEqual(card['attributes']['maxRank'],record['maxRank'])
                self.assertIn(record['family'],card['links'])
                self.assertIn(key,q.get(record['family'])['links'])
                if old:=record.get('previousEn'):
                    self.assertEqual(q.resolve(old),q.resolve(record['en']))
                reading=card['reading']
                raised=record['family']!='tau-support-mods'
                self.assertIn('drops',reading)
                self.assertNotIn('separateSourceRows',reading)
                if raised:
                    rateNote=dict(reading['steps'])['PC 45.0.4 概率']
                    self.assertIn('当前 PC 表',rateNote)
                    self.assertIn('分开显示，不相加',rateNote)
                rows=reading['drops']
                for row in rows:
                    count+=1
                    self.assertEqual(row['section'],'Mod Drops by Source')
                    expected_gate='Mod Drop Chance: 6.00%' if record['family']=='tau-caustic-mods' else 'Mod Drop Chance: 3.00%'
                    self.assertEqual(row['gate'],expected_gate)
                    if row['entry']:
                        enemy=q.get(row['entry'])
                        self.assertEqual(enemy['en'],row['origin'])
                        self.assertIn(key,enemy['links'])
                    else:
                        unlocated+=1
                        self.assertIn(row['origin'],('Alliance Clotholyst','Kuva Bailiff'))
                        if row['origin']=='Alliance Clotholyst':
                            self.assertEqual(row['display'],'Alliance Clotholyst · 支援装备召唤')
                            self.assertIn('Alliance Brawler Support',dict(reading['steps'])['召唤来源'])
                            self.assertIn('不代表常规自然出场',dict(reading['steps'])['召唤来源'])
        self.assertEqual((len(mods),count,unlocated),(27,77,7))
        caustic=q.get(q.resolve('Caustic Induction')['ids'][0])
        self.assertIn('从 3% 提至 6%',dict(caustic['reading']['steps'])['PC 45.0.4 概率'])
        self.assertIn(('Sump Captor','Mod Drop Chance: 6.00%','14.29'),
                      {(r['origin'],r['gate'],r['percent']) for r in caustic['reading']['drops']})
        scout=q.get(q.resolve('Drowner Aerofolis')['ids'][0])
        self.assertIn('万生巢 90-BF 附近',scout['tip']['text'])
        self.assertNotIn('knownIssue',q.get('mayhem')['details'])
        for query,source,weight in [
            ('Caustic Trigger','Sump Captor','14.29'),
            ('感知弹头','Drowner Clotholyst','5.24'),
            ('集中火力','Drowner Clotholyst','1.57'),
        ]:
            key,=q.resolve(query)['ids']
            self.assertIn(weight,[r['percent'] for r in q.get(key)['reading']['drops']
                                  if r['origin']==source])

    def test_vendor_arcanes(self):
        from collections import Counter
        from wiki import data
        notes=data('vendor-arcanes.json')
        self.assertEqual(Counter(n['offer']['vendor'] for n in notes), {
            'Hok':6, 'Rude Zuud':4, 'The Quills':13, 'Vox Solaris':15, 'Operational Supply':2
        })
        for note in notes:
            with self.subTest(arcane=note['en']):
                key,=self.q.resolve(note['en'])['ids']
                card=self.q.get(key)
                self.assertEqual(self.q.resolve(note['zh'])['ids'],[key])
                self.assertEqual((card['game'],card['variant']),(note['game'],note['slot']))
                steps=dict(card['reading']['steps'])
                kind='历史活动' if note['offer']['vendor']=='Operational Supply' else '声望兑换'
                self.assertIn(kind,steps)
                self.assertNotIn('https://www.warframe.com/droptables',card['reading']['sources'])
                if kind=='历史活动':
                    self.assertIn('2026 年 9 月 23 日结束',steps[kind])
        self.assertIn('2 级，每份 5,000 声望',
                      dict(self.q.get(self.q.resolve('正直·节奏')['ids'][0])['reading']['steps'])['声望兑换'])
        self.assertIn('4 级，每份 10,000 声望',
                      dict(self.q.get(self.q.resolve('魔导·封锁')['ids'][0])['reading']['steps'])['声望兑换'])

    def test_virtuos_conversion_distinguishes_display_and_wiki(self):
        for name, game, damage in (
            ('Virtuos Surge', 'VoidToElectricDamage', '电击'),
            ('Virtuos Forge', 'VoidToHeatDamage', '火焰'),
            ('Virtuos Spike', 'VoidToPunctureDamage', '穿刺'),
            ('Virtuos Trojan', 'VoidToViralDamage', '病毒'),
        ):
            with self.subTest(arcane=name):
                key, = self.q.resolve(name)['ids']
                card = self.q.get(key)
                self.assertEqual(card['game'],
                    '/Lotus/Upgrades/CosmeticEnhancers/OperatorAmps/' + game)
                self.assertIn(damage, card['summary'])
                self.assertIn('卡面显示 98%', card['summary'])
                self.assertIn('Wiki 记载实际转换率为 96%', card['summary'])
                detail = dict(card['reading']['steps'])['转换范围']
                self.assertIn('单项转换率', detail)
                self.assertIn('多种转换赋能', detail)
                self.assertNotIn('保留 2%', detail)
                self.assertIn('https://wiki.warframe.com/w/' + name.replace(' ', '_'),
                              card['reading']['sources'])
                self.assertIn('https://forums.warframe.com/topic/1212935-derelict-shift-update-2830/',
                              card['reading']['sources'])

    def test_vendor_arcane_rejects_changed_price_or_id(self):
        from atlas import digest,encode
        from tau_arcanes import vendor_route
        name='Virtuos Tempo'
        game='/Lotus/test/Tempo'
        offer={'1':name,'2':'Arcane','3':5000,'4':1,'Prereq':2}
        rank='Agent'
        note=dict(en=name,game=game,ranks=4,slot='增幅器',
                  offer=dict(vendor='The Quills',sha256=digest(encode(['Standing',rank,offer]))))
        vendors={'The Quills':dict(Currency='Standing',Ranks={'2':rank},Offerings=[offer])}
        definitions={name:dict(InternalName=game,MaxRank=3,Type='Amp')}
        self.assertIn('5,000 声望',vendor_route(note,vendors,definitions)[1])
        offer['3']=2500
        with self.assertRaisesRegex(ValueError,'vendor price and rank'):
            vendor_route(note,vendors,definitions)
        offer['3']=5000
        definitions[name]['InternalName']='/Lotus/test/OtherArcane'
        with self.assertRaisesRegex(ValueError,'vendor identity'):
            vendor_route(note,vendors,definitions)

    def test_closed(self):
        s="The Gunsen's blueprint can be researched from the Tenno Lab in the dojo."
        self.assertIn('军扇',closed(s,[['Gunsen','军扇']])[1])
        self.assertIsNone(closed(s,[]))
        self.assertIsNone(closed(s+' Except during events.',[['Gunsen','军扇']]))
        self.assertIsNone(closed(s,[['Gunsen','军扇'],['Gunsen','冲突']]))
        self.assertEqual(risk('Not available for at least 10 minutes.','等待 10 分钟。'),['否定','下限'])
        self.assertIn('数字或单位',risk('Up to 50%.','最多 5%。'))

    def test_nested_term_hints_do_not_hide_standalone_occurrences(self):
        from concordance import term_hints
        pairs=[['Ammo Stock','霰弹扩充'],['Stock','存货储备'],['Stock','存货储备']]
        self.assertEqual(term_hints('The Ammo Stock mod.', '「霰弹扩充」Mod。',pairs),[])
        self.assertEqual(term_hints('Ammo Stock and Stock.', '「霰弹扩充」和另一个 Mod。',pairs),
                         ['术语候选未出现 · Stock → 存货储备'])
        self.assertEqual(term_hints('Ammo Stock.', '另一个 Mod。',pairs),
                         ['术语候选未出现 · Ammo Stock → 霰弹扩充',
                          '术语候选未出现 · Stock → 存货储备'])
        event=[['Spear','战矛基地']]
        self.assertEqual(term_hints('Operation: Scarlet Spear.', '行动代号：猩红之矛。',event),[])
        self.assertEqual(term_hints('Scarlet Spear and Spear.', '猩红之矛和另一地点。',event),
                         ['术语候选未出现 · Spear → 战矛基地'])
        self.assertEqual(term_hints('Scarlet Spear.', '另一个活动。',event),
                         ['术语候选未出现 · Spear → 战矛基地'])
        self.assertEqual(term_hints('SuperScarlet Spear.', '猩红之矛。',event),
                         ['术语候选未出现 · Spear → 战矛基地'])

    def test_alert_index_tracks_appended_review_decisions(self):
        from concordance import updated_selection,history_fingerprint
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript('''
          create table history(seq integer primary key,stamp text,status text,edit text,reason text,time text);
          create table jobs(stamp text,en text,zh text,alt text,status text,edit text,terms text);
          insert into history(seq,stamp) values(3,'already-indexed');
          insert into jobs values('fixed','At least 3 items.','至少 3 件。','','approved','至少 3 件。','[]');
          insert into jobs values('new-risk','At least 3 items.','至少 3 件。','','approved','至少 2 件。','[]');
        ''')
        snapshot={'decisionSeq':3,'decisionHash':history_fingerprint(db,3),'alerts':['fixed'],'modifiers':[],'patterns':[]}
        self.assertEqual(updated_selection(snapshot,'alerts',db),['fixed'])
        db.executemany('insert into history(seq,stamp) values(?,?)',[(4,'fixed'),(5,'new-risk')])
        self.assertEqual(updated_selection(snapshot,'alerts',db),['new-risk'])
        db.execute("update jobs set status='open',edit='' where stamp='new-risk'")
        db.execute("insert into history(seq,stamp) values(6,'new-risk')")
        self.assertEqual(updated_selection(snapshot,'alerts',db),[])
        db.execute("update history set stamp='changed' where seq=3")
        with self.assertRaisesRegex(ValueError,'audit'):
            updated_selection(snapshot,'alerts',db)
        db.execute('delete from history')
        with self.assertRaisesRegex(ValueError,'audit'):
            updated_selection(snapshot,'alerts',db)

    def test_reverted(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript(SCHEMA+"""
          attach ':memory:' as queue;
          create table queue.item(stamp,title,en,key,terms text default '[]');
          create table queue.context(key,id,rev,part,line);
          insert into queue.item(stamp,title,en,key) values('a','Sample','At least three items.',1);
          insert into queue.context values(1,2,17,0,3);
          insert into history(stamp,status,edit) values('a','approved','至少三件。');
        """)
        row=dict(stamp='b',en='At least three mods.',terms='[]',alt='',zh='三张。')
        self.assertEqual(suggest(db,row)['examples'][0]['source']['rev'],17)
        # A missed term is a review signal, not an automatic judgment of correctness.
        db.execute('update queue.item set terms=? where stamp=?',
                   (json.dumps([['items','物品']]),'a'))
        self.assertIn('术语候选未出现 · items → 物品',risk('At least three items.','至少三件。',[['items','物品']]))
        self.assertEqual(suggest(db,row)['examples'],[])
        db.execute("insert into history(stamp,status,edit) values('a','approved','至少三件物品。')")
        self.assertEqual(len(suggest(db,row)['examples']),1)
        db.execute("update queue.item set terms='[]' where stamp='a'")
        db.execute("insert into history(stamp,status,edit) values('a','approved','至少两件。')")
        self.assertEqual(suggest(db,row)['examples'],[])
        db.execute("insert into history(stamp,status,edit) values('a','approved','至少 3 件。')")
        self.assertEqual(suggest(db,row)['examples'][0]['edit'],'至少 3 件。')
        db.execute("insert into history(stamp,status) values('a','open')")
        self.assertEqual(suggest(db,row)['examples'],[])

    def test_english_fallback(self):
        with self.assertRaises(ValueError):
            localized_digest('<div class="content">'+'A'*40000+'detail-navigation')
