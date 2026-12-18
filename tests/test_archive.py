import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import archive


class SnapshotFreshness(unittest.TestCase):
    def test_poll_discloses_locked_content_snapshot_metadata(self):
        revision=archive.data('archive.json')['revision']
        response=json.dumps({'sha':revision}).encode('utf8')
        output=io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(archive,'HOME',Path(folder)), patch.object(archive,'get',return_value=response):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(archive.poll(),revision)
        self.assertIn('unchanged '+revision,output.getvalue())
        self.assertIn('baseline_snapshot=2026-04-09T17:39:11Z',output.getvalue())
        self.assertIn('baseline_rows=171466',output.getvalue())


if __name__=='__main__':
    unittest.main()
