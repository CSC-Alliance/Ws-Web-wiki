import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from retained_english import index_published, verify


class RetainedEnglish(unittest.TestCase):
    def test_public_registry_matches_pinned_sources_and_entries(self):
        self.assertEqual(verify(), 11)

    def test_duplicate_published_id_is_rejected_even_if_names_match(self):
        entry = {'game': '/Lotus/Example', 'en': 'Example', 'zh': 'Example'}
        self.assertEqual(index_published([entry]), {'/Lotus/Example': entry})
        with self.assertRaisesRegex(ValueError, 'duplicate published game ID'):
            index_published([entry, dict(entry)])
        with self.assertRaisesRegex(ValueError, 'duplicate published game ID'):
            index_published([entry, {**entry, 'zh': '其他'}])


if __name__ == '__main__':
    unittest.main()
