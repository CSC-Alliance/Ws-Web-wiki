"""Second-pass terminology candidates. Offline translations never approve themselves."""
from collections import Counter
import json
import re
import sqlite3
from translate import OUTPUT,NUM,load_model,VER
from passages import digest
from wiki import LOCAL

TARGET=LOCAL/'second.sqlite'
# Case-sensitive labels for reviewer comparison. Discard nested terms like Vallis inside Orb Vallis.
WORDS={'Orokin':'奥罗金','Kuva':'赤毒','Railjack':'航道星舰','Narmer':'合一众','Eximus':'卓越者',
       'Orb Vallis':'奥布山谷','Dojo':'道场','Nightwave':'午夜电波','Plains of Eidolon':'夜灵平野',
       'Cambion Drift':'魔胎之境','The New War':'新纪之战','The Duviri Paradox':'双衍悖论',
       'The Hex':'六人组','The War Within':'内战','Parazon':'灭骸之刃','The Circuit':'无尽回廊',
       'Warframes':'战甲','Warframe':'战甲','Tenno':'Tenno','Tau':'Tau','Perita':'佩里塔',
       'Fornax':'熔城','The Deadlock Protocol':'僵局协议','Whispers in the Walls':'墙中低语',
       'Orokin Reactor':'奥罗金反应堆','Orokin Catalyst':'奥罗金催化剂','Orokin Ducats':'奥罗金杜卡德金币',
       'Forma':'Forma','Void Relics':'虚空遗物','Void Relic':'虚空遗物','Steel Path':'钢铁之路'}
PAT=re.compile(r'\b(?:'+'|'.join(map(re.escape,sorted(WORDS,key=len,reverse=True)))+r')\b')
VERSION=digest(VER+json.dumps(WORDS)+'-beam2-r1')
JUNK=re.compile(r'^(?:([\w-]{2,6}:){3,}|[{"\[]?\w+"?\s*:\s*["\[]|.*?/Lotus/|.*?(?:\d+px |\.png\b|\.ogg\b|\.jpg\b|\.webp\b))',re.I)


def mask(en):
    labels=[]
    def replace(m):
        labels.append(WORDS[m[0]])
        return ' '+str(831710+len(labels))+' '
    return PAT.sub(replace,en),labels


def recover(text,labels,en):
    for i,word in enumerate(labels,1):
        k=str(831710+i)
        if text.count(k)!=1:
            return None
        text=text.replace(k,word)
    if NUM.findall(text)!=NUM.findall(en) or not re.search('[一-龥]',text) or re.search(r'(.{2,})\1{3}',text):
        return None
    return text


def build():
    src=sqlite3.connect(OUTPUT.as_uri()+'?mode=ro',uri=True)
    db=sqlite3.connect(TARGET,timeout=120)
    db.execute('pragma journal_mode=wal')
    db.execute('create table if not exists retry(key text,version text,text text,primary key(key,version))')
    done={k for k, in db.execute('select key from retry where version=?',(VERSION,))}
    todo=[]
    for k,en,zh,review in src.execute('select key,en,zh,review from draft where key in (select key from position)'):
        if k in done or JUNK.search(en) or '8317' in en:
            continue
        masked,labels=mask(en)
        if any(zh.count(w)<n for w,n in Counter(labels).items()) or any(r in review for r in ('number','length','language')):
            todo.append((k,en,masked,labels))
    print('to retry',len(todo),flush=True)
    if not todo:
        return
    t,s,d=load_model('cuda')
    for i in range(0,len(todo),64):
        rows=todo[i:i+64]
        inputs=[['>>cmn_Hans<<']+s.encode(x,out_type=str) for _,_,x,_ in rows]
        out=t.translate_batch(inputs,beam_size=2,max_input_length=0,max_decoding_length=224,
            max_batch_size=1200,batch_type='tokens',disable_unk=True)
        with db:
            for (k,en,_,labels),r in zip(rows,out):
                text=recover(d.decode(r.hypotheses[0]),labels,en) if len(r.hypotheses[0])<223 else None
                db.execute('insert into retry values(?,?,?)',(k,VERSION,text))
        if i%2048==0:
            print(i+len(rows),flush=True)
    print(db.execute('select count(*),count(text) from retry where version=?',(VERSION,)).fetchone())
    db.close()


if __name__=='__main__':
    build()
