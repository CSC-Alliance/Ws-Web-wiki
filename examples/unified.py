"""One fixed commit, no account or runtime service. Public data only."""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import hashlib
import json
import unicodedata


def norm(text):
    return ''.join(unicodedata.normalize('NFKC',text).lower().split()).rstrip('?')


class Query:
    def __init__(self,root):
        def read(path):
            if str(root).startswith('https://'):
                with urlopen(root.rstrip('/')+'/'+path,timeout=40) as r:
                    return r.read(8_000_000)
            return (Path(root)/path).read_bytes()
        m=json.loads(read('v4/manifest.json'))
        if m['schema']!=4 or m['version']!='v4-'+m['sha256'][:16]:
            raise ValueError('schema')
        self.manifest=m
        def checked(name,size,h):
            raw=read(name)
            if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=h:
                raise ValueError('integrity '+name)
            return json.loads(raw)
        self.book=checked('v4/lookup.json',m['bytes'],m['sha256'])
        self.pages=checked('v3/pages.json',m['wikiBytes'],m['wikiHash'])
        if len(self.book['entries'])!=m['entries']:
            raise ValueError('count')
        self.byname={}
        for k,r in self.pages.items():
            for n in {r[0].replace('_',' '),r[3]}-{''}:
                self.byname.setdefault(norm(n),[]).append('wiki:'+k)

    def resolve(self,query):
        q=norm(query)
        if not q:
            return dict(status='missing',ids=[])
        if q.startswith('wiki:'):
            value=q[5:]
            ids=[q] if value in self.pages else self.byname.get(norm(value.replace('_',' ')),[])
        elif q.startswith('id:'):
            ids=[q[3:]] if q[3:] in self.book['entries'] else []
        elif q in self.book['exclusions']:
            see,reason=self.book['exclusions'][q]
            return dict(status='conflict',ids=[],see=see,reason=reason)
        else:
            ids=self.book['index'].get(q) or self.byname.get(q,[])
        return dict(status='match' if len(ids)==1 else 'choose' if ids else 'missing',ids=ids)

    def get(self,key):
        if not key.startswith('wiki:'):
            return self.book['entries'].get(key)
        r=self.pages.get(key[5:])
        if not r:
            return None
        return dict(id=key,en=r[0],zh=r[3],revision=r[1],target=r[2],anchor=r[4],type='维基索引',
            path='#wiki/'+quote(r[0],safe="~()*!.'-_"))

    def frames(self,filter_id='all'):
        """Filter only explicitly reviewed families, without guessing by item names."""
        info=self.book['foundry']
        if filter_id not in info['filters']:
            raise ValueError('filter')
        return sorted((key for key,p in info['plans'].items() if filter_id=='all' or filter_id in p['filters']),
                      key=lambda k:self.get(k)['en'])

    def blueprints(self,entry_id):
        info=self.book['foundry']
        item=self.get(entry_id)
        if not item or not item.get('family'):
            return None
        k=item['family']
        parts=[dict(p,routes=[info['rules'][t] for t in p['routes']],
                    path='#entry/'+k+'?piece='+p['entry']) for p in info['frames'][k]]
        selected=next((p['entry'] for p in parts if entry_id==p['entry'] or item.get('game')==p['recipe']),None)
        return dict(frame=k,parts=parts,selected=selected if k!=entry_id else None,plan=info['plans'][k])

    def blueprint(self,query):
        match=self.resolve(query)
        if match['status']!='match':
            return dict(**match,foundry=None)
        result=self.blueprints(match['ids'][0])
        if result:
            key=norm(query)
            selected=self.book['foundry']['targets'].get(key,result['selected'])
            result['selected']=selected
            result['path']='#entry/'+result['frame']+('?piece='+selected if selected else '')
        return dict(**match,foundry=result)

    def skill(self,frame_id,slot):
        if not isinstance(frame_id,str) or type(slot) is not int or not 1<=slot<=4:
            raise ValueError('skill')
        key=(self.get(frame_id) or {}).get('skillSlots',{}).get(str(slot))
        return self.get(key) if key else None

    def recall(self,key,pool):
        entry=self.get('perita-rebellion')
        path=next((p for p in entry['reading']['paths'] if p['key']==key),None) if entry else None
        if not path or pool not in ('A','B','C'):
            raise ValueError('recall')
        return dict(origin=path['origin'],pool=pool,rows=path['pools'][pool],sources=entry['reading']['sources'],
                    path=entry['path']+'?recall='+key+'&pool='+pool)

    def lookup(self,queries,kind=None):
        """Bounded exact lookup. Preserve repeated questions, ambiguity and conflicts."""
        if not isinstance(queries,list) or not 1<=len(queries)<=100 or not all(
            isinstance(s,str) and 0<len(s.strip()) and len(s)<=256 for s in queries):
            raise ValueError('queries')
        if kind is not None and (not isinstance(kind,str) or not kind.strip()):
            raise ValueError('kind')
        out=[]
        for query in queries:
            result=self.resolve(query)
            options=[]
            for key in result['ids']:
                entry=self.get(key)
                if kind is not None and kind!=entry['type']:
                    continue
                options.append({k:entry[k] for k in ('id','type','en','zh','variant','summary','path',
                               'revision','target','anchor') if k in entry})
            status=result['status']
            if status!='conflict':
                status='match' if len(options)==1 else 'choose' if options else 'missing'
            out.append(dict(query=query,status=status,options=options,
                            **{k:result[k] for k in ('reason','see') if k in result}))
        return dict(version=self.manifest['version'],results=out)
