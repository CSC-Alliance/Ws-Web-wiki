"""Build a static review candidate from the committed public query files."""
import json
from datetime import datetime
from html import escape
from urllib.parse import quote

from atlas import digest, encode as canonical_encode
from wiki import ROOT, LOCAL, require


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf8')


def history_snapshot(manifest, history, wiki):
    version=history['version']
    unsigned={key:value for key,value in history.items() if key!='version'}
    require(history['schema']==3 and version==manifest['versions']['v3'] and
            version=='v3-'+digest(canonical_encode(unsigned))[:16] and
            history['files']['pages.json']['sha256']==manifest['wikiHash'] and
            history['files']['pages.json']['bytes']==len(wiki), 'v3 manifest')
    snapshot=datetime.fromisoformat(history['snapshot'].replace('Z','+00:00'))
    require(snapshot.utcoffset() is not None and snapshot.utcoffset().total_seconds()==0, 'v3 snapshot timezone')
    return snapshot


def build():
    manifest = json.loads((ROOT/'v4/manifest.json').read_bytes())
    require(manifest['schema'] == 4 and manifest['version'] == 'v4-'+manifest['sha256'][:16],
            'v4 manifest')
    raw = (ROOT/'v4/lookup.json').read_bytes()
    wiki = (ROOT/'v3/pages.json').read_bytes()
    history_manifest = json.loads((ROOT/'v3/manifest.json').read_bytes())
    require(len(raw) == manifest['bytes'] and digest(raw) == manifest['sha256'], 'v4 lookup')
    require(len(wiki) == manifest['wikiBytes'] and digest(wiki) == manifest['wikiHash'], 'v3 pages')
    snapshot = history_snapshot(manifest,history_manifest,wiki)
    try:
        drops_date = datetime.strptime(manifest['drops'], '%d %B, %Y').date().isoformat()
    except ValueError:
        raise ValueError('unrecognized DE drop-table date') from None
    book = json.loads(raw)
    require(len(book['entries']) == manifest['entries'], 'v4 count')
    generated = {}

    def asset(name, body):
        sha = digest(body)
        file = f'{name}.{sha[:16]}.json'
        generated[file] = body
        return [file, len(body), sha]

    parts = {}
    titles = []
    position = {}
    for key, entry in book['entries'].items():
        require(entry['id'] == key and entry['path'] == '#entry/'+key, key)
        reading = entry.get('reading') or {}
        if reading.get('separateSourceRows'):
            require(isinstance(reading.get('separateSourceRowsNote'), str) and
                    reading['separateSourceRowsNote'].strip(), key+' separate source note')
        group = digest(key.encode('utf8'))[:2]
        parts.setdefault(group, {})[key] = entry
        position[key] = len(titles)
        titles.append([key, entry['zh'], entry['en'], entry['type'], group, entry.get('variant', '')])
    aliases, game_ids = {}, {}
    for alias, ids in book['index'].items():
        target = game_ids if alias.startswith('/lotus/') else aliases
        target[alias] = [position[key] for key in ids]
    boot = dict(version=manifest['version'], drops=manifest['drops'], dropSnapshot=drops_date, historySnapshot=snapshot.isoformat(), count=len(titles),
                index=asset('search', encode(dict(titles=titles, aliases=aliases, exclusions=book['exclusions']))),
                game=asset('game-ids', encode(game_ids)), history=asset('wiki-history', wiki),
                sources=asset('sources', encode(book['sources'])),
                foundry=asset('foundry', encode(book['foundry'])),
                details={group:asset('entry-'+group,encode(rows)) for group,rows in parts.items()})
    template = (ROOT/'tools/site_candidate.html').read_text('utf8')
    reader = (ROOT/'examples/reader.mjs').read_text('utf8')
    fields = {
        '__CSS__': (ROOT/'tools/preview.css').read_text('utf8'),
        '__LOGO__': (ROOT/'design/folio.svg').read_text('utf8'),
        '__ICON__': quote((ROOT/'design/folio-small.svg').read_text('utf8')),
        '__ART__': (ROOT/'tools/landscape.svg').read_text('utf8'),
        '__BOOT__': encode(boot).decode().replace('<', r'\u003c'),
        '__DROP_DATE__': escape(drops_date),
        '__WIKI_DATE__': escape(snapshot.date().isoformat()),
        '__SDK__': reader[reader.index('export function normalize'):].replace('export function','function'),
        '__APP__': '\n'.join((ROOT/'tools'/name).read_text('utf8')
                            for name in ('foundry-text.js','site_candidate.js')),
    }
    for name,value in fields.items():
        template=template.replace(name,value)
    require(not any(key in template for key in fields), 'unexpanded template token')
    return template.encode('utf8'), generated, boot


if __name__ == '__main__':
    html, assets, manifest = build()
    output = LOCAL/'site-candidate'/digest(html)[:16]
    output.mkdir(parents=True, exist_ok=True)
    require(set(p.name for p in output.iterdir()) <= set(assets)|{'index.html','index.next'},
            'unexpected files in candidate directory')
    for name, body in assets.items():
        path=output/name
        if path.exists():
            require(path.read_bytes()==body, 'candidate asset drift '+name)
        else:
            path.write_bytes(body)
    page = output/'index.html'
    pending = output/'index.next'
    pending.write_bytes(html)
    pending.replace(page)
    print(manifest['version'], len(assets), len(html), manifest['index'][1], page)
