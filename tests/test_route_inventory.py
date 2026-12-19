import sys
import unittest
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from route_inventory import inventory,title_path,source_ids


class RouteInventory(unittest.TestCase):
    def test_source_shapes_preserve_exact_revision_urls(self):
        url='https://wiki.warframe.com/w/Example?oldid=123#Acquisition'
        self.assertEqual(set(source_ids({'rules':[{'source':url}],
            'details':{'rotation':{'sources':['wiki-example']}}})),{url,'wiki-example'})
    def test_title_roundtrip(self):
        for title in ['Module:Missions/data','A/B & C','100% Test','中文标题','A#B?C']:
            path=title_path(title)
            self.assertEqual(unquote(path[3:]),title.replace(' ','_'))
            self.assertNotIn('#',path)
            self.assertNotIn('?',path)

    def test_historical_identity_and_revision_are_separate(self):
        report=inventory()
        self.assertEqual(len(report['routes']),28949)
        self.assertEqual(len({r['path'] for r in report['routes']}),28949)
        self.assertIsNone(report['latestFullSiteDenominator'])
        rows={r['pageId']:r for r in report['routes']}
        self.assertEqual(rows['1013823']['redirectPageId'],7462)
        self.assertEqual(rows['1013823']['anchor'],'Bullet Jump')
        self.assertEqual(rows['7462']['path'],'/w/Maneuvers')
        mayhem=report['references']['wiki-mayhem']
        self.assertEqual(mayhem['revision'],'2834582')
        self.assertNotEqual(mayhem['relation'],'same-revision')
        self.assertIn('mayhem',mayhem['publicConsumers'])
        self.assertEqual(report['references']['loki-market']['relation'],'unversioned-reference')
        self.assertEqual(report['references']['wiki-brysko-main']['registeredPageId'],'1642408')
        self.assertEqual(report['references']['wiki-perita-monitor']['monitorConsumers'],['perita'])
        self.assertTrue(report['references']['wiki-brysko-main']['acquisitionConsumers'])
        self.assertEqual(sum(report['counts'].values()),28949)
        acquisitions=report['acquisitionSources']
        self.assertTrue(acquisitions)
        families={row['family'] for rows in acquisitions.values() for row in rows}
        self.assertEqual(len(families),65)
        self.assertEqual(len(report['familiesWithoutRuleSources']),2)
        self.assertFalse(families & set(report['familiesWithoutRuleSources']))
        self.assertTrue(any(row['family']=='brysko' for rows in acquisitions.values() for row in rows))
