import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from retained_english import verify


class RetainedEnglish(unittest.TestCase):
    def test_public_registry_matches_pinned_sources_and_entries(self):
        self.assertEqual(verify(), 11)


if __name__ == '__main__':
    unittest.main()
