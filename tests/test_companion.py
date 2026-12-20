import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
from companion import compare,package,generate,OUT,LOCK
from unified import Query
from signals import classify
from watch import observe
from revisions import compare_sections,inspect
from passages import STORE,digest
from archive import INDEX
from translate import audit,segmentation
from wiki import DB,LOCAL,data
from library import read


class Companion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=Query(ROOT)

    def test_query(self):
        q=self.q
        for k in q.book['entries']:
            self.assertEqual(q.resolve('id:'+k)['ids'],[k])
            self.assertEqual(q.get(k)['path'],'#entry/'+k)
            self.assertTrue(all(q.get(i) for i in q.get(k).get('links',[])))
        for k in q.pages:
            self.assertEqual(q.resolve('wiki:'+k)['ids'],['wiki:'+k])
        self.assertEqual(q.resolve('Wiki:Disruption')['ids'],['wiki:1421156'])
        self.assertEqual(q.resolve('黑产 Ｃ 轮？')['ids'],['racket'])
        self.assertEqual(q.resolve('Yareli 主蓝图 道场')['status'],'conflict')
        self.assertEqual(q.resolve('膛线')['status'],'choose')
        self.assertEqual(q.resolve('__proto__')['status'],'missing')
        self.assertEqual(q.resolve('溺亡帮蛛行使'),q.resolve('Drowner Raknolyst'))

    def test_tau(self):
        members=[r['details'] for r in self.q.book['entries'].values() if 'pools' in r.get('details',{})]
        self.assertEqual(len(members),12)
        self.assertEqual(sum(len(p) for t in members for p in t['pools'].values()),373)
        self.assertEqual(sum(len(p)*len(t['blocks']) for t in members for p in t['pools'].values()),600)
        c=self.q.get('convoy')['details']['pools']['C']
        self.assertIn(['后纪 F6 遗物','Axi F6 Relic','6.67'],c)
        self.assertEqual(len(self.q.get('bounties')['details']['parts']),3)
        self.assertEqual(len(LOCK['selected']),23)
        self.assertEqual(LOCK['selected']['Honorias-data']['page'],'Module:Honorias/data')
        pc='https://www.warframe.com/en/patch-notes/pc/45-0-4'
        for key,affected in [('fornax','单独撤离'),('mayhem','非房主'),('bounties','调整熔城敌人刷新')]:
            topic=self.q.get(key)['details']
            self.assertNotIn('knownIssue',topic)
            self.assertIn(affected,topic['note'])
            self.assertIn(pc,topic['sources'])
            if key=='bounties':
                self.assertIn('https://www.warframe.com/en/patch-notes/pc/45-0-5',topic['sources'])
                self.assertIn('tau-hotfix-45-0-5',topic['links'])
        self.assertNotIn('knownIssue',self.q.get('racket')['details'])

    def test_repeated_credit_value_cannot_hide_duplicates(self):
        v=('','5X 5,000 Bits Cache','6.31')
        w={'A':[['Bits Cache','Credits',6.31,25000]]}
        self.assertEqual(compare([v,v],w)['onlyDE'],[('single','Bits Cache',25000,6.31)])

    def test_update_guard(self):
        self.assertEqual(classify({'x':1,'y':1},{'y':2,'z':3}),{'x':'absent','y':'modified','z':'added'})
        signals=observe(dict(first=lambda:1/0,second=lambda:dict(status='unchanged')))
        self.assertEqual(signals['first']['status'],'unavailable')
        self.assertEqual(signals['second']['status'],'unchanged')
        rows=[(0,'X','a'),(1,'X','a'),(2,'Y','b')]
        d=compare_sections(rows,[(0,'X','a'),(1,'Y','c')])
        self.assertEqual((d['removed'],d['reused'],d['changed'][0]['part']),(2,1,1))

    def test_draft_guard(self):
        self.assertEqual(audit('Never spend 15% on Forma','使用 10% 的福尔玛',[['Forma','Forma']]),
                         ['number','term','condition'])
        self.assertFalse(list(segmentation('de:es:ja:fr:zh:ko:ru:it:en:')))
        self.assertFalse(list(segmentation('〔模板〕 is the only source of this item.')))

    @unittest.skipUnless(os.getenv('MODULES')=='1','local modules')
    def test_published(self):
        db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
        objects,deltas=generate(db)
        db.close()
        for name,raw in package(objects).items():
            self.assertEqual(raw,(OUT/name).read_bytes())
        self.assertEqual(sum(v['same'] for v in deltas.values()),373)
        self.assertEqual({k for k,v in deltas.items() if v['onlyDE'] or v['onlyWiki']},set())

    @unittest.skipUnless(os.getenv('PASSAGES')=='1','local text')
    def test_relic_pages(self):
        from render import relic_lookup
        db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
        rows=db.execute('select reward,origin,stage,percent,section,gate,block,pos from rewards order by block,pos').fetchall()
        rel=relic_lookup(db,dict(drops=rows))
        self.assertEqual(len(rel),841)
        self.assertNotIn('Requiem',rel)
        linked=[i for spec in rel.values() for _,r in spec['grades'] for i in r]
        self.assertEqual(sorted(linked),[i for i,r in enumerate(rows) if r[4]=='Relics'])
        self.assertEqual(len(linked),20150)
        f=rel['Meso_D1']['grades'][0][1]
        self.assertEqual(sorted(rows[i][3] for i in f if rows[i][0]=='2X Forma Blueprint'),['11.00','25.33'])
        db.close()
        db=sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)
        db.execute('attach database ? as parsed',(STORE.as_uri()+'?mode=ro',))
        names=[t.replace(' ','_') for t, in db.execute("""select title from pages p join parsed.section s
            on p.id=s.id where s.part=0 and s.calls like '%"RelicPage"%'""")]
        self.assertEqual(len(names),748)
        self.assertFalse(set(names)-rel.keys())
        db.close()

    @unittest.skipUnless(os.getenv('PASSAGES')=='1','local text')
    def test_revision_safety(self):
        db=sqlite3.connect(INDEX.as_uri()+'?mode=ro',uri=True)
        book=sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)
        self.assertEqual(book.execute('select count(distinct id),sum(length(raw)) from section').fetchone(),
                         db.execute('select count(*),sum(length(wikitext)) from body').fetchone())
        self.assertEqual(book.execute('select count(distinct id),sum(length(raw)) from section where length(raw)>0').fetchone(),
                         db.execute('select count(*),sum(length(wikitext)) from body where length(wikitext)>0').fetchone())
        pid=1421156
        rev,date,text=db.execute('select rev,stamp,wikitext from pages join body on pages.id=body.rowid where pages.id=?',(pid,)).fetchone()
        obj=dict(pageid=pid,revid=rev,title='Disruption',ns=0,timestamp=date,content=text,sha256=digest(text))
        self.assertEqual(inspect(obj,db,book,{})[0]['status'],'same')
        self.assertEqual(inspect(obj,db,book,{'Disruption':rev+3})[0]['status'],'older')
        new=text+'\n==Synthetic==\nExample.'
        update=dict(obj,content=new,sha256=digest(new))
        with self.assertRaises(ValueError):
            inspect(update,db,book,{})
        changed,pending=inspect(dict(update,revid=rev+1),db,book,{})
        self.assertGreater(changed['reused'],10)
        self.assertLessEqual(len(pending),2)
        db.close()
        book.close()
        self.assertEqual(read({'id':'1421156','part':'6'})['grids'][0][-1],['4+','B','B','C','C'])
        with self.assertRaises(ValueError):
            read({'id':'1421156','part':'-2'})
