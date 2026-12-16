import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from desk import change, ModifierError, SCHEMA
from editor import check_translation
from modifiers import compare


class ModifierTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA + """
            create table jobs(stamp text, seq integer, en text, places int, flags text);
            create table context(id int, rev int, part int, line int);
        """)
        self.en = 'Weapons receive 100% Ammo Efficiency and have their damage increased by 25%.'
        self.db.execute("insert into jobs values ('a', 0, ?, 1, 'unit')", (self.en,))
        self.db.commit()
        self.body = dict(status='approved', reason='人工校对示例', checked=True,
                         rows=[dict(stamp='a', seq=0)], edit='弹药效率 25%，伤害提高 100%。')

    def test_real_pairing_and_reorder(self):
        for good in ['获得 100% 弹药效率，伤害提高 25%。', '伤害提高２５％，弹药效率为１００％。',
                     '伤害提高 25% 并获得 100% 弹药效率']:
            with self.subTest(good=good):
                self.assertIsNone(compare(self.en, good))
                self.assertFalse(check_translation(self.db, self.en, good, []))
        bad = self.body['edit']
        self.assertIn('attribute/value mismatch', check_translation(self.db, self.en, bad, []))
        self.assertEqual(compare(self.en, bad).details, (('弹药效率','100%','25%'),('伤害','25%','100%')))

    def test_desk_uses_stored_source_and_rolls_back(self):
        with self.assertRaises(ModifierError) as error:
            change(self.db, dict(self.body, en='Ammo efficiency 25%, damage 100%.', checked=True))
        self.assertEqual(error.exception.issue.code, 'mismatch')
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.db.execute('select count(*) from history').fetchone()[0], 0)
        self.assertEqual(change(self.db, dict(self.body, edit='伤害提升 25%，弹药效率 100%。')), {'saved': 1})

    def test_ambiguous_pairs_are_reviewable(self):
        for bad in ['弹药效率与伤害分别为 25%、100%', '弹药效率 100%，弹药效率 25%',
                    '弹药效率 100%，提高 25%', '效率 100%，伤害 25%', '弹药效率 100%，护甲 25%']:
            with self.subTest(bad=bad), self.assertRaises(ModifierError):
                change(self.db, dict(self.body, edit=bad))
        self.assertEqual(change(self.db, dict(self.body, status='hold')), {'saved': 1})

    def test_units_signs_directions_and_overlapping_names(self):
        examples = [
            ('Duration 10s and range 25m', '范围 25 米，持续时间 10 秒', '持续时间 10 米，范围 25 秒'),
            ('Damage +50% for 10s and fire rate +20%', '射速 +20%，伤害 +50%，持续 10 秒', '射速 +50%，伤害 +20%，持续 10 秒'),
            ('Health 500, Armor 100', '护甲 100，生命值 500', '护甲 500，生命值 100'),
            ('Critical Damage +20%, damage -15%', '伤害 −15%，暴击伤害 +20%', '暴击伤害 -15%，伤害 +20%'),
            ('Damage 5.5% and Critical Chance 2.5%', '暴击几率 2.5%，伤害 5.5%', '暴击率 5.5%，伤害 2.5%'),
            ('Status Chance varies from 2% to 25%.', '触发几率为 2% 至 25%。', '触发几率为 25% 至 2%。'),
            (self.en, '弹药效率 100%，伤害增加 25%', '弹药效率 100%，伤害减少 25%'),
            (self.en, '弹药效率 100%，伤害增加 25%', '弹药效率 100%，伤害增加 25'),
            ('A +15%, B +30%', 'B +30%，A +15%', 'B +15%，A +30%'),
            ('Ability Strength 150%, Casting Speed 40%, Armor 300',
             '护甲 300，技能强度 150%，施放速度 40%', '护甲 300，技能强度 40%，施放速度 150%'),
        ]
        for en, good, bad in examples:
            with self.subTest(en=en):
                self.assertIsNone(compare(en, good))
                self.assertIsNotNone(compare(en, bad))
        self.assertTrue(compare('Damage +50% for 10s and fire rate +20%', '伤害 +50%，射速 +20%，持续 10 秒'))
        self.assertTrue(compare('Status Chance 20%', '暴击几率 20%'))

    def test_unbound_percentage_and_narrative_dates(self):
        self.assertEqual(compare('First 10%, second 20%', '先 20%，后 10%').code, 'ambiguous')
        self.assertIsNone(compare('Update 45.0.3 on December 15, 2026', '2026 年十二月 15 日更新 45.0.3'))

    def test_per_rank_maximum(self):
        en = 'Increases base damage by 15% per rank, at a maximum of 165% at rank 10.'
        self.assertIsNone(compare(en, '基础伤害每级提高 15%，最高加成为 165%，在 10 级时达到。'))
        issue = compare(en, '基础伤害每级提高 165%，最高加成为 15%，在 10 级时达到。')
        self.assertEqual(issue.details[0], ('基础伤害 · 每级', '15%', '165%'))
        self.assertTrue(compare(en, '每级提高 15% 暴击伤害，10 级时最高 165%。'))

    def test_caller_terms(self):
        self.db.execute('create table terms(id, en, zh)')
        self.db.execute("insert into terms values (1,'Affinity','经验值')")
        en = 'Affinity +10% and damage +30%.'
        self.assertFalse(check_translation(self.db, en, '经验值 +10%，伤害 +30%。', [1]))
        self.assertTrue(check_translation(self.db, en, '经验值 +30%，伤害 +10%。', [1]))
