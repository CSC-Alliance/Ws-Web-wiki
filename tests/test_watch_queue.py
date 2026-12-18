from contextlib import redirect_stdout
import io
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from watch_queue import QueueError, connect, history, list_candidates, main, record_action


class WatchQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.path = Path(self.temp.name) / 'events.sqlite'
        db = sqlite3.connect(self.path)
        try:
            db.executescript('''CREATE TABLE queue(
                id TEXT PRIMARY KEY,source TEXT,seen TEXT,payload TEXT);
                INSERT INTO queue VALUES(
                'a111111111111111111111111111111111111111111111111111111111111111',
                'publicExport','2026-12-18T08:00:00Z','{"status":"candidate"}');
                INSERT INTO queue VALUES(
                'b222222222222222222222222222222222222222222222222222222222222222',
                'modules','2026-12-18T09:00:00Z','{"status":"candidate"}');''')
        finally:
            db.close()
        self.db = connect(self.path)
        self.first = 'a111111111111111111111111111111111111111111111111111111111111111'

    def tearDown(self):
        self.db.close()
        self.db = None
        self.temp.cleanup()

    def test_list_is_non_destructive_and_never_returns_payload(self):
        rows = list_candidates(self.db)
        self.assertEqual([row['status'] for row in rows], ['open', 'open'])
        self.assertNotIn('payload', rows[0])
        self.assertEqual(self.db.execute('SELECT count(*) FROM queue').fetchone()[0], 2)

    def test_ack_defer_and_reopen_are_append_only(self):
        record_action(self.db, self.first, 'acknowledged', '比对了来源差异',
                      now='2026-12-18T10:00:00+00:00')
        self.assertEqual(list_candidates(self.db, 'acknowledged')[0]['id'], self.first)
        record_action(self.db, self.first, 'deferred', '等官方导出新版本',
                      now='2026-12-18T11:00:00+00:00')
        record_action(self.db, self.first, 'reopened', '补到新证据，重新核对',
                      now='2026-12-18T12:00:00+00:00')
        self.db.close()
        self.db = connect(self.path)
        self.assertEqual(list_candidates(self.db, 'open')[0]['id'], self.first)
        self.assertEqual([row['action'] for row in history(self.db, self.first)],
                         ['acknowledged', 'deferred', 'reopened'])
        self.assertEqual(self.db.execute('SELECT count(*) FROM queue').fetchone()[0], 2)

    def test_reopen_requires_a_closed_triage_state(self):
        with self.assertRaisesRegex(QueueError, 'already open'):
            record_action(self.db, self.first, 'reopened', '误点后修正')
        self.assertEqual(history(self.db, self.first), [])

    def test_unknown_id_and_empty_note_are_rejected(self):
        with self.assertRaisesRegex(QueueError, 'not found'):
            record_action(self.db, 'c' * 64, 'acknowledged', '核对完成')
        with self.assertRaisesRegex(QueueError, 'note'):
            record_action(self.db, self.first, 'deferred', '  ')
        self.assertEqual(history(self.db, self.first), [])

    def test_missing_database_does_not_create_a_new_one(self):
        absent = self.path.parent / 'absent.sqlite'
        with self.assertRaisesRegex(QueueError, 'does not exist'):
            connect(absent)
        self.assertFalse(absent.exists())

    def test_cli_ack_reports_triage_without_changing_candidate(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main(['--db', str(self.path), 'ack', self.first,
                  '--note', '仅完成差异分流'])
        result = json.loads(output.getvalue())
        self.assertEqual(result['status'], 'acknowledged')
        self.db.close()
        self.db = connect(self.path)
        self.assertEqual(list_candidates(self.db, 'acknowledged')[0]['id'], self.first)
        self.assertEqual(self.db.execute('SELECT count(*) FROM queue').fetchone()[0], 2)
        self.assertEqual(self.db.execute('SELECT count(*) FROM queue_actions').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
