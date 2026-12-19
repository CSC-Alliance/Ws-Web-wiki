"""Offline translator for local reviewers. Machine output never enters player-facing data."""
import argparse
import ctypes
import hashlib
import json
import os
import re
import sqlite3
from passages import STORE,digest
from modifiers import compare
from wiki import LOCAL,require,data

MODEL=LOCAL/'mt'
OUTPUT=LOCAL/'drafts.sqlite'
NUM=re.compile(r'[+-]?\d+(?:[.,]\d+)*%?')
VER='opus-en-zh-ab1bacf0-v1'
SENTENCE_BOUNDARY=re.compile(r'(?<=[.!?])\s+(?=[A-Z])')
UNSAFE_SENTENCE=re.compile(r'〔模板〕|[{}|<>]|https?://')


def load_model(device):
    manifest=data('translator.json')
    for f in manifest['files']:
        require(hashlib.sha256((MODEL/f['name']).read_bytes()).hexdigest()==f['sha256'],'model '+f['name'])
    if device=='cuda' and os.name=='nt':
        folder=LOCAL/'accelerate/nvidia/cublas/bin'
        if folder.exists():
            for dll in ('cublasLt64_12.dll','cublas64_12.dll'):
                ctypes.WinDLL(str(folder/dll))
    import ctranslate2 as ct
    import sentencepiece as sp
    return (ct.Translator(str(MODEL),device=device,compute_type='float16' if device=='cuda' else 'int8',intra_threads=3),
        *[sp.SentencePieceProcessor(model_file=str(MODEL/(f+'.spm'))) for f in ('source','target')])


def audit(en,zh,pairs):
    reasons=[]
    if compare(en,zh):
        reasons.append('number')
    if any(v not in zh for _,v in pairs):
        reasons.append('term')
    if not re.search('[一-龥]',zh) or re.search(r'(.{2,})\1{3}',zh) or len(zh)>len(en)*2:
        reasons.append('language')
    if re.search(r'\b(not|never|cannot|without|only|except|unless|no longer)\b',en,re.I):
        reasons.append('condition')
    return reasons


def segmentation(text):
    def accepts(sentence):
        sentence=sentence.strip(' •*#\t')
        if not (22<=len(sentence)<=420 and len(re.findall('[A-Za-z]+',sentence))>=5
                and sentence.count(':')<4 and not UNSAFE_SENTENCE.search(sentence)):
            return None
        return sentence

    def complete(sentence):
        return bool(re.search(r'[.!?][\"\'’”»)\]]*\s*$',sentence.strip()))

    for line in text.splitlines():
        if line.strip().startswith('〔表格行〕'):
            # Cell joins are preserved for context, but are not prose sentences.
            # Table cells need their own row/column aware review pass.
            continue
        fragments=line.split('〔模板〕')
        for index,fragment in enumerate(fragments):
            sentences=SENTENCE_BOUNDARY.split(fragment)
            if len(fragments)==1:
                candidates=sentences
            elif index==0:
                # A complete sentence before an unresolved template is safe to
                # retain; the marker must not suppress the preceding prose.
                candidates=sentences[:-1]
                if sentences and complete(sentences[-1]):
                    candidates.append(sentences[-1])
            else:
                # The first fragment after an unresolved template may depend on
                # its missing value. Resume only after the next clear sentence
                # boundary, while retaining later complete sentences.
                candidates=sentences[1:-1] if len(sentences)>1 else []
                if len(sentences)>1 and complete(sentences[-1]):
                    candidates.append(sentences[-1])
            for sentence in candidates:
                accepted=accepts(sentence)
                if accepted:
                    yield accepted


def prepare(db,src):
    db.executescript("""
        create table if not exists draft(key text primary key,en text,zh text,review text,engine text);
        drop table if exists position;
        create table position(id integer,rev integer,part integer,line integer,key text,terms text,
            primary key(id,part,line));""")
    words=dict(src.execute('select en,zh from lemma'))
    terms={}
    for key in sorted(words,key=len,reverse=True):
        if len(key)>3:
            terms.setdefault(key.split(' ')[0],[]).append(key)
    seen=set()
    with db:
        for pid,rev,part,plain in src.execute("""select id,rev,part,plain from section where length(plain)>20
               order by case when part=0 then 0 when heading='Acquisition' then 1 else 2 end,part,id"""):
            for i,s in enumerate(segmentation(plain)):
                pairs=[]
                for m in re.finditer(r'\b[A-Z]\w*',s):
                    for name in terms.get(m[0],[]):
                        end=m.start()+len(name)
                        if s.startswith(name,m.start()) and (end==len(s) or not s[end].isalnum()):
                            pairs.append([name,words[name]])
                            break
                label=json.dumps(pairs,ensure_ascii=False)
                k=digest(VER+'\0'+s+'\0'+label)
                if k not in seen:
                    db.execute('insert or ignore into draft values(?,?,null,null,?)',(k,s,VER))
                    seen.add(k)
                db.execute('insert into position values(?,?,?,?,?,?)',(pid,rev,part,i,k,label))
    db.execute('create index by_key on position(key)')
    db.commit()
    print('segments',len(seen),flush=True)


def run(device,budget):
    src=sqlite3.connect(STORE.as_uri()+'?mode=ro',uri=True)
    require(src.execute('select revision from source').fetchone()[0]==data('archive.json')['revision'],'source')
    db=sqlite3.connect(OUTPUT)
    prepare(db,src)
    t,s,d=load_model(device)
    rows=db.execute("""select p.key,en,terms from position p join draft using(key)
      where zh is null group by p.key order by min(p.line),min(p.rowid) limit ?""",(budget,)).fetchall()
    for i in range(0,len(rows),64):
        batch=rows[i:i+64]
        inputs=[['>>cmn_Hans<<']+s.encode(en,out_type=str) for _,en,_ in batch]
        results=t.translate_batch(inputs,beam_size=1,max_input_length=0,max_decoding_length=200,
            max_batch_size=1500,batch_type='tokens',disable_unk=True)
        with db:
            for (k,en,pairs),r in zip(batch,results):
                zh=d.decode(r.hypotheses[0])
                reasons=audit(en,zh,json.loads(pairs))
                if len(r.hypotheses[0])>=199:
                    reasons.append('length')
                db.execute('update draft set zh=?,review=? where key=?',(zh,','.join(reasons) or 'unchecked',k))
        if i%1280==0:
            print(i+len(batch),'/',len(rows),flush=True)
    print(db.execute("""select count(distinct p.id),count(distinct p.key) from position p join draft using(key)
                      where zh is not null""").fetchone())
    db.close()
    src.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',choices=['cpu','cuda'],default='cpu')
    parser.add_argument('--limit',type=int,default=128)
    args=parser.parse_args()
    require(args.limit>0,'limit')
    run(args.device,args.limit)
