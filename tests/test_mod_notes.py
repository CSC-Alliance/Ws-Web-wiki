import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'examples')]
from mod_notes import tip, RANKS, reviewed_ranks
from verify_mods import literal_table, compare_table, inspect, inspect_levels
from unified import Query
from wiki import data


TABLE = """{| class="emodtable"
|-
! [[Mod#Mod Rank|Rank]]
! Effect
! [[Mod#Attributes|Cost]]
|-
| 0 || +5% || 4
|-
| 1 || +10% || 5
|}
"""


def mod(name, stats):
    return dict(name=name, uniqueName='ID', compatName='测试', fusionLimit=1, baseDrain=4,
                levelStats=[dict(stats=[s]) for s in stats])


class Review(unittest.TestCase):
    def test_tables_do_not_cross(self):
        normal = TABLE.replace('|-', '|+ Normal\n|-', 1)
        flawed = normal.replace('Normal', '[[Flawed Mods|Flawed]]').replace('+5%', '+2%')
        self.assertEqual(literal_table(flawed+normal)[1][0][1], '+5%')
        self.assertEqual(literal_table(normal+flawed, True)[1][0][1], '+2%')
        self.assertIsNone(literal_table(normal+normal))
        self.assertIsNone(literal_table(TABLE, True))
        self.assertIsNone(literal_table(TABLE+flawed))
        self.assertIsNone(literal_table(TABLE.replace('| 1', '| 0')))
        self.assertIsNone(literal_table(TABLE.replace('+5%', '{{value|5}}%')))
        self.assertIsNone(literal_table(TABLE.replace('+5%', '+5% || +5%')))
        self.assertIsNone(literal_table(TABLE.replace('Cost', 'Duration')))
        self.assertIsNone(literal_table('<!--' + TABLE + '-->'))
        self.assertEqual(literal_table(TABLE.replace('|-\n!', '!', 1)), literal_table(TABLE))

    def test_one_row_mismatch(self):
        en = mod('Probe', ['+5% Armor', '+10% Armor'])
        zh = mod('样例', ['+5% 护甲', '+10% 护甲'])
        self.assertEqual(compare_table(TABLE, en, zh)['status'], 'numeric-match')
        changed = compare_table(TABLE.replace('+5%', '-5%').replace('|| 4', '|| 6'), en, zh)
        self.assertEqual(changed['differences'], [
            dict(rank=0, percent=['-5%', '+5%', '+5%'], drain=[6, 4, 4])])
        zh['levelStats'][0]['stats'].append('+1% 护盾')
        with self.assertRaises(ValueError):
            inspect_levels({'ID': (en, zh)})
        self.assertEqual(compare_table(TABLE, en, zh)['status'], 'non-scalar-export')

    def test_swapped_export_cannot_create_tip(self):
        rule = ['Probe', '样例', '测试', 1, 'slashPuncture']
        en = mod('Probe', ['unused', 'unused'])
        zh = mod('样例', ['unused', 'unused'])
        en['levelStats'][1]['stats'] = ['+90% <DT_SLASH_COLOR>Slash', '+110% <DT_PUNCTURE_COLOR>Puncture']
        zh['levelStats'][1]['stats'] = ['+90% <DT_SLASH_COLOR>切割伤害', '+110% <DT_PUNCTURE_COLOR>穿刺伤害']
        patches = data('patches.json')
        self.assertEqual(tip('ID', rule, en, zh, patches)['text'], '切割伤害提高 90%，穿刺伤害提高 110%。')
        with self.assertRaises(ValueError):
            tip('alias', rule, en, zh, patches)
        zh['levelStats'][1]['stats'] = ['+110% <DT_SLASH_COLOR>切割伤害', '+90% <DT_PUNCTURE_COLOR>穿刺伤害']
        with self.assertRaises(ValueError):
            tip('ID', rule, en, zh, patches)

    def test_public_scope(self):
        q = Query(ROOT)
        notes = data('mod-notes.json')
        entries = q.book['entries']
        cards = {v['game']: v for v in entries.values() if v.get('type') == 'Mod' and 'tip' in v}
        self.assertEqual(set(cards), set(notes))
        self.assertEqual(len(cards), 51)
        for game, c in cards.items():
            en, zh, owner, rank, kind = notes[game]
            self.assertEqual([c['en'], c['zh'], c['attributes']['maxRank']], [en, zh, rank])
            for query in (game, en, zh):
                self.assertIn(c['id'], q.resolve(query)['ids'])
            self.assertIn(owner, c['tip']['title'])
            self.assertEqual(q.get(c['id'])['tip'], c['tip'])
        effects = {v['en']:v['tip']['text'] for v in cards.values()}
        self.assertEqual(effects['Argon Plating'], '护甲提高 100%。')
        self.assertEqual(effects['Auxiliary Power'], '最大能量提高 100%。')
        self.assertIn('切割伤害提高 150%', effects['Astral Slash'])
        self.assertIn('10 秒', effects['Anabolic Pollination'])
        self.assertIn('15 秒', effects['Anabolic Pollination'])
        self.assertIn('上限增加 2 只，达到 5 只', effects["Desiccation's Curse"])
        self.assertIn('乘以 1.4', effects['Volatile Parasite'])
        for name in ['Bore', 'Auger Strike', 'Breach Loader', 'Piercing Caliber']:
            self.assertTrue(effects[name].startswith('穿刺伤害提高 180%'))
            self.assertIn('上限增加 1 层', effects[name])
        for name in ('Shred', 'Serration', 'Primed Heavy Trauma'):
            self.assertNotIn(name, effects)

    @unittest.skipUnless(all(os.getenv(k)=='1' for k in ('MODULES','FULL','PASSAGES','ARCHIVE')), 'local evidence')
    def test_locked_data(self):
        from atlas import paired
        levels = {k: (x['levelStats'], y['levelStats']) for k, x, y in paired('ExportUpgrades') if k in RANKS}
        self.assertEqual(set(levels), set(RANKS))
        self.assertEqual(sum(len(reviewed_ranks(k, *v)) for k, v in levels.items()), 30)
        for key, (en, zh) in levels.items():
            with self.assertRaises(ValueError):
                reviewed_ranks(key, en, list(reversed(zh)))
        report = inspect()
        rows = {t['name']: t for t in report['tables']}
        self.assertEqual(len(rows), 1583)
        self.assertEqual(report['totals']['fields'], 10719)
        self.assertEqual(rows['Argon Plating']['differences'][-1]['percent'], ['+90%', '+100%', '+100%'])
        self.assertEqual(rows['Rubedo-Lined Barrel']['differences'][-1]['percent'], ['+99.96%', '+100%', '+100%'])
        self.assertEqual(rows['Nebula Bore']['differences'][-1]['percent'], ['+90%', '+150%', '+150%'])
        self.assertEqual(rows['Serration']['rows'], 11)
        self.assertEqual(rows['Flawed Serration']['rows'], 4)
        self.assertNotEqual(rows['Serration']['game'], rows['Flawed Serration']['game'])
        self.assertEqual(rows['Stand Ground']['status'], 'rank-count')
        self.assertIn('metadataDifference', rows['Point Strike'])
