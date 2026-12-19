import json
import sys
import unittest
from pathlib import Path
from urllib.parse import quote, unquote

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import site_public


class PublicDeepRoutes(unittest.TestCase):
    def test_pages_fallback_is_integrity_bound_reader(self):
        output=site_public.files()
        self.assertNotIn('404.html',output)
        fallback=site_public.fallback_bytes(output)
        self.assertTrue(fallback.startswith(site_public.FALLBACK_MARKER))
        self.assertEqual(fallback[len(site_public.FALLBACK_MARKER):],output['index.html'])
        html=fallback.decode('utf8')
        self.assertIn("function routeFromLocation()",html)
        self.assertIn("type==='wiki-path'",html)
        self.assertIn("fetch(appBase()+path",html)
        manifest=json.loads(output['public-manifest.json'])
        self.assertIn('index.html',manifest['files'])

    def test_historical_titles_have_unique_lossless_url_keys(self):
        pages=json.loads((ROOT/'v3/pages.json').read_bytes())
        titles=[row[0] for row in pages.values()]
        self.assertEqual(len(titles),len(set(titles)))
        keys=[]
        for title in titles:
            canonical=title.replace(' ','_')
            encoded='/'.join(quote(part,safe="!~*'()-_.:") for part in canonical.split('/'))
            keys.append('/w/'+encoded)
            self.assertEqual('/'.join(unquote(part) for part in encoded.split('/')),canonical)
        self.assertEqual(len(keys),len(set(keys)))


if __name__=='__main__':
    unittest.main()
