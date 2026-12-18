import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'examples')]
from mod_notes import export_tip, tip, RANKS, reviewed_ranks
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
        direct = data('mod-effects.json')
        self.assertFalse(set(direct) & set(notes))
        self.assertEqual(set(cards), set(notes) | set(direct))
        self.assertEqual(len(cards), 202)
        self.assertEqual(len(direct), 151)
        self.assertEqual(sum(rule[4] == 0 for rule in direct.values()), 21)
        for game, c in cards.items():
            if game in direct:
                en, zh, _, owner, rank, text, _ = direct[game]
                self.assertEqual(c['tip']['text'], text)
                self.assertEqual(c['tip']['url'], data('sources.lock.json')['ExportUpgrades_en.json']['url'])
                self.assertIn('满级效果' if rank else '固定效果', c['tip']['title'])
            else:
                en, zh, owner, rank, kind = notes[game]
            self.assertEqual([c['en'], c['zh'], c['attributes']['maxRank']], [en, zh, rank])
            for query in (game, en, zh):
                self.assertIn(c['id'], q.resolve(query)['ids'])
            self.assertIn(owner, c['tip']['title'])
            self.assertEqual(q.get(c['id'])['tip'], c['tip'])
        for key, text in [('ebd3b58ef19fc15c', '入侵时间延长 8 秒。'), ('c1c711c931df85e9', '入侵时间延长 2 秒。'),
                          ('93b356fb834087c2', '伤害提高 40%。'), ('499d87003237c5d9', '伤害提高 90%。'),
                          ('826d5b73d6e93641', '护盾恢复速度提高 40%。'),
                          ('389a856b3080cbc7', '护盾恢复速度提高 90%，恢复延迟缩短 45%。'),
                          ('def68696f4582483', '多重射击提高 200%，伤害降低 66%。')]:
            self.assertEqual(q.get(key)['tip']['text'], text)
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

    def test_timing_and_chance_require_their_own_ids(self):
        q = Query(ROOT)
        expected = {
            'bd1730352d5a3fe9': '连击持续时间延长 10 秒，触发几率提高 40%。',
            '10dd75f822a4b992': '暴击伤害提高 60%，触发几率提高 80%。',
            '93616c78ab0583e2': '连击持续时间延长 6 秒。',
            '960e6733e94736f0': '连击持续时间延长 12 秒。',
            '081a9d55a25d294f': '触发时间延长 90%。',
            '40decf5e7ae3f9ce': '触发几率提高 4%。',
            '26c341f8f3cd6d6c': '触发几率提高 90%。',
        }
        for key, text in expected.items():
            self.assertEqual(q.get(key)['tip']['text'], text)
        self.assertEqual(q.resolve('准确射手')['status'], 'choose')
        self.assertEqual(q.resolve('Drifting Contact')['ids'], ['bd1730352d5a3fe9'])

    @unittest.skipUnless(all(os.getenv(k)=='1' for k in ('MODULES','FULL','PASSAGES','ARCHIVE')), 'local evidence')
    def test_locked_data(self):
        from atlas import paired
        levels = {k: (x['levelStats'], y['levelStats']) for k, x, y in paired('ExportUpgrades') if k in RANKS}
        self.assertEqual(set(levels), set(RANKS))
        self.assertEqual(sum(len(reviewed_ranks(k, *v)) for k, v in levels.items()), 42)
        martial = '/Lotus/Upgrades/Mods/PvPMods/Melee/MeleeAutoTargetBonus'
        self.assertEqual(reviewed_ranks(martial, *levels[martial]), [
            '+5% 攻击速度 · -12.5% 能量恢复率',
            '+10% 攻击速度 · -25% 能量恢复率',
            '+15% 攻击速度 · -37.5% 能量恢复率',
            '+20% 攻击速度 · -50% 能量恢复率'])
        biting = '/Lotus/Powersuits/Frost/FrostPassiveAugmentCard'
        self.assertEqual(reviewed_ranks(biting, *levels[biting]), [
            f'被动强化：Frost 攻击被冻住的敌人时获得 +{v}% 暴击几率和 +{v}% 暴击伤害。'
            for v in (130, 150, 175, 200)])
        for key, (en, zh) in levels.items():
            with self.assertRaises(ValueError):
                reviewed_ranks(key, en, list(reversed(zh)))
        direct = data('mod-effects.json')
        checked = set()
        for k, en, zh in paired('ExportUpgrades'):
            if k not in direct:
                continue
            rule = direct[k]
            self.assertEqual(export_tip(k, rule, en, zh)['text'], rule[5])
            checked.add(k)
            with self.assertRaises(ValueError):
                export_tip(k, [*rule[:5], rule[5] + '0', rule[6]], en, zh)
            with self.assertRaises(ValueError):
                export_tip(k, rule, en, dict(zh, compatName='其他'))
            if k.endswith('MarelokMultishot'):
                with self.assertRaises(ValueError):
                    export_tip(k, [*rule[:5], '多重射击提高 66%，伤害降低 200%。', rule[6]], en, zh)
                with self.assertRaises(ValueError):
                    export_tip(k, rule, en, dict(zh, levelStats=[dict(stats=['+200% 伤害', '-66% 多重射击'])]))
        self.assertEqual(checked, set(direct))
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
