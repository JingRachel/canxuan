"""Western natal chart read as a whole: angles, houses, rulers, dignities and aspects.

Input on stdin:
  {"local":"2001-09-03T13:20","zone":"Asia/Shanghai","longitude_east":116.4,"latitude":39.9}
Without a birth time or place there is no ascendant and no houses, so both are required.
"""
import school_why
from reasons import why
from itertools import combinations
import json
from pathlib import Path
import sys

from calendar_core import SIGNS, TimeInputError
from input_guard import unique_pairs
import natal_houses

SEVEN = ('太阳', '月球', '水星', '金星', '火星', '木星', '土星')
OUTER = ('天王星', '海王星', '冥王星')
TEXT_FILE = Path(__file__).resolve().parent.parent / 'references' / 'xingpan.json'

# Traditional essential dignities; outer planets are given none.
EXALT = dict(太阳='白羊', 月球='金牛', 水星='处女', 金星='双鱼', 火星='摩羯', 木星='巨蟹', 土星='天秤')
# This version's choice of orbs, in degrees; sources differ.
ASPECTS = ((0, '合', 8), (60, '六合', 5), (90, '刑', 7), (120, '拱', 7), (180, '对冲', 8))
# Common house topics, this project's wording rather than a quotation.
HOUSES = ('自己、身体气质和做事开头', '钱和手里的东西', '沟通、学习、手足邻里', '家、住处和根基', '作品、恋爱、玩乐和子女',
          '日常事务、服务和身体作息', '伴侣和合作对手', '别人的钱、风险和转折', '远行、深造和信念', '事业、名声和长辈', '朋友、圈子和盼头',
          '独处、隐藏的事和自我消耗')


def opposite(sign):
    return SIGNS[(SIGNS.index(sign) + 6) % 12]


def dignity(star, sign):
    if star not in EXALT:
        return ''
    ruled = [SIGNS[i] for i, ruler in enumerate(natal_houses.CLASSIC) if ruler == star]
    found = []
    if sign in ruled:
        found.append('入庙')
    if sign == EXALT[star]:
        found.append('耀升')
    if sign in map(opposite, ruled):
        found.append('落陷')
    if sign == opposite(EXALT[star]):
        found.append('失势')
    return '、'.join(found)


def aspects(points):
    found = []
    for (a, x), (b, y) in combinations(points.items(), 2):
        if {a, b} <= set(OUTER) or {a, b} == {'上升', '天顶'}:
            continue
        arc = abs((x - y + 180) % 360 - 180)
        for angle, name, orb in ASPECTS:
            if abs(arc - angle) <= orb:
                found.append(dict(甲=a, 乙=b, 相位=name, 偏差=round(abs(arc - angle), 1)))
    return sorted(found, key=lambda r: r['偏差'])


def compute(local, zone, longitude_east, latitude, fold=None):
    raw = natal_houses.compute(local, zone, longitude_east, latitude, ['整宫', 'Placidus'], fold)
    whole, placidus = raw['宫制对照']
    stars = {}
    for name, body in whole['天体'].items():
        sign = SIGNS[int(body['黄经'] // 30) % 12]
        stars[name] = dict(星座=sign, 度=round(body['黄经'] % 30, 1), 宫=body['宫'], 另一宫制=placidus['天体'][name]['宫'],
                           庙旺=dignity(name, sign))
    houses = []
    for i, row in enumerate(whole['宫头']):
        ruler = natal_houses.CLASSIC[SIGNS.index(row['星座'])]
        houses.append(dict(宫=i + 1, 主题=HOUSES[i], 星座=row['星座'], 宫内=[n for n, s in stars.items() if s['宫'] == i + 1],
                           宫主=ruler, 宫主落宫=stars[ruler]['宫'], 宫主庙旺=stars[ruler]['庙旺']))
    asc = raw['上升']
    points = {name: body['黄经'] for name, body in whole['天体'].items()}
    points.update(上升=asc['黄经'], 天顶=raw['天顶']['黄经'])
    return dict(上升=dict(星座=asc['星座'], 度=round(asc['黄经'] % 30, 1), 临界待核=asc['临界待核'] or whole['整宫全盘待核']),
                天顶=dict(星座=raw['天顶']['星座'], 度=round(raw['天顶']['黄经'] % 30, 1)),
                昼生=(points['太阳'] - asc['黄经']) % 360 >= 180, 命主=houses[0]['宫主'], 星=stars, 十二宫=houses,
                相位=aspects(points))


def shown(name, out):
    s = out['星'][name]
    extra = f"，{s['庙旺']}" if s['庙旺'] else ''
    return f"{name}在{s['星座']}座第{s['宫']}宫（{HOUSES[s['宫'] - 1]}）{extra}"


def linked(name, out):
    rows = [f"{r['相位']}{r['乙'] if r['甲'] == name else r['甲']}" for r in out['相位'] if name in (r['甲'], r['乙'])]
    return '、'.join(rows) or '没有主要相位'


def said(row):
    quote = f"（{row['出处']}：“{row['原文']}”）"
    if row['重话']:
        return '重话（讲清依据，提一句风险和可做的事，不当预言）' + quote + why(row['原文'])
    return row['白话'].rstrip('。') + quote + why(row['原文'])


def quotations(out):
    """Old-book lines for this chart: sun, moon and rising sign, each planet's house, the chart ruler's nature."""
    book = json.loads(TEXT_FILE.read_text(encoding='utf-8'))
    signs = dict(太阳=out['星']['太阳']['星座'], 月球=out['星']['月球']['星座'], 上升=out['上升']['星座'])
    lines = ['', '## 星座：太阳、月亮、上升', '', book['说明']]
    for r in book['星座']:
        if r['星'] in signs and r['座'].removesuffix('座') == signs[r['星']]:
            lines.append(f"- {r['星']}{signs[r['星']]}座：{said(r)}")
    lines += ['', f"## 命主星{out['命主']}的本性（得位和失位两面）", '']
    lines += [f"- {said(r)}" for r in book['本性'] if r['星'] == out['命主']]
    lines += ['', '## 各星落宫的书上说法', '', '这些话换谁星落同一宫都一样，和相位、庙旺合起来看。']
    for r in book['落宫']:
        if r['星'] in out['星'] and int(r['宫']) == out['星'][r['星']]['宫']:
            lines.append(f"- {r['星']}在第{r['宫']}宫：{said(r)}")
    return lines


def render(out):
    asc = out['上升']
    lines = ['# 西方本命星盘（试验版）', '',
             '回归黄道，整宫制为主，Placidus 落宫不同时并列。宫位主题是本项目按通行理解写的，相位容许度是本版的选择。', '',
             f"上升{asc['星座']}座 {asc['度']}°" + ('（靠近换座，待核）' if asc['临界待核'] else '') +
             f"；天顶{out['天顶']['星座']}座 {out['天顶']['度']}°；{'昼生' if out['昼生'] else '夜生'}。", '',
             '## 主线', '']
    for title, name in (('命主星（代表本人怎么行动）', out['命主']), ('太阳（想成为什么样）', '太阳'), ('月亮（感受和习惯）', '月球')):
        lines.append(f"- {title}：{shown(name, out)}；{linked(name, out)}。")
    lines.append(f"- 上升点：{linked('上升', out)}。")
    lines += [''] + school_why.western(out, HOUSES)
    lines += quotations(out)
    lines += ['', '## 十二宫', '', '|宫|主题|星座|宫内|宫主去向|', '|---|---|---|---|---|']
    for h in out['十二宫']:
        inside = '、'.join(n + ('' if out['星'][n]['另一宫制'] == h['宫'] else f"（另一宫制第{out['星'][n]['另一宫制']}宫）")
                          for n in h['宫内']) or '—'
        went = f"{h['宫主']}→第{h['宫主落宫']}宫（{HOUSES[h['宫主落宫'] - 1]}）" + (f"，{h['宫主庙旺']}" if h['宫主庙旺'] else '')
        lines.append(f"|{h['宫']}|{h['主题']}|{h['星座']}|{inside}|{went}|")
    lines += ['', '## 相位（偏差越小越紧）', '']
    lines += [f"- {r['甲']} {r['相位']} {r['乙']}（偏差 {r['偏差']}°）" for r in out['相位']]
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
        sys.exit('请核对当地时刻、时区和经纬度。')
