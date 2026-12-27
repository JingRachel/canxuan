"""梅花易数: cast a hexagram, derive 互卦 and 变卦, and weigh 体 against 用.

stdin is one JSON object:
  {"method":"time","local":"2026-12-27T01:40","zone":"Asia/Shanghai"}
  {"method":"gua","upper":"兑","lower":"离","moving":1}
--report prints Chinese Markdown; otherwise JSON.
"""
import json
import sys
from importlib.metadata import version
from pathlib import Path

from calendar_core import TimeInputError, instant, resolve_zone
from input_guard import unique_pairs
from pillars import BRANCHES as B

GUA_FILE = Path(__file__).resolve().parent.parent / 'references' / 'zhouyi.json'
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
    main, mutual, after = hexagram(lines), hexagram(lines[1:4] + lines[2:5]), hexagram(changed)
    # The trigram holding the moving line is 用, the still one is 体.
    in_lower = moving <= 3
    body, use = (upper, lower) if in_lower else (lower, upper)
    turned = after['下' if in_lower else '上']
    steps = [('用（本卦，事情本身）', use), ('互卦下（过程）', mutual['下']), ('互卦上（过程）', mutual['上']), ('变卦（结果）', turned)]
    return dict(本卦=main, 互卦=mutual, 变卦=after, 动爻=moving, 动爻辞=main['爻辞'][moving - 1],
                体=body, 用=use, 生克=[dict(位=where, 卦=gua, 关系=relation(body, gua)) for where, gua in steps])


def by_time(local, zone, fold=None):
    """年支数+农历月+日 gives the upper trigram; add the hour number for the lower and the moving line."""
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
    return upper, lower, moving, note


def compute(method=None, local=None, zone=None, fold=None, upper=None, lower=None, moving=None):
    if method == 'time' and upper is lower is moving is None:
        upper, lower, moving, note = by_time(local, zone, fold)
    elif method == 'gua' and local is zone is fold is None:
        if upper not in LINES or lower not in LINES or type(moving) != int or not 1 <= moving <= 6:
            raise TimeInputError('upper、lower 填八卦名（乾兑离震巽坎艮坤），moving 填 1–6。')
        note = '按给定的上下卦和动爻。'
    else:
        raise TimeInputError('method 填 time（加 local、zone）或 gua（加 upper、lower、moving）。')
    return dict(起卦=note, **derive(upper, lower, moving))


def render(out):
    name = lambda g: f"{IMAGES[g['上']]}{IMAGES[g['下']]}{g['名']}（上{g['上']}下{g['下']}）"
    main, after = out['本卦'], out['变卦']
    lines = ['# 梅花易数（试验版）', '', out['起卦'], '',
             f"- 本卦：{name(main)}——现在的局面", f"- 互卦：{name(out['互卦'])}——中间的过程",
             f"- 变卦：{name(after)}——往后的走向", f"- 动爻：第 {out['动爻']} 爻",
             '', f"## 体与用", '',
             f"体卦{out['体']}（{ELEMENTS[out['体']]}，代表问事的人），用卦{out['用']}（{ELEMENTS[out['用']]}，代表所问的事）。", '',
             '|位置|卦|对体卦|', '|---|---|---|']
    lines += [f"|{r['位']}|{r['卦']}（{ELEMENTS[r['卦']]}）|{r['关系']}|" for r in out['生克']]
    lines += ['', '## 《周易》原文', '',
              f"- {main['名']}卦辞：{main['卦辞']}", f"- {main['名']}大象：{main['大象']}",
              f"- 动爻：{out['动爻辞']}", f"- 变{after['名']}卦辞：{after['卦辞']}",
              f"- 互{out['互卦']['名']}卦辞：{out['互卦']['卦辞']}"]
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
