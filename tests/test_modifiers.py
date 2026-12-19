import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from desk import change, ModifierError, SCHEMA
from editor import check_translation
from modifiers import compare


class ModifierTests(unittest.TestCase):
    def test_delay_and_radius_are_bound_independently(self):
        source='Orbital Strike hits after a ~2s delay and has a 7m radius.'
        good='轨道轰炸在约 2 秒延迟后命中，作用半径为 7 米。'
        self.assertIsNone(compare(source,good))
        for bad in ['轨道轰炸在约 7 秒延迟后命中，作用半径为 2 米。',
                    '轨道轰炸在约 2 米延迟后命中，作用半径为 7 秒。',
                    '轨道轰炸在约 2 秒后命中，作用范围为 7 米。']:
            self.assertIsNotNone(compare(source,bad))
        repeat='There is a 1.5 second delay before the same enemy can generate additional Motes.'
        self.assertIsNone(compare(repeat,'同一名敌人再次产生虚空微粒，至少要间隔 1.5 秒。'))
        self.assertIsNotNone(compare(repeat,'同一名敌人再次产生虚空微粒，至少要间隔 5.1 秒。'))

    def test_distinct_acquisition_sources_keep_count_binding(self):
        source='Adramalium can be acquired from two different sources:'
        for text in ['两种不同来源','两种来源','2 种不同的途径']:
            self.assertIsNone(compare(source,'阿德拉玛金属可通过'+text+'获得：'))
        for text in ['三种不同来源','2 个部件','一种来源']:
            self.assertIsNotNone(compare(source,'阿德拉玛金属可通过'+text+'获得：'))

    def test_historical_shield_cast_example_preserves_each_transition(self):
        source = ('For example, with an ability that removes 50% shields, the first cast '
                  'will bring shields down from 100% to 50%, and the second cast will '
                  'bring the 50% down to 25%.')
        good = '例如，某个技能会削减 50% 的护盾；第一次施放将护盾从 100% 降至 50%，第二次施放则将剩余的 50% 降至 25%。'
        bad = '例如，某个技能会削减 50% 的护盾；第二次施放将护盾从 100% 降至 50%，第一次施放则将剩余的 50% 降至 25%。'
        self.assertIsNone(compare(source, good))
        swapped = compare(source, bad)
        self.assertEqual(swapped.code, 'mismatch')
        self.assertEqual(swapped.details[0][0], '施放次序与护盾数值')
        self.assertEqual(compare(source, good.replace('25%', '50%')).code, 'mismatch')
        self.db.execute("insert into jobs values ('shield-casts', 0, ?, 1, 'number')", (source,))
        self.db.commit()
        body = dict(status='approved', reason='核对护盾削减次序', checked=True,
                    rows=[dict(stamp='shield-casts', seq=0)])
        with self.assertRaises(ModifierError):
            change(self.db, dict(body, edit=bad))
        self.assertEqual(self.db.execute("select count(*) from history where stamp='shield-casts'").fetchone()[0], 0)
        self.assertEqual(change(self.db, dict(body, edit=good)), {'saved': 1})

    def test_written_numbers_share_the_same_review_guard(self):
        from translate import audit
        from desk import classify
        from revise import recover
        from editor import check_translation

        examples = [
            ('Collect ten reactants.', '收集十个反应物。', '收集十一份反应物。'),
            ('Collect 10 reactants.', '收集十个反应物。', '收集九个反应物。'),
            ('Choose two of five adapters.', '从五种灵化之源中选两种。', '从五种灵化之源中选三种。'),
        ]
        for source, valid, invalid in examples:
            with self.subTest(source=source):
                self.assertIsNone(compare(source, valid))
                self.assertEqual(check_translation(self.db, source, valid, []), [])
                self.assertTrue(compare(source, invalid))
                self.assertTrue(check_translation(self.db, source, invalid, []))
                self.assertNotIn('number', audit(source, valid, []))
                self.assertIn('number', audit(source, invalid, []))
                self.assertNotIn('number', classify(source, valid, 'unchecked'))
                self.assertIn('number', classify(source, invalid, 'unchecked'))
                self.assertEqual(recover(valid, [], source), valid)
                self.assertIsNone(recover(invalid, [], source))

    def test_bilingual_quantities(self):
        source = 'Let enemies take one or two towers and collect the ten reactants.'
        for valid in ['占领一两座塔，收集 10 个反应物。', '收集十个反应物，允许敌人占领 1 座或 2 座塔。']:
            self.assertIsNone(compare(source, valid))
        for invalid in ['占领十座塔，收集一两个反应物。', '占领两座塔，收集十个反应物。',
                        '占领一两座塔，收集九个反应物。', '占领一两座塔。', '占领一至两座塔，收集十个反应物。']:
            self.assertIsNotNone(compare(source, invalid))
        for en, valid, invalid in [
                ('Collect ten reactants.', '收集十个反应物。', '收集十一份反应物。'),
                ('Collect 10 Reactant.', '收集十个反应物。', '收集九个反应物。'),
                ('Defend four conduits.', '守住四条导管。', '守住三条导管。'),
                ('Destroy three Orphix.', '摧毁三台奥菲斯。', '摧毁四台奥菲斯。'),
                ('Wait twenty-five seconds.', '等待二十五秒。', '等待二十五分钟。'),
                ('Two waves in five minutes.', '五分钟内两波。', '两分钟内五波。'),
                ('Collect ten crystals.', '收集10个水晶。', '收集九个水晶。'),
                ('Three common drops, two uncommon drops and one rare drop.',
                 '三个常见奖励、两个罕见奖励和一个稀有奖励。', '两个常见奖励、三个罕见奖励和一个稀有奖励。'),
                ('Select two of five adapters.', '从五种灵化之源中选两种。', '从五种灵化之源中选三种。'),
                ('There are twenty-eight points.', '共有二十八点。', '共有二十八个地点。'),
                ('Capturing all four points generates approximately 1 capture point every 2 seconds.',
                 '同时占领全部四个据点时，大约每 2 秒获得 1 点占领进度。',
                 '同时占领全部三个据点时，大约每 2 秒获得 1 点占领进度。'),
                ('Rank 2: 50 Kills (+25 per additional squad member, 125 max)',
                 '第 2 档需要击杀 50 名敌人。小队每多一人，击杀要求 +25 名，最多需要击杀 125 名。',
                 '第 2 档需要击杀 40 名敌人。小队每多一人，击杀要求 +25 名，最多需要击杀 125 名。'),
                ('Combine three Amber Archon Shards.', '融合三颗普通琥珀执刑官源力石。', '融合三颗普通深红执刑官源力石。'),
                ('Six Vanguards fighting you in groups of: one, two, one, two; and then all six Vanguards.',
                 '六名先锋依次出场一名、两名、一名、两名，最后六名先锋出战。',
                 '六名先锋依次出场两名、一名、一名、两名，最后六名先锋出战。'),
                ('Gain ten percent damage.', '获得10%伤害。', '获得百分之九伤害。')]:
            with self.subTest(en=en):
                self.assertIsNone(compare(en, valid))
                self.assertIsNotNone(compare(en, invalid))
        self.assertIsNone(compare('Zariman Ten Zero missions.', '扎里曼号任务。'))
        self.assertIsNone(compare('Gain 10% damage.', '获得百分之十伤害。'))
        self.assertIsNone(compare('Capture a tower for 3 minutes.', '占领一座塔 3 分钟。'))

    def test_enemy_shield_recovery_delay_keeps_object_limit_and_dependency(self):
        source='Enemy shields take a maximum of 3 seconds to begin regenerating, depending on depleted amount.'
        good='敌人护盾最多需要 3 秒开始恢复，具体取决于护盾的损失量。'
        self.assertIsNone(compare(source,good))
        for bad in ['玩家护盾最多需要 3 秒开始恢复，具体取决于护盾的损失量。',
                    '敌人护盾最多需要 3 秒开始恢复。',
                    '敌人护盾需要 3 秒开始恢复，具体取决于护盾的损失量。',
                    '敌人护盾最多需要 4 秒开始恢复，具体取决于护盾的损失量。']:
            with self.subTest(bad=bad):
                self.assertIsNotNone(compare(source,bad))

    def test_enemy_shield_recovery_save_blocks_missing_condition(self):
        source='Enemy shields take a maximum of 3 seconds to begin regenerating, depending on depleted amount.'
        self.db.execute("insert into jobs values ('enemy-shield-delay',0,?,1,'number')",(source,))
        self.db.commit()
        body=dict(status='approved',reason='隔离回归',checked=True,rows=[dict(stamp='enemy-shield-delay',seq=0)])
        with self.assertRaises(ModifierError):
            change(self.db,dict(body,edit='敌人护盾最多需要 3 秒开始恢复。'))
        self.assertEqual(self.db.execute('select count(*) from history').fetchone()[0],0)
        good='敌人护盾最多需要 3 秒开始恢复，具体取决于护盾的损失量。'
        self.assertEqual(change(self.db,dict(body,edit=good)),{'saved':1})
        self.assertEqual(self.db.execute('select edit from history').fetchone()[0],good)

    def test_english_and_chinese_ordinal_numbers(self):
        source = 'Boosters increase by 0.25x up to 2x, occurring at the nineteenth interval.'
        for valid in [
                '加成每次增加 0.25 倍，最高为 2 倍，在第十九次间隔达到上限。',
                '加成每次增加 0.25 倍，最高为 2 倍，在第 19 次间隔达到上限。',
        ]:
            self.assertIsNone(compare(source, valid))
        for invalid in [
                '加成每次增加 0.25 倍，最高为 2 倍，在第十八次间隔达到上限。',
                '加成每次增加 0.25 倍，最高为 2 倍，在第 18 次间隔达到上限。',
                '加成每次增加 0.25 倍，最高为 2 倍，在第 19 轮达到上限。',
        ]:
            with self.subTest(invalid=invalid):
                self.assertIsNotNone(compare(source, invalid))
        self.assertIsNone(compare('Rewards are given at the fifth wave.', '奖励在第 5 波发放。'))
        self.assertIsNotNone(compare('Rewards are given at the fifth wave.', '奖励在第四波发放。'))
        stack_rule = 'Any stacks applied after the 10th will replace the oldest stack.'
        self.assertIsNone(compare(stack_rule, '\u7b2c 10 \u5c42\u4e4b\u540e\u65bd\u52a0\u7684\u65b0\u5c42\u4f1a\u66ff\u6362\u6700\u65e9\u65bd\u52a0\u7684\u4e00\u5c42\u3002'))
        self.assertIsNotNone(compare(stack_rule, '\u7b2c 9 \u5c42\u4e4b\u540e\u65bd\u52a0\u7684\u65b0\u5c42\u4f1a\u66ff\u6362\u6700\u65e9\u65bd\u52a0\u7684\u4e00\u5c42\u3002'))

    def test_tau_status_vulnerability_binds_each_quantity(self):
        source = ('It increases Status Chance received from all other status effects by 10% per stack for up to '
                  '10 stacks for 100% status chance vulnerability and lasts for 8 seconds, with each stack having '
                  'its own duration.')
        good = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高 10%；最多叠加 10 层，'
                '触发几率加成最高为 100%。每层持续 8 秒，各自独立计时。')
        chinese_numbers = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高百分之十；最多叠加十层，'
                           '触发几率加成最高为百分之一百。每层持续八秒，各自独立计时。')
        spelled_source = source.replace('10% per stack', 'ten percent per stack').replace(
            'up to 10 stacks for 100%', 'up to ten stacks for one hundred percent').replace(
                '8 seconds', 'eight seconds')
        for original, translated in ((source, good), (source, chinese_numbers), (spelled_source, good)):
            with self.subTest(source=original, target=translated):
                self.assertIsNone(compare(original, translated))

        swapped = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高 100%；最多叠加 10 层，'
                   '触发几率加成最高为 10%。每层持续 8 秒，各自独立计时。')
        self.assertEqual(compare(source, swapped).code, 'mismatch')
        self.assertEqual(compare(source, good.replace('最多叠加 10 层', '最多叠加 8 层')).code, 'numbers')
        self.assertEqual(compare(source, good.replace('每层持续 8 秒', '每层持续 10 秒')).code, 'numbers')
        unclear = good.replace('触发几率每层提高', '触发几率提高')
        self.assertEqual(compare(source, unclear).code, 'ambiguous')

        current_source = source.replace('status effects by', 'status sources by')
        current_source = current_source.replace(' stacks for 100% status chance vulnerability', ' stacks')
        current_good = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高 10%；最多叠加 10 层，'
                        '每层持续 8 秒，各自独立计时。')
        self.assertIsNone(compare(current_source, current_good))
        self.assertIsNotNone(compare(current_source, current_good.replace('每层提高 10%', '每层提高 100%')))

    def test_tau_status_vulnerability_writer_blocks_swapped_percentages(self):
        source = ('It increases Status Chance received from all other status effects by 10% per stack for up to '
                  '10 stacks for 100% status chance vulnerability and lasts for 8 seconds, with each stack having '
                  'its own duration.')
        good = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高 10%；最多叠加 10 层，'
                '触发几率加成最高为 100%。每层持续 8 秒，各自独立计时。')
        swapped = ('Tau 异常状态会使目标受到其他异常状态的触发几率每层提高 100%；最多叠加 10 层，'
                   '触发几率加成最高为 10%。每层持续 8 秒，各自独立计时。')
        self.db.execute("insert into jobs values ('tau-vulnerability', 0, ?, 1, 'number')", (source,))
        self.db.commit()
        body = dict(status='approved', reason='DE U45 数值与国际服客户端术语核对', checked=True,
                    rows=[dict(stamp='tau-vulnerability', seq=0)])
        with self.assertRaises(ModifierError) as error:
            change(self.db, dict(body, edit=swapped))
        self.assertEqual(error.exception.issue.code, 'mismatch')
        self.assertEqual(self.db.execute("select count(*) from history where stamp='tau-vulnerability'").fetchone()[0], 0)
        self.assertEqual(change(self.db, dict(body, edit=good)), {'saved': 1})
        saved = self.db.execute("select status,edit from history where stamp='tau-vulnerability'").fetchone()
        self.assertEqual(tuple(saved), ('approved', good))

    def test_ordinal_forms_and_numbered_labels(self):
        valid = [
            ('Tier 3 missions are present on Uranus.', '\u7b2c 3 \u6863\u95f4\u8c0d\u4efb\u52a1\u5206\u5e03\u5728\u5929\u738b\u661f\u3002'),
            ('Tier 1 Bounty has a chance to award a Voidplume Down.', '\u624e\u91cc\u66fc\u7684\u7b2c 1 \u6863\u8d4f\u91d1\u6709\u51e0\u7387\u5956\u52b1\u865a\u7a7a\u7ed2\u7fce\u3002'),
            ('The Steel Path also adds a 6th tier Landscape Bounty.', '\u94a2\u94c1\u4e4b\u8def\u4e5f\u4e3a\u5f00\u653e\u4e16\u754c\u8d4f\u91d1\u589e\u52a0\u4e86\u7b2c 6 \u6863\u3002'),
            ('Mastery Rank 3 is required.', '\u9700\u8981\u6bb5\u4f4d 3\u3002'),
            ('Waves 15 and 18 give Rotation A rewards.', '\u7b2c 15 \u6ce2\u548c\u7b2c 18 \u6ce2\u4f1a\u7ed3\u7b97 A \u8f6e\u5956\u52b1\u3002'),
            ('The fifth and final wave awards the item.', '\u7b2c 5 \u6ce2\u662f\u6700\u540e\u4e00\u6ce2\uff0c\u4f1a\u5956\u52b1\u8be5\u7269\u54c1\u3002'),
            ('Cannot appear before the 5th Stage.', '\u7b2c 5 \u9636\u6bb5\u4e4b\u524d\u4e0d\u4f1a\u51fa\u73b0\u3002'),
            ('Second instance of damage is dealt.', '\u4f1a\u518d\u9020\u6210\u7b2c 2 \u6b21\u4f24\u5bb3\u3002'),
            ('For example, stage 1 is A, stage 2 is B, then stage 8, 15, 22, etc. are A.', '\u4f8b\u5982\uff0c\u7b2c 1 \u9636\u6bb5\u662f A\uff0c\u7b2c 2 \u9636\u6bb5\u662f B\uff0c\u4e4b\u540e\u7b2c 8\u300115\u300122 \u7b49\u9636\u6bb5\u662f A\u3002'),
            ('There are three tiers, with rewards every 3rd wave.', '\u5171\u6709\u4e09\u4e2a\u6863\u4f4d\uff0c\u6bcf\u5b8c\u6210 3 \u6ce2\u4f1a\u7ed3\u7b97\u5956\u52b1\u3002'),
        ]
        for source, target in valid:
            with self.subTest(source=source):
                self.assertIsNone(compare(source, target))

        invalid = [
            ('The Steel Path adds a 6th tier.', '\u589e\u52a0\u7b2c 5 \u6863\u3002'),
            ('Collect two waves before extracting.', '\u6536\u96c6\u7b2c 2 \u6ce2\u540e\u64a4\u79bb\u3002'),
            ('The name originally chosen is retained.', '\u4fdd\u7559\u7b2c\u4e00\u6b21\u9009\u62e9\u7684\u540d\u5b57\u3002'),
        ]
        for source, target in invalid:
            with self.subTest(source=source):
                self.assertEqual(compare(source, target).code, 'mismatch')

    def test_historical_ordinal_patterns_and_writer_guard(self):
        valid = [
            ('Players receive the 5th and 10th award tiers.', '\\u7b2c 5 \\u9636\\u548c\\u7b2c 10 \\u9636\\u5956\\u52b1\\u3002'),
            ('Tiers 1 through 3 and Tiers 4 and 5 are available.', '\\u7b2c 1 \\u81f3 3 \\u6863\\u548c\\u7b2c 4\\u30015 \\u6863\\u5747\\u53ef\\u83b7\\u5f97\\u3002'),
            ('Tier 2, 6, 7 or 8 gives the weekly reward.', '\\u6bcf\\u5468\\u5956\\u52b1\\u53ef\\u80fd\\u6765\\u81ea\\u7b2c 2\\u30016\\u30017 \\u6216 8 \\u6863\\u3002'),
            ('Mastery Rank 11 or higher is required.', '\\u9700\\u81f3\\u5c11\\u8fbe\\u5230\\u6bb5\\u4f4d\\u81f3\\u5c11\\u4e3a 11\\u3002'),
            ('A player with a Mastery Rank of 30 or higher has abilities unlocked at rank 3.', '\\u6bb5\\u4f4d\\u8fbe\\u5230\\u6216\\u8d85\\u8fc7 30 \\u65f6\\uff0c\\u6280\\u80fd\\u7b49\\u7ea7\\u4e3a 3\\u3002'),
            ('Formula: (Mastery Rank  50) + 100; the additional 100 is from Mastery Rank 0 initial capacity.', '\\u516c\\u5f0f\\uff1a\\uff08\\u7cbe\\u901a\\u6bb5\\u4f4d \\u00d7 50\\uff09+ 100\\uff1b\\u989d\\u5916\\u7684 100 \\u6765\\u81ea\\u7cbe\\u901a\\u6bb5\\u4f4d 0 \\u7684\\u521d\\u59cb\\u5bb9\\u91cf\\u3002'),
            ('Instead of starting at wave 1 and counting up until the players extract or leave, the waves start at a predetermined number and count down to 1, after which the mission ends automatically.', '\\u8be5\\u6a21\\u5f0f\\u4ece\\u9884\\u8bbe\\u6ce2\\u6570\\u5f00\\u59cb\\u5012\\u6570\\uff0c\\u6570\\u5230 1 \\u65f6\\u4efb\\u52a1\\u81ea\\u52a8\\u7ed3\\u675f\\uff1b\\u666e\\u901a\\u9632\\u5fa1\\u5219\\u4ece\\u7b2c 1 \\u6ce2\\u5f00\\u59cb\\u9012\\u589e\\uff0c\\u76f4\\u5230\\u73a9\\u5bb6\\u64a4\\u79bb\\u6216\\u79bb\\u5f00\\u3002'),
            ('When replaying the quest, naming the newborn is skipped and Stalker will automatically speak whichever name was originally chosen.', '\\u91cd\\u73a9\\u6b64\\u4efb\\u52a1\\u65f6\\u4f1a\\u8df3\\u8fc7\\u4e3a\\u65b0\\u751f\\u513f\\u547d\\u540d\\u7684\\u6b65\\u9aa4\\uff1b\\u8ffd\\u730e\\u8005\\u4f1a\\u81ea\\u52a8\\u8bf4\\u51fa\\u6b64\\u524d\\u9009\\u5b9a\\u7684\\u540d\\u5b57\\u3002'),
        ]
        valid = [(source, target.encode('ascii').decode('unicode_escape')) for source, target in valid]
        for source, target in valid:
            with self.subTest(source=source):
                self.assertIsNone(compare(source, target))
        extra = '\\u4fdd\\u7559\\u7b2c\\u4e00\\u6b21\\u9009\\u62e9\\u7684\\u540d\\u5b57\\u3002'.encode('ascii').decode('unicode_escape')
        self.assertEqual(compare('The name originally chosen is retained.', extra).code, 'mismatch')

        source = 'The reward appears at the nineteenth interval and reaches 2x.'
        good = '\\u5956\\u52b1\\u4f1a\\u5728\\u7b2c\\u5341\\u4e5d\\u6b21\\u95f4\\u9694\\u51fa\\u73b0\\uff0c\\u4e0a\\u9650\\u4e3a 2 \\u500d\\u3002'.encode('ascii').decode('unicode_escape')
        bad = good.replace(chr(0x5341) + chr(0x4e5d), chr(0x5341) + chr(0x516b))
        self.db.execute("insert into jobs values ('ordinal', 0, ?, 1, 'number')", (source,))
        self.db.commit()
        body = dict(status='approved', reason='\\u9694\\u79bb\\u5b9e\\u4f8b\\u7684\\u5e8f\\u6570\\u6821\\u9a8c', checked=True,
                    rows=[dict(stamp='ordinal', seq=0)])
        with self.assertRaises(ModifierError) as error:
            change(self.db, dict(body, edit=bad))
        self.assertEqual(error.exception.issue.code, 'mismatch')
        self.assertEqual(self.db.execute("select count(*) from history where stamp='ordinal'").fetchone()[0], 0)
        self.assertEqual(change(self.db, dict(body, edit=good)), {'saved': 1})
        saved = self.db.execute("select status,edit from history where stamp='ordinal'").fetchone()
        self.assertEqual(tuple(saved), ('approved', good))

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

    def test_perita_rotation_cadence_stays_with_named_reward(self):
        source = ('Every 3 Orders completed awards an item from Rotation A, every 1 Order completed awards an item '
                  'from Rotation B (depending on the boss chosen), and completing the mission awards an item from Rotation C.')
        good = ('每完成 3 次遭遇战可获得一份 A 轮奖励；每完成 1 次遭遇战可获得一份 B 轮奖励'
                '（奖励内容取决于所选首领）；完成任务后可获得一份 C 轮奖励。')
        self.assertIsNone(compare(source, good))
        swapped = good.replace('3 次遭遇战可获得一份 A', '1 次遭遇战可获得一份 A')
        swapped = swapped.replace('1 次遭遇战可获得一份 B', '3 次遭遇战可获得一份 B')
        issue = compare(source, swapped)
        self.assertIsNotNone(issue)
        self.assertEqual(issue.code, 'mismatch')
        han = good.replace('3 次', '三次').replace('1 次', '一次')
        self.assertIsNone(compare(source, han))
        spelled = source.replace('Every 3 Orders', 'Every three Orders').replace('every 1 Order', 'every one Order')
        self.assertIsNone(compare(spelled, good))
        self.assertEqual(compare(source, good.replace('奖励内容取决于所选首领', '')).code, 'ambiguous')
        self.assertEqual(compare(source, good.replace('完成任务后可获得一份 C 轮奖励', '可获得一份 C 轮奖励')).code,
                         'ambiguous')
        self.assertEqual(compare(source, good.replace('获得一份 B 轮奖励', '获得 10% B 轮奖励')).code,
                         'ambiguous')

    def test_perita_rotation_swap_is_blocked_at_review_write(self):
        source = ('Every 3 Orders completed awards an item from Rotation A, every 1 Order completed awards an item '
                  'from Rotation B (depending on the boss chosen), and completing the mission awards an item from Rotation C.')
        good = ('每完成 3 次遭遇战可获得一份 A 轮奖励；每完成 1 次遭遇战可获得一份 B 轮奖励'
                '（奖励内容取决于所选首领）；完成任务后可获得一份 C 轮奖励。')
        swapped = good.replace('3 次遭遇战可获得一份 A', '1 次遭遇战可获得一份 A')
        swapped = swapped.replace('1 次遭遇战可获得一份 B', '3 次遭遇战可获得一份 B')
        self.db.execute("insert into jobs values ('perita', 0, ?, 1, 'condition')", (source,))
        self.db.commit()
        body = dict(status='approved', reason='固定 Wiki 修订与 DE 公告核对', checked=True,
                    rows=[dict(stamp='perita', seq=0)])
        with self.assertRaises(ModifierError) as error:
            change(self.db, dict(body, edit=swapped))
        self.assertEqual(error.exception.issue.code, 'mismatch')
        self.assertEqual(self.db.execute("select count(*) from history where stamp='perita'").fetchone()[0], 0)
        self.assertEqual(change(self.db, dict(body, edit=good)), {'saved': 1})
        row = self.db.execute("select status,edit from history where stamp='perita'").fetchone()
        self.assertEqual(tuple(row), ('approved', good))

    def test_caller_terms(self):
        self.db.execute('create table terms(id, en, zh)')
        self.db.execute("insert into terms values (1,'Affinity','经验值')")
        en = 'Affinity +10% and damage +30%.'
        self.assertFalse(check_translation(self.db, en, '经验值 +10%，伤害 +30%。', [1]))
        self.assertTrue(check_translation(self.db, en, '经验值 +30%，伤害 +10%。', [1]))
