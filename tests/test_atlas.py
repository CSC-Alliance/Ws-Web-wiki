import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
from atlas_reader import Atlas,changes
import atlas
import changes as watch
from editor import inbox
from wiki import build,data


class PublicAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=Atlas(ROOT/'v2')
        cls.cards=cls.client.all()

    def test_full_read_and_canonical_package(self):
        a=self.client
        self.assertEqual(len(self.cards),4338)
        self.assertEqual(len({c['game'] for c in self.cards}),len(self.cards))
        self.assertEqual(sum(len(c.get('recipes',[])) for c in self.cards),1856)
        for c in self.cards:
            self.assertIn(c['id'],a.search(c['zh'])['ids'])
            self.assertIn(c['id'],a.search(c['en'])['ids'])
            self.assertTrue(c['source']+'_zh.json' in a.manifest['sources'])
            for r in c.get('recipes',[]):
                self.assertTrue(r['count']>0 and r['seconds']>=0 and r['credits']>=0)
                self.assertTrue(all(x['quantity']>0 and x['zh'] and x['en'] for x in r['ingredients']))
        atlas.verify(atlas.package({c['id']:c for c in self.cards}))

    def test_ambiguity_and_exact(self):
        a=self.client
        same=a.search('膛线')
        self.assertEqual(same,a.search(' Serration '))
        self.assertEqual('choose',same['status'])
        self.assertEqual(sorted(x['facts']['maxRank'] for x in a.batch(same['ids'])),[3,5,10])
        self.assertNotEqual(a.search('Loki'),a.search('Loki Prime'))
        self.assertEqual(a.search('Loki Prime')['status'],'match')
        self.assertEqual(a.search('__proto__')['status'],'missing')
        with self.assertRaises(KeyError):
            a.get('../names')
        card=a.get(a.search('Gauss Prime')['ids'][0])
        self.assertEqual([x['quantity'] for x in card['recipes'][0]['ingredients']],[1,1,1,5])

    def test_cache_delta_and_tamper(self):
        seen=[]
        def read(name):
            seen.append(name)
            return (ROOT/'v2'/name).read_bytes()
        new=Atlas('',self.client,read)
        self.assertEqual(new.all(),self.cards)
        self.assertEqual(seen,['manifest.json'])
        self.assertEqual(changes({'a':[1],'b':[2]},{'a':[2],'c':[1]}),
                         dict(removed=['b'],added=['c'],changed=['a']))
        with self.assertRaises(ValueError):
            Atlas('',read=lambda k:read(k)+(b' ' if k=='names.json' else b''))
        with self.assertRaises(ValueError):
            Atlas('',read=lambda k:read(k).replace(b'"schema":2',b'"schema":7'))

    def test_revision_input_and_nested_dependencies(self):
        db=sqlite3.connect(':memory:')
        build(db,False)
        def event(pid,rev,title,deps):
            inbox(db,dict(id=pid,revision=rev,title=title,status='active',site=watch.SITE,
                  sha256='1'*64,dependencies=deps,approved=True,proof='isolated test'))
        before=watch.inventory(db)
        self.assertEqual(len(before),171)
        self.assertTrue(all(i['state']=='historical-only' for i in before))
        event(1,2831556,'Racket',[2])
        event(2,1,'Example',[3])
        event(3,1,'Nested',[1])
        a=watch.inventory(db)
        row=next(r for r in a if r['title']=='Racket')
        self.assertEqual(row['state'],'same-revision')
        self.assertIn('racket',row['consumers'][0]['review'])
        self.assertEqual(len(row['dependencies']),2)
        event(3,2,'Nested',[])
        self.assertEqual(watch.diff(a,watch.inventory(db)),['Racket'])
        event(1,2831557,'Racket new name',[2])
        self.assertEqual(next(r for r in watch.inventory(db) if r['title']=='Racket')['state'],'renamed')

    def test_failed_de_check_is_not_unchanged(self):
        def fail(job,folder):
            raise OSError()
        with tempfile.TemporaryDirectory() as temp,patch.object(watch,'LOCAL',Path(temp)):
            result=watch.check_de(data('sources.lock.json'),fail)
            self.assertEqual([r['status'] for r in result.values()],['unavailable']*3)

    @unittest.skipUnless(os.getenv('FULL')=='1','locked inputs')
    def test_full_derive(self):
        db=sqlite3.connect(':memory:')
        build(db,True)
        cards,lex,recipes,report=atlas.derive(db)
        atlas.verify(atlas.package(cards))
        self.assertEqual(len(recipes),1891)
        self.assertEqual(len(report['missingProducts']),8)
        self.assertEqual(len(report['withoutComparison']),56)
        self.assertEqual(db.execute("select count(*) from terms where category='Ability' and comparison='same'").fetchone()[0],312)
        self.assertEqual(len(report['localOnly']),35)
        self.assertEqual(len(report['restricted']),15)
        self.assertEqual(lex['labels']['2X Forma Blueprint'][0],'Forma 蓝图 ×2')
        self.assertEqual(lex['labels']['Forma Blueprint'][0],'Forma 蓝图')
        self.assertEqual(len(report['unmatched']),0)
        self.assertEqual(lex['labels']['Lightning Dash'],['电光冲刺','market'])
        self.assertEqual(lex['labels']['Albumchip'],['专辑芯片','project'])
        self.assertEqual(len(lex['labels']),2900)
        with tempfile.TemporaryDirectory() as temp,patch.object(atlas,'LOCAL',Path(temp)):
            atlas.local_index(db,lex,report)
            check=sqlite3.connect(Path(temp)/'atlas.sqlite')
            try:
                self.assertEqual(check.execute('select count(*),count(zh) from bilingual_rewards').fetchone(),(45323,45323))
                self.assertEqual(check.execute('select count(*) from component').fetchone()[0],6858)
            finally:
                check.close()
