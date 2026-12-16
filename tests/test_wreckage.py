from pathlib import Path
import os
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from verify_wreckage import claims, classify, inspect
from modifiers import compare


class Wreckage(unittest.TestCase):
    def test_percentages_stay_with_the_enemy(self):
        line = ('The Zetki Apoc Mk III is dropped as wreckage by '
                'Elite Exo Gokstad Crewships (2%) and Elite Exo Outriders (11.11%).')
        valid = '残骸掉落来源为 Elite Exo Outrider（11.11%）和 Elite Exo Gokstad Crewship（2%）。'
        self.assertIsNone(compare(line, valid))
        self.assertEqual(compare(line, '残骸掉落来源为 Elite Exo Outrider（2%）和 '
                                 'Elite Exo Gokstad Crewship（11.11%）。').code, 'mismatch')
        for bad in (valid.replace('Elite ', ''), valid.replace('Gokstad Crewship', 'Outrider'),
                    valid.replace('（2%）', '（2% 或 11.11%）'), valid.replace('和', '另加')):
            self.assertTrue(compare(line, bad))
        equal = 'Item can be dropped as wreckage by Vorac Gox (2.5%) and Orm Gox (2.5%).'
        self.assertIsNone(compare(equal, '残骸掉落来源为 Vorac Gox（2.5%）和 Orm Gox（2.5%）。'))
        self.assertTrue(compare(equal, '残骸掉落来源为 Orm Gox（2.5%）和 Orm Gox（2.5%）。'))

    def test_names_and_grade(self):
        line = ('Vidar Engines Mk III can be rewarded when completing missions in Pluto Proxima or '
                'Veil Proxima, and can be dropped as wreckage by Vorac Gox (2.5%) and Orm Gox (2.5%).')
        self.assertEqual(claims('Engines', line), ('Vidar Engines MK III', ['Pluto Proxima', 'Veil Proxima'],
                                                [('Vorac Gox', '2.5'), ('Orm Gox', '2.5')]))
        for bad in (line.replace('III', 'IV'), line.replace('Engines', 'Plating'),
                    line.replace('Vorac', 'Orm'), line.replace('Veil Proxima', 'Unknown'),
                    line.replace('2.5%', '250%'), line.replace('Vorac Gox', 'Elite Vorac Gox')):
            with self.assertRaises(ValueError):
                claims('Engines', bad)

    def test_gate_level_and_elite(self):
        def row(level, chance):
            return dict(origin=f'Elite Orm Weaver (Level {level})',
                        gate='Blueprint/Item Drop Chance: 20.00%', percent=chance)
        a, b = row('0 - 70', '12.50'), row('71 - 100', '10.00')
        name = 'Elite Orm Weaver'
        self.assertEqual(classify('Orm Weaver', '2.5', [a, b])['state'], 'missing')
        self.assertEqual(classify(name, '2.5', [a])['state'], 'consistent')
        self.assertEqual(classify(name, '2.5', [a, b])['state'], 'partial')
        self.assertEqual(classify(name, '12.50', [a, b])['state'], 'different')
        self.assertEqual(classify(name, '4.5', [a, b])['state'], 'different')
        with self.assertRaises(ValueError):
            classify(name, '2.5', [dict(a, gate=None)])

    @unittest.skipUnless(all(os.getenv(k) == '1' for k in ('FULL', 'PASSAGES', 'ARCHIVE')), 'local evidence')
    def test_snapshot(self):
        report = inspect()
        self.assertEqual(len(report['items']), 117)
        self.assertEqual(report['counts'], dict(consistent=70, partial=55, different=16, missing=24))
        self.assertEqual((report['regions'], report['matchedRegions']), (52, 52))
        self.assertEqual(sum(len(e['allRecords']) for e in report['items']), 618)
        self.assertEqual(sum(bool(e['comparisons']) for e in report['items']), 109)
        self.assertEqual(len({e['page'] for e in report['items']}), 13)
