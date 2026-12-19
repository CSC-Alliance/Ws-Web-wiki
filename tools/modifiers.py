"""Bilingual modifier checks for local translation and editorial review.

Only bind a value when its clause identifies the attribute unambiguously.
The English text and all expected values come from the stored source.
"""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata
from counts import counts, WORDS, ZH


# The first Chinese name is used in the correction prompt. Longer aliases win.
ATTRIBUTES = (
    ("ammo efficiency", "弹药效率"),
    ("ammo maximum", "弹药上限", "最大弹药量"),
    ("magazine capacity", "弹匣容量", "弹夹容量"),
    ("critical chance", "暴击几率", "暴击率", "暴击概率"),
    ("critical damage", "暴击伤害", "暴伤"),
    ("status chance", "触发几率", "触发率", "触发概率"),
    ("status duration", "触发时间", "触发持续时间", "异常状态持续时间"),
    ("combo duration", "连击持续时间"),
    ("base damage", "基础伤害"),
    ("damage reduction", "伤害减免", "减伤"),
    ("damage resistance", "伤害抗性"),
    ("damage", "伤害"),
    ("multishot", "多重射击"),
    ("zoom", "变焦"),
    ("recoil", "武器后坐力", "后坐力"),
    ("fire rate", "射速"),
    ("reload speed", "装填速度", "换弹速度"),
    ("attack speed", "攻击速度", "攻速"),
    ("ability strength", "技能强度"),
    ("ability efficiency", "技能效率"),
    ("ability range", "技能范围"),
    ("ability duration", "技能持续时间"),
    ("casting speed", "施放速度", "施法速度", "技能施放速度"),
    ("sprint speed", "冲刺速度"),
    ("movement speed", "移动速度"),
    ("health", "生命值", "生命"),
    ("armor", "护甲"),
    ("oxygen", "氧气", "氧气量"),
    ("shields", "护盾", "护盾值"),
    ("max shields", "最大护盾", "最大护盾值"),
    ("base shields", "基础护盾", "基础护盾值"),
    ("energy capacity", "能量容量", "能量上限", "最大能量"),
    ("energy", "能量"),
    ("duration", "持续时间"),
    ("range", "范围"),
    ("affinity range", "经验共享范围"),
    ("radius", "半径"),
    ("delay", "延迟", "间隔"),
    ("cooldown", "冷却时间", "冷却"),
    ("punch through", "穿透"),
    ("projectile speed", "弹道速度", "投射物速度"),
    ("resource drop chance", "资源掉落几率", "资源掉落率"),
    ("mod drop chance", "mod 掉落几率", "mod掉落几率", "mod 掉落率"),
)
DISPLAY = {key: name for key, name, *_ in ATTRIBUTES}
VALUE = re.compile(r'[+-]?(?:[0-9]+(?:[.,][0-9]+)*|\.[0-9]+)%?')
BREAK = re.compile(r'(?<!\d)[,.]|[,.](?!\d)|[;。！!、\n]|\b(?:and|while|but|whereas)\b|以及|并且|同时|和|与|及|并|且|而')
LOWER = re.compile(r'\b(?:decreas\w*|reduc\w*|lose|loses|lost|lower\w*)\b|降低|下降|减少|损失|削减')
UPPER = re.compile(r'\b(?:increas\w*|gain\w*|raise\w*|boost\w*)\b|提高|增加|提升|获得|加成|上升')
UNITS = (
    ('秒', re.compile(r'\s*(?:[-‐‑]?seconds?\b|s\b|秒)', re.ASCII)),
    ('米', re.compile(r'\s*(?:[-‐‑]?meters?\b|m\b|米)', re.ASCII)),
    ('分钟', re.compile(r'\s*(?:[-‐‑]?minutes?\b|min\b|分钟)', re.ASCII)),
    ('倍', re.compile(r'\s*(?:x\b|×|倍)', re.ASCII)),
)


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold().replace('−', '-')
    text = re.sub(r'(?<=\d)\s+%', '%', text)
    return re.sub(r'([+-])[ \t]+(?=\d)', r'\1', text)


@lru_cache(maxsize=32)
def vocabulary(extra, lang):
    names = {}
    for key, *aliases in ATTRIBUTES:
        for name in aliases if lang == 'zh' else [key]:
            names[name] = key
    if lang == 'en':
        names['shield'] = 'shields'
        names['ammunition efficiency'] = 'ammo efficiency'
        names['critical multiplier'] = 'critical damage'
        names['maximum energy reserve'] = 'energy capacity'
        names['energy max'] = 'energy capacity'
    else:
        names['暴击倍率'] = 'critical damage'
    for en, zh in extra:
        if en and zh:
            names.setdefault(normalize(zh if lang == 'zh' else en), normalize(en))
    # Limit single-letter labels to explicit formula variables followed by numbers.
    words = '|'.join(re.escape(name) for name in sorted(names, key=len, reverse=True))
    if lang == 'en':
        words = rf'(?<![a-z])(?:{words})(?![a-z])'
    return names, re.compile(rf'{words}|(?<![a-z0-9])[a-z](?=\s*(?:[:=]|[+-]\s*\d))', re.ASCII)


@dataclass(frozen=True)
class Binding:
    label: str
    amount: str
    direction: int


def unit_for(text, value):
    if value.start() and value[0][0].isdigit() and re.fullmatch('[a-z]', text[value.start()-1]):
        return ''
    return next((unit for unit, rule in UNITS if rule.match(text, value.end())), '')


def ranked(text, lang, extra):
    """Recognize one modifier with an increment, a maximum and its rank."""
    names, pattern = vocabulary(extra, lang)
    labels = [names.get(m[0], m[0]) for m in pattern.finditer(text)]
    if len(labels) != 1 or labels[0] not in DISPLAY:
        return None
    if lang == 'en':
        roles = (r'([+-]?\d+(?:\.\d+)?%) per rank', r'maximum of ([+-]?\d+(?:\.\d+)?%)',
                 r'at rank (\d+)\b')
    else:
        roles = (r'每级[^,。;0-9+-]*([+-]?\d+(?:\.\d+)?\s*%)', r'(?:最高|上限)[^,。;0-9+-]*([+-]?\d+(?:\.\d+)?%)',
                 r'(?<!\d)(\d+)\s*级')
    amounts = [re.findall(role, text) for role in roles]
    if any(len(matches) != 1 for matches in amounts):
        return None
    if Counter(values[0] for values in amounts) != Counter(VALUE.findall(text)):
        return None
    key = labels[0]
    if LOWER.search(text) and UPPER.search(text):
        return None
    direction = -1 if LOWER.search(text) else int(bool(UPPER.search(text)))
    return {(key, role): Binding(DISPLAY[key] + ' · ' + role, value, direction)
            for role, (value,) in zip(('每级', '上限', '等级'), amounts)}


def parse(text, lang, extra):
    if ('per rank' if lang == 'en' else '每级') in text:
        parsed = ranked(text, lang, extra)
        if parsed:
            return parsed
    names, pattern = vocabulary(extra, lang)
    # A stated initial penetration depth and a ceiling are not per-rank increments.
    effect = text.removeprefix('「穿透力」') if lang == 'zh' else text
    if [names.get(m[0]) for m in pattern.finditer(effect)] == ['punch through']:
        if lang == 'en':
            trio = re.search(r'\bstarting at (\d+(?:\.\d+)?) meters?, with a maximum of '
                             r'(\d+(?:\.\d+)?) meters? at rank (\d+)\b', text, re.ASCII)
        else:
            trio = re.search(r'初始(?:增加)?\s*(\d+(?:\.\d+)?)\s*米穿透,\s*(\d+)\s*级时'
                             r'最高(?:增加)?\s*(\d+(?:\.\d+)?)\s*米', text)
        if trio and Counter(trio.groups()) == Counter(VALUE.findall(text)):
            start, end, rank = trio.groups() if lang == 'en' else trio.group(1, 3, 2)
            if LOWER.search(text) and UPPER.search(text):
                return None
            direction = -1 if LOWER.search(text) else int(bool(UPPER.search(text)))
            return {('punch through', role): Binding('穿透 · ' + role, value, direction)
                    for role, value in (('初始', start+'米'), ('上限', end+'米'), ('等级', rank))}
    found = {}
    previous = None
    for clause in BREAK.split(text):
        duration = re.search(r'(?:\bfor\s+|持续\s*|在\s*(?=\d+(?:\.\d+)?\s*秒内))(\d+(?:\.\d+)?)\s*(?:seconds?\b|s\b|秒)', clause, re.ASCII)
        if duration:
            clause = clause[:duration.start()] + clause[duration.end():]
        values = list(VALUE.finditer(clause))
        labels = [names.get(m[0], m[0]) for m in pattern.finditer(clause)]
        if duration:
            parent = labels[0] if labels else previous
            if not parent or (parent, 'time') in found:
                return None
            time_label = DISPLAY.get(parent, parent.upper()) + ' · 持续时间'
            found[parent, 'time'] = Binding(time_label, duration[1] + '秒', 0)
        if not values and not labels:
            continue
        if len(labels) != 1 or labels[0] in found:
            return None
        key = labels[0]
        previous = key
        label = DISPLAY.get(key, key.upper())
        if len(values) == 2 and all(v[0].endswith('%') for v in values):
            # A range has ordered endpoints. A change, a threshold and its cap do not.
            middle = clause[values[0].end():values[1].start()].strip()
            if middle not in ('to', '至', '到', '–', '~'):
                return None
            amount = ' → '.join(v[0] for v in values)
        elif len(values) == 1:
            v = values[0]
            amount = v[0] + unit_for(clause, v)
        else:
            return None
        direction = -1 if LOWER.search(clause) else int(bool(UPPER.search(clause)))
        found[key] = Binding(label, amount, direction)
    return found


@dataclass(frozen=True)
class Issue:
    code: str
    details: tuple = ()


# Require an explicit translation only for well-defined gameplay restrictions.
# A negation in an unrelated clause cannot stand in for the excluded object.
RESTRICTIONS = tuple((re.compile(english, re.I), re.compile(chinese), label)
                     for english, chinese, label in (
    (r'\bexcluding shotguns\b',
     r'霰弹枪(?:除外|除去|不(?:适用|包括在内|在此列|受影响))|(?:不含|不包括|不适用于|排除)霰弹枪|除霰弹枪(?:外|以外)',
     '霰弹枪除外'),
    (r'\bit is not a vote and extraction occurs for individual players, not the group\b',
     r'(?:不是|并非|不属于)(?:一次|一场)?投票|无需投票|不通过投票', '撤离选择不是投票'),
    (r'\bwill not move or have any reaction to being attacked by the scaldra\b',
     r'(?:不会|不|无法|不再)(?:自行)?移动|保持原地不动|不会离开(?:原地|舞台)', '受攻击时不会移动'),
    (r'\bwill not move or have any reaction to being attacked by the scaldra\b',
     r'(?:受到|遭到|面对).{0,14}攻击.{0,24}(?:不会|不|没有).{0,5}反应|对.{0,14}攻击.{0,12}(?:不会|不|没有).{0,5}反应',
     '受攻击时不会作出反应'),
    (r'\bno cooldown\b', r'(?:无|没有|不设|无需|不存在|不受|不需等待)冷却|冷却时间为零', '无冷却时间'),
    (r'\bis not inheritable\b', r'(?:无法|不可|不能|不会)(?:被)?继承', '额外伤害无法继承'),
    (r'\bnot dashing distance\b', r'(?:不(?:会)?(?:影响|增加|改变|延长)|无关乎)(?:虚空)?(?:弹射|冲刺)距离|(?:弹射|冲刺)距离(?:不变|不受影响)', '弹射距离不变'),
    (r'\bdoes not apply to the ability that granted the buff\b',
     r'(?:不(?:会)?(?:作用|适用|应用)于|不影响)触发(?:该|此|这项)?增益的技能|触发(?:该|此|这项)?增益的技能(?:本身)?(?:不享受|不受|无法获得|不会获得)',
     '触发增益的技能本身不享受该增益'),
    (r'\bexcluding the vanguard\b',r'先锋(?:部队)?(?:除外|不包括在内)|(?:不含|不包括|排除)(?:prime)?先锋|除(?:prime)?先锋(?:部队)?(?:以外|外)', '先锋除外'),
    (r'\bfully charged tauron strike, it will not charge over time after use\b',
     r'(?:充满|满充能|充能已满|满能量).{0,32}(?:使用|施放|释放)后(?:就|将)?(?:不会|不再|无法).{0,8}充能',
     '入场时已充满，使用后不会自动充能'),
))


def missing_restrictions(en, zh):
    text = re.sub(r'\s+', '', normalize(zh))
    return [label for source, target, label in RESTRICTIONS if source.search(en) and not target.search(text)]


def rotation(source, target):
    """Keep the tier, unit and ordered milestones together in literal schedule rows."""
    row = re.fullmatch(r'rotation ([abc]): (.+); etc\.', source)
    if not row:
        return NotImplemented
    tier, body = row.groups()
    numbers = r'\d+(?:, \d+)*'
    ordinal = r'\d+(?:st|nd|rd|th)'
    for unit, label, form in (
        ('minutes', '分钟', r'在任务计时达到\s*\d+(?:、\s*\d+)*\s*分钟时结算'),
        ('squads', '支小队', r'在累计撤离\s*\d+(?:、\s*\d+)*\s*支小队时结算'),
        ('', '次', r'对应第\s*\d+(?:、\s*\d+)*\s*次(?:,\s*第\s*\d+(?:、\s*\d+)*\s*次)*(?:成功挖掘)?'),
    ):
        group = numbers + ' ' + unit if unit else ordinal + '(?:, ' + ordinal + ')*'
        if not all(re.fullmatch(group, part) for part in body.split('; ')):
            continue
        if not re.fullmatch(tier + r'\s*轮' + form + r',\s*依此类推。?', target):
            return Issue('ambiguous')
        expected = VALUE.findall(source)
        actual = VALUE.findall(target)
        if expected != actual:
            return Issue('mismatch', ((tier.upper() + ' 轮 · ' + label, '、'.join(expected), '、'.join(actual)),))
        return None
    return NotImplemented


def perita_rotation(source, target):
    """Bind Perita A/B reward cadence to its named rotation, not just its number set."""
    number = r'\d+|[a-z]+(?:[ -][a-z]+)*'
    match = re.fullmatch(
        r'every\s+(?P<a>' + number + r')\s+(?:orders?|encounters?)\s+completed awards an item from rotation a,\s*'
        r'every\s+(?P<b>' + number + r')\s+(?:orders?|encounters?)\s+completed awards an item from rotation b\s*'
        r'\(depending on the boss chosen\), and completing the mission awards an item from rotation c\.',
        source)
    if not match:
        return NotImplemented

    def english_value(value):
        value = value.replace('-', ' ')
        return str(int(value)) if value.isdigit() else WORDS.get(value)

    expected = {'a': english_value(match['a']), 'b': english_value(match['b'])}
    if None in expected.values():
        return Issue('ambiguous')

    chinese_number = r'\d+|[零一两二三四五六七八九十百]+'

    def chinese_value(value):
        return str(int(value)) if value.isdigit() else ZH.get(value)

    actual = {}
    cadence_clauses = {}
    b_clause = ''
    completion_clauses = []
    for clause in re.split(r'[;；。]', target):
        cadence = re.search(r'每完成\s*(' + chinese_number + r')\s*次遭遇战', clause)
        tier = re.search(r'(?<![a-z])([abc])\s*轮奖励', clause)
        if cadence or (tier and tier[1] in 'ab'):
            if not cadence or not tier or tier[1] not in 'ab' or tier[1] in actual:
                return Issue('ambiguous')
            actual[tier[1]] = chinese_value(cadence[1])
            cadence_clauses[tier[1]] = clause
            if tier[1] == 'b':
                b_clause = clause
        if re.search(r'完成任务', clause) and re.search(r'(?<![a-z])c\s*轮奖励', clause):
            completion_clauses.append(clause)

    if set(actual) != {'a', 'b'} or len(completion_clauses) != 1:
        return Issue('ambiguous')
    if not re.search(r'(?:取决于|根据).{0,12}首领', b_clause):
        return Issue('ambiguous')
    reward_clauses = [cadence_clauses['a'], cadence_clauses['b'], completion_clauses[0]]
    if not all(re.search(r'获得\s*(?:一|1)\s*份', clause) for clause in reward_clauses):
        return Issue('ambiguous')
    residual = re.sub(r'每完成\s*(' + chinese_number + r')\s*次遭遇战', '', target)
    residual = re.sub(r'获得\s*(?:一|1)\s*份', '获得', residual)
    if re.search(r'\d|[零一两二三四五六七八九十百]', residual):
        return Issue('ambiguous')
    differences = [(tier.upper() + ' 轮触发次数', expected[tier], actual[tier])
                   for tier in ('a', 'b') if expected[tier] != actual[tier]]
    return Issue('mismatch', tuple(differences)) if differences else None


def wreckage(source, target):
    """Bind each parenthesized percentage to its explicit English source name."""
    _, marker, tail = source.partition(' as wreckage by ')
    if not marker or tail.count('%') < 2:
        return NotImplemented

    def pairs(text, separator):
        result = {}
        for part in re.split(separator, text):
            item = re.fullmatch(r'((?:[a-z]+ ){1,3}(?:gox|crewship|weaver|outrider))(?:(?<!gox)s)?'
                                r'\s*\((\d+(?:\.\d+)?)%\)', part.strip())
            if not item or item[1] in result:
                return None
            result[item[1]] = item[2] + '%'
        return result

    left = pairs(tail.removesuffix('.'), r', | and ')
    _, prefix, translated = target.partition('残骸掉落来源为')
    if not left or not prefix or len(left) != source.count('%'):
        return Issue('ambiguous')
    right = pairs(translated.removesuffix('。'), r'、|和|与')
    if not right or left.keys() != right.keys():
        return Issue('ambiguous')
    differences = [(name, value, right[name]) for name, value in left.items() if right[name] != value]
    return Issue('mismatch', tuple(differences)) if differences else None


def tau_status_vulnerability(source, target):
    """Bind Tau status chance, stack cap and duration to their own source roles."""
    number = r'(?P<n>\d+|[零一两二三四五六七八九十百]+)'
    pattern = re.compile(
        r'it increases status chance received from all other status (?:effects|sources) by (?P<per>\d+)% per stack '
        r'for up to (?P<stacks>\d+) stacks(?: for (?P<cap>\d+)% status chance vulnerability)? and lasts for '
        r'(?P<duration>\d+) seconds, with each stack having its own duration\.')
    original = pattern.fullmatch(source)
    if not original:
        return NotImplemented

    per = re.search(r'触发几率[^。；;]{0,24}?每(?:一)?层[^。；;]{0,12}?(?:提高|增加)\s*' + number + r'\s*%', target)
    stacks = re.search(r'最多(?:可)?叠加\s*' + number + r'\s*层', target)
    tail_start = stacks.end() if stacks else len(target)
    cap = None
    if original['cap'] is not None:
        cap = re.search(r'(?:提高|增加|提升|上限为|最高为|达到)\s*' + number + r'\s*%',
                        target[tail_start:])
        if cap:
            tail_start += cap.end()
    duration = re.search(r'每(?:一)?层[^。；;]{0,12}?(?:持续|时长(?:为)?)\s*' + number + r'\s*秒',
                         target[tail_start:])
    separate = re.search(r'(?:独立|分别|各自)(?:计时|计算|持续)', target[tail_start:])
    if not (per and stacks and duration and separate) or (original['cap'] is not None and not cap):
        return Issue('ambiguous')

    def value(raw):
        return str(int(raw)) if raw.isdigit() else ZH.get(raw)

    expected = [(original['per'], '每层触发几率增幅', '%'),
                (original['stacks'], '最大叠加层数', '层')]
    matches = [per, stacks]
    if original['cap'] is not None:
        expected.append((original['cap'], '最大触发几率增幅', '%'))
        matches.append(cap)
    expected.append((original['duration'], '单层持续时间', '秒'))
    matches.append(duration)
    actual = [value(match['n']) for match in matches]
    if any(item is None for item in actual):
        return Issue('ambiguous')
    differences = [(label, before + unit, after + unit)
                   for (before, label, unit), after in zip(expected, actual) if before != after]
    return Issue('mismatch', tuple(differences)) if differences else None


STRIKE_NAMES = {'lorak':'落书', 'thara':'狂勇', 'nidri':'义决', 'cogron':'克戎', 'vexoric':'断命'}
STRIKE_COST = (r'(?P<bridge>\d+) lyroic bridge, (?P<core>\d+) ren hypercore, '
               r'and (?P<prime>\d+) ascaris prime')
STRIKE_POINTS = r'(?P<points>\d{1,3}(?:,\d{3})+|\d+) points'
STRIKE_ITEMS = (('bridge','抒情桥'), ('core','人格超核'), ('prime','蛔虫 Prime'))


@dataclass(frozen=True)
class StrikeCost:
    prefix: str
    items: dict
    suffix: str = ''
    consistent: bool = True


def strike_cost(en):
    source=normalize(en).removesuffix('.')
    if 'lyroic bridge' not in source:
        return None
    def materials(match):
        return {label:match[key] for key,label in STRIKE_ITEMS}
    purchase=re.fullmatch('each artifact requires '+STRIKE_COST+' to purchase',source)
    if purchase:
        return StrikeCost('购买每件文物需要', materials(purchase))
    usage=re.fullmatch(
        r'(?:(?:obtaining and upgrading all (?P<count>\d+) weapons)|'
        r'(?:excluding the (?P<each>\d+) of each resource it takes to obtain all (?P<owned>\d+) weapons, '
        r'upgrading all (?P<upgrade>\d+) weapons to the max)) requires '+STRIKE_COST+
        r' for a total of (?P<total>\d+) the perita rebellion resources',source)
    if usage:
        items=materials(usage)
        prefix=(f"获得并升级全部 {usage['count']} 件武器" if usage['count'] else
                f"获得全部 {usage['owned']} 件武器需每种资源各 {usage['each']} 份。"
                f"不计这笔开销，将这 {usage['upgrade']} 件武器升至满级")
        total=int(usage['total'])
        return StrikeCost(prefix+f'共需 {total} 份佩里塔叛乱资源，包括',items,
                          consistent=total==sum(map(int,items.values())) and usage['owned']==usage['upgrade'])
    if 'tauron strike' not in source:
        return None
    unlock=re.fullmatch(
        "each school's tektolyst artifacts requires "+STRIKE_COST+
        r' to unlock their tauron strike and their ways, to a total of (?P<total>\d+) of each resource',source)
    if unlock:
        items=materials(unlock)
        return StrikeCost('购买工匠使文物可解锁对应学派的 Tauron 打击及相关节点。每个学派需要',items,
                          f"。全部学派合计每种资源各需 {unlock['total']} 份",
                          all(int(n)*len(STRIKE_NAMES)==int(unlock['total']) for n in items.values()))
    upgrade=re.fullmatch(
        'a total of '+STRIKE_COST+r' is needed to max out all school tauron strike ways',source)
    if upgrade:
        return StrikeCost('将所有学派的 Tauron 打击节点升满，升级材料合计为',materials(upgrade))
    for owned,pattern in (
        (False,STRIKE_POINTS+', '+STRIKE_COST+r' to obtain and fully unlock (?P<name>[a-z]+) tauron strike'),
        (True,r'if a player has already spent the resources to obtain (?P<name>[a-z]+) tauron strike '
              r'a player would only need '+STRIKE_COST+', along with the same '+STRIKE_POINTS)):
        m=re.fullmatch(pattern,source)
        if m and m['name'] in STRIKE_NAMES:
            title=STRIKE_NAMES[m['name']]+' Tauron 打击'
            prefix=('若已获得'+title+'，还需' if owned else '获取并完全解锁'+title+'共需')
            return StrikeCost(prefix,{'专精点数':m['points'],**materials(m)})


def strike_suggestion(cost):
    if not cost.consistent:
        return ''
    amounts='、'.join(n+' '+label if label=='专精点数' else label+' × '+n
                     for label,n in cost.items.items())
    return cost.prefix+(' ' if amounts[0].isdigit() else '')+amounts+cost.suffix+'。'


def check_strike_cost(cost,target):
    if not cost.consistent or re.search(r'\d\s+\d',target):
        return Issue('ambiguous')
    def compact(text):
        return re.sub(r'\s+','',normalize(text))
    text=compact(target).removesuffix('。')
    prefix,suffix=compact(cost.prefix),compact(cost.suffix)
    if not text.startswith(prefix) or not text.endswith(suffix):
        return Issue('ambiguous')
    expected={compact(label) for label in cost.items}
    actual={}
    for part in text.removeprefix(prefix).removesuffix(suffix).split('、'):
        part=re.sub(r'^(抒情桥|人格超核|蛔虫prime)×([\d,]+)$',r'\2个\1',part)
        m=re.fullmatch(r'(\d{1,3}(?:,\d{3})+|\d+)个?(抒情桥|人格超核|蛔虫prime|专精点数)',part)
        if not m or m[2] in actual or m[2] not in expected:
            return Issue('ambiguous')
        actual[m[2]]=m[1].replace(',','')
    differences=[(label,n,actual.get(compact(label),'缺失')) for label,n in cost.items.items()
                 if actual.get(compact(label))!=n.replace(',','')]
    return Issue('mismatch',tuple(differences)) if differences else None


def perita_gauge(source, target):
    """Bind Perita turret reload and enemy kill progress to their own percentages."""
    if source.removesuffix('.') != 'each turret reloaded adds 10% to the gauge, which each enemy adds 1%':
        return NotImplemented
    clauses = re.split(r'[;；。]', target)
    turret = []
    enemy = []
    for clause in clauses:
        if re.search(r'炮塔', clause) and re.search(r'(?:重新装填|重装|装填)', clause):
            match = re.search(r'(?:提高|增加|提升)\s*(\d+(?:\.\d+)?)\s*%', clause)
            if not match or not re.search(r'(?:进度|仪表|计量)', clause):
                return Issue('ambiguous')
            turret.append(match[1])
        elif re.search(r'敌人', clause) and re.search(r'(?:击杀|消灭|杀死)', clause):
            match = re.search(r'(?:提高|增加|提升)\s*(\d+(?:\.\d+)?)\s*%', clause)
            if not match or not re.search(r'(?:进度|仪表|计量)', clause):
                return Issue('ambiguous')
            enemy.append(match[1])
    if len(turret) != 1 or len(enemy) != 1 or len(VALUE.findall(target)) != 2:
        return Issue('ambiguous')
    differences = []
    if turret[0] != '10':
        differences.append(('炮塔重装后的进度增幅', '10%', turret[0]+'%'))
    if enemy[0] != '1':
        differences.append(('击杀敌人后的进度增幅', '1%', enemy[0]+'%'))
    return Issue('mismatch', tuple(differences)) if differences else None


def enemy_shield_recovery(source, target):
    # This historical sentence has one timeout attached to an enemy shield,
    # not a shield-value modifier. Require the object, maximum and dependency.
    if source.removesuffix('.') != 'enemy shields take a maximum of 3 seconds to begin regenerating, depending on depleted amount':
        return NotImplemented
    text=re.sub(r'\s+', '', target)
    if re.fullmatch(r'敌(?:人|方)护盾(?:最多需要|最多等待)3秒(?:开始)?恢复[，,]具体取决于护盾(?:的)?(?:损失量|耗损量)[。.]?',text):
        return None
    return Issue('ambiguous')


def shield_strip_example(source, target):
    # Limit this numeric binding to the exact historical example. A generic
    # ordinal count cannot associate each cast with its start and end values.
    example = ('for example, with an ability that removes 50% shields, '
               'the first cast will bring shields down from 100% to 50%, '
               'and the second cast will bring the 50% down to 25%')
    if source.removesuffix('.') != example:
        return NotImplemented
    text = re.sub(r'\s+', '', target)
    if re.fullmatch(r'例如[，,]某个技能会削减50%的护盾[；;]第一次施放将护盾从100%降至50%[，,]第二次施放则将剩余的50%降至25%[。.]?', text):
        return None
    return Issue('mismatch', (('施放次序与护盾数值',
                               '第一次：100%→50%；第二次：50%→25%',
                               '请按英文原句核对'),))


def compare(en, zh, extra=()):
    """Flag unresolved multi-stat clauses instead of guessing at their alignment."""
    source, target = normalize(en), normalize(zh)
    if cost:=strike_cost(source):
        return check_strike_cost(cost,target)
    shield_example = shield_strip_example(source, target)
    if shield_example is not NotImplemented:
        return shield_example
    gauge = perita_gauge(source, target)
    if gauge is not NotImplemented:
        return gauge
    schedule = perita_rotation(source, target)
    if schedule is not NotImplemented:
        return schedule
    source, target, differences = counts(source, target)
    if differences:
        return Issue('mismatch', differences)
    values = VALUE.findall(source)
    if Counter(values) != Counter(VALUE.findall(target)):
        return Issue('numbers')
    if not values:
        return None
    shield = enemy_shield_recovery(source, target)
    if shield is not NotImplemented:
        return shield
    tau = tau_status_vulnerability(source, target)
    if tau is not NotImplemented:
        return tau
    schedule = rotation(source, target)
    if schedule is not NotImplemented:
        return schedule
    drops = wreckage(source, target)
    if drops is not NotImplemented:
        return drops
    if len(values) == 1:
        # One amount can still migrate to a different named stat or lose its unit.
        pattern = vocabulary(extra, 'en')[1]
        labels = pattern.findall(source)
        numbered = next(part for part in BREAK.split(source) if VALUE.search(part))
        if '%' not in source:
            number = VALUE.search(source)
            unit = unit_for(source, number)
            if not unit:
                return None
            # Outside stat clauses, '90s' can be a decade and '10x' an item count.
            if not pattern.search(numbered) and not re.match(
                    r'\s*[-‐‑]?(?:seconds?|minutes?|meters?)\b', source[number.end():]):
                return None
            if unit_for(target, VALUE.search(target)) != unit:
                return Issue('numbers')
            # A shared multiplier or mission timer need not describe a single stat.
            if len(labels) != 1 or not pattern.search(numbered):
                return None
        if not labels:
            return None
        if len(labels) == 1:
            # A single effect may have a comma before its limit in translation.
            source = BREAK.sub(' ', source)
            target = BREAK.sub(' ', target)
        else:
            # With only one number, another clause may mention an unrelated stat.
            # Do not treat its name as the owner of the earlier percentage.
            source = numbered
            if len(pattern.findall(source)) != 1:
                return Issue('ambiguous')
            target = next(part for part in BREAK.split(target) if VALUE.search(part))
    elif source.count('%') < 2 and len(re.findall(r'(?<!\d)[+-]\d', source)) < 2:
        # Prices, dates, ranks and item IDs often use several numbers without stats.
        terms = vocabulary(extra, 'en')[1].findall(source)
        if not terms or (len(terms) == 1 and '%' not in source and
                         not any(unit_for(source, v) for v in VALUE.finditer(source))):
            return None
    left = parse(source, 'en', extra)
    right = parse(target, 'zh', extra)
    if not left or not right:
        return Issue('ambiguous')
    differences = []
    for key, original in left.items():
        other = right.get(key)
        if not other or original.amount != other.amount:
            differences.append((original.label, original.amount, other.amount if other else '缺少对应项'))
        elif original.direction * other.direction < 0:
            differences.append((original.label, '提高' if original.direction > 0 else '降低',
                                '提高' if other.direction > 0 else '降低'))
    if differences:
        return Issue('mismatch', tuple(differences))
    return None
