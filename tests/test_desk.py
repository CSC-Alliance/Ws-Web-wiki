import io
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from examples.unified import Query
from desk import change, classify, pattern, SCHEMA
from dump import records
from revise import mask,recover


class DeskTests(unittest.TestCase):
    def test_typed(self):
        api=Query(Path(__file__).resolve().parents[1])
        results=api.lookup(['膛线','Yareli 主蓝图 道场','护送车队 C 轮','wiki:Disruption','膛线'])['results']
        self.assertEqual(results[0],results[-1])
        self.assertEqual(len(results[0]['options']),3)
        self.assertEqual(results[1]['status'],'conflict')
        self.assertEqual(results[2]['options'][0]['id'],'convoy')
        self.assertEqual(results[3]['options'][0]['id'],'wiki:1421156')
        self.assertEqual(api.lookup(['作乱'],'任务')['results'][0]['status'],'match')
        for bad in ([],['  '],['a']*101,'Tau'):
            with self.assertRaises(ValueError):
                api.lookup(bad)

    def test_grammar(self):
        self.assertEqual(classify('de:es:fr:hu:it:','假文','unchecked'),'markup')
        self.assertIn('condition',classify('Only 5 shots','5','unchecked'))
        en='Once all ammunition is expended, the Gorgon reverts to its normal form.'
        self.assertIn('蛇发女妖',pattern(en,{'Gorgon':'蛇发女妖'}))
        self.assertFalse(pattern(en+' Except on Tuesdays.',{'Gorgon':'蛇发女妖'}))
        self.assertFalse(pattern(en,{}))

    def test_mask(self):
        en='Orb Vallis and Orokin Catalyst at 15%'
        masked,labels=mask(en)
        self.assertEqual(labels,['奥布山谷','奥罗金催化剂'])
        self.assertIn('ZXQ831711QXZ',masked)
        self.assertIn('ZXQ831712QXZ',masked)
        self.assertIsNone(recover('在 ZXQ831711QXZ 只有 15%',labels,en))
        self.assertIsNone(recover('在 ZXQ831711QXZ 和 ZXQ831712QXZ 只有 5%',labels,en))
        self.assertIn('奥布山谷',recover('在 ZXQ831711QXZ 和 ZXQ831712QXZ 只有 15%',labels,en))
        self.assertIsNone(recover('ZXQ831711QXZ号中发射箭矢', ['Tauron 打击'], 'The Tauron Strike fires arrows.'))

    def test_warframe_acquisition_terms(self):
        en=('The Clan Dojo research uses the Foundry; purchase this Warframe\'s main blueprint '
            'from the Market for Credits. Assassination missions and Quests require a Warframe storage slot.')
        masked,labels=mask(en)
        self.assertEqual(labels,[
            '氏族道场研究','铸造厂','战甲','主蓝图','商店','现金','刺杀任务','系列任务','战甲槽位',
        ])
        recovered=recover('术语对照：'+masked,labels,en)
        self.assertTrue(recovered.startswith('术语对照：'))
        for i,word in enumerate(labels,1):
            self.assertIn(word,recovered)
            self.assertNotIn('ZXQ'+str(831710+i)+'QXZ',recovered)

    def test_tau_client_terms(self):
        en=('The Old Peace arrived with Tau. Sentients remain a protected term; Dark Refractory is the older mode. '
            'Mag Prime and Caliban Prime remain official names. Tauron Strike and Tauron Strikes keep their official term, '
            'as do Tauron strike and Tauron strikes. TAURON STRIKES is an uppercase section heading. '
            'Thara Tauron Strike, Nidri Tauron Strike, Lorak Tauron Strike, '
            'Vexoric Tauron Strike, and Cogron Tauron Strike use the official school names. '
            'TAURON STRIKE CHARGE RATE and FOCUS SCHOOL use official terms. '
            'Thara Tauron Strike Charge is generated during use.')
        masked,labels=mask(en)
        self.assertEqual(labels,[
            '旧日和平','Tau','Sentients','深溯池','Mag Prime','Caliban Prime',
            'Tauron 打击','Tauron 打击','Tauron 打击','Tauron 打击',
            'Tauron 打击','狂勇 Tauron 打击','义决 Tauron 打击','落书 Tauron 打击','断命 Tauron 打击','克戎 Tauron 打击',
            'Tauron 打击充能速率','专精学派','狂勇 Tauron 打击充能',
        ])
        recovered=recover('术语：'+masked,labels,en)
        for term in ('旧日和平','Tau','Sentients','深溯池','Mag Prime','Caliban Prime'):
            self.assertIn(term,recovered)
        self.assertEqual(recovered.count('Tauron 打击'),12)
        for term,expected in (('狂勇',2),('义决',1),('落书',1),('断命',1),('克戎',1)):
            self.assertEqual(recovered.count(term+' Tauron 打击'),expected)
        self.assertEqual(recovered.count('狂勇 Tauron 打击充能'),1)
        self.assertNotIn('ZXQ831',recovered)

    def test_tau_resource_terms(self):
        en=('Lyroic Bridge and Ren Hypercore, plus Ascaris Prime, unlock each Tektolyst Artifact. '
            '5 Tektolyst Artifacts and 5,005,000 Focus Points are required.')
        masked,labels=mask(en)
        self.assertEqual(labels,[
            '抒情桥','人格超核','蛔虫 Prime','工匠使文物','工匠使文物','专精点数',
        ])
        candidate=('ZXQ831711QXZ和ZXQ831712QXZ，以及ZXQ831713QXZ，可解锁ZXQ831714QXZ。'
                   '需要5个ZXQ831715QXZ和5,005,000 ZXQ831716QXZ。')
        recovered=recover(candidate,labels,en)
        self.assertIn('抒情桥和人格超核',recovered)
        self.assertIn('蛔虫 Prime',recovered)
        self.assertIn('5个工匠使文物',recovered)
        self.assertIn('5,005,000 专精点数',recovered)
        self.assertNotIn('ZXQ831',recovered)
        self.assertIsNone(recover(candidate+' XZ',labels,en))
        self.assertIsNone(recover(candidate+'QXZ',labels,en))

    def test_tau_combat_terms(self):
        en=("Madurai Tauron Strike, Naramon Tauron Strike, Unairu Tauron Strike, "
            "Vazarin's Tauron Strike, and Zenurik Tauron Strike. Arcane Enhancements "
            "for Focus Nodes increase Ammo Efficiency and Status Chance on Warframe "
            "weapons and Amps used by the Operator in the Void. Focus Convergence Orbs "
            "charge the Tauron Strike meter; Tauron Strike Initial Charge is separate. "
            "Hunhullus, Dactolyst, "
            "Prime Vanguards, and Commandeered Primes appear in mission.")
        masked,labels=mask(en)
        expected=[
            '狂勇 Tauron 打击','断命 Tauron 打击','克戎 Tauron 打击',
            '义决 Tauron 打击','落书 Tauron 打击','赋能','专精学派节点',
            '弹药效率','触发几率','战甲武器','增幅器','指挥官','虚空',
            '专精球','Tauron 打击充能计量表','Tauron 打击初始充能',
            '英魂统使','指节使','Prime 先锋','被控制的 Prime 战甲',
        ]
        self.assertEqual(labels,expected)
        candidate='、'.join('ZXQ'+str(831710+i)+'QXZ' for i in range(1,len(labels)+1))
        recovered=recover(candidate,labels,en)
        self.assertEqual(recovered,'、'.join(expected))

    def test_perita_tauron_acquisition_terms(self):
        en=('In The Perita Rebellion, Commandeered Primes (excluding the Vanguard) '
            'have a chance to drop Tektolyst Mods.')
        _,labels=mask(en)
        expected=['佩里塔叛乱','被控制的 Prime 战甲','先锋','有几率掉落','工匠使 Mod']
        self.assertEqual(labels,expected)
        candidate='ZXQ831711QXZ，ZXQ831712QXZ（不包括ZXQ831713QXZ）ZXQ831714QXZ ZXQ831715QXZ。'
        self.assertEqual(recover(candidate,labels,en),
                         '佩里塔叛乱，被控制的 Prime 战甲（不包括先锋）有几率掉落 工匠使 Mod。')

    def test_atomic(self):
        with sqlite3.connect(':memory:') as db:
            db.row_factory=sqlite3.Row
            db.executescript(SCHEMA+"""create table jobs(stamp text,seq integer,en text,places int,flags text);
              insert into jobs values('a',0,'only 5%',1,'number'),('b',1,'only 5%',1,'number');""")
            body=dict(rows=[dict(stamp='a',seq=0),dict(stamp='b',seq=0)],reason='check',status='hold')
            with self.assertRaises(ValueError):
                change(db,body)
            self.assertEqual(db.execute('select count(*) from history').fetchone()[0],0)
            body.update(status='approved',checked=True,edit='仅 5%')
            with self.assertRaises(ValueError):
                change(db,body)
            body['rows'].pop()
            with self.assertRaises(ValueError):
                change(db,dict(body,edit='仅 15%'))
            self.assertEqual(change(db,body)['saved'],1)

    def test_xml(self):
        xml=b'<mediawiki xml:lang="en" xmlns="urn:test"><siteinfo><base>https://wiki.warframe.com/w/Page</base></siteinfo><page><id>1</id><ns>0</ns><title>One</title><revision><id>5</id><timestamp>2026-12-15T00:00:00Z</timestamp><text bytes="3">One</text></revision></page></mediawiki>'
        self.assertEqual(list(records(io.BytesIO(xml)))[0]['content'],'One')
        for bad in [xml.replace(b'.com',b'.invalid'),xml.replace(b'"en"',b'"ko"'),xml.replace(b'"3"',b'"1"'),
                    xml.replace(b'</mediawiki>',xml[xml.index(b'<page>'):])]:
            with self.assertRaises((ValueError,RuntimeError,AssertionError)):
                list(records(io.BytesIO(bad)))
