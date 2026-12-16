import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'examples')]
from unified import Query
from verify_rotations import MATRIX, conduits, inspect, validate


class Rotations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q = Query(ROOT)

    def test_columns(self):
        raw = """{| class="wikitable"
|-
! Round !! 1 conduit defended !! 2 conduits defended !! 3 conduits defended !! 4 conduits defended
|-
! 1
| A || A || A || B
|-
! 2
| A || A || B || B
|-
! 3
| A
| B
| B
| C
|-
! 4+
| B || B || C || C
|}"""
        self.assertEqual(conduits(raw), MATRIX)
        for changed in (raw + raw, raw.replace('! 4+', '! 4'), raw.replace('! 2\n', '! 3\n'),
                        raw.replace('3 conduits defended !! 4', '4 conduits defended !! 3'),
                        raw.replace('| C\n', '|\n'), '<!--' + raw + '-->'):
            with self.assertRaises(ValueError):
                conduits(changed)

    def test_pairs(self):
        entries = self.q.book['entries']
        validate(entries)
        for key, field, wrong in (
            ('guide-1421156', 'matrix', ['AAAB', 'AABB', 'ABCB', 'BBCC']),
            ('guide-23767', 'matrix', ['3 波', '6 波', '12 波', '9 波']),
            ('guide-534729', 'note', '200 个冰冻核心和 10 个反应物'),
            ('guide-534729', 'note', '10 个永冻晶矿和 200 个反应物'),
            ('fornax-survival', 'how', '将安保速通装置插入控制台'),
        ):
            with self.subTest(key=key, wrong=wrong), self.assertRaises(ValueError):
                validate({**entries, key: {**entries[key], 'details': {**entries[key]['details'], field: wrong}}})

    def test_guide_lookup(self):
        q = self.q
        notes = json.loads((ROOT / 'v3/guides.json').read_bytes())
        for pid, g in notes.items():
            key = 'guide-' + pid
            self.assertEqual(q.get(key)['details'], g)
            for alias in g['aliases']:
                self.assertIn(key, q.resolve(alias)['ids'], alias)
        for k, v in q.book['entries'].items():
            pools = v.get('details', {}).get('pools', {})
            for tier in pools.keys() - {'single'}:
                for name in (v['zh'] + tier + '轮', v['en'] + ' ' + tier, v['en'] + ' Rotation ' + tier):
                    self.assertEqual(q.resolve(name)['ids'], [k], name)
        for alias in ['Security Bypass', '安保速通装置', '速通装置']:
            self.assertCountEqual(q.resolve(alias)['ids'], ['guide-180619', 'fornax-survival'])
        for left, right in [('guide-180619', 'fornax-survival'), ('guide-534729', '0c63ca0f8dc1f67e')]:
            self.assertIn(left, q.get(right)['links'])
            self.assertIn(right, q.get(left)['links'])

    @unittest.skipUnless(os.getenv('PASSAGES') and os.getenv('FULL'), 'local source files')
    def test_pins(self):
        self.assertEqual(len(inspect()['sections']), 13)
