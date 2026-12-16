import copy
import json
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import wiki
from editor import check_translation


class Integrity(unittest.TestCase):
    def setUp(self):
        self.cards = copy.deepcopy(wiki.data("entries.json"))
        self.by_id = {r["id"]: r for r in self.cards}
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def run_build(self):
        original = wiki.data
        with patch.object(wiki, "data", lambda k: self.cards if k == "entries.json" else original(k)):
            wiki.build(self.db, False)

    def test_d01_route(self):
        a = self.by_id["stock"]
        a["summary"] = a["summary"].replace("4.67%", "4.70%")
        a["rows"][3]["value"] = a["rows"][3]["value"].replace("4.70%", "4.67%")
        with self.assertRaisesRegex(ValueError, "stock.summary"):
            self.run_build()

    def test_d02_quantity(self):
        a = self.by_id["forma"]["rows"][1]
        a["value"] = a["value"].replace("×2", "×1")
        with self.assertRaisesRegex(ValueError, "forma.axi"):
            self.run_build()

    def test_d03_swapped_stat(self):
        en = "A +15%, B +30%"
        self.assertTrue(check_translation(self.db, en, "A +30%，B +15%", []))
        self.assertTrue(check_translation(self.db, en, "B +15%，A +30%", []))
        self.assertFalse(check_translation(self.db, en, "B +30%，A +15%", []))

    def test_d03_translation(self):
        en = "Damage +15%, critical chance +30%."
        self.assertTrue(check_translation(self.db, en, "伤害 +30%，暴击几率 +15%。", []))
        self.assertFalse(check_translation(self.db, en, "伤害 +15%，暴击几率 +30%。", []))

    def test_cycle(self):
        self.by_id["racket"]["cycle"]["groups"] = 4
        with self.assertRaisesRegex(ValueError, "racket"):
            self.run_build()
