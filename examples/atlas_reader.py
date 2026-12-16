"""Read a pinned v2 snapshot from a directory or a trusted HTTPS base. Standard library only."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
from urllib.request import urlopen


def canon(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()


def digest(b):
    return sha256(b).hexdigest()


def norm(value):
    return ''.join(unicodedata.normalize('NFKC',value).lower().split())


def changes(old,new):
    return dict(added=sorted(new.keys()-old.keys()),removed=sorted(old.keys()-new.keys()),
                changed=sorted(i for i in old.keys() & new.keys() if old[i]!=new[i]))


class Atlas:
    def __init__(self,base,previous=None,read=None):
        def fetch(name):
            if str(base).startswith('https://'):
                with urlopen(str(base).rstrip('/')+'/'+name,timeout=20) as r:
                    if not r.url.startswith('https://'):
                        raise ValueError('HTTPS required')
                    return r.read(4194305)
            return (Path(base)/name).read_bytes()
        self.read=read or fetch
        raw=self.read('manifest.json')
        if len(raw)>65536:
            raise ValueError('large manifest')
        m=json.loads(raw)
        version=m.pop('version')
        if version!='v2-'+digest(canon(m))[:16] or m['schema']!=2:
            raise ValueError('unsupported manifest')
        required={'names.json',*('part-'+x+'.json' for x in '0123456789abcdef')}
        if set(m['files'])!=required or sum(v['count'] for v in m['files'].values())!=2*m['count']:
            raise ValueError('invalid file set')
        self.manifest=dict(m,version=version)
        self.version=version
        self.cache={k:v for k,v in (previous.cache.items() if previous else [])
                    if previous.manifest['files'][k]==m['files'][k]}
        self.names=self._file('names.json')
        if len(self.names)!=m['count']:
            raise ValueError('index size')
        self.index=defaultdict(set)
        for i,row in self.names.items():
            if not re.fullmatch('[a-f0-9]{16}',i) or len(row)!=5 or not re.fullmatch('[a-f0-9]{64}',row[4]):
                raise ValueError('bad index')
            for value in row[:2]:
                self.index[norm(value)].add(i)

    def _file(self,name):
        if name not in self.cache:
            spec=self.manifest['files'][name]
            raw=self.read(name)
            if len(raw)!=spec['bytes'] or len(raw)>4194304 or digest(raw)!=spec['sha256']:
                raise ValueError('integrity mismatch '+name)
            if len(json.loads(raw))!=spec['count']:
                raise ValueError('file count')
            self.cache[name]=raw
        return json.loads(self.cache[name])

    def search(self,q):
        key=norm(q)
        ids=[key] if key in self.names else sorted(self.index.get(key,()))
        return dict(status='match' if len(ids)==1 else 'choose' if ids else 'missing',
                    ids=ids,version=self.version)

    def get(self,i):
        return self.batch([i])[0]

    def batch(self,ids):
        parts={}
        result=[]
        for i in ids:
            if i not in self.names:
                raise KeyError(i)
            if i[0] not in parts:
                parts[i[0]]=self._file('part-'+i[0]+'.json')
            card=parts[i[0]][i]
            row=self.names[i]
            if (i!=card['id'] or digest(card['game'].encode())[:16]!=i or not card['summary']
                    or row!=[card['zh'],card['en'],card['kind'],card.get('variant',''),digest(canon(card))]):
                raise ValueError('inconsistent record '+i)
            result.append(card)
        return result

    def all(self):
        return self.batch(sorted(self.names))


if __name__=='__main__':
    import sys
    atlas=Atlas(sys.argv[1])
    result=atlas.search(sys.argv[2])
    if result['status']=='match':
        result['entry']=atlas.get(result['ids'][0])
    elif result['ids']:
        result['choices']={k:atlas.names[k][:4] for k in result['ids']}
    print(json.dumps(result,ensure_ascii=False,indent=2))
