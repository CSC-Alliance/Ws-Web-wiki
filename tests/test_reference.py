import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
import archive
import directory
import library
from reference import Reference
from atlas_reader import Atlas


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Atlas(ROOT/'v2')
        cls.r=Reference(ROOT/'v3',cls.a)

    def test_read_all(self):
        r=self.r
        self.assertEqual(len(r.pages),28949)
        self.assertEqual(len(r.guides),14)
        for pid,(t,rev,dest,zh,anchor) in r.pages.items():
            self.assertIn(pid,r.search(t))
            if dest:
                self.assertIsNone(r.page(dest)['target'])
            self.assertEqual(r.page(pid)['revision'],rev)
        self.assertEqual(r.heading('Acquisition'),'获取方式')
        self.assertEqual(r.metrics('170a77a0367c9686')['shield'],550)
        self.assertEqual(r.heading('Unknown heading'),'Unknown heading')
        for i,x in r.guides.items():
            self.assertEqual(r.page(i)['revision'],x['revision'])
            self.assertIn(i,r.search(x['zh']))
            self.assertTrue(all(str(k) in r.guides for k in x['links']))
        self.assertEqual(r.page(r.search('中断 C 轮')[0])['guide']['matrix'],['AAAB','AABB','ABBC','BBCC'])
        self.assertEqual(r.page(r.search('Loki Prime')[0])['target'],int(r.search('Loki/Prime')[0]))
        self.assertEqual(r.page(r.search('World seeder')[0])['target'],0)
        self.assertEqual(r.search('Racket'),[])
        for c in self.a.all():
            for s in c['facts'].get('abilityIds',[]):
                self.assertIn(c['id'],r.relation(s)['skills'])
            for recipe in c.get('recipes',[]):
                for item in recipe['ingredients']:
                    self.assertIn([c['id'],recipe['recipeId'],item['quantity']],r.relation(item['game'])['uses'])

    def test_reject_broken_input(self):
        def bad(name):
            raw=(ROOT/'v3'/name).read_bytes()
            return raw+b' ' if name=='pages.json' else raw
        with self.assertRaises(ValueError):
            Reference('',read=bad)
        with self.assertRaises(ValueError):
            Reference(ROOT/'v3',type('Wrong',(),{'version':'old'})())
        self.assertEqual(archive.resolve('A',{'A':'B','B':'A'},{'A','B'}),(None,'cycle'))
        self.assertEqual(archive.resolve('A',{'A':'b#Test|display'},{'A','B'}),('B','Test'))
        self.assertEqual(archive.parse('<!-- [[Unused]] -->{{Transclude|A/B}} [[Test]]')[1:],({'Test'},{'A/B'}))
        self.assertEqual(archive.parse('{{template:quest Guide}}{{#invoke: stats |run}}{{:Module: boss stats}}')[2],
                         {'Template:Quest_Guide','Module:Stats','Module:Boss_stats'})

    def test_snapshot_rechecks_callers_of_template_and_module_redirects(self):
        revisions=[
            (1,0,'Caller',1,'','a',None,1),
            (2,10,'Template:Alias',1,'','b','template:main#Overview',1),
            (3,10,'Template:Main',1,'','c',None,1),
            (4,828,'Module:Alias',1,'','d','Module:Main',1),
            (5,828,'Module:Main',1,'','e',None,1),
            (6,0,'Ordinary link',1,'','f',None,1),
        ]
        names={archive.key(row[2]):row[0] for row in revisions}
        aliases=list(archive.redirect_edges(revisions,names))
        self.assertEqual(aliases,[(2,3,'redirect'),(4,5,'redirect')])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'prior.sqlite'
            a=sqlite3.connect(path)
            a.executescript("""create table pages(id,ns,title,rev,stamp,digest,target,bytes);
                create table edges(src,dst,kind); create table snapshot(revision);
                insert into snapshot values('pinned');
                insert into edges values(1,2,'include'),(3,4,'include'),(6,5,'link');""")
            a.executemany('insert into pages values(?,?,?,?,?,?,?,?)',revisions)
            a.executemany('insert into edges values(?,?,?)',aliases)
            a.commit()
            b=sqlite3.connect(':memory:')
            a.backup(b)
            a.close()
            b.execute('update pages set rev=2 where id=5')
            self.assertEqual(archive.compare(b,path)['dependents'],[1,2,3,4])
            b.close()

    def test_snapshot_delta_and_transitive_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            prior=Path(temp)/'old.sqlite'
            def fixture(conn):
                conn.executescript("""create table pages(id,ns,title,rev,digest,target);
                    create table edges(src,dst,kind); create table snapshot(revision);
                    insert into snapshot values('pinned');
                    insert into pages values (1,0,'One',15,'a',NULL),(2,10,'Two',2,'b',NULL),
                      (3,828,'Three',3,'c',NULL),(4,0,'Four',1,'d',NULL);
                    insert into edges values(1,2,'include'),(2,3,'include'),(3,2,'include');""")
            a=sqlite3.connect(prior)
            fixture(a)
            a.close()
            b=sqlite3.connect(':memory:')
            fixture(b)
            b.executescript("update pages set rev=2,title='Renamed' where id=3; delete from pages where id=4;")
            delta=archive.compare(b,prior)
            self.assertEqual(delta['dependents'],[1,2])
            self.assertEqual(delta['absent'],[4])
            self.assertEqual(delta['older'],[3])
            self.assertEqual(delta['renamed'],[3])
            b.close()

    def test_incremental_poll(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(archive,'HOME',Path(temp)):
            with patch.object(archive,'get',return_value=json.dumps({'sha':'a'*40}).encode()):
                archive.poll()
                archive.poll()
            with patch.object(archive,'get',side_effect=OSError()),self.assertRaises(OSError):
                archive.poll()
            db=sqlite3.connect(Path(temp)/'checks.sqlite')
            self.assertEqual(db.execute('select count(*) from queue').fetchone()[0],1)
            self.assertEqual(db.execute('select status from checks order by rowid desc limit 1').fetchone()[0],'unavailable')
            db.close()

    @unittest.skipUnless(os.getenv('ARCHIVE')=='1','locked archive')
    def test_locked_snapshot(self):
        archive.check_files(archive.data('archive.json'))
        db=sqlite3.connect(archive.INDEX.as_uri()+'?mode=ro',uri=True)
        self.assertEqual(db.execute('select count(*) from pages').fetchone()[0],171466)
        self.assertEqual(db.execute('select count(*) from body').fetchone()[0],9623)
        self.assertEqual(archive.compare(db,archive.INDEX)['dependents'],[])
        self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
        self.assertIn(1614984,library.read({'q':'Arcane Fortifier'})['hits'])
        empty=library.read({'id':1614984})
        self.assertEqual((empty['revision'],empty['bytes'],empty['sections']),(2735999,0,[]))
        for name,raw in directory.bundle(db).items():
            self.assertEqual((ROOT/'v3'/name).read_bytes(),raw)
        self.assertEqual(library.read({'q':'""'})['hits'],[])
        self.assertGreater(len(library.read({'q':'Life Support'})['hits']),0)
        self.assertIn('error',library.read({'id':db.execute('select id from pages where ns=2 limit 1').fetchone()[0]}))
        self.assertIn('Conduit',library.read({'id':1421156,'offset':0})['text'])
        db.close()
