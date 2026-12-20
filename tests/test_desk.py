import io
import sqlite3
import sys
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from examples.unified import Query
from desk import change, classify, pattern, SCHEMA, ModifierError
import desk
from dump import records
from revise import mask,recover,valid_candidate
from concordance import risk,suggest


class DeskTests(unittest.TestCase):
    def test_typed(self):
        api=Query(Path(__file__).resolve().parents[1])
        results=api.lookup(['膛线','Yareli 主蓝图 道场','护送车队 C 轮','wiki:Disruption','膛线'])['results']
        self.assertEqual(results[0],results[-1])
        self.assertEqual(len(results[0]['options']),3)
        self.assertEqual(results[1]['status'],'conflict')
        self.assertEqual(results[2]['options'][0]['id'],'convoy')
        self.assertEqual(results[3]['options'][0]['id'],'wiki:1421156')
        self.assertEqual(api.lookup(['作乱'],'任务')['results'][0]['status'],'match')
        for bad in ([],['  '],['a']*101,'Tau'):
            with self.assertRaises(ValueError):
                api.lookup(bad)

    def test_grammar(self):
        self.assertEqual(classify('de:es:fr:hu:it:','假文','unchecked'),'markup')
        self.assertIn('condition',classify('Only 5 shots','5','unchecked'))
        en='Once all ammunition is expended, the Gorgon reverts to its normal form.'
        self.assertIn('蛇发女妖',pattern(en,{'Gorgon':'蛇发女妖'}))
        self.assertFalse(pattern(en+' Except on Tuesdays.',{'Gorgon':'蛇发女妖'}))
        self.assertFalse(pattern(en,{}))

    def test_mask(self):
        en='Orb Vallis and Orokin Catalyst at 15%'
        masked,labels=mask(en)
        self.assertEqual(labels,['奥布山谷','奥罗金催化剂'])
        self.assertIn('ZXQ831711QXZ',masked)
        self.assertIn('ZXQ831712QXZ',masked)
        self.assertIsNone(recover('在 ZXQ831711QXZ 只有 15%',labels,en))
        self.assertIsNone(recover('在 ZXQ831711QXZ 和 ZXQ831712QXZ 只有 5%',labels,en))
        self.assertIn('奥布山谷',recover('在 ZXQ831711QXZ 和 ZXQ831712QXZ 只有 15%',labels,en))
        self.assertIsNone(recover('ZXQ831711QXZ号中发射箭矢', ['Tauron 打击'], 'The Tauron Strike fires arrows.'))

    def test_warframe_acquisition_terms(self):
        en=('The Clan Dojo research uses the Foundry; purchase this Warframe\'s main blueprint '
            'from the Market for Credits. Assassination missions and Quests require a Warframe storage slot.')
        masked,labels=mask(en)
        self.assertEqual(labels,[
            '氏族道场研究','铸造厂','战甲','主蓝图','商店','现金','刺杀任务','系列任务','战甲槽位',
        ])
        recovered=recover('术语对照：'+masked,labels,en)
        self.assertTrue(recovered.startswith('术语对照：'))
        for i,word in enumerate(labels,1):
            self.assertIn(word,recovered)
            self.assertNotIn('ZXQ'+str(831710+i)+'QXZ',recovered)

    def test_tau_client_terms(self):
        en=('The Old Peace arrived with Tau. Sentients remain a protected term; Dark Refractory is the older mode. '
            'Mag Prime and Caliban Prime remain official names. Tauron Strike and Tauron Strikes keep their official term, '
            'as do Tauron strike and Tauron strikes. TAURON STRIKES is an uppercase section heading. '
            'Thara Tauron Strike, Nidri Tauron Strike, Lorak Tauron Strike, '
            'Vexoric Tauron Strike, and Cogron Tauron Strike use the official school names. '
            'TAURON STRIKE CHARGE RATE and FOCUS SCHOOL use official terms. '
            'Thara Tauron Strike Charge is generated during use. '
            "Archimedean Yonta and Yonta are on the Zariman Ten Zero's Xenoflora route.")
        masked,labels=mask(en)
        self.assertEqual(labels[-4:],['哲士扬塔','扬塔','扎里曼号的','异星花'])
        self.assertEqual(labels,[
            '旧日和平','Tau','Sentients','深溯池','Mag Prime','Caliban Prime',
            'Tauron 打击','Tauron 打击','Tauron 打击','Tauron 打击',
            'Tauron 打击','狂勇 Tauron 打击','义决 Tauron 打击','落书 Tauron 打击','断命 Tauron 打击','克戎 Tauron 打击',
            'Tauron 打击充能速率','专精学派','狂勇 Tauron 打击充能',
            '哲士扬塔','扬塔','扎里曼号的','异星花',
        ])
        recovered=recover('术语：'+masked,labels,en)
        for term in ('旧日和平','Tau','Sentients','深溯池','Mag Prime','Caliban Prime'):
            self.assertIn(term,recovered)
        self.assertEqual(recovered.count('Tauron 打击'),12)
        for term,expected in (('狂勇',2),('义决',1),('落书',1),('断命',1),('克戎',1)):
            self.assertEqual(recovered.count(term+' Tauron 打击'),expected)
        self.assertEqual(recovered.count('狂勇 Tauron 打击充能'),1)
        self.assertNotIn('ZXQ831',recovered)
        self.assertIn('哲士扬塔',recovered)
        self.assertIn('扬塔',recovered)
        self.assertIn('扎里曼号的',recovered)
        self.assertIn('异星花',recovered)

    def test_tau_system_official_export_term(self):
        en='Tau System; Tau; Tau Systems.'
        masked,labels=mask(en)
        self.assertEqual(labels,['Tau 星系','Tau','Tau Systems'])
        candidate='前往 ZXQ831711QXZ；ZXQ831712QXZ 原文保留；ZXQ831713QXZ 暂保留英文。'
        recovered=recover(candidate,labels,en)
        self.assertIn('Tau 星系',recovered)
        self.assertIn('Tau 原文保留',recovered)
        self.assertIn('Tau Systems',recovered)
        plural,plural_labels=mask('Tau Systems')
        self.assertEqual(plural_labels,['Tau Systems'])

    def test_official_scanner_terms_keep_codex_concept_and_item_distinct(self):
        en='Codex Scanner, Synthesis Scanner, and Data-Parse Widget are listed in the Codex.'
        masked,labels=mask(en)
        self.assertEqual(labels,['扫描器','结合扫描器','数据解析改造器','资料库'])
        recovered=recover(masked,labels,en)
        self.assertTrue(all(term in recovered for term in labels))
        self.assertEqual([recovered.index(term) for term in labels],
                         sorted(recovered.index(term) for term in labels))
        self.assertNotIn('Codex',masked)

    def test_tau_resource_terms(self):
        en=('Lyroic Bridge and Ren Hypercore, plus Ascaris Prime, unlock each Tektolyst Artifact. '
            '5 Tektolyst Artifacts and 5,005,000 Focus Points are required.')
        masked,labels=mask(en)
        self.assertEqual(labels,[
            '抒情桥','人格超核','蛔虫 Prime','工匠使文物','工匠使文物','专精点数',
        ])
        candidate=('ZXQ831711QXZ和ZXQ831712QXZ，以及ZXQ831713QXZ，可解锁ZXQ831714QXZ。'
                   '需要5个ZXQ831715QXZ和5,005,000 ZXQ831716QXZ。')
        recovered=recover(candidate,labels,en)
        self.assertIn('抒情桥和人格超核',recovered)
        self.assertIn('蛔虫 Prime',recovered)
        self.assertIn('5个工匠使文物',recovered)
        self.assertIn('5,005,000 专精点数',recovered)
        self.assertNotIn('ZXQ831',recovered)
        self.assertIsNone(recover(candidate+' XZ',labels,en))
        self.assertIsNone(recover(candidate+'QXZ',labels,en))

    def test_tau_combat_terms(self):
        en=("Madurai Tauron Strike, Naramon Tauron Strike, Unairu Tauron Strike, "
            "Vazarin's Tauron Strike, and Zenurik Tauron Strike. Arcane Enhancements "
            "for Focus Nodes increase Ammo Efficiency and Status Chance on Warframe "
            "weapons and Amps used by the Operator in the Void. Focus Convergence Orbs "
            "charge the Tauron Strike meter; Tauron Strike Initial Charge is separate. "
            "Hunhullus, Dactolyst, "
            "Prime Vanguards, and Commandeered Primes appear in mission.")
        masked,labels=mask(en)
        expected=[
            '狂勇 Tauron 打击','断命 Tauron 打击','克戎 Tauron 打击',
            '义决 Tauron 打击','落书 Tauron 打击','赋能','专精学派节点',
            '弹药效率','触发几率','战甲武器','增幅器','指挥官','虚空',
            '专精球','Tauron 打击充能计量表','Tauron 打击初始充能',
            '英魂统使','指节使','Prime 先锋','被控制的 Prime 战甲',
        ]
        self.assertEqual(labels,expected)
        candidate='、'.join('ZXQ'+str(831710+i)+'QXZ' for i in range(1,len(labels)+1))
        recovered=recover(candidate,labels,en)
        self.assertEqual(recovered,'、'.join(expected))

    def test_perita_tauron_acquisition_terms(self):
        en=('In The Perita Rebellion, Commandeered Primes (excluding the Vanguard) '
            'have a chance to drop Tektolyst Mods.')
        _,labels=mask(en)
        expected=['佩里塔叛乱','被控制的 Prime 战甲','先锋','有几率掉落','工匠使 Mod']
        self.assertEqual(labels,expected)
        candidate='ZXQ831711QXZ，ZXQ831712QXZ（不包括ZXQ831713QXZ）ZXQ831714QXZ ZXQ831715QXZ。'
        self.assertEqual(recover(candidate,labels,en),
                         '佩里塔叛乱，被控制的 Prime 战甲（不包括先锋）有几率掉落 工匠使 Mod。')

    def test_perita_exact_conditions(self):
        source='Commandeered Primes (excluding the Vanguard) have a chance to drop a Tektolyst Mod.'
        self.assertEqual(pattern(source,{}),'被控制的 Prime 战甲（先锋除外）有几率掉落工匠使 Mod。')
        for altered in (source.replace('excluding','including'),source.replace('have a chance to','always')):
            self.assertEqual(pattern(altered,{}),'')
        arena='If entering the arena with a fully charged Tauron Strike, it will not charge over time after use.'
        self.assertIn('施放后就不会',pattern(arena,{}))
        self.assertEqual(pattern(arena.replace('not ',''),{}),'')

    def test_high_impact_negative_condition_guards(self):
        cases=(
            ('Spectral Serration increases primary weapon damage (excluding shotguns).',
             '幽灵 膛线提高主要武器伤害。','幽灵 膛线提高主要武器伤害，霰弹枪除外。'),
            ('This effect does not apply to the ability that granted the buff.',
             '该效果通常会在施放其他技能时生效。',
             '该效果不作用于触发该增益的技能。'),
            ('Extra damage is not inheritable.',
             '额外伤害会继承。','额外伤害无法继承。'),
            ('It affects hitbox radius, not dashing distance.',
             '提高命中判定范围。','提高命中判定范围，不影响虚空弹射距离。'),
            ('It is not a vote and extraction occurs for individual players, not the group; these players will appear to disconnect.',
             '每位玩家独立选择撤离或继续战斗。撤离的队员看起来会像断开了连接。',
             '这不是投票：撤离以玩家个人为单位，而不是让整个小队强制撤离；已撤离的队员看起来会像断开了连接。'),
            ('The defense target, Flare, will rock out on the center stage, and will not move or have any reaction to being attacked by the Scaldra.',
             '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时仍会留在那里继续演出。',
             '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时既不会移动，也不会作出反应。'),
            ('Duration can be triggered again with no cooldown.',
             '可以再次触发以刷新持续时间。',
             '可以再次触发以刷新持续时间，无冷却时间。'),
            ('Commandeered Primes (excluding the Vanguard) drop a Tektolyst Mod.',
             '被控制的 Prime 战甲有几率掉落工匠使 Mod。',
             '被控制的 Prime 战甲（先锋除外）有几率掉落工匠使 Mod。'),
            ('If entering with a fully charged Tauron Strike, it will not charge over time after use.',
             '入场时已充满的 Tauron 打击在使用后会自动充能。',
             '入场时已充满的 Tauron 打击在使用后不会自动充能。'),
        )
        for source,bad,good in cases:
            self.assertTrue(missing:=desk.missing_restrictions(source,bad),(source,missing))
            self.assertFalse(valid_candidate(source,bad),source)
            self.assertEqual(desk.missing_restrictions(source,good),[],source)
            self.assertTrue(valid_candidate(source,good),source)
            self.assertTrue(risk(source,bad),source)
            self.assertFalse(risk(source,good),source)
        self.assertFalse(desk.missing_restrictions('Only ten seconds remain.',
                                                    '只剩十秒。'))
        self.assertFalse(desk.missing_restrictions('The mission uses one recharge between each phase.',
                                                    '每个阶段之间只有一次充能。'))

    def test_second_chance_is_not_a_duration(self):
        source=('Archimedean Yonta mentions that if given a second chance, she could make the jump '
                "to Tau by disabling the Zariman Ten Zero's safeties in sequence.")
        old_translation=('Archimedean Yonta 提到，如果给第二次机会，她可以让 Zariman Ten Zero 安全区按顺序瘫痪，'
                         '跳到 Tau。')
        translation='哲士扬塔提到，如果再给她一次机会，她可以依次关闭扎里曼号的安全装置，从而跃迁至 Tau 星系。'
        self.assertIsNone(desk.compare(source,old_translation))
        self.assertNotIn('时长',risk(source,old_translation))
        self.assertIsNone(desk.compare(source,translation))
        self.assertNotIn('时长',risk(source,translation))
        self.assertIsNone(desk.compare('A second instance is recorded.','第2次实例被记录。'))
        self.assertEqual(desk.compare('A second instance is recorded.','第3次实例被记录。').code,'mismatch')
        patches='Deepest Dark: In a dead-end Xenoflora shrine off the main path, near two xenoflora patches.'
        self.assertIsNone(desk.compare(patches,'“最深的黑暗”位于主路线外异星花圣所尽头的死路，附近有两片异星花丛。'))
        self.assertEqual(desk.compare(patches,'“最深的黑暗”位于主路线外异星花圣所尽头的死路，附近有三片异星花丛。').code,'mismatch')
        duration='This effect lasts for 1 second.'
        self.assertIn('时长',risk(duration,'该效果会持续。'))
        self.assertNotIn('时长',risk(duration,'该效果会持续 1 秒。'))

    def test_perita_gauge_progress_binding_and_save(self):
        source='Each turret reloaded adds 10% to the gauge, which each enemy adds 1%.'
        good='每次为一座炮塔重新装填弹药，进度条增加 10%；每击杀一名敌人，进度条增加 1%。'
        swapped='每次为一座炮塔重新装填弹药，进度条增加 1%；每击杀一名敌人，进度条增加 10%。'
        self.assertIsNone(desk.compare(source,good))
        self.assertEqual(desk.compare(source,swapped).code,'mismatch')
        self.assertTrue(valid_candidate(source,good))
        self.assertFalse(valid_candidate(source,swapped))
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript(SCHEMA+"""create table jobs(stamp text,seq int,en text,places int,flags text,key text,title text);
          insert into jobs values('gauge',0,'Each turret reloaded adds 10% to the gauge, which each enemy adds 1%.',1,'number,unit','g','The Perita Rebellion');""")
        body=dict(status='approved',rows=[dict(stamp='gauge',seq=0)],reason='逐项核对来源中两类进度增幅',
                  checked=True,edit=swapped,positions=None)
        with self.assertRaises(ModifierError) as error:
            change(db,body)
        self.assertEqual(error.exception.issue.code,'mismatch')
        self.assertEqual(db.execute('select count(*) from history').fetchone()[0],0)
        body['edit']=good
        self.assertEqual(change(db,body),dict(saved=1))
        self.assertEqual(db.execute('select edit from history').fetchone()[0],good)

    def test_prior_candidate_does_not_transfer_approval(self):
        with TemporaryDirectory() as folder:
            cache=Path(folder)/'retry.db'
            con=sqlite3.connect(cache)
            con.executescript("create table retry(key,text);insert into retry values('k','旧候选');")
            con.close()
            db=sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            db.row_factory=sqlite3.Row
            db.executescript(SCHEMA+"""attach ':memory:' as queue;
                create table queue.context(key,id,rev,part,line);
                insert into queue.context values('k',1,2,3,4);""")
            row=dict(key='k',en='Source',zh='初稿',terms='',flags='plain',stamp='current')
            old=desk.review_stamp(desk.data('archive.json')['revision'],[('k',1,2,3,4)],
                                  'Source','初稿','','plain','retry','旧候选',[])
            db.execute("insert into history(stamp,status,edit) values(?,'approved','校订')",(old,))
            self.assertEqual(desk.previous_reviews(db,row,cache)[0]['edit'],'校订')
            self.assertFalse(desk.previous_reviews(db,dict(row,stamp=old),cache))
            self.assertFalse(desk.previous_reviews(db,dict(row,en='Changed'),cache))
            db.execute('update queue.context set rev=3')
            self.assertFalse(desk.previous_reviews(db,row,cache))
            self.assertEqual(db.execute('select count(*) from history').fetchone()[0],1)

    def test_review_stamp_changes_when_parser_revision_changes(self):
        args=(desk.data('archive.json')['revision'],[('k',1,2,3,4)],
              'Source sentence.','来源句。','','plain','','',[])
        with patch.object(desk,'PARSE_VERSION','previous-parser'):
            previous=desk.review_stamp(*args)
        with patch.object(desk,'PARSE_VERSION','current-parser'):
            current=desk.review_stamp(*args)
        self.assertNotEqual(previous,current)

    def test_tauron_resource_binding(self):
        en=('5,005,000 points, 198 Lyroic Bridge, 159 Ren Hypercore, and 166 Ascaris Prime '
            'to obtain and fully unlock Lorak Tauron Strike')
        owned=('If a player has already spent the resources to obtain Lorak Tauron Strike '
               'a player would only need 48 Lyroic Bridge, 9 Ren Hypercore, and 16 Ascaris Prime, '
               'along with the same 5,005,000 points')
        for source,first,second in [(en,'198','159'),(owned,'48','9')]:
            zh=pattern(source,{})
            pair='抒情桥 × '+first+'、人格超核 × '+second
            self.assertIn(pair,zh)
            self.assertIsNone(desk.compare(source,zh))
            self.assertIsNone(desk.compare(source,zh.replace(pair,'、'.join(reversed(pair.split('、'))))))
            swapped=zh.replace(pair,'抒情桥 × '+second+'、人格超核 × '+first)
            self.assertIsNone(desk.compare(source,zh.replace(pair,first+' 个抒情桥、'+second+' 个人格超核')))
            self.assertEqual(desk.compare(source,swapped).code,'mismatch')
            for bad in (zh.replace('落书','义决'),zh.replace('人格超核','抒情桥'),
                        zh.replace('若已获得','若未获得').replace('共需','还需')):
                self.assertIsNotNone(desk.compare(source,bad))

    def test_tauron_upgrade_materials_exclude_purchase(self):
        source=('A total of 114 Lyroic Bridge, 162 Ren Hypercore, and 89 Ascaris Prime '
                'is needed to max out all school Tauron Strike Ways.')
        suggestion=pattern(source,{})
        self.assertIsNone(desk.compare(source,suggestion))
        self.assertIn('升级材料合计',suggestion)
        self.assertEqual(desk.compare(source,suggestion.replace('114','864')).code,'mismatch')
        self.assertEqual(desk.compare(source,suggestion.replace('114','162',1)
                                      .replace('人格超核 × 162','人格超核 × 114')).code,'mismatch')
        self.assertEqual(desk.compare(source,suggestion.replace('升级材料','购买材料')).code,'ambiguous')
        self.assertTrue(valid_candidate(source,suggestion))
        self.assertFalse(valid_candidate(source,suggestion.replace('114','864')))
        self.assertFalse(valid_candidate(source,suggestion+' QXZ'))
        extra=suggestion[:-1]+'、999 专精点数。'
        self.assertFalse(valid_candidate(source,extra))
        self.assertEqual(desk.compare(source,extra).code,'ambiguous')

    def test_tauron_purchase_and_resource_totals(self):
        materials='150 Lyroic Bridge, 150 Ren Hypercore, and 150 Ascaris Prime'
        single='Each artifact requires '+materials+' to purchase.'
        schools=("Each school's Tektolyst Artifacts requires "+materials+
                 ' to unlock their Tauron Strike and their Ways, to a total of 750 of each resource.')
        both=('Obtaining and upgrading all 5 weapons requires 864 Lyroic Bridge, 912 Ren Hypercore, '
              'and 839 Ascaris Prime for a total of 2615 The Perita Rebellion resources.')
        upgrade=('Excluding the 750 of each resource it takes to obtain all 5 weapons, upgrading all 5 weapons '
                 'to the max requires 114 Lyroic Bridge, 162 Ren Hypercore, and 89 Ascaris Prime '
                 'for a total of 365 The Perita Rebellion resources.')
        for source in (single,schools,both,upgrade):
            good=pattern(source,{})
            self.assertTrue(good)
            self.assertIsNone(desk.compare(source,good))
            self.assertIsNotNone(desk.compare(source,good.replace('人格超核','抒情桥')))
        for source,bad in ((schools,pattern(schools,{}).replace('750','150')),
                           (single,pattern(schools,{})),(both,pattern(upgrade,{})),
                           (both,pattern(both,{}).replace('864','912').replace('人格超核 × 912','人格超核 × 864')),
                           (upgrade,pattern(upgrade,{}).replace('不计','包含'))):
            self.assertIsNotNone(desk.compare(source,bad))
        for bad in (both.replace('2615','2616'),upgrade.replace('365','2615'),
                    upgrade.replace('upgrading all 5','upgrading all 4'),schools.replace('750','749')):
            self.assertEqual(pattern(bad,{}),'')
            self.assertIsNotNone(desk.compare(bad,pattern(both,{})))

    def test_previous_approved_translation_with_missing_restriction_is_flagged(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript(SCHEMA+"""attach ':memory:' as queue;
            create table queue.item(stamp,title,en,terms text default '[]');
            insert into queue.item(stamp,title,en) values('old','Spectral Serration',
            'Spectral Serration increases primary weapon damage (excluding shotguns).');
            create table context(key,id,rev,part,line);
            insert into context values('k',1,2655359,3,1);
            create table item(stamp,key);
            insert into item values('old','k');
            insert into history(stamp,status,edit,reason) values('old','approved','幽灵 膛线提高主要武器伤害。','初次校订');""")
        target=dict(stamp='new',
                    en='Spectral Serration increases primary weapon damage (excluding shotguns).',
                    zh='幽灵 膛线提高主要武器伤害，霰弹枪除外。',alt='',terms='[]',flags='condition')
        self.assertEqual(suggest(db,target)['examples'],[])

    def test_saving_restricted_translation_needs_explicit_condition(self):
        source='Duration can be triggered again with no cooldown.'
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        db.executescript(SCHEMA+"""create table jobs(stamp text,seq int,en text,places int,flags text,key text,title text);
          insert into jobs values('restricted',0,'Duration can be triggered again with no cooldown.',1,'condition','k','Sample');
          attach ':memory:' as queue;
          create table queue.context(key text,id int,rev int,part int,line int);
          insert into queue.context values('k',1,2,0,0);""")
        body=dict(status='approved',rows=[dict(stamp='restricted',seq=0)],reason='隔离反例',
                  checked=True,edit='可以再次触发以刷新持续时间。',positions=None)
        with self.assertRaises(ModifierError) as error:
            change(db,body)
        self.assertEqual(error.exception.issue.code,'condition')
        self.assertEqual(db.execute('select count(*) from history').fetchone()[0],0)
        body['edit']='可以再次触发以刷新持续时间，无冷却时间。'
        self.assertEqual(change(db,body),dict(saved=1))
        self.assertEqual(db.execute('select edit from history').fetchone()[0],body['edit'])

    def test_defense_restrictions_block_omissions_and_accept_complete_text(self):
        cases=[
            ('It is not a vote and extraction occurs for individual players, not the group; these players will appear to disconnect.',
             '每位玩家独立选择撤离或继续战斗。撤离的队员看起来会像断开了连接。',
             '这不是投票：撤离以玩家个人为单位，而不是让整个小队强制撤离；已撤离的队员看起来会像断开了连接。'),
            ('The defense target, Flare, will rock out on the center stage, and will not move or have any reaction to being attacked by the Scaldra.',
             '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时仍会留在那里继续演出。',
             '防御目标弗莱尔在舞台中央演奏，受到炽蛇军攻击时既不会移动，也不会作出反应。')]
        for source,bad,good in cases:
            with self.subTest(source=source),sqlite3.connect(':memory:') as db:
                db.row_factory=sqlite3.Row
                db.executescript(SCHEMA+"create table jobs(stamp text,seq int,en text,places int,flags text,key text,title text);")
                db.execute('insert into jobs values(?,?,?,?,?,?,?)',('case',0,source,1,'condition','k','Defense'))
                body=dict(status='approved',rows=[dict(stamp='case',seq=0)],reason='隔离回归',checked=True,edit=bad)
                db.commit()
                with self.assertRaises(ModifierError):
                    change(db,body)
                self.assertEqual(db.execute('select count(*) from history').fetchone()[0],0)
                body['edit']=good
                self.assertEqual(change(db,body),dict(saved=1))
                self.assertEqual(db.execute('select edit from history').fetchone()[0],good)

    def test_atomic(self):
        with sqlite3.connect(':memory:') as db:
            db.row_factory=sqlite3.Row
            db.executescript(SCHEMA+"""create table jobs(stamp text,seq integer,en text,places int,flags text);
              insert into jobs values('a',0,'only 5%',1,'number'),('b',1,'only 5%',1,'number');""")
            body=dict(rows=[dict(stamp='a',seq=0),dict(stamp='b',seq=0)],reason='check',status='hold')
            with self.assertRaises(ValueError):
                change(db,body)
            self.assertEqual(db.execute('select count(*) from history').fetchone()[0],0)
            body.update(status='approved',checked=True,edit='仅 5%')
            with self.assertRaises(ValueError):
                change(db,body)
            body['rows'].pop()
            with self.assertRaises(ValueError):
                change(db,dict(body,edit='仅 15%'))
            self.assertEqual(change(db,body)['saved'],1)

    def test_xml(self):
        xml=b'<mediawiki xml:lang="en" xmlns="urn:test"><siteinfo><base>https://wiki.warframe.com/w/Page</base></siteinfo><page><id>1</id><ns>0</ns><title>One</title><revision><id>5</id><timestamp>2026-12-15T00:00:00Z</timestamp><text bytes="3">One</text></revision></page></mediawiki>'
        self.assertEqual(list(records(io.BytesIO(xml)))[0]['content'],'One')
        for bad in [xml.replace(b'.com',b'.invalid'),xml.replace(b'"en"',b'"ko"'),xml.replace(b'"3"',b'"1"'),
                    xml.replace(b'</mediawiki>',xml[xml.index(b'<page>'):])]:
            with self.assertRaises((ValueError,RuntimeError,AssertionError)):
                list(records(io.BytesIO(bad)))
