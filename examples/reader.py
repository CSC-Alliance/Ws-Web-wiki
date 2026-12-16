"""Python 3.10+ • public v1 reader and offline QQ reply example. No third-party packages."""
import hashlib
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path


def load(base, previous=None):
    def read(name):
        if str(base).startswith(('https://','http://127.0.0.1:')):
            with urllib.request.urlopen(str(base).rstrip('/')+'/'+name,timeout=15) as response:
                return response.read(4_194_305)
        return (Path(base)/name).read_bytes()

    m = json.loads(read('manifest.json'))
    if (m['schema']!=1 or m['path']!='catalog.json' or m['update']!='full'
            or m['bytes']>4_194_304 or m['version']!='v1-'+m['sha256'][:16]):
        raise ValueError('unsupported manifest')
    if previous and m == previous['manifest']:
        return previous
    raw=read('catalog.json')
    if len(raw)!=m['bytes'] or hashlib.sha256(raw).hexdigest()!=m['sha256']:
        raise ValueError('catalog integrity mismatch')
    data=json.loads(raw)
    if data['schema']!=1 or len(data['entries'])!=m['entries']:
        raise ValueError('incompatible catalog')
    for key,entry in data['entries'].items():
        if entry['id']!=key or key in m['removed'] or not entry['summary']:
            raise ValueError(key)
    return dict(data,manifest=m)


def search(book,term):
    key=''.join(unicodedata.normalize('NFKC',term).casefold().split()).rstrip('?')
    if key in book['exclusions']:
        link,reason=book['exclusions'][key]
        return dict(status='conflict',ids=[],see=link,reason=reason)
    ids=book['index'].get(key,[])
    return dict(status='match' if len(ids)==1 else 'choose' if ids else 'missing',ids=ids)


def reply(book,term,site=None):
    """Format only. Never posts messages."""
    result=search(book,term)
    if not result['ids']:
        return result.get('reason','当前试点未收录该查询。')
    entries=[book['entries'][k] for k in result['ids']]
    if len(entries)>1:
        return '请选择　'+' / '.join(e['zh']+' · '+e.get('variant',e['type']) for e in entries)
    e=entries[0]
    link=site+'#entry/'+e['id'] if site else 'ID '+e['id']
    sources=' '.join(book['sources'][s]['url'] for s in e['sources'])
    return f"{e['zh']} · {e['en']}\n{e['summary']}\nCSC-Alliance · {link}\n{sources}"


if __name__=='__main__':
    print(reply(load(sys.argv[1]),sys.argv[2]))
