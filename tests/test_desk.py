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
        _,labels=mask(en)
        self.assertEqual(labels,['奥布山谷','奥罗金催化剂'])
        self.assertIsNone(recover('在 831711 只有 15%',labels,en))
        self.assertIsNone(recover('在 831711 和 831712 只有 5%',labels,en))
        self.assertIn('奥布山谷',recover('在 831711 和 831712 只有 15%',labels,en))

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
