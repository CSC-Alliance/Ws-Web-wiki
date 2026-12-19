"""Count expressions in bilingual prose. Keep names and idioms out of arithmetic."""
import re
from collections import Counter, defaultdict


def alternatives(values):
    return '(?:' + '|'.join(sorted(values, key=len, reverse=True)) + ')'


SMALL = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
WORDS = {word: str(i) for i, word in enumerate(SMALL)}
for n, tens in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(), 2):
    WORDS[tens] = str(n * 10)
    for i in range(1, 10):
        WORDS[tens + ' ' + SMALL[i]] = str(n * 10 + i)
HAN = '零一二三四五六七八九'
ZH = {c: str(i) for i, c in enumerate(HAN)}
ZH['两'] = '2'
for i in range(10, 100):
    ZH[('' if i < 20 else HAN[i // 10]) + '十' + (HAN[i % 10] if i % 10 else '')] = str(i)
ZH['一百'] = '100'
WORDS['one hundred'] = '100'

ORDINALS = {
    w: str(i) for i, w in enumerate(
        'zeroth first second third fourth fifth sixth seventh eighth ninth tenth '
        'eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth '
        'nineteenth twentieth'.split())
}
ORDINALS.update({
    'twenty-first': '21', 'twenty-second': '22', 'twenty-third': '23',
    'twenty-fourth': '24', 'twenty-fifth': '25', 'twenty-sixth': '26',
    'twenty-seventh': '27', 'twenty-eighth': '28', 'twenty-ninth': '29',
    'thirtieth': '30', 'thirty-first': '31',
})
EN_ORDINAL = re.compile(
    r'(?<![\w.])(?P<n>' + alternatives(ORDINALS).replace(' ', '[ -]') +
    r')\s+(?:and\s+final\s+)?(?P<u>intervals?|instances?|waves?|rounds?|rotations?|tiers?|ranks?|stages?|phases?|days?)\b', re.I)
EN_ORDINAL_SUFFIX = re.compile(
    r'(?<![\w.])(?P<n>\d+(?:st|nd|rd|th))\s+(?P<u>intervals?|instances?|waves?|rounds?|rotations?|tiers?|ranks?|stages?|phases?|days?)\b', re.I)
EN_ORDINAL_SUFFIX_LIST = re.compile(
    r'(?<![\w.])(?P<n>\d+(?:st|nd|rd|th))(?P<tail>(?:\s*(?:[,;]|and|or)\s*\d+(?:st|nd|rd|th))*)'
    r'\s+(?:(?:award|reward)\s+)?(?P<u>intervals?|instances?|waves?|rounds?|rotations?|tiers?|ranks?|stages?|phases?|days?)\b', re.I)
EN_ORDINAL_TOKEN = '(?:' + alternatives(ORDINALS).replace(' ', '[ -]') + r'|\d+(?:st|nd|rd|th))'
EN_ROTATION_COUNT = re.compile(
    r'(?<![\w.])Rotation\s+[ABC]\s*:\s*(?P<n>' + EN_ORDINAL_TOKEN +
    r')(?P<tail>(?:\s*(?:[,;]|\band\b)\s*' + EN_ORDINAL_TOKEN + r')*)', re.I)
EN_LABEL_RANGE = re.compile(
    r'(?<![\w.])(?P<u>tiers?|ranks?|stages?|phases?|waves?|rounds?|rotations?|days?)\s+'
    r'(?:of\s+)?(?P<start>\d+)\s*(?:through|to|[-–—])\s*(?P<end>\d+)(?!\d)', re.I)
EN_NUMBERED_LABEL = re.compile(
    r'(?<![\w.])(?P<u>tiers?|ranks?|stages?|phases?|waves?|rounds?|rotations?|days?)\s+'
    r'(?:of\s+)?(?P<n>\d+(?:st|nd|rd|th)?)(?P<tail>(?:\s*(?:,|and|or)\s*\d+(?:st|nd|rd|th)?)*)\b', re.I)
CN_NUMBER = r'(?:\d+|' + alternatives(ZH) + ')'
CN_KILL_ACTION = re.compile(
    r'(?:击杀|杀死|消灭)\s*(?P<n>' + CN_NUMBER + r')\s*(?:名|个)?\s*(?:敌人|敌方单位)')
CN_ORDINAL_RANGE = re.compile(
    r'第\s*(?P<start>' + CN_NUMBER + r')\s*(?:至|到|[-–—])\s*(?P<end>' +
    CN_NUMBER + r')\s*(?P<u>次|波次|波|轮次|轮|档位|档|阶段|阶|级|天)')
CN_ORDINAL_LIST = re.compile(
    r'第\s*(?P<n>' + CN_NUMBER + r')\s*(?P<tail>(?:\s*(?:、|,|，|和|及|与|或)\s*(?:第\s*)?' +
    CN_NUMBER + r')+)\s*(?:等)?\s*(?P<u>次|波次|波|轮次|轮|档位|档|阶段|阶|级|天)')
CN_ORDINAL = re.compile(
    r'第\s*(?P<n>' + CN_NUMBER + r')\s*(?P<u>波次|次(?!机会)|波|轮次|轮|档位|档|阶段|阶|级|天)')
CN_NUMBERED_LABEL = re.compile(
    r'(?<!\d)(?P<n>' + CN_NUMBER + r')\s*(?P<u>波次|波|轮次|轮|档位|档|阶段|阶|级|天)(?![A-Za-z0-9])')
CN_LABEL_FIRST = re.compile(
    r'(?<![A-Za-z])(?P<u>段位|等级)\s*(?:(?:至少为|至少|不低于|达到或超过|达到|达|为|是)\s*)?'
    r'(?P<n>' + CN_NUMBER + r')(?:\s*(?:及以上|或以上|以上|或超过|及更高))?(?!\d)')
ORDINAL_UNITS = {
    'interval': ('次', 'intervals', 'instances'), 'wave': ('波', '波次', 'waves'),
    'round': ('轮', '轮次', 'rounds', 'rotations'),
    'tier': ('档', '档位', '阶', '级', '段位', '等级', 'tiers', 'ranks'), 'stage': ('阶段', 'stages', 'phases'),
    'day': ('天', 'days'),
}


def ordinal_number(value):
    if value.isdigit():
        return value
    if value in ORDINALS:
        return ORDINALS[value]
    suffix = re.fullmatch(r'(\d+)(?:st|nd|rd|th)', value)
    return suffix[1] if suffix else None


def ordinal_range(start, end):
    first = ordinal_number(start)
    last = ordinal_number(end)
    if first is None or last is None:
        return []
    a, b = int(first), int(last)
    return [str(n) for n in range(a, b + 1)] if 0 <= b - a <= 500 else [first, last]


def ordinal_pairs(source, target):
    left = []
    right = []
    for match in EN_ORDINAL.finditer(source):
        raw_unit = match['u'].rstrip('s').lower()
        unit = ('round' if raw_unit == 'rotation' else 'stage' if raw_unit == 'phase' else
                'tier' if raw_unit == 'rank' else 'interval' if raw_unit == 'instance' else raw_unit)
        left.append((unit, ordinal_number(match['n'])))
    english_suffix_lists = []
    for match in EN_ORDINAL_SUFFIX_LIST.finditer(source):
        raw_unit = match['u'].rstrip('s').lower()
        unit = ('round' if raw_unit == 'rotation' else 'stage' if raw_unit == 'phase' else
                'tier' if raw_unit == 'rank' else 'interval' if raw_unit == 'instance' else raw_unit)
        numbers = [match['n'], *re.findall(r'\d+(?:st|nd|rd|th)', match['tail'], re.I)]
        left.extend((unit, ordinal_number(number)) for number in numbers)
        english_suffix_lists.append(match.span())
    for match in EN_ORDINAL_SUFFIX.finditer(source):
        if any(start <= match.start() < end for start, end in english_suffix_lists):
            continue
        raw_unit = match['u'].rstrip('s').lower()
        unit = ('round' if raw_unit == 'rotation' else 'stage' if raw_unit == 'phase' else
                'tier' if raw_unit == 'rank' else 'interval' if raw_unit == 'instance' else raw_unit)
        left.append((unit, ordinal_number(match['n'])))
    for match in EN_ROTATION_COUNT.finditer(source):
        numbers = [match['n'], *re.findall(EN_ORDINAL_TOKEN, match['tail'], re.I)]
        left.extend(('interval', ordinal_number(number)) for number in numbers)
    english_ranges = []
    for match in EN_LABEL_RANGE.finditer(source):
        raw_unit = match['u'].rstrip('s').lower()
        unit = ('round' if raw_unit == 'rotation' else 'stage' if raw_unit == 'phase' else
                'tier' if raw_unit == 'rank' else raw_unit)
        left.extend((unit, number) for number in ordinal_range(match['start'], match['end']))
        english_ranges.append(match.span())
    for match in EN_NUMBERED_LABEL.finditer(source):
        if any(start <= match.start() < end for start, end in english_ranges):
            continue
        raw_unit = match['u'].rstrip('s').lower()
        prefix = source[max(0, match.start() - 100):match.start()]
        if raw_unit == 'rank' and re.search(r'\bformula\s*:\s*\([^)]*$', prefix, re.I):
            continue
        unit = ('round' if raw_unit == 'rotation' else 'stage' if raw_unit == 'phase' else
                'tier' if raw_unit == 'rank' else raw_unit)
        numbers = [match['n'], *re.findall(r'\d+(?:st|nd|rd|th)?', match['tail'])]
        left.extend((unit, ordinal_number(number)) for number in numbers)
    covered = []
    for match in CN_ORDINAL_RANGE.finditer(target):
        unit = next((k for k, aliases in ORDINAL_UNITS.items() if match['u'] in aliases), None)
        right.extend((unit, number) for number in ordinal_range(match['start'], match['end']))
        covered.append(match.span())
    for match in CN_ORDINAL_LIST.finditer(target):
        unit = next((k for k, aliases in ORDINAL_UNITS.items() if match['u'] in aliases), None)
        numbers = [match['n'], *re.findall(CN_NUMBER, match['tail'])]
        right.extend((unit, ZH.get(number, number)) for number in numbers)
        covered.append(match.span())
    for match in CN_ORDINAL.finditer(target):
        if any(start <= match.start() < end for start, end in covered):
            continue
        unit = next((k for k, aliases in ORDINAL_UNITS.items() if match['u'] in aliases), None)
        right.append((unit, ZH.get(match['n'], match['n'])))
        covered.append(match.span())
    source_pairs = set(left)
    for pattern in (CN_NUMBERED_LABEL, CN_LABEL_FIRST):
        for match in pattern.finditer(target):
            if any(start <= match.start() < end for start, end in covered):
                continue
            raw_unit = match['u']
            unit = next((k for k, aliases in ORDINAL_UNITS.items() if raw_unit in aliases), None)
            pair = (unit, ZH.get(match['n'], match['n']))
            # Bare labels such as "3级" can represent a source's "Rank 3";
            # only consume them when they pair exactly with a source label.
            # This leaves cardinal counts like "two waves" out of the ordinal check.
            if unit and pair in source_pairs and right.count(pair) < left.count(pair):
                right.append(pair)
    if not left and not right:
        return ()
    if sorted(left) != sorted(right):
        return (('序数', '、'.join(f'{n}{u}' for u, n in left),
                 '、'.join(f'{n}{u}' for u, n in right) or '缺少对应项'),)
    return ()

# Match longest forms before their prefixes. Restrict Chinese conversion to
# counters or explicit nouns, so names like 七段 and 十字弓 are not split blindly.
def alternatives(values):
    return '(?:' + '|'.join(sorted(values, key=len, reverse=True)) + ')'


EN_NUM = r'(?:\d+|\b' + alternatives(WORDS).replace(' ', '[ -]') + r'\b)'
ZH_NUM = r'(?:\d+|' + alternatives(ZH) + ')'
NOUNS = (
    (r'reactants?', '反应物'),
    (r'(?:(?:communication|broadcast) )?towers?', '通讯塔|通信塔|信号塔|广播塔|塔'),
    (r'(?:nearby )?(?:control )?consoles?', '控制台'),
    (r'(?:(?:corrupted|nearby) )?enem(?:y|ies)(?! waves?)', '敌人|堕落敌人|同类敌人|敌方单位'),
    (r'(?:enemy )?waves?', '波次|波'),
    (r'stacks?', '层'),
    (r'(?:real-life )?minutes?', '分钟'),
    (r'seconds?', '秒'),
    (r'hours?', '小时'),
    (r'meters?', '米'),
    (r'(?:(?:data|spy) )?vaults?', '数据室|金库|密室|资料库'),
    (r'(?:(?:void|relic) )?relics?', '虚空遗物|遗物'),
    (r'excavators?|(?:completed )?digs?', '挖掘机|次挖掘'),
    (r'(?:(?:bounty|reward) )?tiers?', '档位|档|纪元|难度'),
    (r'platforms?', '平台'),
    (r'planets?', '星球|行星'),
    (r'cryopods?', '冷冻舱'),
    (r'items?', '物品|件'),
    (r'rounds?|rotations?|reward pools?|pools of rewards', '轮次|轮|奖励池|类奖励池'),
    (r'rewards?(?! pools?)', '奖励|选项|种奖励'),
    (r'hits?', '命中|次击中|击摧毁'),
    (r'shards?', '源力石|碎片|同色普通源力石'),
    (r'groups?', '组|集团'),
    (r'players?', '玩家'),
    (r'objectives?(?! affinity)', '目标|分布在随机地点的目标'),
    (r'caches?', '储藏箱|储藏舱'),
    (r'projectiles?', '弹丸|投射物|弹体'),
    (r'(?:different )?components?', '部件|组件|不同部件'),
    (r'(?:limited )?charges?', '充能'),
    (r'weapons?', '武器'),
    (r'mods?', 'mod'),
    (r'times?', '次'),
    (r'days?', '天'),
    (r'boss(?:es)?', '首领|头目|boss'),
    (r'crystals?', '水晶|晶体'),
    (r'percent', '%'),
    (r'points?', '据点|点数|点生命值|点(?!地|占领进度|进度|生命值|数)'),
    (r'beams?', '光束'),
    (r'(?:void fissure )?missions?', '任务|虚空裂缝任务'),
    (r'targets?', '靶子|目标物'),
    (r'kills?', '击杀'),
    (r'conduits?', '导管'),
    (r'orphix', '奥菲斯'),
    (r'(?:permanent )?bount(?:y|ies)', '常驻赏金|赏金'),
    (r'(?:prime )?vanguards?', '先锋'),
    (r'stages?|phases?', '阶段'),
    (r'bridges?', '桥梁|桥'),
    (r'months?', '个月|月'),
    (r'common drops?', '常见奖励'),
    (r'uncommon drops?', '罕见奖励'),
    (r'rare drops?', '稀有奖励'),
    (r'(?:successful )?zones?', '区域'),
    (r'eximus amalgam units?', '并合体卓越者单位'),
    (r'(?:incarnon genesis )?adapters?', '种灵化之源'),
    (r'tile sets?', '种地图场景'),
    (r'fully-ranked copies of each arcane', '满级赋能'),
    (r'warframe blueprints?', '套战甲蓝图'),
    (r'riven transmuters?', '裂罅转换器'),
    (r'(?:(?:selected )?riven mods?|rivens?)', '裂罅(?!转换器)'),
    (r'resource bundles?', '资源组合'),
    (r'bullet jumps?', '旋身飞跃|子弹跳'),
    (r'recall options?', '种回忆'),
    (r'primary elements?', '种基础元素'),
    (r'seasons?', '季节|季'),
    (r'dactolysts?', '指节使'),
    (r'primary shard colors?', '种基础颜色'),
    (r'(?:separate )?story arcs?', '剧情线'),
    (r'alerts?', '警报'),
    (r'stats?', '种属性'),
    (r'ascents?', '坡道'),
    (r'requiem mods?', '种安魂 mod'),
    (r'castable abilities', '可以主动施放的技能|主动技能'),
    (r'(?:additional )?focus nodes?', '专精节点'),
    (r'initiative fragments?', '先机碎片'),
    (r'tektolyst artifacts?', '工匠使文物'),
    (r'duviri nodes?', '节点'),
    (r'main avenues of approach', '主要进攻路线'),
    (r'entrances?', '通往内部的入口|入口'),
    (r'different sources?', '种不同的途径|种不同途径|种不同的来源|种不同来源|种来源|种途径'),
    (r'xenoflora patches', r'片\s*xenoflora|片\s*异星花丛'),
    *((color + ' archon shards?', '普通' + zh + '执刑官源力石|' + zh + '执刑官源力石')
      for color, zh in zip('amber azure crimson emerald topaz violet'.split(), '琥珀 蔚蓝 深红 翡翠 黄玉 紫晶'.split())),
)


def expression(lang):
    en = lang == 0
    num = EN_NUM if en else ZH_NUM
    head = '|'.join(f'(?P<n{i}>{pair[lang]})' for i, pair in enumerate(NOUNS))
    join = r'\s+(?:or|to)\s+' if en else r'\s*(?:或是|或者|或|到|至)\s*'
    counter = '' if en else r'(?:[个座台名只件颗枚张艘处次把发块份项道根条类]\s*)?'
    start = r'(?<![\w.])(?<!rank )(?<!tier )(?<!zariman ten )' if en else r'(?<![第同这那唯一零二三四五六七八九十百\d.])'
    return re.compile(start + f'(?P<a>{num})' + r'\s*' + counter +
                      f'(?:(?P<join>{join})(?P<b>{num})' + r'\s*' + counter + ')?' +
                      f'(?:{head})' + (r'\b' if en else ''))


EN, CN = expression(0), expression(1)
EN_WORD = re.compile(r'\b' + alternatives(w for w in WORDS if ' ' not in w) + r'\b')
CN_WORD = re.compile(r'[零一两二三四五六七八九十百]')


def counts(source, target):
    """Return normalized prose and differences for quantities with known units."""
    ordinal_issue = ordinal_pairs(source, target)
    if ordinal_issue:
        return source, target, ordinal_issue
    # Ordinals were already paired above. Keep their values for the final
    # numeric multiset check, but remove their units so cardinal counters do
    # not mistake phrases such as "the final wave" for an extra 1 wave.
    source = EN_ORDINAL.sub(lambda m: ordinal_number(m['n']), source)
    target = CN_ORDINAL.sub(lambda m: ZH.get(m['n'], m['n']), target)
    spelled = EN_WORD.search(source)
    if not spelled and not (CN_WORD.search(target) and re.search(r'\d', source)):
        return source, target, ()
    if re.search(r'\b(?:hundred|thousand|million)\s+(?:and\s+)?(?:\d|[a-z]+-)', source) or re.search(
            r'\b(?:hundred|thousand|million)\s+(?:and\s+)?' + EN_WORD.pattern, source):
        return source, target, (('复合数量', '超过支持范围', '需逐项核对'),)
    # 一两座 is an approximate alternative, not the number twelve.
    target = re.sub(r'一两(?=座|个|名|台|件)', '一或两', target)
    target = target.replace('单阶段', '一个阶段')
    source = source.replace('from one rotation to the next', 'between rotations')
    order = re.search(r'vanguards fighting you in groups of: ([a-z, ]+);', source)
    if order:
        expected = [WORDS.get(w.strip()) for w in order[1].split(',')]
        group = re.search(r'依次(?:为|出场)\s*((?:' + ZH_NUM + r'\s*名、)*' + ZH_NUM + r'\s*名)(?!、)', target)
        actual = [ZH.get(w, w) for w in re.findall('(' + ZH_NUM + r')\s*名', group[1])] if group else []
        if expected != actual:
            return source, target, (('出场顺序', '、'.join(order[1].split(', ')), '、'.join(actual) or '缺少对应项'),)
        target = target[:group.start(1)] + '分组' + target[group.end(1):]
    # Selections have two roles. Do not allow a correct pool size to mask
    # a wrong selection count, even when the Chinese sentence reverses them.
    choice = re.search(r'(' + EN_NUM + r') (?:out )?of (' + EN_NUM + r') (?:incarnon genesis )?adapters?', source)
    if choice:
        selected = re.search(r'选(?:出|择)?\s*(' + ZH_NUM + r')\s*种', target)
        expected = WORDS.get(choice[1].replace('-', ' '), choice[1])
        actual = ZH.get(selected[1], selected[1]) if selected else '缺少对应项'
        if expected != actual:
            return source, target, (('选取数量', expected, actual),)
        source = source[:choice.start()] + expected + source[choice.end(1):]
        target = target[:selected.start(1)] + actual + target[selected.end(1):]
    source = re.sub(r'\btier (\d+) and (\d+) rewards\b', r'tier \1 and tier \2 rewards', source)
    target = re.sub(r'百分之(' + ZH_NUM + r')(?![点零一二三四五六七八九十百\d])',
                    lambda m: ZH.get(m[1], m[1]) + '%', target)
    target = re.sub(r'控制台不超过(' + ZH_NUM + r')个', r'不超过\1个控制台', target)
    if 'vault' in source and not re.search(ZH_NUM + r'个?(?:数据室|金库|密室|资料库)', target):
        target = target.replace('份数据', '个数据室')
    if 'items' in source and 'rewards' not in source:
        target = target.replace('种奖励', '件物品')
    source = re.sub(r'\b(one|two|three|four|five) or (less|fewer) (?=vaults|data consoles)', r'\1 ', source)
    source = source.replace('data consoles', 'consoles')
    target = target.replace('数据控制台', '控制台')
    pairs = [defaultdict(list), defaultdict(list)]

    def convert(m, lang):
        lexicon = WORDS if lang == 0 else ZH
        def number(s):
            return lexicon.get(s.replace('-', ' '), s)
        idx = int(m.lastgroup[1:])
        if lang and idx not in pairs[0]:
            return m[0]
        a = number(m['a'])
        value = a
        if m['b']:
            join = '至' if m['join'].strip() in ('to', '到', '至') else '或'
            value += join + number(m['b'])
        pairs[lang][idx].append(value)
        # Keep the original nouns for subsequent modifier and unit checks.
        suffix = m[0][m.end('b' if m['b'] else 'a') - m.start():]
        return value + ('%' if suffix.strip() == 'percent' else suffix)

    left = EN.sub(lambda m: convert(m, 0), source)
    right = CN.sub(lambda m: convert(m, 1), target) if pairs[0] else target
    kill_idx = next((i for i, pair in enumerate(NOUNS) if pair[0] == 'kills?'), None)
    if kill_idx in pairs[0]:
        remaining = Counter(pairs[0][kill_idx]) - Counter(pairs[1][kill_idx])
        for match in CN_KILL_ACTION.finditer(target):
            value = ZH.get(match['n'], match['n'])
            if remaining[value]:
                pairs[1][kill_idx].append(value)
                remaining[value] -= 1
    differences = []
    for idx, values in pairs[0].items():
        actual = pairs[1].get(idx, [])
        if sorted(values) != sorted(actual):
            label = NOUNS[idx][1].split('|')[0].split('(')[0].replace(r'\s*', ' ')
            differences.append((label, '、'.join(values), '、'.join(actual) or '缺少对应项'))
    # Pure noun counts are already bound. Do not inject artificial stat
    # values into otherwise unnumbered clauses about damage or multishot.
    if not re.search(r'\d', source + target) and not any(
            NOUNS[i][1] in ('秒', '分钟', '米', '%') for i in pairs[0]):
        return source, target, tuple(differences)
    return left, right, tuple(differences)
