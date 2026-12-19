import os
import sqlite3
import sys
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'examples')]
import reader
import release
from wiki import build
from bindings import impact
from impact import audit
from calibrate import sample


class ReadContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(':memory:')
        cls.full=os.getenv('FULL')=='1'
        build(cls.db,cls.full)
        cls.book=reader.load(ROOT/'v1')

    def test_exact_publication(self):
        for name,body in release.package(self.db,self.full).items():
            self.assertEqual(body,(ROOT/'v1'/name).read_bytes())
        self.assertNotIn(b'"damagePerShot"',b''.join(release.package(self.db,self.full).values()))
        self.assertEqual(len(self.book['entries']),21)
        for a in self.book['entries'].values():
            for linked in a['links']:
                self.assertIn(linked,self.book['entries'])
            for row in [a,*a['rows']]:
                for source in row['sources']:
                    self.assertTrue(self.book['sources'][source]['url'].startswith('https://'))
            for k in a['facts']:
                self.assertIn(k,self.book['facts'])
        for values in self.book['index'].values():
            self.assertTrue(set(values)<=self.book['entries'].keys())

    def test_release_scope(self):
        policy=release.usage()
        self.assertEqual(len(policy),67)
        self.assertEqual(release.data('baseline.json')['sources'],len(policy))
        self.assertTrue(all(len(x)==6 for x in policy.values()))
        self.assertEqual(policy['wiki-racket']['automatic_read'],'closed')
        self.assertEqual(policy['de-tau-hotfix-45-0-2-zh']['public_export'],'pilot_facts')
        perita=release.data('references.json')['de-pc41-perita-rotation-zh']
        self.assertEqual((perita['revision'],perita['platform'],perita['language'],perita['sha256']),
                         ('PC Update 41.0.0','PC','zh-Hans',
                          'c9bd88e17751c90465a00c9e95cf8a9d8d6f7c93f084cf6d662fe27183c59039'))
        self.assertEqual(perita['sections'],['佩里塔叛乱','遭遇战奖励','普通任务奖励'])
        self.assertEqual(policy['de-pc41-perita-rotation-zh']['public_export'],'pilot_facts')
        self.assertEqual(policy['wiki-perita-monitor']['public_export'],'citation')
        self.assertIn('45.0.2',release.data('references.json')['wiki-perita-monitor']['usage'])
        self.assertEqual(policy['de-droptables-pc-2026-12-10']['public_export'],'pilot_facts')
        self.assertEqual(policy['de-droptables-pc-2026-12-16']['public_export'],'pilot_facts')
        self.assertEqual(policy['de-pc43-sirius-orion']['public_export'],'pilot_facts')
        self.assertEqual(policy['de-pc-hotfix-43-0-3']['public_export'],'pilot_facts')
        self.assertEqual(policy['de-pc45-tau-brysko']['public_export'],'pilot_facts')
        self.assertEqual(policy['de-pc45-hotfix-45-0-4']['public_export'],'pilot_facts')
        hotfix3=release.data('references.json')['de-pc45-hotfix-45-0-3']
        self.assertEqual((hotfix3['revision'],hotfix3['platform'],hotfix3['sha256']),
                         ('Tau: Hotfix 45.0.3 · 15 December, 2026','PC',
                          '3b2e1e725133af7a00ef2fc6b521cf54355b23737a5592289c328fcbae4177ac'))
        self.assertEqual(hotfix3['sections'],['Mayhem Changes & Fixes'])
        self.assertEqual(policy['de-pc45-hotfix-45-0-3']['public_export'],'pilot_facts')
        hotfix5=release.data('references.json')['de-pc45-hotfix-45-0-5']
        self.assertEqual((hotfix5['revision'],hotfix5['platform'],hotfix5['language'],hotfix5['sha256']),
                         ('Tau: Hotfix 45.0.5 (page includes Hotfix 45.0.5.1; rechecked 2026-12-18 UTC)','PC','en',
                          'e949e5de8cc7ec701ca533e6310a45b6c5dc077134fc1102aa6065f5d2dcdf0b'))
        self.assertEqual(policy['de-pc45-hotfix-45-0-5']['public_export'],'pilot_facts')
        self.assertEqual(release.data('patches.json')['latest'],'45-0-5')
        self.assertEqual(policy['de-pc38-cyte-09']['public_export'],'pilot_facts')
        self.assertEqual(policy['wiki-sirius-orion']['public_export'],'citation')
        self.assertEqual(policy['wiki-brysko-latest-monitor']['public_export'],'citation')
        self.assertEqual(policy['wiki-brysko-main']['public_export'],'citation')
        tauron=release.data('references.json')['wiki-tauron-strike-latest-monitor']
        self.assertEqual((tauron['pageId'],tauron['revision'],tauron['revisionTimestamp'],tauron['observedTouched'],
                          tauron['textBytes'],tauron['sha1Base36']),
                         ('1604808','2824207','2026-11-13T19:45:36Z','2026-12-17T22:05:30Z',
                          10608,'pwawd65chjker6t0bp0j3fdz3clrqs9'))
        self.assertEqual(policy['wiki-tauron-strike-latest-monitor']['automatic_read'],'closed')
        self.assertEqual(policy['wiki-tauron-strike-latest-monitor']['external_translation'],'closed')
        self.assertEqual(policy['wiki-tauron-strike-latest-monitor']['public_export'],'citation')
        tauron_index=next(x for x in release.data('wiki-index.json') if x['title']=='Tauron_Strike')
        self.assertEqual((tauron_index['url'],tauron_index['revisions']),
                         ('https://wiki.warframe.com/w/Tauron_Strike',['2824207']))
        rotation_refs={'wiki-mission-rewards','wiki-survival','wiki-missions-data','wiki-ooid','wiki-coral','wiki-basalt','wiki-mayhem'}
        self.assertTrue(rotation_refs<=policy.keys())
        for key in rotation_refs:
            self.assertEqual(policy[key]['public_export'],'citation')
            self.assertEqual(policy[key]['downstream'],'pilot_read')
        mayhem=release.data('references.json')['wiki-mayhem']
        self.assertEqual((mayhem['revision'],mayhem['url']),
                         ('2834582','https://wiki.warframe.com/w/Mayhem?oldid=2834582'))
        self.assertEqual(mayhem['sections'],['Mechanics','Rewards','Patch History'])
        policy['wiki-racket']['downstream']='closed'
        with patch.object(release,'usage',return_value=policy):
            with self.assertRaisesRegex(ValueError,'not distributable'):
                release.catalog(self.db)

    def test_golden_queries(self):
        rows=json.loads((ROOT/'tests/questions.json').read_bytes())
        self.assertEqual(len({q for qs in rows.values() for q in qs}),100)
        for key,questions in rows.items():
            for q in questions:
                self.assertEqual(reader.search(self.book,q),dict(status='match',ids=[key]),q)
                self.assertEqual(release.query(self.book,q),reader.search(self.book,q))
        for q in ('Tau','膛线','Serration'):
            self.assertEqual(reader.search(self.book,q)['status'],'choose')
        for q in ('Loki Prime','Loki Prime 系统','Brysko 机体 万生巢','万噩枪管','__proto__',''):
            self.assertEqual(reader.search(self.book,q)['status'],'missing')
        for q in ('Yareli 主蓝图 道场','道场 Yareli 主蓝图'):
            self.assertEqual(reader.search(self.book,q)['status'],'conflict')
        self.assertIn('8',str(self.book['entries']['racket']['cycle']['firstC']))
        self.assertNotIn('+165%',reader.reply(self.book,'膛线'))

    def test_integrity_cache_and_replacement(self):
        self.assertIs(reader.load(ROOT/'v1',self.book),self.book)
        with tempfile.TemporaryDirectory() as folder:
            for name,body in release.package(self.db).items():
                (Path(folder)/name).write_bytes(body)
            cat=Path(folder)/'catalog.json'
            cat.write_bytes(cat.read_bytes().replace(b'4.67',b'4.70'))
            with self.assertRaisesRegex(ValueError,'integrity'):
                reader.load(folder)
            manifest=Path(folder)/'manifest.json'
            manifest.write_bytes(manifest.read_bytes().replace(b'"schema":1',b'"schema":2'))
            with self.assertRaisesRegex(ValueError,'unsupported'):
                reader.load(folder)
        self.assertEqual(reader.load(ROOT/'v1'),self.book)

    def test_impact_and_row_order(self):
        self.assertEqual(self.db.execute('select count(*) from fields').fetchone()[0],61)
        self.assertEqual(self.db.execute('select count(*) from facts').fetchone()[0],56)
        f=self.book['entries']['stock']['fields']['summary']['facts'][0]
        self.assertEqual(set(x for x,_ in impact(self.db,f)),{'stock','racket'})
        if self.full:
            self.assertEqual(self.db.execute('select count(*) from fact_rows where fact=?',(f,)).fetchone()[0],2)
        self.assertTrue(impact(self.db,'wiki-racket'))
        report=audit(self.db,'wiki-racket')
        self.assertEqual(report['review'],['racket','stock'])
        self.assertEqual(report['linkCheck'],['tau','vondar'])
        self.assertFalse(report['notify'])
        with self.assertRaises(ValueError):
            audit(self.db,'made-up-source')
        a=release.data('entries.json')
        for c in a:
            c['rows'].reverse()
        with patch('wiki.data',side_effect=lambda k:a if k=='entries.json' else release.data(k)):
            build(sqlite3.connect(':memory:'),False)

    @unittest.skipUnless(os.getenv('FULL')=='1','local DE inputs')
    def test_local_preview(self):
        import render
        with tempfile.TemporaryDirectory() as folder, patch.object(render,'LOCAL',Path(folder)):
            page=Path(render.render(self.db)).read_text('utf8')
            self.assertIn('2026.12.16',page)
            for key in ('__SNAPSHOT__','__CSS__','__PACK__','__APP__','__ART__','__SDK__'):
                self.assertNotIn(key,page)

    @unittest.skipUnless(os.getenv('FULL')=='1','local DE inputs')
    def test_two_waves(self):
        early=sample(self.db,True)
        all_rows=sample(self.db)
        self.assertEqual(len(all_rows),100)
        self.assertEqual(len(early),20)
        self.assertEqual(early,[r for r in all_rows if r['wave']==1])
        self.assertEqual(len({r['group'] for r in all_rows}),5)
        self.assertEqual(sum(r['zh'] is None for r in all_rows),4)
