import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

import mwparserfromhell as mw
from passages import extract_tables,parse,render_nodes
from translate import segmentation


class PassageRenderingTests(unittest.TestCase):
    def render(self,raw):
        parsed=mw.parse(raw)
        text=mw.parse(render_nodes(parsed.nodes,mw)).strip_code(
            keep_template_params=False,collapse=True)
        return str(parsed),text

    def test_nested_html_table_cells_and_rows_survive(self):
        raw=('<onlyinclude><div><table>'
             '<tr><th>Item</th><th>Effect</th></tr>'
             '<tr><td>Blueprint</td><td>{{D|Tau}} damage.</td></tr>'
             '</table></div></onlyinclude>')
        preserved,text=self.render(raw)
        self.assertEqual(preserved,raw)
        self.assertIn('〔表格行〕Item | Effect',text)
        self.assertIn('〔表格行〕Blueprint | Tau damage.',text)
        self.assertLess(text.index('〔表格行〕Item | Effect'),text.index('〔表格行〕Blueprint | Tau damage.'))
        tables=extract_tables(mw.parse(raw).nodes,mw)
        self.assertEqual(len(tables),1)
        self.assertEqual([[cell['text'] for cell in row['cells']] for row in tables[0]['rows']],
                         [['Item','Effect'],['Blueprint','Tau damage.']])

    def test_nested_table_keeps_parent_and_cell_identity(self):
        raw=('<div><table><tr><td>Outer<table><tr><td>Inner</td><td>Detail</td></tr>'
             '</table></td></tr></table></div>')
        tables=extract_tables(mw.parse(raw).nodes,mw)
        self.assertEqual([(t['index'],t['parent']) for t in tables],[(0,None),(1,0)])
        self.assertEqual([[c['text'] for c in row['cells']] for row in tables[1]['rows']],
                         [['Inner','Detail']])

    def test_direct_table_header_is_a_preserved_row(self):
        raw='<div><table><th>Standalone chart legend</th></table></div>'
        preserved,text=self.render(raw)
        self.assertEqual(preserved,raw)
        self.assertIn('〔表格行〕Standalone chart legend',text)
        tables=extract_tables(mw.parse(raw).nodes,mw)
        self.assertEqual(tables[0]['rows'][0]['cells'][0]['text'],'Standalone chart legend')

    def test_empty_table_tag_is_still_indexed(self):
        tables=extract_tables(mw.parse('<div><table /></div>').nodes,mw)
        self.assertEqual(len(tables),1)
        self.assertEqual(tables[0]['rows'],[])

    def test_json_page_has_the_same_parser_record_shape(self):
        result=parse((7,9,'Synthetic.json','{"value":1}'))
        self.assertEqual(len(result[3][0]),8)
        self.assertEqual(result[3][0][7],[])

    def test_unknown_table_template_remains_explicit(self):
        raw=('<div><table><tr><td>Known label</td>'
             '<td>{{UnresolvedThing|Secret value}}</td></tr></table></div>')
        preserved,text=self.render(raw)
        self.assertEqual(preserved,raw)
        self.assertIn('Known label | 〔模板〕',text)
        self.assertNotIn('Secret value',text)

    def test_table_rows_are_context_only_until_structured_review(self):
        text='Before this table, a complete sentence remains available.\n〔表格行〕A long table row with several English words and a number 42.\nAfter the table, another complete sentence remains available.'
        self.assertEqual(list(segmentation(text)),[
            'Before this table, a complete sentence remains available.',
            'After the table, another complete sentence remains available.',
        ])

    def test_unknown_template_does_not_suppress_complete_sentence_before_it(self):
        text='Additional life support has arrived. 〔模板〕'
        self.assertEqual(list(segmentation(text)),['Additional life support has arrived.'])

    def test_unknown_template_dependent_fragment_stays_withheld(self):
        text='This value depends on 〔模板〕 an unresolved parameter and remains incomplete.'
        self.assertEqual(list(segmentation(text)),[])

    def test_segmentation_resumes_after_a_clear_boundary(self):
        text='〔模板〕 The unknown value is omitted. A separate complete sentence remains eligible.'
        self.assertEqual(list(segmentation(text)),['A separate complete sentence remains eligible.'])


if __name__=='__main__':
    unittest.main()
