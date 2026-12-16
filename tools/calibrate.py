"""Local-only stratified calibration. Run against a fresh, hash-verified build."""
from collections import Counter
import json
import hashlib
import re
import sqlite3
from pathlib import Path
from ingest import read
from collect import LOCAL

# Reviewed pilot IDs, plus 81 dedicated probes. Positions 1–4 of each group are the smoke set.
GROUPS = {
    "战甲与装备": ("loki rhino brysko yareli vondar loki-system", "Warframes",
        "Ash|Atlas|Banshee|Baruuk|Caliban|Chroma|Citrine|Cyte-09|Dante|Equinox|Excalibur|Frost|Ivara|Mesa"),
    "Mod 与赋能": ("serration energize", "Upgrades",
        "Serration@3|Serration@5|Flow|Stretch|Intensify|Continuity|Redirection|Vitality|Streamline|Split Chamber|Point Strike|Vital Sense|Adaptation|Blind Rage|Transient Fortitude|Narrow Minded|Overextended|Heavy Caliber"),
    "任务与地区": ("racket psamathe stock", "Regions",
        "Fossa|Carpo|Malva|Cassini|Hydron|Hepit|Ukko|Io|Apollo|Mot|Cambria|Callisto|Lith|!Scaldra Screamer|!Scaldra Ti-92|!H-09 Apex|!Techrot Babau"),
    "材料与遗物": ("forma axi-a22 lith-a1 neurodes", "Resources",
        "Alloy Plate|Argon Crystal|Circuits|Control Module|Cryotic|Ferrite|Gallium|Morphics|Nano Spores|Neural Sensors|Orokin Cell|Oxium|Plastids|Polymer Bundle|Rubedo|Salvage"),
    "剧情与公告": ("wiki-move tau u45 waverider", "Keys",
        "Awakening|Angels of the Zariman|Apostasy Prologue|Call of the Tempestarii|Chains of Harrow|Heart of Deimos|Jade Shadows|Jade Shadows: Constellations|Natah|Patient Zero|The Duviri Paradox|The New War|The Second Dream|The War Within|The Old Peace|Whispers in the Walls")
}

# Explicit ID overrides for names that have multiple game objects.
RIFLE = '/Lotus/Upgrades/Mods/Rifle/'
FRAME = '/Lotus/Upgrades/Mods/Warframe/'
EXACT = {
    "Serration@3": RIFLE+"Beginner/WeaponDamageAmountModBeginner",
    "Serration@5": RIFLE+"Intermediate/WeaponDamageAmountModIntermediate",
    **{n:FRAME+k for n,k in zip("Flow Stretch Intensify Continuity Redirection Vitality Streamline Adaptation".split(),
        "AvatarPowerMaxMod AvatarAbilityRangeMod AvatarAbilityStrengthMod AvatarAbilityDurationMod AvatarShieldMaxMod AvatarHealthMaxMod AvatarAbilityEfficiencyMod AvatarResistanceOnDamageMod".split())},
    "Split Chamber": RIFLE+"WeaponFireIterationsMod", "Point Strike": RIFLE+"WeaponCritChanceMod",
    "Vital Sense": RIFLE+"WeaponCritDamageMod",
    "Polymer Bundle": "/Lotus/Types/Items/MiscItems/PolymerBundle",
    "Salvage": "/Lotus/Types/Items/MiscItems/Salvage",
}


def sample(db, first=False):
    out = []
    ingredients = Counter(i['ItemType'] for raw, in db.execute("select ingredients from recipes")
                          for i in json.loads(raw))
    for group,(ids,kind,more) in GROUPS.items():
        samples = ids.split() + more.split('|')
        if len(samples)!=20:
            raise ValueError(group)
        cat = 'Export'+kind
        records = {r['uniqueName']:r for r in read(cat+'_zh.json')[cat]}
        for idx, token in enumerate(samples[:4] if first else samples):
            pilot = db.execute("select body from articles where id=?",(token,)).fetchone()
            if pilot:
                c = json.loads(pilot[0])
                row = dict(id=token, game=c['game'], zh=c['zh'],en=c['en'], summary=c['summary'],
                           kind=c['type'], sources=c['sources'], state='pilot')
            elif token.startswith('!'):
                name = token[1:]
                hits = db.execute("""select count(*),count(distinct block),min(block) from rewards
                      where section='Mod Drops by Source' and origin=? and gate is not null""",(name,)).fetchone()
                if hits[1]!=1:
                    raise ValueError(name)
                row = dict(id='pool:'+name,game=None,zh=None,en=name,kind='敌人来源',
                           summary=f'{name} 的 Mod 奖励池有 {hits[0]} 条原始记录。表头和池内数值分开，不能据此推算单次击杀获得率。',
                           sources=['drops.html'],state='english-source',block=hits[2])
            else:
                matches = db.execute("select id,zh,en from terms where category=? and en=? collate nocase",
                                     (cat,token.split('@')[0])).fetchall()
                if token in EXACT:
                    matches = [m for m in matches if m[0]==EXACT[token]]
                if len(matches)!=1:
                    raise ValueError((token,matches))
                key,zh,en = matches[0]
                x = records[key]
                sources = [cat+'_en.json',cat+'_zh.json']
                if kind=='Warframes':
                    abilities = [s['abilityName'] for s in x['abilities']]
                    detail = '公开导出记录的技能包括'+'、'.join(abilities)+'。'
                elif kind=='Upgrades':
                    rank = x['fusionLimit']
                    if '@' in token and rank!=int(token.split('@')[1]):
                        raise ValueError(token)
                    detail = f'此游戏 ID 对应的最高等级为 {rank} 级，基础消耗为 {x["baseDrain"]}。'
                elif kind=='Regions':
                    detail = f'所属地区为{x["systemName"]}，导出中的敌人等级范围为 {x["minEnemyLevel"]} 至 {x["maxEnemyLevel"]} 级。'
                elif kind=='Resources':
                    detail = f'在固定制作快照中，此 ID 出现于 {ingredients[key]} 条配方材料记录。'
                    sources += ['ExportRecipes_en.json']
                else:
                    detail = '系列任务名称已按同一游戏 ID 对照。此索引不包含剧情结局。'
                row = dict(id='game:'+key,game=key,zh=zh,en=en,kind=kind,summary=zh+' · '+detail,
                           sources=sources,state='local-probe')
            for source in row['sources']:
                if not db.execute('select 1 from sources where id=?',(source,)).fetchone():
                    raise ValueError(source)
            row.update(group=group,wave=1 if idx<4 else 2)
            out.append(row)
    if len({r['id'] for r in out})!=len(out):
        raise ValueError('duplicate sample')
    return out


def calibrate(db):
    first = sample(db,True)
    rows = sample(db)
    if first != [r for r in rows if r['wave']==1]:
        raise ValueError('batch drift')
    body = json.dumps(rows,ensure_ascii=False,indent=2).encode()
    result = dict(phase1=len(first),total=len(rows),states=dict(Counter(x['state'] for x in rows)),
                  distribution=dict(Counter(x['group'] for x in rows)),bytes=len(body),
                  characters=sum(len(r['summary']) for r in rows),sha256=hashlib.sha256(body).hexdigest())
    (LOCAL/'review').mkdir(exist_ok=True)
    (LOCAL/'review'/'samples.json').write_bytes(body)
    return result


if __name__ == '__main__':
    from wiki import build
    db = sqlite3.connect(':memory:')
    build(db,True)
    print(json.dumps(calibrate(db),ensure_ascii=False))
