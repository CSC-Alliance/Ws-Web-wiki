from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from atlas import digest
from site_candidate import build, history_snapshot


class SiteCandidate(unittest.TestCase):
    def test_history_date_must_belong_to_pinned_manifest(self):
        v4=json.loads((ROOT/'v4/manifest.json').read_bytes())
        v3=json.loads((ROOT/'v3/manifest.json').read_bytes())
        pages=(ROOT/'v3/pages.json').read_bytes()
        self.assertEqual(history_snapshot(v4,v3,pages).isoformat().replace('+00:00','Z'),v3['snapshot'])
        v3['snapshot']='2099-01-01T00:00:00Z'
        with self.assertRaisesRegex(ValueError,'v3 manifest'):
            history_snapshot(v4,v3,pages)

    def test_public_projection_can_roundtrip(self):
        html, files, meta = build()
        self.assertLess(len(html), 200 * 1024)
        history = json.loads((ROOT/'v3/manifest.json').read_bytes())
        self.assertEqual(meta['historySnapshot'].replace('+00:00','Z'), history['snapshot'])
        drops = datetime.strptime(meta['drops'],'%d %B, %Y').date().isoformat()
        self.assertIn(('datetime="'+drops+'"').encode(),html)
        self.assertIn(('datetime="'+history['snapshot'][:10]+'"').encode(),html)
        source = json.loads((ROOT/'v4/lookup.json').read_bytes())
        descriptors = [
            meta[k] for k in ('index', 'game', 'history', 'sources', 'foundry')
        ] + list(meta['details'].values())
        self.assertEqual(Counter(row[0] for row in descriptors), Counter(files.keys()))
        for name, length, sha in descriptors:
            self.assertEqual((len(files[name]), digest(files[name])), (length, sha))
        self.assertNotIn(b'"separateSourceRows":', html)
        self.assertNotIn(b'"scope":"local-probe"', html)
        index = json.loads(files[meta['index'][0]])
        game = json.loads(files[meta['game'][0]])
        self.assertFalse(set(index['aliases']) & set(game))
        aliases = {key:[index['titles'][i][0] for i in hits]
                   for key,hits in {**index['aliases'], **game}.items()}
        self.assertEqual(aliases, source['index'])
        self.assertEqual(index['exclusions'], source['exclusions'])
        joined = {}
        for group, ref in meta['details'].items():
            part = json.loads(files[ref[0]])
            for key, row in part.items():
                self.assertEqual(digest(key.encode())[:2], group)
                self.assertNotIn(key, joined)
                joined[key] = row
        self.assertEqual(joined, source['entries'])
        self.assertEqual(files[meta['history'][0]], (ROOT/'v3/pages.json').read_bytes())
        self.assertEqual(json.loads(files[meta['foundry'][0]]), source['foundry'])
        self.assertEqual(json.loads(files[meta['sources'][0]]), source['sources'])
