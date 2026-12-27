"""八字 relationship reading: spouse palace, spouse star, years touching the day pillar."""
import json
import sys

from bazi_practical import prepare
from calendar_core import TimeInputError
from input_guard import unique_pairs
from pillars import BRANCHES as B, STEMS
from ten_gods import HIDDEN, relation

COMBINE = dict(zip('子丑寅亥卯戌辰酉巳申午未', '丑子亥寅戌卯酉辰申巳未午'))
CLASH = {B[i]: B[(i + 6) % 12] for i in range(12)}
TRIADS = ('申子辰', '寅午戌', '巳酉丑', '亥卯未')
STEM_PAIR = {STEMS[i]: STEMS[(i + 5) % 10] for i in range(10)}
# Traditional convention, not a statement about anyone's partner.
SPOUSE = dict(男=('正财', '偏财'), 女=('正官', '七杀'))


def year_pillar(year):
    offset = (year - 1984) % 60
    return STEMS[offset % 10] + B[offset % 12]


def luan(year_branch):
    start = (3 - B.index(year_branch)) % 12
    return B[start], B[(start + 6) % 12]


def signals(pillars, gender, year):
    stem, branch = year_pillar(year)
    day_stem, day_branch = pillars['日柱']
    found, friction = [], []
    if branch == COMBINE[day_branch]:
        found.append(f'{branch}与日支{day_branch}六合')
    elif branch != day_branch and any(branch in t and day_branch in t for t in TRIADS):
        found.append(f'{branch}与日支{day_branch}半合')
    if branch == CLASH[day_branch]:
        friction.append(f'{branch}冲日支{day_branch}，传统看作感情和住处容易有变动')
    if stem == STEM_PAIR[day_stem]:
        found.append(f'流年{stem}与日干{day_stem}相合')
    if gender and relation(day_stem, stem)['十神'] in SPOUSE[gender]:
        found.append(f"流年天干是传统所说的配偶星（{relation(day_stem, stem)['十神']}）")
    for name, where in zip(('红鸾', '天喜'), luan(pillars['年柱'][1])):
        if branch == where:
            found.append(f'流年逢{name}')
    return dict(年=year, 干支=stem + branch, 信号=found, 磕绊=friction)


def direction(year_stem, gender):
    """阳年男、阴年女顺行，其余逆行。"""
    return '顺' if (STEMS.index(year_stem) % 2 == 0) == (gender == '男') else '逆'


def render(pillars, gender, years, traditional=False):
    day_stem, day_branch = pillars['日柱']
    hidden = '、'.join(f"{s}（{relation(day_stem, s)['十神']}）" for s in HIDDEN[day_branch])
    lines = [f"四柱：{' '.join(pillars.values())}", '', '### 配偶宫（日支）', '',
             f'- 日支 {day_branch}，藏 {hidden}。传统看作亲密关系里的处境和对方的底色。']
    touched = []
    for position, value in pillars.items():
        if position == '日柱':
            continue
        if value[1] == COMBINE[day_branch]:
            touched.append(f'与{position}{value[1]}六合')
        if value[1] == CLASH[day_branch]:
            touched.append(f'与{position}{value[1]}相冲')
    lines.append('- 原局里' + ('、'.join(touched) if touched else '日支没有被合或冲') + '。')
    def placed(gods):
        where = [f'{p}天干{v[0]}' for p, v in pillars.items() if p != '日柱' and relation(day_stem, v[0])['十神'] in gods]
        where += [f'{p}支藏{s}' for p, v in pillars.items() for s in HIDDEN[v[1]] if relation(day_stem, s)['十神'] in gods]
        return '、'.join(where) if where else '原局未见'

    # Gender sets the direction of 大运 only. The old 男看财、女看官杀 reading is used when asked for.
    lines.append(f"- 关系里主动打理的一面（财）：{placed(('正财', '偏财'))}。")
    lines.append(f"- 关系里对自己有要求的一面（官杀）：{placed(('正官', '七杀'))}。")
    if traditional and gender:
        lines.append(f"- 配偶星（传统分男女，以{'、'.join(SPOUSE[gender])}看）：{placed(SPOUSE[gender])}。")
    lines.append(f"- 大运按{direction(pillars['年柱'][0], gender)}排。" if gender else '- 没有性别，大运顺逆两种并列。')
    lines.append('- 这些只描述盘面，不能说明有没有对象、对方是什么人。')
    total = [signals(pillars, gender if traditional else None, y) for y in range(years[0], years[0] + 12)]
    lines += ['', '### 哪些年份有信号', '',
              f"从 {years[0]} 年起的 12 年里有 {sum(bool(s['信号']) for s in total)} 年至少出现一种信号，单有信号说明不了什么。", '']
    for year in range(years[0], years[1] + 1):
        s = signals(pillars, gender if traditional else None, year)
        lines.append(f"- {year}（{s['干支']}）：结缘类信号：{'、'.join(s['信号']) or '无'}"
                     + (f"。另有变动标记：{'、'.join(s['磕绊'])}" if s['磕绊'] else ''))
    return '\n'.join(lines)


def compute(payload):
    if not isinstance(payload, dict) or set(payload) - {'local', 'zone', 'fold', 'gender', 'years', '传统性别看法'}:
        raise ValueError()
    years, gender = payload.get('years'), payload.get('gender')
    if gender not in (None, '男', '女'):
        raise TimeInputError('性别只接受“男”或“女”。')
    if (not isinstance(years, list) or len(years) != 2 or any(type(y) != int for y in years)
            or not 1900 <= years[0] <= years[1] <= 2099 or years[1] - years[0] > 19):
        raise TimeInputError('years 要给起止两个年份，最多 20 年。')
    result = prepare({k: payload[k] for k in ('local', 'zone', 'fold') if k in payload})
    parts = []
    for row in result['候选']:
        pillars = {p: row['四柱'][p]['干支'] for p in ('年柱', '月柱', '日柱', '时柱') if p in row['四柱']}
        parts.append(render(pillars, gender, years, payload.get('传统性别看法') is True))
    head = '## 八字感情与婚期（传统信号，不是预测）\n\n年份按立春换年理解。'
    return '\n\n'.join([head] + parts)


if __name__ == '__main__':
    try:
        print(compute(json.load(sys.stdin, object_pairs_hook=unique_pairs)))
    except TimeInputError as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit('需要 lunar_python 和 astronomy-engine。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, OSError):
        sys.exit('请核对 local、zone、gender、years。')
