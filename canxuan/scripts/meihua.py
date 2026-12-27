"""梅花易数: cast a hexagram, derive 互卦 and 变卦, and weigh 体 against 用.

stdin is one JSON object:
  {"method":"time","local":"2026-12-27T01:40","zone":"Asia/Shanghai"}
  {"method":"number","number":7,"local":"2026-12-27T01:40","zone":"Asia/Shanghai"}
  {"method":"gua","upper":"兑","lower":"离","moving":1}
"ask" may name a kind of question (求财, 出行 …) to quote the matching 体用 lines.
--report prints Chinese Markdown; otherwise JSON.
"""
import json
import sys
import school_why
from reasons import why
from importlib.metadata import version
from pathlib import Path

from calendar_core import TimeInputError, instant, resolve_zone
from input_guard import unique_pairs
from pillars import BRANCHES as B

GUA_FILE = Path(__file__).resolve().parent.parent / 'references' / 'zhouyi.json'
TEXT_FILE = GUA_FILE.with_name('meihua.json')
ASKS = ('人事', '家宅', '屋舍', '感情婚姻', '生产', '饮食', '求谋', '求名', '求财', '交易', '出行', '行人', '谒见', '失物',
        '疾病', '官讼', '坟墓')
# 卷一 lists 旺 and 衰 by season; 卷二 ties them to month branches.
STRONG = dict(木='寅卯', 火='巳午', 金='申酉', 水='亥子', 土='辰戌丑未')
WEAK = dict(土='寅卯', 金='巳午', 木='申酉', 火='亥子', 水='辰戌丑未')
# 先天数 1–8, lines bottom to top.
TRIGRAMS = '乾兑离震巽坎艮坤'
LINES = dict(乾=(1, 1, 1), 兑=(1, 1, 0), 离=(1, 0, 1), 震=(1, 0, 0), 巽=(0, 1, 1), 坎=(0, 1, 0), 艮=(0, 0, 1), 坤=(0, 0, 0))
IMAGES = dict(乾='天', 兑='泽', 离='火', 震='雷', 巽='风', 坎='水', 艮='山', 坤='地')
ELEMENTS = dict(乾='金', 兑='金', 离='火', 震='木', 巽='木', 坎='水', 艮='土', 坤='土')
# The source text writes these traditionally.
TRADITIONAL = dict(兌='兑', 離='离')
CYCLE = '木火土金水'


def relation(body, other):
    """How `other` stands to the 体 trigram's element."""
    step = (CYCLE.index(ELEMENTS[other]) - CYCLE.index(ELEMENTS[body])) % 5
    return ('比和', '体生用', '体克用', '用克体', '用生体')[step]


def hexagram(lines):
    lower, upper = (next(t for t, v in LINES.items() if v == tuple(part)) for part in (lines[:3], lines[3:]))
    for row in json.loads(GUA_FILE.read_text(encoding='utf-8')):
        if (TRADITIONAL.get(row['下'], row['下']), TRADITIONAL.get(row['上'], row['上'])) == (lower, upper):
            return dict(row, 下=lower, 上=upper)
    raise ValueError()


def derive(upper, lower, moving):
    lines = LINES[lower] + LINES[upper]
    changed = tuple(bit ^ (i == moving - 1) for i, bit in enumerate(lines))
    main, after = hexagram(lines), hexagram(changed)
    # 「又云：乾坤無互，互其變卦」: the pure 乾 and 坤 take the 互 from the changed hexagram.
    source = changed if len(set(lines)) == 1 else lines
    mutual = hexagram(source[1:4] + source[2:5])
    # The trigram holding the moving line is 用, the still one is 体.
    in_lower = moving <= 3
    body, use = (upper, lower) if in_lower else (lower, upper)
    turned = after['下' if in_lower else '上']
    steps = [('用（本卦，事情本身）', use), ('互卦下（过程）', mutual['下']), ('互卦上（过程）', mutual['上']), ('变卦（结果）', turned)]
    return dict(本卦=main, 互卦=mutual, 变卦=after, 动爻=moving, 动爻辞=main['爻辞'][moving - 1],
                体=body, 用=use, 生克=[dict(位=where, 卦=gua, 关系=relation(body, gua)) for where, gua in steps])


def by_time(local, zone, fold=None, number=None):
    """年支数+农历月+日 gives the upper trigram; add the hour number for the lower and the moving line.

    With `number`: 「即以此數起作上卦，以時數配作下卦」, moving line from the trigram number plus the hour."""
    wall = instant(local, zone, fold).astimezone(resolve_zone(zone))
    if version('lunar_python') != '1.5.0':
        raise ImportError()
    from lunar_python import Solar
    day = Solar.fromYmd(wall.year, wall.month, wall.day).getLunar()
    year = B.index(day.getYearZhi()) + 1
    month = abs(day.getMonth())
    hour = (wall.hour + 1) // 2 % 12 + 1
    base = year + month + day.getDay()
    upper = TRIGRAMS[(base - 1) % 8]
    lower = TRIGRAMS[(base + hour - 1) % 8]
    moving = (base + hour - 1) % 6 + 1
    note = f'农历{day.getYearZhi()}年{month}月{day.getDay()}日{B[hour - 1]}时：年{year}、月{month}、日{day.getDay()}、时{hour}。'
    if day.getMonth() < 0:
        note += '这是闰月，按本月的月数起卦。'
    if wall.hour == 23:
        note += '23 点已入子时，日子仍按公历当天算；按次日算会得到另一卦。'
    if number is not None:
        first = (number - 1) % 8 + 1
        upper, lower = TRIGRAMS[first - 1], TRIGRAMS[(hour - 1) % 8]
        moving = (first + hour - 1) % 6 + 1
        note = f'报数 {number} 作上卦，{B[hour - 1]}时（{hour}）作下卦，动爻按卦数加时数。大于 8 的数先除八取余。'
        if number > 8:
            note += f'另一种读法动爻用原数加时数，会是第 {(number + hour - 1) % 6 + 1} 爻。'
    return upper, lower, moving, note, day.getMonthZhiExact() if hasattr(day, 'getMonthZhiExact') else day.getMonthZhi()


def season(element, branch):
    return '旺' if branch in STRONG[element] else '衰' if branch in WEAK[element] else '不旺不衰'


def compute(method=None, local=None, zone=None, fold=None, upper=None, lower=None, moving=None, number=None,
            ask=None):
    if ask is not None and ask not in ASKS:
        raise TimeInputError('ask 只认这些类别：' + '、'.join(ASKS) + '；对不上就不填。')
    branch = None
    if method == 'time' and upper is lower is moving is number is None:
        upper, lower, moving, note, branch = by_time(local, zone, fold)
    elif method == 'number' and upper is lower is moving is None:
        if type(number) != int or not 1 <= number <= 10**9:
            raise TimeInputError('number 填一个正整数。')
        upper, lower, moving, note, branch = by_time(local, zone, fold, number)
    elif method == 'gua' and local is zone is fold is number is None:
        if upper not in LINES or lower not in LINES or type(moving) != int or not 1 <= moving <= 6:
            raise TimeInputError('upper、lower 填八卦名（乾兑离震巽坎艮坤），moving 填 1–6。')
        note = '按给定的上下卦和动爻。'
    else:
        raise TimeInputError('method 填 time（local、zone）、number（再加 number）或 gua（upper、lower、moving）。')
    out = dict(起卦=note, **derive(upper, lower, moving))
    out['问'] = dict(人事='人事').get(ask, ask)
    text = json.loads(TEXT_FILE.read_text(encoding='utf-8'))
    found = dict(人事='人事').get(ask, ask)
    wanted = ['体用总诀'] + ([found] if found else [])
    out['断语'] = [dict(row, 位=step['位']) for step in out['生克'] for kind in wanted for row in text['体用']
                 if row['类'] == kind and row['关系'].removeprefix('体用') == step['关系']]
    if branch:
        out['月支'] = branch
        out['旺衰'] = {gua: season(ELEMENTS[gua], branch) for gua in [out['体']] + [s['卦'] for s in out['生克']]}
        out['旺衰原文'] = f"{text['旺衰原文']}（{text['旺衰出处']}）"
    return out


def render(out):
    name = lambda g: (f"{g['名']}为{IMAGES[g['上']]}" if g['上'] == g['下']
                      else f"{IMAGES[g['上']]}{IMAGES[g['下']]}{g['名']}") + f"（上{g['上']}下{g['下']}）"
    main, after = out['本卦'], out['变卦']
    lines = ['# 梅花易数（试验版）', '', out['起卦'], '',
             f"- 本卦：{name(main)}——现在的局面", f"- 互卦：{name(out['互卦'])}——中间的过程",
             f"- 变卦：{name(after)}——往后的走向", f"- 动爻：第 {out['动爻']} 爻",
             '', f"## 体与用", '',
             f"体卦{out['体']}（{ELEMENTS[out['体']]}，代表问事的人），用卦{out['用']}（{ELEMENTS[out['用']]}，代表所问的事）。", '',
             '|位置|卦|对体卦|', '|---|---|---|']
    lines += [f"|{r['位']}|{r['卦']}（{ELEMENTS[r['卦']]}）|{r['关系']}|" for r in out['生克']]
    lines += [''] + school_why.meihua(out, ELEMENTS, out.get('问'))
    lines += ['', '## 《周易》原文', '',
              f"- {main['名']}卦辞：{main['卦辞']}", f"- {main['名']}大象：{main['大象']}",
              f"- 动爻：{out['动爻辞']}", f"- 变{after['名']}卦辞：{after['卦辞']}",
              f"- 互{out['互卦']['名']}卦辞：{out['互卦']['卦辞']}"]
    if '旺衰' in out:
        lines += ['', f"## 旺衰（月支{out['月支']}）", '', '、'.join(f'{g}{v}' for g, v in out['旺衰'].items()) + '。'
                  f"体卦{out['体']}{out['旺衰'][out['体']]}。书里说体卦宜旺，克体的卦宜衰。"]
    lines += ['', '## 断语', '', '《梅花易数》的旧说法，不是对结果的保证。']
    for row in out['断语']:
        say = '重话（讲清依据，提一句风险和可做的事，不当预言）' if row['重话'] else row['白话'].rstrip('。')
        lines.append(f"- {row['位']}，{row['类']}：{say}（「{row['原文']}」{row['出处']}）" + why(row['原文']))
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
        sys.exit('需要 lunar_python 1.5.0。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, OSError):
        sys.exit('请核对 method 和对应的字段。')
