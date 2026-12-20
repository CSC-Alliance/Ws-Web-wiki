import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("wiki_project", Path(__file__).resolve().parents[1] / "tools/project.py")
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)


class Handoff(unittest.TestCase):
    def setUp(self):
        self.s, self.rows = project.load()

    def test_live_contract(self):
        project.validate(self.s, self.rows)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows + self.rows[:1])

    def test_pointer(self):
        self.s["current"] = "P99-M01"
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_private_evidence(self):
        self.rows[0]["evidence"] = ".local/state/P0.md"
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_sample_without_evidence(self):
        self.rows[0].update(status="sample", evidence="missing-file")
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_no_silent_acceptance(self):
        next(r for r in self.rows if r["id"] == "P0-M12").update(status="verified", evidence="docs/P0.md")
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_counts(self):
        self.s["coverage"]["目录"] = dict(done=10, total=10, failed=1, excluded=0, unknown=0,
                                      source="sample", version="v1", observed="2026-12-20",
                                      evidence="docs/P0.md")
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_duplicate_field(self):
        with self.assertRaises(ValueError):
            project.unique([("current", 1), ("current", 2)])

    def test_missing_acceptance(self):
        self.rows[0].update(status="accepted", evidence="docs/P0.md", acceptance="")
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)

    def test_gate_skip(self):
        next(r for r in self.rows if r["id"] == "P0-M11")["status"] = "deferred"
        with self.assertRaises(ValueError):
            project.validate(self.s, self.rows)
