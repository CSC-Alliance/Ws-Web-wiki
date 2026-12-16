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

    def test_export_labels_and_hyphenated_units(self):
        for en, zh in [('Music from the 1990s', '1990 年代的音乐'), ('10x Forma', '10 个 Forma'),
                       ('100s of status effects', '数以 100 计的异常状态'), ('MP3s', 'MP3 文件')]:
            self.assertIsNone(compare(en, zh))
        for en, good, bad in (
            ('Status Duration +90%, Status Chance +40%', '触发时间 +90%，触发几率 +40%',
             '触发时间 +40%，触发几率 +90%'),
            ('+5% attack speed, but -1s combo duration', '攻击速度 +5%，连击持续时间 -1 秒',
             '攻击速度 +5%，技能持续时间 -1 秒'),
            ('A pool with an 8-meter radius, lasting for 10 seconds', '形成半径 8 米的水洼，持续 10 秒',
             '形成半径 10 米的水洼，持续 8 秒'),
            ('A 2-minute cooldown, 10-meter radius', '冷却 2 分钟，半径 10 米', '冷却 2 秒，半径 10 米'),
            ('A 10-second cooldown', '冷却 10 秒', '冷却 10 分钟'),
            ('+10s Combo Duration', '连击持续时间 +10 秒', '连击持续时间 +10'),
            ('An excavator needs 100 seconds to finish the task.', '挖掘机需要 100 秒。', '挖掘机需要 100 分钟。'),
            ('Grants a 2x multiplier to Ability Strength and Ability Range.',
             '技能强度和技能范围变为 2 倍。', '技能强度和技能范围提高 2 秒。'),
            ('Use only below 20% oxygen, as they have less armor.',
             '由于它们的护甲较少，氧气低于 20% 时才使用。', '氧气不足时使用，它们的护甲低于 20%。'),
        ):
            with self.subTest(source=en):
                self.assertIsNone(compare(en, good))
                self.assertTrue(compare(en, bad))

    def test_per_rank_maximum(self):
        en = 'Increases base damage by 15% per rank, at a maximum of 165% at rank 10.'
        self.assertIsNone(compare(en, '基础伤害每级提高 15%，最高加成为 165%，在 10 级时达到。'))
        issue = compare(en, '基础伤害每级提高 165%，最高加成为 15%，在 10 级时达到。')
        self.assertEqual(issue.details[0], ('基础伤害 · 每级', '15%', '165%'))
        self.assertTrue(compare(en, '每级提高 15% 暴击伤害，10 级时最高 165%。'))

    def test_recoil_zoom_and_penetration(self):
        en = ('Stabilizer is a rifle mod that reduces the recoil produced from firing a weapon '
              'by 15% per rank for a maximum of 60% at Rank 3.')
        good = '「稳定」是步枪 Mod，每级降低 15% 武器后坐力，3 级时最高降低 60%。'
        self.assertIsNone(compare(en, good))
        self.assertTrue(compare(en, good.replace('降低', '提高')))
        self.assertTrue(compare(en, good.replace('后坐力', '变焦')))
        self.assertTrue(compare(en, good.replace('最高降低', '最高提高')))
        self.assertTrue(compare(en, good.replace('15%', '60%').replace('最高降低 60%', '最高降低 15%')))
        en = ('Seeking Force is a mod that increases punch through of a shotgun starting at 0.4 meters, '
              'with a maximum of 2.1 meters at rank 5.')
        good = '「穿透力」是霰弹枪 Mod，初始增加 0.4 米穿透，5 级时最高增加 2.1 米。'
        self.assertIsNone(compare(en, good))
        for bad in [good.replace('米穿透', '米射程'), good.replace('米', '秒'), good.replace('增加', '减少'),
                    '「穿透力」初始增加 2.1 米穿透，5 级时最高增加 0.4 米。']:
            self.assertTrue(compare(en, bad))

    def test_rotation_order_and_units(self):
        for source, good, wrong in (
            ('Rotation A: 5, 10 minutes; 25, 30 minutes; etc.',
             'A 轮在任务计时达到 5、10、25、30 分钟时结算，依此类推。', '5、25、10、30'),
            ('Rotation C: 4th; 8th; 12th; etc.',
             'C 轮对应第 4、8、12 次成功挖掘，依此类推。', '8、4、12'),
            ('Rotation B: 6 squads; 14 squads; etc.',
             'B 轮在累计撤离 6、14 支小队时结算，依此类推。', '14、6'),
        ):
            with self.subTest(source=source):
                self.assertIsNone(compare(source, good))
                self.assertTrue(compare(source, 'X' + good[1:]))
                self.assertTrue(compare(source, good.replace('分钟', '秒').replace('次', '秒').replace('支小队', '人')))
                self.assertEqual(compare(source, good.replace('、'.join(sorted(wrong.split('、'), key=int)), wrong)).code, 'mismatch')
        self.assertIsNone(compare('Rotation A: 1st, 2nd; 5th, 6th; 9th, 10th; etc.',
                                  'A 轮对应第 1、2 次，第 5、6 次，第 9、10 次，依此类推。'))

    def test_caller_terms(self):
        self.db.execute('create table terms(id, en, zh)')
        self.db.execute("insert into terms values (1,'Affinity','经验值')")
        en = 'Affinity +10% and damage +30%.'
        self.assertFalse(check_translation(self.db, en, '经验值 +10%，伤害 +30%。', [1]))
        self.assertTrue(check_translation(self.db, en, '经验值 +30%，伤害 +10%。', [1]))
