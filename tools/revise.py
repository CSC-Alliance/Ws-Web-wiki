"""Second-pass terminology candidates. Offline translations never approve themselves."""
from collections import Counter
import json
import re
import sqlite3
from translate import OUTPUT,load_model,VER
from passages import digest
from wiki import LOCAL
from modifiers import compare, missing_restrictions

TARGET=LOCAL/'second.sqlite'
# Case-sensitive labels for reviewer comparison. Discard nested terms like Vallis inside Orb Vallis.
# DE PublicExport stable-ID mappings; source file hashes are pinned in data/sources.lock.json.
# ExportGear /LibraryScanner = Synthesis Scanner; /Scanner = Codex Scanner.
# ExportResources /LibraryScannerEnemyWeaknessUpgrade = Data-Parse Widget.
# The generic "Codex" is 资料库 in the localized Codex Scanner description, while the full
# item name "Codex Scanner" is 扫描器. Longest-first matching keeps the two meanings distinct.
# ExportCustoms Helios Deluxe Sentinel cosmetic IDs map "Tau System" to "Tau 星系" in DE's zh export.
WORDS={'Orokin':'奥罗金','Kuva':'赤毒','Railjack':'航道星舰','Narmer':'合一众','Eximus':'卓越者',
       'Codex Scanner':'扫描器','Codex':'资料库','Synthesis Scanner':'结合扫描器',
       'Data-Parse Widget':'数据解析改造器',
       'Orb Vallis':'奥布山谷','Dojo':'道场','Nightwave':'午夜电波','Plains of Eidolon':'夜灵平野',
       'Cambion Drift':'魔胎之境','The New War':'新纪之战','The Duviri Paradox':'双衍悖论',
       'The Hex':'六人组','The War Within':'内战','Parazon':'灭骸之刃','The Circuit':'无尽回廊',
       'Warframes':'战甲','Warframe':'战甲','Tenno':'Tenno','Tau Systems':'Tau Systems',
       'Tau System':'Tau 星系','Tau':'Tau','Perita':'佩里塔',
       'Archimedean Yonta':'哲士扬塔','Yonta':'扬塔',
       "Zariman Ten Zero's":'扎里曼号的','Zariman Ten Zero’s':'扎里曼号的',
       'Zariman Ten Zero':'扎里曼号',
       'Xenoflora Decorations':'异星花装饰','Xenoflora Decoration':'异星花装饰',
       'Xenoflora Patch':'异星花丛','Xenoflora':'异星花',
       'xenoflora patches':'异星花丛','xenoflora patch':'异星花丛','xenoflora':'异星花',
       'The Old Peace':'旧日和平','Dark Refractory':'深溯池','Sentients':'Sentients','Sentient':'Sentient',
       'Caliban Prime':'Caliban Prime','Mag Prime':'Mag Prime',
       'Tauron Strikes':'Tauron 打击','Tauron Strike':'Tauron 打击',
       'Tauron strikes':'Tauron 打击','Tauron strike':'Tauron 打击',
       'TAURON STRIKES':'Tauron 打击','TAURON STRIKE':'Tauron 打击',
       'Thara Tauron Strike':'狂勇 Tauron 打击','Nidri Tauron Strike':'义决 Tauron 打击',
       'Lorak Tauron Strike':'落书 Tauron 打击','Vexoric Tauron Strike':'断命 Tauron 打击',
       'Cogron Tauron Strike':'克戎 Tauron 打击',
       'Tauron Strike Charge Rate':'Tauron 打击充能速率',
       'Tauron strike charge rate':'Tauron 打击充能速率',
       'TAURON STRIKE CHARGE RATE':'Tauron 打击充能速率',
       'Tauron Strike Initial Charge':'Tauron 打击初始充能',
       'Tauron strike initial charge':'Tauron 打击初始充能',
       'TAURON STRIKE INITIAL CHARGE':'Tauron 打击初始充能',
       'Tauron Strike meter':'Tauron 打击充能计量表',
       'Tauron strike meter':'Tauron 打击充能计量表',
       'TAURON STRIKE METER':'Tauron 打击充能计量表',
       'Tauron Strike Charge':'Tauron 打击充能','Tauron strike charge':'Tauron 打击充能',
       'TAURON STRIKE CHARGE':'Tauron 打击充能',
       'Lyroic Bridge':'抒情桥','Ren Hypercore':'人格超核','Ascaris Prime':'蛔虫 Prime',
       'Tektolyst Artifacts':'工匠使文物','Tektolyst Artifact':'工匠使文物',
       'tektolyst artifacts':'工匠使文物','tektolyst artifact':'工匠使文物',
       'Tektolyst Mods':'工匠使 Mod','Tektolyst Mod':'工匠使 Mod',
       'tektolyst mods':'工匠使 Mod','tektolyst mod':'工匠使 Mod',
       'The Perita Rebellion':'佩里塔叛乱','the Perita Rebellion':'佩里塔叛乱',
       'THE PERITA REBELLION':'佩里塔叛乱','Perita Rebellion':'佩里塔叛乱',
       'perita rebellion':'佩里塔叛乱','PERITA REBELLION':'佩里塔叛乱',
       'have a chance to drop':'有几率掉落','has a chance to drop':'有几率掉落',
       'Have a chance to drop':'有几率掉落','Has a chance to drop':'有几率掉落',
       'Vanguard':'先锋','vanguard':'先锋',
       'Focus Points':'专精点数','Focus points':'专精点数','focus points':'专精点数',
       'Arcane Enhancements':'赋能','Arcane Enhancement':'赋能',
       'Arcane enhancements':'赋能','Arcane enhancement':'赋能',
       'ARCANE ENHANCEMENTS':'赋能','ARCANE ENHANCEMENT':'赋能',
       'Focus Nodes':'专精学派节点','Focus Node':'专精学派节点',
       'focus nodes':'专精学派节点','focus node':'专精学派节点',
       'FOCUS NODES':'专精学派节点','FOCUS NODE':'专精学派节点',
       'Ammo Efficiency':'弹药效率','Ammo efficiency':'弹药效率',
       'ammo efficiency':'弹药效率','AMMO EFFICIENCY':'弹药效率',
       'Status Chance':'触发几率','Status chance':'触发几率',
       'status chance':'触发几率','STATUS CHANCE':'触发几率',
       'Invisibility':'隐身','invisibility':'隐身','INVISIBILITY':'隐身',
       'Warframe weapons':'战甲武器','Warframe Weapons':'战甲武器',
       'WARFRAME WEAPONS':'战甲武器','Amps':'增幅器','Amp':'增幅器',
       'amps':'增幅器','amp':'增幅器','AMPS':'增幅器','AMP':'增幅器',
       "Operator's":'指挥官的','Operator’s':'指挥官的',
       "operator's":'指挥官的','operator’s':'指挥官的',
       'the Operator':'指挥官','The Operator':'指挥官','THE OPERATOR':'指挥官',
       'Operator':'指挥官','operator':'指挥官','OPERATOR':'指挥官',
       'the Void':'虚空','The Void':'虚空','THE VOID':'虚空','Void':'虚空',
       'Madurai Tauron Strike':'狂勇 Tauron 打击',
       'Naramon Tauron Strike':'断命 Tauron 打击',
       'Unairu Tauron Strike':'克戎 Tauron 打击',
       'Vazarin Tauron Strike':'义决 Tauron 打击',
       'Zenurik Tauron Strike':'落书 Tauron 打击',
       "Madurai's Tauron Strike":'狂勇 Tauron 打击',
       "Naramon's Tauron Strike":'断命 Tauron 打击',
       "Unairu's Tauron Strike":'克戎 Tauron 打击',
       "Vazarin's Tauron Strike":'义决 Tauron 打击',
       "Zenurik's Tauron Strike":'落书 Tauron 打击',
       'Madurai’s Tauron Strike':'狂勇 Tauron 打击',
       'Naramon’s Tauron Strike':'断命 Tauron 打击',
       'Unairu’s Tauron Strike':'克戎 Tauron 打击',
       'Vazarin’s Tauron Strike':'义决 Tauron 打击',
       'Zenurik’s Tauron Strike':'落书 Tauron 打击',
       'Commandeered Primes':'被控制的 Prime 战甲',
       'Commandeered Prime':'被控制的 Prime 战甲',
       'commandeered primes':'被控制的 Prime 战甲',
       'commandeered prime':'被控制的 Prime 战甲',
       'Prime Vanguards':'Prime 先锋',
       'Prime Vanguard':'Prime 先锋',
       'prime vanguards':'Prime 先锋','prime vanguard':'Prime 先锋',
       'Hunhullus':'英魂统使','hunhullus':'英魂统使',
       'Dactolyst':'指节使','dactolyst':'指节使',
       'Focus Convergence Orbs':'专精球','Focus Convergence Orb':'专精球',
       'focus convergence orbs':'专精球','focus convergence orb':'专精球',
       'Thara Tauron Strike Charge':'狂勇 Tauron 打击充能',
       'Nidri Tauron Strike Charge':'义决 Tauron 打击充能',
       'Lorak Tauron Strike Charge':'落书 Tauron 打击充能',
       'Vexoric Tauron Strike Charge':'断命 Tauron 打击充能',
       'Cogron Tauron Strike Charge':'克戎 Tauron 打击充能',
       'Focus Schools':'专精学派','Focus School':'专精学派',
       'Focus schools':'专精学派','Focus school':'专精学派',
       'FOCUS SCHOOLS':'专精学派','FOCUS SCHOOL':'专精学派',
       'Fornax':'熔城','The Deadlock Protocol':'僵局协议','Whispers in the Walls':'墙中低语',
       'Orokin Reactor':'奥罗金反应堆','Orokin Catalyst':'奥罗金催化剂','Orokin Ducats':'奥罗金杜卡德金币',
       'Forma':'Forma','Void Relics':'虚空遗物','Void Relic':'虚空遗物','Steel Path':'钢铁之路',
       'Foundry':'铸造厂','Market':'商店','Platinum':'白金','Credits':'现金','Resources':'资源',
       'Assassination missions':'刺杀任务','Assassination':'刺杀','Quests':'系列任务','Quest':'系列任务',
       'Clan Dojo research':'氏族道场研究','Clan Dojo':'氏族道场','Clan':'氏族',
       'main blueprint':'主蓝图','component blueprints':'部件蓝图','component blueprint':'部件蓝图',
       'component parts':'部件','Warframe storage slot':'战甲槽位','storage slots':'槽位','storage slot':'槽位'}
PAT=re.compile(r'\b(?:'+'|'.join(map(re.escape,sorted(WORDS,key=len,reverse=True)))+r')\b')
VERSION=digest(VER+json.dumps(WORDS)+'-beam2-r7')
RESIDUE=re.compile(r'(?i)(?:ZXQ|QXZ|(?<![A-Za-z0-9])XZ(?![A-Za-z0-9]))')
JUNK=re.compile(r'^(?:([\w-]{2,6}:){3,}|[{"\[]?\w+"?\s*:\s*["\[]|.*?/Lotus/|.*?(?:\d+px |\.png\b|\.ogg\b|\.jpg\b|\.webp\b))',re.I)


def mask(en):
    labels=[]
    def replace(m):
        labels.append(WORDS[m[0]])
        return ' ZXQ'+str(831710+len(labels))+'QXZ '
    return PAT.sub(replace,en),labels


def valid_candidate(en,text):
    return bool(text and re.search('[一-龥]',text)
                and not RESIDUE.search(text)
                and not re.search(r'(.{2,})\1{3}',text)
                and not compare(en,text)
                and not missing_restrictions(en,text))


def recover(text,labels,en):
    for i,word in enumerate(labels,1):
        k='ZXQ'+str(831710+i)+'QXZ'
        if text.count(k)!=1 or k+'号' in text:
            return None
        text=text.replace(k,word)
    return text if valid_candidate(en,text) else None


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
