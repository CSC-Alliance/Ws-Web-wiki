"""Check reviewed retained-English names against pinned source identities."""
import json
from pathlib import Path
from collect import ROOT, LOCAL, digest
from ingest import names, clean


def index_published(entries):
    published = {}
    for entry in entries:
        game = entry.get('game')
        if not game:
            continue
        if game in published:
            raise ValueError('duplicate published game ID: '+game)
        published[game] = entry
    return published


def verify(local=False):
    registry = json.loads((ROOT/'data/retained-english.json').read_text(encoding='utf-8'))
    lock = json.loads((ROOT/'data/sources.lock.json').read_text(encoding='utf-8'))
    entries = json.loads((ROOT/'v4/lookup.json').read_text(encoding='utf-8'))['entries'].values()
    published = index_published(entries)
    ids = set()
    for filename, sha in registry['locks'].items():
        if lock[filename]['sha256'] != sha:
            raise ValueError('source changed; review retained-English evidence: '+filename)
        if local and digest((LOCAL/filename).read_bytes()) != sha:
            raise ValueError('local source hash mismatch: '+filename)
    for item in registry['items']:
        game, label, category = item['game'], item['name'], item['category']
        if game in ids or item['source'] not in registry['sources']:
            raise ValueError('duplicate ID or missing evidence: '+game)
        ids.add(game)
        entry = published.get(game)
        if not entry or (entry['en'], entry['zh'], entry['source']) != (label, label, category):
            raise ValueError('published identity mismatch: '+game)
        if local:
            for language in ('en', 'zh'):
                matches = {clean(name) for cat, key, name, _ in names(category+'_'+language+'.json') if cat == category and key == game and clean(name)}
                if matches != {label}:
                    raise ValueError('DE identity mismatch: '+game+' '+language)
            wfcd = json.loads((LOCAL/'wfcd.json').read_text(encoding='utf-8'))
            if clean(wfcd.get(game, {}).get('name')) != label:
                raise ValueError('WFCD identity mismatch: '+game)
    return len(ids)


if __name__ == '__main__':
    import sys
    print('Reviewed IDs verified:', verify('--local' in sys.argv))
