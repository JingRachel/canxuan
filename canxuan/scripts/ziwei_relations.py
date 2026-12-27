"""Relationship questions on top of the natal chart: extra stars, year signals, months, two charts."""
import json
import sys

import ziwei
import ziwei_reading
from calendar_core import TimeInputError
from input_guard import unique_pairs
from pillars import BRANCHES as B, STEMS, month_pillar

LONELY = {'寅卯辰': ('巳', '丑'), '巳午未': ('申', '辰'), '申酉戌': ('亥', '未'), '亥子丑': ('寅', '戌')}
PEACH = {'申子辰': '酉', '寅午戌': '卯', '巳酉丑': '午', '亥卯未': '子'}
MEANING = dict(红鸾='传统看作结缘、喜事', 天喜='传统看作喜庆、添喜', 天姚='传统看作风情、异性缘',
               咸池='传统称桃花', 孤辰='传统看作偏独处', 寡宿='传统看作偏独处')


def used_month(row):
    return row['月'] % 12 + 1 if '下月' in row.get('闰月取法', '') else row['月']


def extra_stars(year_branch, month):
    """Positions from the common 安星 verses; not cross-checked against another program."""
    y = B.index(year_branch)
    luan = (3 - y) % 12
    lone = next(v for k, v in LONELY.items() if year_branch in k)
    peach = next(v for k, v in PEACH.items() if year_branch in k)
    return dict(红鸾=B[luan], 天喜=B[(luan + 6) % 12], 天姚=B[month % 12], 咸池=peach,
                孤辰=lone[0], 寡宿=lone[1])


def palace_at(row, branch):
    return next(name for name, p in row['十二宫'].items() if p['干支'][1] == branch)


def star_palace(row, star):
    for name, p in row['十二宫'].items():
        if star in p['主星'] + p['辅星'] + p['煞星']:
            return name
    return None


def flights(row, stem):
    """Where one stem sends 禄权科忌 inside this chart."""
    return {label: (star, star_palace(row, star)) for label, star in zip('禄权科忌', ziwei.TRANS[stem].split())}


def year_signals(row, year):
    """Signals often read for a relationship year. None of them predicts a marriage."""
    offset = (year - 1984) % 60
    stem, branch = STEMS[offset % 10], B[offset % 12]
    spouse = row['十二宫']['夫妻']['干支'][1]
    stars = extra_stars(branch, 1)
    found, friction = [], []
    if branch == spouse:
        found.append('流年走到感情这一格')
    for name in ('红鸾', '天喜'):
        where = palace_at(row, stars[name])
        if where in ('命', '夫妻'):
            found.append(f'流年{name}落{where}宫')
    for label, (star, where) in flights(row, stem).items():
        if where == '夫妻' and label in '禄科':
            found.append(f'流年{star}化{label}入夫妻宫')
        if where == '夫妻' and label == '忌':
            friction.append(f'流年{star}化忌入夫妻宫，传统看作容易有卡住、需要谈开的事')
    return dict(年=year, 干支=stem + branch, 信号=found, 磕绊=friction)


def months(row, year):
    """斗君: from the year's palace count back to the birth month, then forward to the birth hour."""
    offset = (year - 1984) % 60
    stem, branch = STEMS[offset % 10], B[offset % 12]
    first = (B.index(branch) - (used_month(row) - 1) + B.index(row['时支'])) % 12
    out = []
    for m in range(1, 13):
        where = B[(first + m - 1) % 12]
        month_stem = month_pillar(stem, B[(m + 1) % 12])[0]
        out.append(dict(农历月=m, 走到=palace_at(row, where), 四化=flights(row, month_stem)))
    return out


def turned(row):
    """Read the chart again with 夫妻 as the first palace."""
    names = ziwei.PALACES
    start = names.index('夫妻')
    result = []
    for i, label in enumerate(names):
        source = names[(start + i) % 12]
        result.append(dict(对方的=label, 本盘=source, 主星=row['十二宫'][source]['主星']))
    return result


def pair(a, b):
    """How one chart's birth-year changes and main stars fall into the other's palaces."""
    out = []
    for first, second, x, y in (('你', '对方', a, b), ('对方', '你', b, a)):
        lands = {label: (cell['星'], star_palace(y, cell['星'])) for label, cell in x['生年四化']['生年四化'].items()}
        wants = ziwei_reading.main_stars(x['十二宫'], '夫妻')[0]
        has = ziwei_reading.main_stars(y['十二宫'], '命')[0]
        out.append(dict(方向=f'{first}对{second}', 四化落点=lands, 期待=wants, 对方本人=has,
                        重合=[s for s in wants if s in has]))
    return out


def names(values):
    return '、'.join(values) or '无'


def landing(table):
    return '；'.join(f'{star}化{label}入{where}宫' for label, (star, where) in table.items() if where)


def render(row, years, partner=None, month_year=None):
    lines = ['## 感情与婚期（传统信号，不是预测）', '']
    natal = extra_stars(row['农历年'][1], used_month(row))
    lines += ['### 和关系有关的小星', '', '红鸾、天喜和斗君起法与《全书》口诀一致；天姚、咸池、孤辰、寡宿按通行排法，原文未核。都没有和别的排盘程序对照过。', '']
    for star, where in natal.items():
        lines.append(f'- {star}在{palace_at(row, where)}宫（{MEANING[star]}）')
    signals = [year_signals(row, y) for y in range(years[0], years[1] + 1)]
    total = [year_signals(row, y) for y in range(years[0], years[0] + 12)]
    lines += ['', '### 哪些年份有信号', '',
              f"从 {years[0]} 年起的 12 年里有 {sum(bool(s['信号']) for s in total)} 年至少出现一种信号，"
              '所以单有信号说明不了什么。', '']
    for s in signals:
        lines.append(f"- {s['年']}（{s['干支']}）：结缘类信号：{names(s['信号'])}"
                     + (f"。另有变动或卡住的标记：{names(s['磕绊'])}" if s['磕绊'] else ''))
    lines += ['', '### 宫干飞化（飞星派做法，和三合派分开看）', '',
              f"- 从感情这一格的干发出：{landing(flights(row, row['十二宫']['夫妻']['干支'][0]))}"]
    lines += ['', '### 以感情那一格当对方的命宫来看', '', '只用一方的盘推出来的样子，不等于对方实际情况。', '']
    for cell in turned(row)[:11:2]:
        stars, borrowed = ziwei_reading.main_stars(row['十二宫'], cell['本盘'])
        note = f'本宫无主星，借对面{borrowed}宫' if borrowed else f"本盘{cell['本盘']}宫"
        lines.append(f"- 对方的{cell['对方的']}：{names(stars)}（{note}）")
    if month_year:
        lines += ['', f'### {month_year} 年逐月（斗君起法）', '', '月份是农历月。', '']
        for m in months(row, month_year):
            jam = m['四化']['忌']
            lines.append(f"- {m['农历月']} 月：走{m['走到']}宫；{jam[0]}化忌在{jam[1]}宫")
    if partner:
        lines += ['', '### 两张盘对照', '', '后世常见做法，不是《全书》原句；不打分，也不判合不合适。', '']
        lines += ['看法：化禄、权、科、忌分别是“给好处、拿主意、给名分、添牵挂”；一方的年干让哪颗星起变化，那颗星在另一方盘上坐哪一宫，就是这股作用落到对方生活的哪一块。', '']
        for side in pair(row, partner):
            lines.append(f"- {side['方向']}：{landing(side['四化落点'])}。"
                         f"{side['方向'].split('对', 1)[0]}感情格的主星 {names(side['期待'])}，"
                         f"{'对方' if side['方向'].startswith('你') else '你'}本人的主星 {names(side['对方本人'])}"
                         + (f"，重合 {names(side['重合'])}" if side['重合'] else '，没有重合（不代表不合）'))
    return '\n'.join(lines)


def compute(payload):
    if not isinstance(payload, dict) or set(payload) - {'birth', 'partner', 'years', 'month_year'}:
        raise ValueError()
    years = payload.get('years')
    if (not isinstance(years, list) or len(years) != 2 or any(type(y) != int for y in years)
            or not 1900 <= years[0] <= years[1] <= 2099 or years[1] - years[0] > 19):
        raise TimeInputError('years 要给起止两个农历年份，最多 20 年。')
    month_year = payload.get('month_year')
    if month_year is not None and (type(month_year) != int or not 1900 <= month_year <= 2099):
        raise TimeInputError('month_year 要给一个 1900–2099 的年份。')

    def charts(data):
        if not isinstance(data, dict) or set(data) - {'local', 'zone', 'fold', 'gender', 'longitude_east'}:
            raise ValueError()
        return ziwei.compute(**data)['候选']

    mine = charts(payload.get('birth'))
    other = charts(payload['partner']) if 'partner' in payload else [None]
    parts = []
    for row in mine:
        label = f"{row['时支']}时" + (' · ' + row['时间口径'] if '时间口径' in row else '')
        parts.append(f'# {label}\n\n' + render(row, years, other[0], month_year))
    note = ['对方有两种可能的盘，合盘只用了第一张。'] if len(other) > 1 else []
    return '\n\n'.join(note + parts)


if __name__ == '__main__':
    try:
        print(compute(json.load(sys.stdin, object_pairs_hook=unique_pairs)))
    except TimeInputError as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit('需要 lunar_python 1.5.0。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, OSError):
        sys.exit('请核对 birth、partner、years、month_year。')
