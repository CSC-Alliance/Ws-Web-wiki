"""Factual page locators and original reading notes. No credentials or dependencies."""
import json
import hashlib
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen


def norm(value):
    return ' '.join(unicodedata.normalize('NFKC',value).lower().replace('_',' ').split())


def link(title,revision):
    return 'https://wiki.warframe.com/w/'+quote(title)+'?oldid='+str(revision)


class Reference:
    def __init__(self,base,atlas=None,read=None):
        def fetch(name):
            if str(base).startswith('https://'):
                with urlopen(str(base).rstrip('/')+'/'+name,timeout=25) as res:
                    if not res.url.startswith('https://'):
                        raise ValueError('HTTPS required')
                    return res.read(4194305)
            return (Path(base)/name).read_bytes()
        self.read=read or fetch
        m=json.loads(self.read('manifest.json'))
        version=m.pop('version')
        token=(json.dumps(m,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
        if m.get('schema')!=3 or version!='v3-'+hashlib.sha256(token).hexdigest()[:16]:
            raise ValueError('unknown manifest')
        if atlas and m['atlas']!=atlas.version:
            raise ValueError('incompatible atlas')
        self.manifest=dict(m,version=version)
        self._cache={}
        self.pages=self._load('pages')
        self.guides=self._load('guides')
        self.index=defaultdict(set)
        for i,(t,r,dest,zh,anchor) in self.pages.items():
            if not i.isdecimal() or not t or not r or dest and str(dest) not in self.pages:
                raise ValueError('invalid citation')
            for q in (t,zh,*self.guides.get(i,{}).get('aliases',[])):
                if q:
                    self.index[norm(q)].add(i)

    def _load(self,key):
        if key not in self._cache:
            name=key+'.json'
            meta=self.manifest['files'][name]
            raw=self.read(name)
            if len(raw)!=meta['bytes'] or len(raw)>4194304 or hashlib.sha256(raw).hexdigest()!=meta['sha256']:
                raise ValueError('integrity mismatch')
            obj=json.loads(raw)
            if len(obj)!=meta['count']:
                raise ValueError('invalid count')
            self._cache[key]=obj
        return self._cache[key]

    def search(self,q):
        return sorted(self.index.get(norm(q),()))

    def page(self,pid):
        i=str(pid)
        title,rev,dest,zh,anchor=self.pages[i]
        return dict(id=i,title=title,revision=rev,url=link(title,rev),label=zh,
                    target=dest,anchor=anchor,guide=self.guides.get(i),
                    snapshot=self.manifest['snapshot'],source=self.manifest['attribution'])

    def relation(self,game):
        return {k:self._load(k).get(game,[]) for k in ('uses','skills')}

    def heading(self,title):
        return self._load('headings').get(title,title)

    def metrics(self,card_id):
        return self._load('metrics').get(card_id)
