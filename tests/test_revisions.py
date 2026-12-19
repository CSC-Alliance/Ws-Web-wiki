import hashlib
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from passages import digest,parse
from revisions import compare_sections,inspect as inspect_page


class RevisionImportTests(unittest.TestCase):
    def test_damage_label_survives_nested_formatting(self):
        raw="'''{{D|Tau}} Damage''' is special. <span>{{D|Void}}</span> {{Unknown|secret}}"
        result=parse((1,2,'Example',raw))
        section=result[3][0]
        self.assertEqual(section[2],raw)
        self.assertIn('Tau Damage is special.',section[3])
        self.assertIn('Void',section[3])
        self.assertIn('〔模板〕',section[3])
        self.assertNotIn('secret',section[3])

    def setUp(self):
        self.pages=sqlite3.connect(':memory:')
        self.pages.execute('create table pages(id integer,ns integer,title text,rev integer,stamp text,digest text)')
        self.sections=sqlite3.connect(':memory:')
        self.sections.execute('create table section(id integer,part integer,heading text,signature text)')

    def tearDown(self):
        self.pages.close()
        self.sections.close()

    @staticmethod
    def current(pid,rev,title,content,timestamp='2026-12-17T00:00:00Z'):
        return dict(pageid=pid,revid=rev,ns=0,title=title,timestamp=timestamp,
                    content=content,sha256=digest(content))

    def seed(self,pid,rev,title,content,timestamp='2026-12-16T00:00:00Z'):
        self.pages.execute('insert into pages values(?,?,?,?,?,?)',
            (pid,0,title,rev,timestamp,hashlib.sha1(content.encode()).hexdigest()))

    def test_revision_below_page_floor_is_quarantined(self):
        old='Stable page text.\n'
        self.seed(7001,50,'Synthetic page',old)
        report,changed=inspect_page(self.current(7001,40,'Synthetic page','Old page text.\n'),
                                    self.pages,self.sections,{})
        self.assertEqual(report['status'],'older')
        self.assertEqual(report['known'],50)
        self.assertEqual(changed,[])

    def test_same_revision_requires_identical_body(self):
        content='Stable page text.\n'
        self.seed(7001,50,'Synthetic page',content)
        same,changed=inspect_page(self.current(7001,50,'Synthetic page',content),
                                  self.pages,self.sections,{})
        self.assertEqual(same['status'],'same')
        self.assertEqual(changed,[])
        with self.assertRaisesRegex(ValueError,'immutable revision mismatch'):
            inspect_page(self.current(7001,50,'Synthetic page','Changed under same revision.\n'),
                         self.pages,self.sections,{})

    def test_same_revision_page_move_preserves_identity(self):
        content='Stable page text.\n'
        self.seed(7001,50,'Old title',content)
        report,changed=inspect_page(self.current(7001,50,'New title',content),
                                    self.pages,self.sections,{})
        self.assertEqual(report['status'],'rename')
        self.assertEqual(report['previous'],'Old title')
        self.assertEqual(changed,[])

    def test_same_revision_page_move_cannot_steal_an_owned_title(self):
        content='Stable page text.\n'
        self.seed(7001,50,'Old title',content)
        self.seed(7002,60,'New title','Different page body.\n')
        report,changed=inspect_page(self.current(7001,50,'New title',content),
                                    self.pages,self.sections,{})
        self.assertEqual(report['status'],'title-conflict')
        self.assertEqual(changed,[])

    def test_new_title_owned_by_another_page_is_rejected(self):
        self.seed(7001,50,'Old title','Page one.\n')
        self.pages.execute('insert into pages values(?,?,?,?,?,?)',
            (7002,0,'New title',60,'2026-12-16T00:00:00Z',hashlib.sha1(b'Page two.\n').hexdigest()))
        report,changed=inspect_page(self.current(7001,51,'New title','Page one revised.\n'),
                                    self.pages,self.sections,{})
        self.assertEqual(report['status'],'title-conflict')
        self.assertEqual(changed,[])

    def test_deleted_title_recreation_requires_explicit_review(self):
        old='Old redirect body.\n'
        new='Current Perita body.\n\n== Missions ==\nVerified node names.\n'
        self.seed(7001,50,'Perita',old)
        old_parts=parse((7001,50,'Perita',old))[3]
        self.sections.executemany('insert into section values(?,?,?,?)',
            [(7001,i,part[0],digest(part[2])) for i,part in enumerate(old_parts)])
        page=self.current(7002,60,'Perita',new,'2026-12-17T01:00:00Z')
        review=dict(decision='recreated',pageId=7002,previousPageId=7001,title='Perita',
            reason='Public deletion log confirms the former Perita page was a redirect and was deleted.',
            evidence=['https://wiki.warframe.com/w/Special:Log?type=delete&page=Perita',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7001',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7002'])
        report,changed=inspect_page(page,self.pages,self.sections,{'perita':60},review)
        self.assertEqual(report['status'],'recreated')
        self.assertEqual(report['recreatedFrom']['previousPageId'],7001)
        self.assertEqual(report['reused'],0)
        self.assertEqual(len(changed),2)
        self.assertIn('Verified node names.',changed[-1]['raw'])

    def test_recreation_review_must_match_previous_page(self):
        self.seed(7001,50,'Perita','Old redirect body.\n')
        review=dict(decision='recreated',pageId=7002,previousPageId=9999,title='Perita',
            reason='Public deletion log confirms the former Perita page was deleted.',
            evidence=['https://wiki.warframe.com/w/Special:Log?type=delete&page=Perita',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7001',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7002'])
        with self.assertRaisesRegex(ValueError,'identity review prior page ID'):
            inspect_page(self.current(7002,60,'Perita','New page.\n'),self.pages,self.sections,{},review)

    def test_recreation_review_requires_deletion_and_redirect_evidence(self):
        self.seed(7001,50,'Perita','Old redirect body.\n')
        review=dict(decision='recreated',pageId=7002,previousPageId=7001,title='Perita',
            reason='Public deletion log confirms the former Perita page was deleted.',
            evidence=['https://wiki.warframe.com/w/Special:Log?type=delete&page=Perita',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7002',
                      'https://wiki.warframe.com/w/Perita'])
        with self.assertRaisesRegex(ValueError,'identity review source proof'):
            inspect_page(self.current(7002,60,'Perita','New page.\n'),self.pages,self.sections,{},review)

    def test_recreation_review_cannot_override_stale_revision_floor(self):
        self.seed(7001,50,'Perita','Old redirect body.\n')
        review=dict(decision='recreated',pageId=7002,previousPageId=7001,title='Perita',
            reason='Public deletion log confirms the former Perita page was deleted.',
            evidence=['https://wiki.warframe.com/w/Special:Log?type=delete&page=Perita',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7001',
                      'https://wiki.warframe.com/w/Special:Redirect/page/7002'])
        with self.assertRaisesRegex(ValueError,'cannot override an older revision'):
            inspect_page(self.current(7002,55,'Perita','Old revision.\n'),
                         self.pages,self.sections,{'Perita':60},review)

    def test_new_revision_stages_only_changed_section(self):
        old='Lead sentence.\n\n== Overview ==\nStable fact.\n\n== Rewards ==\nOld rate 20%.\n'
        new='Lead sentence.\n\n== Overview ==\nStable fact.\n\n== Rewards ==\nNew rate 30%.\n'
        self.seed(7001,50,'Synthetic page',old)
        parts=parse((7001,50,'Synthetic page',old))[3]
        self.sections.executemany('insert into section values(?,?,?,?)',
            [(7001,i,part[0],digest(part[2])) for i,part in enumerate(parts)])
        report,changed=inspect_page(self.current(7001,51,'Synthetic page',new,
            '2026-12-17T01:00:00Z'),self.pages,self.sections,{})
        self.assertEqual(report['status'],'updated')
        self.assertEqual((report['reused'],report['removed']), (2,1))
        self.assertEqual([row['heading'] for row in changed],['Rewards'])
        self.assertIn('New rate 30%',changed[0]['raw'])


if __name__=='__main__':
    unittest.main()
