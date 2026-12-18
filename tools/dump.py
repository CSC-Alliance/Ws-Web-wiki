"""Stream a reviewed current-revision English MediaWiki XML file into local batches."""
import argparse
import bz2
import gzip
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from revisions import stage
from wiki import LOCAL,require


def records(stream):
    stack=[]
    seen=set()
    checked=False
    for event,node in ET.iterparse(stream,events=('start','end')):
        tag=node.tag.rsplit('}',1)[-1]
        if event=='start':
            if not stack:
                require(tag=='mediawiki' and node.get('{http://www.w3.org/XML/1998/namespace}lang')=='en','English export required')
            stack.append(node)
            continue
        stack.pop()
        if len(stack)!=1:
            continue
        if tag=='siteinfo':
            host=urlsplit(node.findtext('{*}base','')).hostname
            require(host=='wiki.warframe.com','wrong site')
            checked=True
        if tag=='page' and node.findtext('{*}ns')=='0':
            require(checked,'siteinfo first')
            pid=int(node.findtext('{*}id'))
            require(pid>0 and pid not in seen,'duplicate page')
            seen.add(pid)
            revisions=node.findall('{*}revision')
            require(len(revisions)==1,'current revisions only')
            r=revisions[0]
            body=r.find('{*}text')
            require(body is not None and 'deleted' not in body.attrib,'missing text')
            raw=body.text or ''
            content=raw.encode('utf8')
            require(len(content)<=12000000 and int(body.get('bytes',len(content)))==len(content),'size')
            if sha:=r.findtext('{*}sha1'):
                require(int(sha,36)==int(hashlib.sha1(content).hexdigest(),16),'MediaWiki sha1')
            yield dict(pageid=pid,revid=int(r.findtext('{*}id')),ns=0,title=node.findtext('{*}title'),
                       timestamp=r.findtext('{*}timestamp'),content=raw,sha256=hashlib.sha256(content).hexdigest())
        stack[0].remove(node)
    require(checked and seen,'no main pages')


def run(path,source,identity_review=None):
    require(source.strip(),'source review')
    if identity_review is not None:
        require(isinstance(identity_review,dict) and isinstance(identity_review.get('pages'),dict)
                and bool(identity_review['pages']),
                'identity review file')
        require(all(str(pid).isdecimal() and isinstance(review,dict)
                    for pid,review in identity_review['pages'].items()),'identity review pages')
    with path.open('rb') as f:
        signature=hashlib.file_digest(f,'sha256').hexdigest()
    dest=LOCAL/'imports'/signature/hashlib.sha256(source.encode()).hexdigest()
    dest.mkdir(parents=True,exist_ok=True)
    opener={'.gz':gzip.open,'.bz2':bz2.open}.get(path.suffix,open)
    chunks=[]
    reviewed_page_ids=set()
    def flush(rows):
        batch=dest/('%05d.json'%len(chunks))
        payload=dict(site='wiki.warframe.com',sourceReview=source,pages=rows)
        if identity_review:
            ids={str(row['pageid']) for row in rows}
            reviewed={pid:review for pid,review in identity_review['pages'].items() if pid in ids}
            if reviewed:
                payload['identityReview']=dict(pages=reviewed)
                reviewed_page_ids.update(reviewed)
        batch.write_text(json.dumps(payload,ensure_ascii=False),'utf8',newline='\n')
        chunks.append(batch)
    with opener(path,'rb') as stream:
        buf=[]
        size=0
        for row in records(stream):
            buf.append(row)
            size+=len(row['content'].encode('utf8'))
            if len(buf)>=1000 or size>=5_000_000:
                flush(buf)
                buf=[]
                size=0
        if buf:
            flush(buf)
    require(reviewed_page_ids==set(identity_review['pages']) if identity_review else not reviewed_page_ids,
            'identity review page missing from export')
    totals={}
    for batch in chunks:
        stage(batch)
        report=LOCAL/'revisions'/hashlib.sha256(batch.read_bytes()).hexdigest()/'review.json'
        for item in json.loads(report.read_text('utf8'))['pages'].values():
            k=item['status']
            totals[k]=totals.get(k,0)+1
    summary=dict(inputSha256=signature,sourceReview=source,counts=totals,batches=len(chunks))
    (dest/'complete.json').write_text(json.dumps(summary,ensure_ascii=False),'utf8')
    print(summary)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('path',type=Path)
    cli.add_argument('--source',required=True)
    cli.add_argument('--identity-review',type=Path)
    a=cli.parse_args()
    review=json.loads(a.identity_review.read_text('utf8')) if a.identity_review else None
    run(a.path,a.source,review)
