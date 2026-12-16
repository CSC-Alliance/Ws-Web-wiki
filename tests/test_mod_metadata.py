from pathlib import Path
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'examples')]
from atlas import digest
from unified import Query
from verify_mod_metadata import assess, audit, check_card, compare_levels, metadata, observe, unique

TABLE = """{| class="emodtable"
! Rank
! Effect
! Cost
|-
| 0 || x1.1 || 2
|-
| 1 || x1.2 || 3
|-
| 2 || x1.3 || 4
|}
"""


class Metadata(unittest.TestCase):
    def test_linebreaks_only(self):
        def levels(*stats):
            return dict(levelStats=[dict(stats=list(stats))])
        de = levels('A 5%\r\nB 10%', 'C -2')
        self.assertEqual(compare_levels(de, levels('A 5%\\nB 10%', 'C -2')), 'line-breaks')
        for other in (levels('A 10%\\nB 5%', 'C -2'), levels('A 5%\\nB 10%', 'C +2'),
                      levels('C -2', 'A 5%\\nB 10%'), levels('A 5% B 10%', 'C -2')):
            self.assertEqual(compare_levels(de, other), 'different')

    def test_costs_do_not_identify_a_variant(self):
        flawed = TABLE.replace('! Rank', '|+ [[Flawed Mods|Flawed]]\n! Rank')
        normal = TABLE.replace('! Rank', '|+ Normal\n! Rank')
        self.assertEqual(assess(observe(flawed), False, [2, 2]), 'no-literal-costs')
        self.assertEqual(assess(observe(flawed+TABLE), False, [2, 2]), 'unlabelled-consistent')
        self.assertEqual(assess(observe(normal+TABLE), True, [2, 2]), 'no-literal-costs')
        self.assertEqual(assess(observe(flawed+normal), True, [2, 2]), 'flawed-consistent')
        self.assertEqual(assess(observe(normal+flawed), False, [2, 2]), 'normal-consistent')
        self.assertEqual(assess(observe(TABLE, 'flawed'), True, [2, 2]), 'flawed-consistent')
        self.assertEqual(assess(observe(normal, 'flawed'), True, [2, 2]), 'unparsed')
        self.assertEqual(assess(observe(TABLE+TABLE), False, [2, 2]), 'ambiguous')
        self.assertEqual(assess(observe(TABLE+TABLE.replace('|| 3', '|| -')), False, [2, 2]), 'ambiguous')

    def test_middle_costs_gaps_and_labels(self):
        self.assertEqual(assess(observe(TABLE.replace('|| 3', '|| 9')), False, [2, 2]), 'unlabelled-different')
        self.assertEqual(assess(observe(TABLE), False, [3, 2]), 'unlabelled-different')
        for orig, bad in [('! Rank', '! Level'), ('1 || x1.2', '0 || x1.2'), ('|| 3', '|| 3 || 3'),
                          ('! Cost', '! Rank'), ('|| 2', '|| -'), ('x1.1', '{{value|1}}')]:
            self.assertEqual(assess(observe(TABLE.replace(orig, bad)), False, [2, 2]), 'unparsed')
        for unsafe in ('<!--'+TABLE+'-->', '{|'+TABLE, '<nowiki>'+TABLE+'</nowiki>'):
            self.assertEqual(observe(unsafe), [])

    def test_alias_and_same_name_swap(self):
        en = dict(name='Twin', fusionLimit=2, baseDrain=1)
        zh = dict(name='同名')
        card = dict(id=digest(b'first')[:16], editorial='legacy', game='first', kind='Mod',
                    facts=dict(maxRank=2, baseDrain=1), en='Twin', zh='同名')
        row = dict(id='legacy', game='first', path='#entry/legacy', type='Mod',
                   attributes=dict(card['facts']), en='Twin', zh='同名')
        self.assertEqual(check_card('first', en, zh, card, row), 'both')
        for changed in [dict(game='other'), dict(id='first'), dict(path='#entry/other'),
                        dict(attributes=dict(maxRank=1, baseDrain=2))]:
            with self.assertRaises(ValueError):
                check_card('first', en, zh, card, dict(row, **changed))
        with self.assertRaises(ValueError):
            unique([row, row], 'game')
        with self.assertRaises(ValueError):
            metadata(dict(en, baseDrain=True))

    @unittest.skipUnless(os.getenv('MOD_METADATA') == '1', 'local snapshot, DE, module and WFCD required')
    def test_pinned_card_ids_and_numbers(self):
        report = audit()
        totals = report['totals']
        self.assertEqual((totals['de'], totals['wfcd'], totals['parallelIssues']), (1632, 1839, 0))
        self.assertEqual(totals['levelStats'], {'identical': 1404, 'no-levels': 132, 'line-breaks': 96})
        self.assertFalse(report['levelIssues'])
        self.assertEqual(totals['fields'], {'maxRank': 12, 'baseDrain': 30})
        self.assertEqual(totals['history'], {'normal-consistent': 4, 'flawed-consistent': 2,
                                             'unlabelled-consistent': 35, 'unparsed': 1})
        self.assertEqual(totals['cards'], {'both': 1468, 'rank-only': 1, 'not-published-secret': 162,
                                           'not-published-no-name': 1})
        rows = {d['name']: d for d in report['differences']}
        self.assertEqual(len(rows), 42)
        self.assertEqual((totals['homonyms'], totals['siblingTuple']), (41, 11))
        self.assertEqual(rows['Point Strike']['sameNumbers'], [])
        self.assertEqual(rows['Intruder']['history'], 'unparsed')
        self.assertEqual(rows['Intruder']['export'], [0, 0])
        self.assertEqual(rows['Intruder']['module'], [3, 0])
        query = Query(ROOT)
        for r in rows.values():
            card = query.get(r['card'])
            self.assertEqual(card['game'], r['game'])
            self.assertEqual(r['export'], r['wfcd'])
            self.assertEqual(r['export'], [card['attributes'][k] for k in ('maxRank', 'baseDrain')])
            for key in (card['en'], card['zh'], 'id:'+card['id']):
                self.assertIn(r['card'], query.resolve(key)['ids'])
