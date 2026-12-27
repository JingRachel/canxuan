"""七政四余 natal placements. Positions only: no readings, no prediction. No network."""
import json
import sys
import school_why
from reasons import why
from datetime import datetime, timedelta, timezone
from pathlib import Path
from importlib.metadata import version

import planets
import solar_clocks
from calendar_core import TimeInputError, instant, resolve_zone
from input_guard import unique_pairs
from pillars import BRANCHES as B, STEMS

# 《元史》卷五十四「黄道宿度」, 古度 (365.2575 to the circle), counted from 箕.
WIDTHS = (('箕', 9.59), ('斗', 23.47), ('牛', 6.90), ('女', 11.12), ('虚', 9.0075), ('危', 15.95),
          ('室', 18.32), ('壁', 9.34), ('奎', 17.87), ('娄', 12.36), ('胃', 15.81), ('昴', 11.08),
          ('毕', 16.50), ('觜', 0.05), ('参', 10.28), ('井', 31.03), ('鬼', 2.11), ('柳', 13.00),
          ('星', 6.31), ('张', 17.79), ('翼', 20.09), ('轸', 18.75), ('角', 12.87), ('亢', 9.56),
          ('氐', 16.40), ('房', 5.48), ('心', 6.27), ('尾', 17.95))
CIRCLE = 365.2575
# Same source, 「黄道十二次宿度」: where each branch palace begins.
CUSPS = dict(亥=('危', 12.6491), 戌=('奎', 1.7363), 酉=('胃', 3.7456), 申=('毕', 6.8805),
             未=('井', 8.3494), 午=('柳', 3.8680), 巳=('张', 15.2606), 辰=('轸', 10.0797),
             卯=('氐', 1.1452), 寅=('尾', 3.0115), 丑=('斗', 3.7685), 子=('女', 2.0638))
# Winter solstice of the 授时 epoch, from a modern reconstruction (not stated in 《元史》 this way).
SOLSTICE_AT_EPOCH = 9.2217
EPOCH_JD = 2188925.23667
QI_OFFSET, QI_PERIOD = 1256.5224, 10227.1792
PALACES = '命 财帛 兄弟 田宅 男女 奴仆 妻妾 疾厄 迁移 官禄 福德 相貌'.split()
RULERS = dict(子='土', 丑='土', 寅='木', 亥='木', 卯='火', 戌='火', 辰='金', 酉='金', 巳='水', 申='水', 午='日', 未='月')
MANSION_RULERS = {**{s: '木' for s in '角斗奎井'}, **{s: '金' for s in '亢牛娄鬼'}, **{s: '土' for s in '氐女胃柳'},
                  **{s: '日' for s in '房虚昴星'}, **{s: '月' for s in '心危毕张'}, **{s: '火' for s in '尾室觜翼'},
                  **{s: '水' for s in '箕壁参轸'}}
ORDER = ('太阳', '月球', '水星', '金星', '火星', '木星', '土星', '紫气', '月孛', '罗睺', '计都')
SHOWN = dict(太阳='日', 月球='月')
FRAMES = ('授时', '回归')
# 《张果星宗》二「天干化曜星例」: each year stem starts one step further round the same ring.
CHANGE_NAMES = '天禄 天暗 天福 天耗 天荫 天贵 天刑 天印 天囚 天权'.split()
CHANGE_RING = '火星 月孛 木星 金星 土星 月球 水星 紫气 计都 罗睺'.split()
# Same book, 「变曜」: what each one is said to govern.
CHANGE_PALACES = '官禄 相貌 财帛 兄弟 妻妾 男女 奴仆 田宅 疾厄 命'.split()
VERSE_FILE = Path(__file__).resolve().parent.parent / 'references' / 'qizheng_verses.json'
DIGNITY_FILE = VERSE_FILE.with_name('qizheng_dignity.json')
BASIS_FILE = VERSE_FILE.with_name('qizheng_basis.json')
# How another palace looks at this one, by the number of branches between them. 《星学大成》:
# a star inside is 「临」, one arriving from the opposite or trine palaces is 「照」.
ASPECTS = ((6, '对照'), (4, '三合照'), (8, '三合照'), (3, '四正照'), (9, '四正照'), (1, '夹'), (11, '夹'))
# Palaces and verses are listed below.
# 《张果星宗》三「定行限度法」, after the 命 palace; 命 itself lasts until the starting age.
LIMITS = (('相貌', 10), ('福德', 11), ('官禄', 15), ('迁移', 8), ('疾厄', 7), ('妻妾', 11),
          ('奴仆', 4.5), ('男女', 4.5), ('田宅', 4.5), ('兄弟', 5), ('财帛', 5))


def mansion_start(name):
    total = 0.0
    for mansion, width in WIDTHS:
        if mansion == name:
            return total
        total += width
    raise ValueError()


def julian_day(utc):
    return 2440587.5 + (utc - datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds() / 86400


def precession(jd):
    t = (jd - 2451545.0) / 36525
    return (5028.796195 * t + 1.1054348 * t * t) / 3600


def to_ancient(longitude, jd):
    """Tropical longitude of date to 古度 from the start of 箕, against the 1281 stars."""
    moved = precession(jd) - precession(EPOCH_JD)
    return ((longitude - 270 - moved) * CIRCLE / 360 + SOLSTICE_AT_EPOCH) % CIRCLE


def to_longitude(ancient, jd):
    moved = precession(jd) - precession(EPOCH_JD)
    return ((ancient - SOLSTICE_AT_EPOCH) * 360 / CIRCLE + 270 + moved) % 360


def mansion(ancient):
    total = 0.0
    for name, width in WIDTHS:
        if ancient < total + width:
            return name, ancient - total
        total += width
    return WIDTHS[-1][0], WIDTHS[-1][1]


def palace_sign(longitude, ancient, frame):
    """Branch palace of a point, and its distance to the nearer edge in degrees."""
    if frame == '回归':
        step, inside = divmod(longitude, 30)
        return B[(10 - int(step)) % 12], min(inside, 30 - inside)
    starts = sorted((mansion_start(m) + d, branch) for branch, (m, d) in CUSPS.items())
    branch = next((b for at, b in reversed(starts) if ancient >= at), starts[-1][1])
    edge = min(min(abs(ancient - at), CIRCLE - abs(ancient - at)) for at, _ in starts)
    return branch, edge * 360 / CIRCLE


def palace_span(sign, jd, frame):
    """Where a branch palace starts and ends, in 古度 from 箕."""
    if frame == '回归':
        first = ((10 - B.index(sign)) % 12) * 30
        return to_ancient(first, jd), to_ancient(first + 30, jd)
    at = lambda b: mansion_start(CUSPS[b][0]) + CUSPS[b][1]
    starts = sorted(at(b) for b in CUSPS)
    begin = at(sign)
    return begin, starts[(starts.index(begin) + 1) % 12]


# 《元史》卷54 赤道宿度, in the same order as WIDTHS. The 「量天尺」 widths are not given in any
# book; using the equatorial ones follows goodstar.app's reconstruction (checked 2026-12-27).
RULER_WIDTHS = dict(角=12.1, 亢=9.2, 氐=16.3, 房=5.6, 心=6.5, 尾=19.1, 箕=10.4, 斗=25.2, 牛=7.2, 女=11.35, 虚=8.9575,
                    危=15.4, 室=17.1, 壁=8.6, 奎=16.6, 娄=11.8, 胃=15.6, 昴=11.3, 毕=17.4, 觜=0.05, 参=11.1, 井=33.3,
                    鬼=2.2, 柳=13.3, 星=6.3, 张=17.25, 翼=18.75, 轸=17.3)


def ruler_degree(sun, sun_sign, life_sign):
    """Sun's mansion and degree laid on the ruler, then moved back 30° of ruler per palace."""
    name, degree = mansion(sun % CIRCLE)
    order = list(RULER_WIDTHS)
    before = sum(RULER_WIDTHS[x] for x in order[:order.index(name)])
    point = (before + degree - (B.index(life_sign) - B.index(sun_sign)) % 12 * CIRCLE / 12) % CIRCLE
    for x in order:
        if point < RULER_WIDTHS[x]:
            return dict(宿=x, 入宿=round(point, 2), 度主=MANSION_RULERS[x])
        point -= RULER_WIDTHS[x]
    return dict(宿=order[-1], 入宿=RULER_WIDTHS[order[-1]], 度主=MANSION_RULERS[order[-1]])


def life_degree(sun, sun_sign, life_sign, jd, frame):
    """《张果星宗》一: the life degree sits in its palace where the Sun sits in the Sun's.

    Palaces differ in width, so counting from either edge can disagree; both are kept then."""
    s0, s1 = palace_span(sun_sign, jd, frame)
    l0, l1 = palace_span(life_sign, jd, frame)
    before, after = (sun - s0) % CIRCLE, (s1 - sun) % CIRCLE
    found = []
    for inside, point in ((before, l0 + before), (after, l1 - after)):
        if inside > (l1 - l0) % CIRCLE:
            continue
        name, degree = mansion(point % CIRCLE)
        if not any(x['宿'] == name for x in found):
            found.append(dict(宿=name, 入宿=round(degree, 2), 度主=MANSION_RULERS[name]))
    return found


def changes(year_stem):
    start = STEMS.index(year_stem)
    return [dict(名=name, 星=CHANGE_RING[(start + i) % 10], 管=CHANGE_PALACES[i])
            for i, name in enumerate(CHANGE_NAMES)]


def limits(inside):
    """大限 in 虚岁. 《星学大成》三: 11 岁起, one year later for every 3 度 the life degree is into its palace."""
    first = min(11 + int(inside // 3), 20)
    out, age = [dict(宫='命', 从=1, 到=first)], first
    for name, length in LIMITS:
        out.append(dict(宫=name, 从=age, 到=age + length))
        age += length
    return out


def yearly(life, birth_branch, year):
    """小限: put the birth-year branch on 命 and count backwards to the year's branch."""
    branch = B[(year - 1984) % 12]
    where = B[(B.index(life) - (B.index(branch) - B.index(birth_branch))) % 12]
    return dict(年=year, 太岁=branch, 支=where)


def dignity(star, branch, mansion_name):
    """庙旺喜乐怒 for one star where it stands; side readings from the same book are marked."""
    rows = json.loads(DIGNITY_FILE.read_text(encoding='utf-8'))
    name = '太阴' if star == '月球' else star
    return [r['类'] + ('' if r['总说'] else '（另说）') for r in rows
            if r['星'] == name and r['位置'] in (branch, mansion_name)]


def around(palace_branch, out):
    """Stars in the other palaces that bear on this one, grouped by how they do."""
    found = {}
    for step, how in ASPECTS:
        branch = B[(B.index(palace_branch) + step) % 12]
        found.setdefault(how, []).extend(n for n in ORDER if out['星'][n]['宫'] == branch)
    return {how: stars for how, stars in found.items() if stars}


def holds(condition, out):
    """Every part of the condition must be visible on this chart; anything unknown is False."""
    stars = out['星']
    named = lambda word: stars.get('月球' if word == '太阴' else word)
    for part in condition.split('、'):
        if part in ('昼生', '夜生'):
            # 卯时到申时算昼; an hour-based stand-in for sunrise and sunset.
            if (out['时支'] in '卯辰巳午未申') != (part == '昼生'):
                return False
        elif '与' in part and part.endswith('同宫'):
            a, b = (named(x) for x in part[:-2].split('与'))
            if not a or not b or a['宫'] != b['宫']:
                return False
        elif '守照' in part or ('照' in part and part.endswith('宫')):
            # 「照」: from the opposite or a trine palace; 「守照」 also counts the palace itself.
            star, place = part[:-1].split('守照' if '守照' in part else '照')
            body = named(star)
            branch = out['十二宫'].get(place)
            steps = (0, 4, 6, 8) if '守照' in part else (4, 6, 8)
            if not body or not branch or (B.index(body['宫']) - B.index(branch)) % 12 not in steps:
                return False
        elif '在' in part and part.endswith('宫'):
            star, place = part[:-1].split('在')
            body = named(star)
            if not body or place not in (body['宫'], body['事宫']):
                return False
        else:
            return False
    return True


PALACES = ('命', '财帛', '兄弟', '田宅', '男女', '奴仆', '妻妾', '疾厄', '迁移', '官禄', '福德', '相貌')
# 《星学大成》卷六「论命宫主星歌」
EMPTY_RULE = '本位無星理對宮，縱橫三合理皆同。若無一宿推宮主，宮主星同斷吉凶。'
LETTERS = dict(日='太阳', 月='月球', 木='木星', 火='火星', 土='土星', 金='金星', 水='水星')


def described(name, out):
    """「日（庙、旺）」: the star with its standing where it sits."""
    body = out['星'][name]
    state = dignity(name, body['宫'], body['宿'])
    return SHOWN.get(name, name) + (f"（{'、'.join(state)}）" if state else '')


def lords(out):
    """宫主、度主、身主、身度主; 昼生以命度主为重, 夜生以身度主为重."""
    day = out['时支'] in '卯辰巳午未申'
    found = [('命宫主', LETTERS[out['命主']])]
    found += [('命度主', LETTERS[d['度主']]) for d in out['命度']]
    found += [('身宫主', LETTERS[out['身宫主']]), ('身度主', LETTERS[out['身度主']])]
    return day, found


def readings(out):
    rows = json.loads(VERSE_FILE.read_text(encoding='utf-8'))
    found = []
    for palace in PALACES:
        branch = out['十二宫'][palace]
        ruler = LETTERS[RULERS[branch]]
        found.append(dict(宫=palace, 支=branch, 星=[n for n in ORDER if out['星'][n]['宫'] == branch],
                          照=around(branch, out), 宫主=ruler, 宫主所在=out['星'][ruler]['事宫'],
                          条文=[r for r in rows if r['宫'].removesuffix('宫') == palace and holds(r['条件'], out)]))
    return found


def nodes(jd):
    """Mean ascending node and mean apogee of the Moon, tropical degrees of date."""
    t = (jd - 2451545.0) / 36525
    node = 125.0445479 - 1934.1362891 * t + 0.0020754 * t * t
    perigee = 83.3532465 + 4069.0137287 * t - 0.0103200 * t * t
    return node % 360, (perigee + 180) % 360


def four_remainders(jd):
    node, apogee = nodes(jd)
    qi = ((jd - EPOCH_JD + QI_OFFSET) % QI_PERIOD) * CIRCLE / QI_PERIOD
    # 中式 convention chosen here: 计都 is the ascending node, 罗睺 opposite.
    return {'月孛': apogee, '罗睺': (node + 180) % 360, '计都': node}, qi


def chart(utc, hour_branch, frame='授时'):
    if frame not in FRAMES:
        raise TimeInputError('frame 只接受“授时”或“回归”。')
    jd = julian_day(utc)
    found = planets.at_utc(utc, include_sun=True)['天体']
    longitudes = {name: found[name]['黄经'] for name in ORDER[:7]}
    others, qi = four_remainders(jd)
    longitudes.update(others)
    longitudes['紫气'] = to_longitude(qi, jd)
    bodies = {}
    for name in ORDER:
        longitude = longitudes[name]
        ancient = qi if name == '紫气' else to_ancient(longitude, jd)
        sign, edge = palace_sign(longitude, ancient, frame)
        lodge, degree = mansion(ancient)
        bodies[name] = dict(黄经=round(longitude, 3), 宫=sign, 宿=lodge, 入宿=round(degree, 2),
                            离宫界=round(edge, 2))
    sun, moon = bodies['太阳'], bodies['月球']
    life = (B.index(sun['宫']) + 3 - B.index(hour_branch)) % 12
    houses = {B[(life - i) % 12]: name for i, name in enumerate(PALACES)}
    for body in bodies.values():
        body['事宫'] = houses[body['宫']]
    degree = life_degree(to_ancient(longitudes['太阳'], jd), sun['宫'], B[life], jd, frame)
    start, _ = palace_span(sun['宫'], jd, frame)
    inside = (to_ancient(longitudes['太阳'], jd) - start) % CIRCLE
    by_ruler = ruler_degree(to_ancient(longitudes['太阳'], jd), sun['宫'], B[life])
    return dict(量天尺命度=by_ruler, 时支=hour_branch, 取法=frame, 命度入宫=round(inside, 2), 命宫=B[life], 命主=RULERS[B[life]], 身宫=moon['宫'],
                身宫主=RULERS[moon['宫']], 身度主=MANSION_RULERS[moon['宿']], 命度=degree,
                十二宫={name: branch for branch, name in houses.items()}, 星=bodies)


def compute(local=None, zone=None, fold=None, longitude_east=None, frame='授时', years=None):
    if years is not None and (type(years) != list or not 1 <= len(years) <= 12
                              or any(type(y) != int or not 1900 <= y <= 2099 for y in years)):
        raise TimeInputError('years 要给 1 到 12 个年份（1900–2099）。')
    utc = instant(local, zone, fold)
    wall = utc.astimezone(resolve_zone(zone))
    clock, note = wall, '时辰按钟表时间定；给出生地东经可改按太阳时。'
    if longitude_east is not None:
        solar_clocks.validate_longitude(longitude_east)
        clock = (utc.replace(tzinfo=None) + timedelta(seconds=240 * longitude_east)
                 + timedelta(seconds=solar_clocks.equation_seconds(utc)))
        note = f'时辰按出生地太阳时 {clock:%H:%M} 定（钟表 {wall:%H:%M}）。'
    hour = lambda t: B[(t.hour + 1) // 2 % 12]
    out = chart(utc, hour(clock), frame)
    out['时间说明'] = note
    if version('lunar_python') != '1.5.0':
        raise ImportError()
    from lunar_python import Solar
    born = Solar.fromYmd(wall.year, wall.month, wall.day).getLunar()
    out['农历年'] = born.getYearInGanZhi()
    out['化曜'] = changes(born.getYearGan())
    out['大限'] = limits(out['命度入宫'])
    for period in out['大限']:
        period['年份起'] = born.getYear() + int(period['从']) - 1
    if years:
        branches = {branch: name for name, branch in out['十二宫'].items()}
        rows = [yearly(out['命宫'], born.getYearZhi(), y) for y in years]
        out['小限'] = [dict(row, 宫=branches[row['支']]) for row in rows]
    if hour(clock) != hour(wall):
        out['钟表时辰命宫'] = chart(utc, hour(wall), frame)['命宫']
    return out


def render(out):
    lines = ['# 七政四余命盘（试验版）', '',
             f"取法：{'授时黄道宿度与宫界（随星座，按岁差换算）' if out['取法'] == '授时' else '宫按回归黄道（春分起戌），宿度仍按授时宿表'}；"
             '命宫用太阳过卯法；计都取升交点、罗睺相对；月孛取平远地点；紫气用辛巳元推步，天上没有对应天体。',
             out['时间说明']]
    if '钟表时辰命宫' in out:
        lines.append(f"钟表时辰不同，那样命宫在{out['钟表时辰命宫']}。")
    lines += ['', '“落在”一栏只是那一格的传统名称，不表示吉凶；例如落疾厄宫不等于会生病。']
    degrees = '，或 '.join(f"{d['宿']} {d['入宿']:.1f} 度（度主{d['度主']}）" for d in out['命度'])
    ruler = out['量天尺命度']
    lines += ['', f"命度：{degrees or '两宫宽窄不同，定不下来'}。"
              f"另一种量法（量天尺，按赤道宿宽复原，360 制）：{ruler['宿']} {ruler['入宿']:.1f} 度（度主{ruler['度主']}）。"
              '书里没有载尺上各宿的宽度，两种并列。'
              + ('前一种从宫的两头数会落到两个宿，所以有两个值，度主也两说并看。' if len(out['命度']) > 1 else '')]
    day, found = lords(out)
    lines += ['', '## 主线：命与身', '',
              f"{'昼生' if day else '夜生'}（按时辰粗分）。书里说「{'晝生看命度主' if day else '夜生看身度主'}」。", '']
    for title, name in found:
        body = out['星'][name]
        seen = around(body['宫'], out)
        near_by = [n for n in ORDER if n != name and out['星'][n]['宫'] == body['宫']]
        if near_by:
            seen = {'同宫': near_by, **seen}
        lit = '；'.join(f"{how}{'、'.join(described(n, out) for n in stars)}" for how, stars in seen.items() if how in ('同宫', '对照', '三合照'))
        lines.append(f"- {title}：{described(name, out)}，在{body['事宫']}宫" + (f"；{lit}" if lit else '') + '。')
    lines += ['', f"命宫 {out['命宫']}（宫主{out['命主']}），身宫 {out['身宫']}（宫主{out['身宫主']}，身度主{out['身度主']}）。", '',
              '|星|宫|宿度（古度）|落在|庙旺|', '|---|---|---|---|---|']
    near = []
    for name, body in out['星'].items():
        shown = SHOWN.get(name, name)
        lines.append(f"|{shown}|{body['宫']}|{body['宿']} {body['入宿']:.2f}|{body['事宫']}宫|{'、'.join(dignity(name, body['宫'], body['宿']))}|")
        if body['离宫界'] < 1:
            near.append(shown)
    if near:
        lines += ['', f"{'、'.join(near)}离宫界不到 1 度。本版宿度和实际恒星相比有不到 1 度的出入，换历元或宿表可能落到隔壁。"]
    lines += [''] + school_why.qizheng(out, lords(out), readings(out), dignity)
    lines += ['', f"## 化曜（生年 {out['农历年']}）", '', '书里给每个出生年干配十颗星，各管一件事；这里只列对应关系。', '',
              '|化曜|星|书里说管|所在|', '|---|---|---|---|']
    for c in out['化曜']:
        body = out['星'][c['星']]
        lines.append(f"|{c['名']}|{SHOWN.get(c['星'], c['星'])}|{c['管']}|{body['事宫']}宫|")
    lines += ['', '## 大限（虚岁）', '', '起限岁数按《星学大成》每三度一档推算；交限按整年近似，没有逐日推。表里首尾相同的那一岁是交限年。', '',
              '|走到|虚岁|约从哪年起|', '|---|---|---|']
    for p in out['大限']:
        lines.append(f"|{p['宫']}宫|{p['从']:g}–{p['到']:g}|{p['年份起']}|")
    if '小限' in out:
        lines += ['', '## 小限', '']
        lines += [f"- {r['年']}（太岁{r['太岁']}）：{r['宫']}宫" for r in out['小限']]
    basis = json.loads(BASIS_FILE.read_text(encoding='utf-8'))
    lines += ['', '## 怎么读这些条文', '',
              '先读懂字句，再看星性和宫位，分清时代观念和自己的推测，最后落到能做的事。下面是依据。', '', '星性：']
    lines += [f"- {r['星']}：{r['白话'].rstrip('。')}（「{r['原文']}」{r['出处']}）" for r in basis['星性']]
    lines += ['', '词义：']
    lines += [f"- {r['词']}：{r['意思'].rstrip('。')}（例：「{r['原文']}」）" for r in basis['词义']]
    lines += ['', '## 十二宫', '',
              '条文是《星学大成》等书的旧说法，不是对你的判断。没有星的宫，书里的看法是：',
              f'「{EMPTY_RULE}」（《星学大成》卷六）——先看对宫，再看三合，都没有才看宫主。']
    for item in readings(out):
        lines += ['', f'### {item["宫"]}宫（{item["支"]}）', '']
        lines.append('宫里：' + ('、'.join(described(n, out) for n in item['星']) if item['星'] else '无星') + '。')
        for how, stars in item['照'].items():
            lines.append(f"{how}：{'、'.join(described(n, out) for n in stars)}。")
        lines.append(f"宫主：{described(item['宫主'], out)}，在{item['宫主所在']}宫。")
        for row in item['条文']:
            say = '重话（照“怎么读”拆开讲，提一句风险和可做的事，不当预言）' if row['重话'] else row['白话'].rstrip('。')
            if row['附带条件']:
                say += '；原句还带别的条件，合不合要看原文'
            lines.append(f"- {say}（{row['星']}：「{row['原文'].replace(chr(12288), '，')}」{row['出处']}）" + why(row['原文']))
    return '\n'.join(lines)


if __name__ == '__main__':
    try:
        if sys.argv[1:] not in ([], ['--report']):
            raise ValueError()
        out = compute(**json.load(sys.stdin, object_pairs_hook=unique_pairs))
        print(render(out) if sys.argv[1:] else json.dumps(out, ensure_ascii=False))
    except TimeInputError as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit('需要 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, OSError):
        sys.exit('请核对 local、zone、longitude_east、frame。')
