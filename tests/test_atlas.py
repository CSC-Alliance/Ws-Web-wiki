import os
import json
import ast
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
from wiki import build,data,term_lookup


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
        self.assertEqual(len(before),173)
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

    def test_removed_redirect_and_recovery_states_are_explicit(self):
        db=sqlite3.connect(':memory:')
        build(db,False)
        def event(pid,rev,status):
            return inbox(db,dict(id=pid,revision=rev,title='Racket',status=status,site=watch.SITE,
                  sha256='1'*64,dependencies=[],approved=True,proof='isolated transition test'))
        def racket():
            return next(r for r in watch.inventory(db) if r['title']=='Racket')
        event(701,2831556,'active')
        self.assertEqual(racket()['state'],'same-revision')
        event(701,2831557,'redirect')
        self.assertEqual(racket()['state'],'redirect')
        event(701,2831558,'removed')
        self.assertEqual(racket()['state'],'removed')
        removed_snapshot=watch.inventory(db)
        event(701,2831559,'active')
        self.assertEqual(racket()['state'],'recovered')
        self.assertEqual(watch.diff(removed_snapshot,watch.inventory(db)),['Racket'])
        # A same-title replacement with a new page ID remains ambiguous until explicit identity review.
        event(702,1,'active')
        collision=racket()
        self.assertEqual(collision['state'],'ambiguous')
        self.assertEqual(collision['ids'],[701,702])
        db.close()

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
        public=atlas.package(cards)
        atlas.verify(public)
        publishedNames=json.loads(public['names.json'])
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
        noReference=db.execute("select id,en,zh,category,alternate from terms where comparison='no-reference' order by id").fetchall()
        self.assertEqual(len(noReference),56)
        self.assertEqual({category:sum(row[3]==category for row in noReference)
                          for category in sorted({row[3] for row in noReference})},
                         {'ExportOther':46,'ExportResources':10})
        publicNoReference=0
        for ident,en,zh,category,alternate in noReference:
            self.assertTrue(en and zh,ident)
            self.assertIsNone(alternate,ident)
            sid=atlas.digest(ident.encode())[:16]
            if sid in publishedNames:
                publicNoReference+=1
                self.assertEqual(publishedNames[sid][:2],[zh,en])
        self.assertEqual(publicNoReference,9)
        current=Atlas(ROOT/'v2')
        for ident,en,zh,category,alternate in noReference:
            sid=atlas.digest(ident.encode())[:16]
            if sid not in publishedNames:
                continue
            generated=cards[sid]
            published=current.get(sid)
            self.assertEqual(generated['game'],ident)
            self.assertEqual(generated,published)
            self.assertTrue(generated.get('recipes'),ident)
            for recipe in generated['recipes']:
                source=recipes[recipe['recipeId']]
                self.assertEqual(source['product'],ident)
                self.assertEqual(recipe['count'],source['count'])
                self.assertEqual(recipe['credits'],source['credits'])
                self.assertEqual(recipe['seconds'],source['seconds'])
                self.assertEqual([(x['game'],x['quantity']) for x in recipe['ingredients']],
                                 [tuple(x) for x in source['materials']])
        self.assertEqual(len(report['differences']),17)
        publishedDifferences=0
        for ident,en,zh,alternate in report['differences']:
            self.assertNotEqual(zh,alternate)
            self.assertIn(ident,{row[0] for row in term_lookup(db,alternate)})
            sid=atlas.digest(ident.encode())[:16]
            if sid in publishedNames:
                publishedDifferences+=1
                self.assertEqual(publishedNames[sid][0],zh)
                self.assertEqual(publishedNames[sid][1],en)
                self.assertNotIn(alternate,publishedNames[sid][:2])
        self.assertEqual(publishedDifferences,12)
        englishVariants=db.execute("select id,evidence from review where reason='EN variant' order by id").fetchall()
        self.assertEqual(len(englishVariants),5)
        for ident,evidence in englishVariants:
            wfcdNames=ast.literal_eval(evidence.split(' <> ',1)[0])
            deEnglish=db.execute('select en from terms where id=?',(ident,)).fetchone()[0]
            self.assertTrue(wfcdNames)
            self.assertTrue(any(label.casefold()==deEnglish.casefold() for label in wfcdNames),ident)
        with tempfile.TemporaryDirectory() as temp,patch.object(atlas,'LOCAL',Path(temp)):
            atlas.local_index(db,lex,report)
            check=sqlite3.connect(Path(temp)/'atlas.sqlite')
            try:
                self.assertEqual(check.execute('select count(*),count(zh) from bilingual_rewards').fetchone(),(45323,45323))
                self.assertEqual(check.execute('select count(*) from component').fetchone()[0],6858)
            finally:
                check.close()
