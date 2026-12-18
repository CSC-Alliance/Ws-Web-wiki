import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from translate import segmentation


class TranslationSegmentationTests(unittest.TestCase):
    def test_template_marker_only_blocks_its_sentence(self):
        text=('The first ordinary sentence has enough words to remain in the translation queue. '
              'A second complete sentence also has enough words for the translation queue. '
              'The final sentence contains 〔模板〕 and must not enter the queue.')
        self.assertEqual(list(segmentation(text)),[
            'The first ordinary sentence has enough words to remain in the translation queue.',
            'A second complete sentence also has enough words for the translation queue.',
        ])

    def test_colon_heavy_sentence_does_not_hide_neighbors(self):
        text=('This first ordinary sentence has enough words to remain in the translation queue. '
              'This malformed record: one: two: three: four: five. '
              'This final ordinary sentence also has enough words for the translation queue.')
        self.assertEqual(list(segmentation(text)),[
            'This first ordinary sentence has enough words to remain in the translation queue.',
            'This final ordinary sentence also has enough words for the translation queue.',
        ])

    def test_markup_sentence_is_skipped_without_dropping_the_line(self):
        text=('The first ordinary sentence has enough words to remain in the translation queue. '
              'This sentence has unsupported {markup} and must be skipped. '
              'The final ordinary sentence also has enough words for the translation queue.')
        self.assertEqual(list(segmentation(text)),[
            'The first ordinary sentence has enough words to remain in the translation queue.',
            'The final ordinary sentence also has enough words for the translation queue.',
        ])


if __name__=='__main__':
    unittest.main()
