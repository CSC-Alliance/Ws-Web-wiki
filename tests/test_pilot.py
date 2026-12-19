import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from wiki import ROOT, build, data, preserve_editorial, term_lookup
from ingest import raw, read
from editor import lookup, draft, inbox
from concordance import suggest


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(':memory:')
        cls.full=os.environ.get('FULL')=='1'
        cls.report=build(cls.db,cls.full)

    def find(self,sql):
        return self.db.execute(sql).fetchall()

    def card(self,k):
        return next(x for x in data('entries.json') if x['id']==k)

    def test_identity(self):
        for s in ['万噩枪托蓝图','Vondar 枪托蓝图','Vondar Stock Blueprint']:
            self.assertEqual(lookup(self.db,s)[0]['id'],'stock')
        self.assertEqual(lookup(self.db,'Loki Prime'),[])
        self.assertEqual(lookup(self.db,'万噩枪管蓝图'),[])
        self.assertEqual(len(lookup(self.db,'Tau')),2)
        self.assertEqual(lookup(self.db,'黑产 C 轮怎么打？')[0]['id'],'racket')

    def test_local_term_lookup_includes_alternate_without_collapsing_identity(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('''create table terms(id text,en text,zh text,category text,
                      provenance text,comparison text,alternate text)''')
        db.executemany('insert into terms values(?,?,?,?,?,?,?)',[
            ('sensate-shell','Sensate Shell','感知弹壳','Mod','DE zh','different','感知弹头'),
            ('sensate-rounds','Sensate Rounds','感知弹头','Mod','DE zh','different','感知弹壳'),
        ])
        matches=term_lookup(db,'感知弹壳')
        by_id={row[0]:row for row in matches}
        self.assertEqual(set(by_id),{'sensate-shell','sensate-rounds'})
        self.assertEqual(by_id['sensate-shell'][2],'感知弹壳')
        self.assertEqual(by_id['sensate-rounds'][6],'感知弹壳')
        self.assertEqual({row[0] for row in term_lookup(db,'Sensate Shell')},{'sensate-shell'})
        self.assertEqual({row[0] for row in term_lookup(db,'sensate-rounds')},{'sensate-rounds'})

    def test_racket(self):
        card=self.card('racket')
        t=card['cycle']
        self.assertEqual(t,dict(groups=2,order=['A','A','B','C'],firstC=8,task='Fornax/Racket (Racket)'))
        self.assertEqual(t['firstC'],t['groups']*(1+t['order'].index('C')))
        self.assertEqual(card['rows'][0]['sources'],['wiki-racket'])
        self.assertEqual(card['rows'][1]['sources'],['pc45.html'])
        self.assertEqual(card['rows'][2]['sources'],['wiki-racket','drops.html'])
        self.assertEqual(len(card['proof']),15)
        r=self.card('stock')['proof']
        self.assertEqual([(x[1],x[3]) for x in r if x[0]==t['task']],[('Rotation C','4.67')])
        self.assertEqual([(x[1],x[3]) for x in r if x[0].startswith('Event:') and x[0].endswith('(Racket)')],[('','4.70')])

    def test_blueprints(self):
        self.assertEqual(len(self.card('brysko')['proof']),12)
        self.assertEqual(self.card('loki-system')['proof'][0][3],'22.56')
        self.assertIn('道场',self.card('yareli')['summary'])
        self.assertEqual({row[2] for row in self.card('forma')['proof']},{'Forma Blueprint','2X Forma Blueprint'})

    def test_index(self):
        self.assertEqual(self.find('select count(*) from wiki_index')[0][0],173)
        for row in data('entries.json'):
            self.assertTrue(row['rows'])
            self.assertTrue(row['sources'])
            self.assertLessEqual(len(row['summary']),140)
            for ref in row['sources']:
                self.assertTrue(self.db.execute('select uri from sources where id=?',(ref,)).fetchone()[0].startswith('https://'))

    def test_review_queue(self):
        db=self.db
        record=dict(id=11,revision=1,site='wiki.warframe.com',title='Test',
                    approved=True,proof='synthetic',sha256='0'*64,status='active',dependencies=[12])
        with self.assertRaises(ValueError):
            inbox(db,dict(record,approved=False))
        self.assertEqual(inbox(db,record),[11])
        self.assertEqual(inbox(db,record),[])
        with self.assertRaises(ValueError):
            inbox(db,dict(record,title='other'))
        self.assertEqual(inbox(db,dict(record,id=12,dependencies=[11])),[11,12])
        self.assertEqual(inbox(db,dict(record,id=12,revision=2,status='removed',dependencies=[])),[11,12])
        self.assertEqual(len(self.find('select * from articles')),19)
        db.rollback()

    def test_translation(self):
        db=self.db
        db.execute("insert into terms values('sample','ABC','甲','test','test','same',null)")
        row=dict(segment='one',en='ABC does not add 15% for 3 seconds.',zh='甲在 3 秒内不增加 15%。',ids=['sample'])
        self.assertEqual(draft(db,row),[])
        self.assertEqual(draft(db,dict(row,segment='written',en='ABC does not add fifteen percent for three seconds.',
                                       zh='甲在三秒内不增加百分之十五。',ids=['sample'])),[])
        for i,bad in enumerate(['乙在 3 秒内不增加 15%。','甲在 3 秒内增加 15%。','甲在 3 米内不增加 15%。','甲在 3 秒内不增加 51%。']):
            self.assertTrue(draft(db,dict(row,segment=str(i),zh=bad)))
        self.assertEqual(self.find("select count(*) from translations where review_state='reviewed'"),[(0,)])
        db.rollback()

    def test_mismatched_historical_numbers_are_not_reused_as_examples(self):
        db=sqlite3.connect(':memory:')
        db.row_factory=sqlite3.Row
        db.executescript("""
            attach database ':memory:' as queue;
            create table queue.item(stamp text,title text,en text,terms text default '[]');
            create table history(seq integer primary key,stamp text,status text,edit text,reason text);
            create table item(stamp text,key text);
            create table context(key text,id integer,rev integer,part integer,line integer);
        """)
        old=dict(stamp='approved-1',title='Example page',en='Enemies take 15% damage for 10 seconds.')
        db.execute('insert into queue.item(stamp,title,en) values(?,?,?)',tuple(old.values()))
        db.execute("insert into history(stamp,status,edit,reason) values(?,?,?,?)",
                   (old['stamp'],'approved','敌人承受 51% 伤害，持续 10 秒。','synthetic regression'))
        db.execute('insert into item values(?,?)',(old['stamp'],'example-key'))
        db.execute('insert into context values(?,?,?,?,?)',('example-key',1,1,0,1))
        target=dict(stamp='target-1',en='Enemies take 25% damage for 10 seconds.',
                    zh='敌人承受 25% 伤害，持续 10 秒。',alt='',terms='[]',flags='plain')
        self.assertEqual(suggest(db,target)['examples'],[])
        db.execute('update history set edit=? where stamp=?',
                   ('敌人承受 15% 伤害，持续 10 秒。',old['stamp']))
        self.assertEqual(len(suggest(db,target)['examples']),1)
        db.close()

    def test_editorial_survives_rebuild(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'prior.sqlite'
            db=sqlite3.connect(path)
            build(db,False)
            db.execute("insert into translations values('x','zh','abc','A','a','candidate')")
            db.commit()
            db.close()
            new=sqlite3.connect(':memory:')
            build(new,False)
            preserve_editorial(new,path)
            self.assertEqual(new.execute('select segment from translations').fetchone(),('x',))
            new.close()

    def test_references(self):
        self.assertTrue(self.find("select article from citations where source='wiki-racket' and field='summary'"))
        self.assertEqual(len(data('sources.lock.json')),39)
        self.assertEqual(self.report['citations'],82)


@unittest.skipUnless(os.environ.get('FULL')=='1','requires locked local inputs')
class RealData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(':memory:')
        cls.report=build(cls.db,True)

    def test_baseline(self):
        self.assertEqual(json.loads(json.dumps(self.report)),data('baseline.json'))

    def test_nested(self):
        stages=lambda name:{r[0] for r in self.db.execute('select stage from rewards where origin=?',(name,))}
        self.assertIn('Rotation A · Stage 1',stages('Level 5 - 15 Cetus Bounty'))
        self.assertEqual(stages('Level 40 - 60 PROFIT-TAKER - PHASE 3'),
                         {'First Completion · Final Stage','Subsequent Completions · Final Stage'})

    def test_scope(self):
        self.assertEqual(self.db.execute("select count(distinct reward),count(*) from rewards where origin='Fornax/Racket (Racket)'").fetchone(),(39,88))
        self.assertEqual(self.db.execute("select count(distinct block) from rewards where gate like '%800.00%'").fetchone(),(2,))
        self.assertEqual(self.db.execute("select count(*) from terms where en='Serration'").fetchone(),(3,))

    def test_primary(self):
        def row(f,key):
            return next(x for x in read(f+'_zh.json')[f] if x['uniqueName']==key)
        def game(k):
            return next(x['game'] for x in data('entries.json') if x['id']==k)
        mod=row('ExportUpgrades',game('serration'))
        self.assertEqual(mod['fusionLimit'],10)
        self.assertIn('+165%',str(mod['levelStats'][-1]))
        self.assertEqual(row('ExportWeapons',game('vondar'))['masteryReq'],14)
        arcane=str(row('ExportRelicArcane',game('energize'))['levelStats'][-1])
        for token in ('15 米','60%','150','15 秒'):
            self.assertIn(token,arcane)
        self.assertIn('万噩',raw('tau.html').decode())
        self.assertIn('earn the Yareli Blueprint',raw('pc305.html').decode())
        for text in ['Brysko Chassis Blueprint','two groups of Kin','Takkatamma']:
            self.assertIn(text,raw('pc45.html').decode())
        self.assertEqual(next(r['buildTime'] for r in read('ExportRecipes_en.json')['ExportRecipes']
                              if r['resultType']==game('loki')),72*3600)
