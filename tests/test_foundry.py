from pathlib import Path
import os
import sqlite3
import sys
import unittest
from contextlib import closing
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
from unified import Query
from foundry import reviewed_reward, validate_panel_pool
from release import usage as release_usage
from wiki import DB,data


class Foundry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=Query(ROOT)

    def test_scope(self):
        q=self.q
        self.assertEqual(len(q.frames()),67)
        self.assertEqual(len(q.frames('market')),25)
        self.assertEqual(len(q.frames('dojo')),6)
        self.assertEqual([q.get(k)['en'] for k in q.frames('dojo-parts')],['Yareli'])
        self.assertEqual(sorted(q.get(k)['en'] for k in q.frames('research')),
                         ['Banshee','Nezha','Volt','Wukong','Yareli','Zephyr'])
        self.assertEqual(len(q.frames('circuit')),33)
        self.assertRaises(ValueError,q.frames,'unknown')
        self.assertIsNone(q.blueprints(q.resolve('Loki Prime')['ids'][0]))
        self.assertIsNone(q.blueprints('forma'))
        self.assertEqual(q.resolve('Yareli 主蓝图 道场')['status'],'conflict')

    def test_products(self):
        q=self.q
        seen=set()
        kinds=Counter()
        current=archived=random=warnings=0
        for owner in q.frames():
            card=q.blueprints(owner)
            self.assertEqual(card['frame'],owner)
            self.assertEqual(card['parts'][0]['entry'],owner)
            self.assertIsNone(card['parts'][0]['parent'])
            self.assertIsNone(card['selected'])
            self.assertEqual(sum(p['credits'] for p in card['parts']),card['plan']['credits'])
            for part in card['parts']:
                product=part['entry']
                self.assertNotIn(product,seen)
                seen.add(product)
                self.assertEqual(q.blueprints(product)['frame'],owner)
                self.assertEqual(part['reward'],q.get(product)['en']+' Blueprint')
                self.assertTrue(part['drops'] or any(x['kind']!='condition' for x in part['routes']))
                kinds.update(x['kind'] for x in part['routes'])
                warnings+=bool(part['caution'])
                random+=bool(part['drops'])
                for row in part['drops']:
                    current+=not row['archive']
                    archived+=row['archive']
        self.assertEqual((len(seen),random,current,archived,warnings),(273,168,389,36,7))
        self.assertEqual(sum(kinds.values())-kinds['condition'],331)
        self.assertEqual(kinds['dojo'],27)
        self.assertEqual(kinds['circuit'],132)

    def test_legacy_alias(self):
        q=self.q
        self.assertEqual(q.blueprint('Brysko 头部蓝图')['foundry']['selected'],q.blueprints('brysko')['parts'][1]['entry'])
        self.assertEqual(q.blueprint('Loki 系统蓝图')['foundry']['selected'],q.blueprints('loki')['parts'][3]['entry'])
        self.assertEqual(q.blueprint('Loki')['foundry']['path'],'#entry/loki')
        self.assertEqual(q.blueprint('Loki 制作材料')['foundry']['selected'],'bill')
        self.assertEqual(q.blueprint('Yareli 主蓝图 道场')['status'],'conflict')
        self.assertIsNone(q.blueprint('Loki Prime')['foundry'])
        for frame in q.frames():
            for p in q.blueprints(frame)['parts']:
                self.assertEqual(q.blueprint(p['reward'])['foundry']['path'],p['path'])

    def test_reward_evidence(self):
        notes=data('warframes.json')['rewardEvidence']
        self.assertEqual(len(notes),7)
        expected={
            'Cyte-09 Neuroptics Blueprint':('75–80','11.63',1),
            'Cyte-09 Chassis Blueprint':('65–70','12.20',1),
            'Cyte-09 Systems Blueprint':('85–90','13.33',1),
            'Brysko Neuroptics Blueprint':('终绽休息室','13.16',4),
            'Brysko Chassis Blueprint':('长者锈园','13.16',4),
            'Brysko Systems Blueprint':('万生巢 90-BF','13.16',4),
            'Sirius & Orion Blueprint':('渡界之塔','14.29',2),
        }
        self.assertEqual({ref['reward'] for ref in notes.values()},set(expected))
        for reward,(cue,percent,count) in expected.items():
            with self.subTest(reward=reward):
                result=self.q.blueprint(reward)['foundry']
                piece=next(p for p in result['parts'] if p['entry']==result['selected'])
                self.assertIn(cue,piece['caution'])
                self.assertEqual(piece['evidence'],notes[piece['recipe']]['evidence'])
                drops=piece['drops']
                self.assertEqual((drops[0]['percent'],len(drops)),(percent,count))
                if reward=='Sirius & Orion Blueprint':
                    self.assertEqual({d['section'] for d in drops},{'Missions'})
                    self.assertTrue(all('Extra' not in d['origin'] for d in drops))
                    self.assertEqual({d['origin'] for d in drops},{
                        'Uranus/The Kuva Wytch (Skirmish)',
                        "Uranus/Scoria's Angel (Skirmish)"})
                    self.assertTrue(any(ref['url']=='https://www.warframe.com/droptables' for ref in piece['evidence']))
                    self.assertIn('2026-12-16',piece['caution'])
                    self.assertIn('收件箱奖励',piece['caution'])
                    self.assertIn('渡界之塔兑换',piece['caution'])
                    self.assertNotIn('仍需要',piece['caution'])
                    self.assertTrue(any(ref['url'].endswith('/43-0-3') for ref in piece['evidence']))
                else:
                    self.assertEqual({d['stage'] for d in drops},{'Final stage'})
                if reward.startswith('Cyte-09'):
                    self.assertTrue(any(ref['url'].endswith('/Cyte-09#Acquisition') for ref in piece['evidence']))
                if reward.startswith('Brysko'):
                    route,=piece['routes']
                    self.assertEqual(route['kind'],'standing')
                    self.assertIn('熔城联盟 2 级 · 每件 20,000 声望',route['value'])
                    self.assertTrue(any('7AwFtkoJ6iM&t=133s' in ref['url'] for ref in piece['evidence']))
                    self.assertIn('70–75、80–85、90–95、100–105',piece['caution'])
                    self.assertIn('55–60、65–70、75–80、85–90',piece['caution'])
                    self.assertIn('13.16%、13.16%、13.89%、13.89%',piece['caution'])
                    self.assertIn('两来源的等级标签分开呈现',piece['caution'])
                    self.assertIn('不推断逐档对应',piece['caution'])
                    self.assertIn('概率也不跨档相加',piece['caution'])
                    self.assertNotIn('一一对应',piece['caution'])
                    self.assertEqual([d['percent'] for d in drops],['13.16','13.16','13.89','13.89'])
                if reward=='Brysko Neuroptics Blueprint':
                    self.assertIn('英文 Wiki 获取表',piece['caution'])
                    self.assertTrue(any(ref['url']=='https://www.warframe.com/droptables' for ref in piece['evidence']))
                    self.assertEqual({ref['label'] for ref in piece['evidence'] if 'VTFg8j4ZENs' in ref['url']},
                                     {'170–175 级奖励预览实录','200–205 级奖励预览实录'})
                if reward.startswith('Brysko'):
                    self.assertIn('2833667',piece['caution'])
                    self.assertTrue(any(ref['url']=='https://wiki.warframe.com/w/Brysko/Main?oldid=2833667#Acquisition' for ref in piece['evidence']))
                review=notes[piece['recipe']]
                self.assertEqual(reviewed_reward(review,reward,list(reversed(drops)))['caution'],piece['caution'])
                with self.assertRaisesRegex(ValueError,'reviewed drop rows changed'):
                    reviewed_reward(review,reward,[dict(drops[0],percent='99.99'),*drops[1:]])

    def test_seven_blueprint_wiki_and_de_sources_are_versioned(self):
        refs=data('references.json')
        usage=data('usage.json')['assign']
        drop=refs['de-droptables-pc-2026-12-10']
        self.assertEqual(drop['sha256'],'310e86fd629fb7341f4ad46e17326dba2486fe3f6113da0b9d7d3b6b416c54a3')
        self.assertIn('de-droptables-pc-2026-12-10',usage['official'])
        for key,revision in [('wiki-brysko','2828251'),('wiki-cyte-09','2795749'),('wiki-sirius-orion','2795770')]:
            self.assertEqual(refs[key]['revision'],revision)
            self.assertIn('wiki.warframe.com',refs[key]['url'])
            self.assertIn(key,usage['wiki'])
        cyte=refs['wiki-cyte-09']
        self.assertEqual((cyte['pageId'],cyte['revisionTimestamp']),
                         ('1586681','2026-07-28T22:21:15Z'))
        monitor=refs['wiki-brysko-latest-monitor']
        self.assertEqual((monitor['pageId'],monitor['revision'],monitor['revisionTimestamp']),
                         ('1642407','2832396','2026-12-15T18:54:13Z'))
        self.assertIn('parent wrapper',monitor['monitorNote'].lower())
        self.assertIn('wiki-brysko-latest-monitor',usage['wiki'])
        brysko_main=refs['wiki-brysko-main']
        self.assertEqual((brysko_main['pageId'],brysko_main['revision'],brysko_main['revisionTimestamp']),
                         ('1642408','2833667','2026-12-17T07:14:21Z'))
        self.assertEqual((brysko_main['textBytes'],brysko_main['sha1Base36']),
                         (14214,'2nh4uq33b3iqkqmo84efc2z3gh1ffsi'))
        self.assertIn('wiki-brysko-main',usage['wiki'])
        brysko_index=next(item for item in data('wiki-index.json') if item['title']=='Brysko')
        self.assertEqual(brysko_index['revisions'],['2828251'])
        self.assertNotIn(monitor['revision'],brysko_index['revisions'])
        brysko_main_index=next(item for item in data('wiki-index.json') if item['title']=='Brysko/Main')
        self.assertEqual(brysko_main_index['revisions'],['2833667'])
        for key,url in (
            ('de-pc45-tau-brysko','https://www.warframe.com/en/patch-notes/pc/45-0-0'),
            ('de-pc38-cyte-09','https://www.warframe.com/en/patch-notes/pc/38-0-0'),
        ):
            self.assertEqual(refs[key]['url'],url)
            self.assertIn(key,usage['official'])
            self.assertEqual(release_usage()[key]['public_export'],'pilot_facts')

    def test_brysko_and_cyte_routes_remain_separate_from_drop_rows(self):
        cards=data('warframes.json')
        rules=cards['rules']
        self.assertEqual(rules['quest-11']['source'],data('references.json')['de-pc45-tau-brysko']['url'])
        self.assertEqual(rules['quest-20']['source'],data('references.json')['de-pc38-cyte-09']['url'])
        frames={frame['name']:frame for frame in cards['frames']}
        for name,quest_rule,vendor_rules,component_rule in (
            ('Brysko','quest-11',{'standing-12'},'standing-brysko-components'),
            ('Cyte-09','quest-20',{'standing-21','standing-22'},'standing-22'),
        ):
            parts=frames[name]['parts']
            self.assertEqual(len(parts),4)
            self.assertIn(quest_rule,parts[0]['rules'])
            self.assertTrue(vendor_rules.intersection(parts[0]['rules']))
            for part in parts[1:]:
                self.assertIn(component_rule,part['rules'])
                self.assertTrue(part['random'])

    def test_panel_match_checks_all_rewards_and_the_correct_origin(self):
        checked=data('warframes.json')['rewardEvidence']
        observed=next(row for row in checked.values() if row['reward']=='Brysko Systems Blueprint')
        panel=observed['panel']
        drop=dict(archive=False,section='Tau Fornax Bounty Rewards',
                  stage='Final stage',origin=panel['origin'],block=1)
        with sqlite3.connect(':memory:') as db:
            db.execute('create table rewards(block, origin, stage, reward)')
            db.executemany('insert into rewards values(?,?,?,?)',[
                (1,drop['origin'],drop['stage'],reward) for reward in panel['rewards']])
            validate_panel_pool(db,observed,observed['reward'],[drop])
            wrong=drop | {'block':2,'origin':'Other bounty'}
            db.executemany('insert into rewards values(?,?,?,?)',[
                (2,wrong['origin'],wrong['stage'],reward) for reward in panel['rewards']])
            with self.assertRaisesRegex(ValueError,'panel reward pool changed'):
                validate_panel_pool(db,observed,observed['reward'],[drop,wrong])
            db.execute("update rewards set reward='999 Endo' where block=1 and reward='1800 Endo'")
            with self.assertRaisesRegex(ValueError,'panel reward pool changed'):
                validate_panel_pool(db,observed,observed['reward'],[drop])

    def test_materials(self):
        q=self.q
        def named(n):
            return q.blueprints(q.resolve(n)['ids'][0])
        self.assertEqual(q.blueprints('loki')['plan']['credits'],70000)
        self.assertEqual(q.blueprints('loki-system')['selected'],q.blueprints('loki')['parts'][3]['entry'])
        self.assertEqual(len(named('Equinox')['parts']),9)
        roots=[r['en'] for r in named('Chroma')['plan']['materials'] if r['entry'] and q.get(r['entry']).get('family')]
        self.assertEqual(sorted(roots),['Ember Neuroptics','Frost Chassis','Saryn Systems','Volt Neuroptics'])
        self.assertIn('Mandachord',[r['en'] for r in named('Octavia')['plan']['materials']])
        self.assertEqual([p['label'] for p in named('Yareli')['parts'] if p['drops']],[])
        self.assertEqual(named('Harrow')['parts'][2]['drops'][0]['gate'],'Blueprint/Item Drop Chance: 3.00%')
        self.assertEqual(named('Harrow')['parts'][2]['drops'][0]['percent'],'100.00')

    @unittest.skipUnless(os.environ.get('FULL')=='1','locked DE rows')
    def test_original_records(self):
        with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
            for owner in self.q.frames():
                for p in self.q.blueprints(owner)['parts']:
                    self.assertEqual([(r['origin'],r['section'],r['gate'],r['stage'],r['percent'],r['block'],r['pos'])
                            for r in p['drops']],list(db.execute('select origin,section,gate,stage,percent,block,pos from rewards where reward=? order by block,pos',(p['reward'],))))
