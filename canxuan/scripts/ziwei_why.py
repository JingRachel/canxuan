"""Say why a palace reads as it does: concept first, then strength, then what helps or presses."""
import json
from pathlib import Path

WHY = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_why.json').read_text(encoding='utf-8'))
STRONG = ('庙', '旺')
WEAK = ('陷', '不')
MAIN = ('命', '官禄', '财帛', '迁移', '夫妻', '福德')


def explain(chart, name, around, brightness):
    """Reasoning steps for one palace. `around` is its 三方四正, `brightness` the 庙旺 lookup."""
    palaces = chart['十二宫']
    own = around[0]
    stars, borrowed = own['主星'], None
    if not stars:
        stars, borrowed = around[1]['主星'], around[1]['宫']
    branch = palaces[borrowed or name]['干支'][1]
    steps = [f"这一宫问的是：{WHY['宫'][name]}。"]
    if borrowed:
        steps.append(f'本宫没有主星，书里讲子女宫时看对宫，这里推广到本宫：借{borrowed}宫的星，把握打折。')
    strong = weak = 0
    for s in stars:
        star = WHY['星'][s]
        level = brightness(s, branch)
        if level in STRONG:
            strong += 1
            force = f"它在这里是{level}，使得上力，所以先看到长处：{star['长处']}。"
        elif level in WEAK:
            weak += 1
            force = f"它在这里是{'不得地' if level == '不' else level}，使不上力，所以代价容易先出来：{star['代价']}。"
        else:
            force = f"力度中等，两面都会有：{star['长处']}；{star['代价']}。"
        steps.append(f"{s}：{star['依据']}，核心是“{star['核心']}”。{force}")
    if len(stars) == 2:
        a, b = (WHY['星'][s]['核心'] for s in stars)
        steps.append(f'两颗星同坐，这一宫同时要“{a}”和“{b}”，要看的是这两股怎么分场合，不能挑一颗讲。')
    seen = [(s, r['关系']) for r in around for s in r['辅星'] + r['煞星']]
    # A helper carrying 化忌 counts as neither plain help nor nothing: it is named as both.
    jinxed = {m[:-2] for r in around for m in r['四化'] if m.endswith('化忌')}
    helps = [f"{s}（{r}，{WHY['帮手'][s]}）" for s, r in seen if s in WHY['帮手'] and s not in jinxed]
    mixed = [f"{s}（{r}）" for s, r in seen if s in WHY['帮手'] and s in jinxed]
    presses = [f"{s}（{r}，{WHY['压力'][s]}）" for s, r in seen if s in WHY['压力']]
    if helps:
        steps.append('来帮忙的：' + '、'.join(helps) + '。')
    if presses:
        steps.append('来施压的：' + '、'.join(presses) + '。')
    if mixed:
        steps.append('带着化忌的帮手，帮忙里夹着麻烦，两边都不计分：' + '、'.join(mixed) + '。')
    marks = [m for m in own['四化'] if m[-2:-1] == '化']
    for mark in marks:
        item = WHY['四化'][mark[-1]]
        steps.append(f"{mark}在本宫：化{mark[-1]}是{item['意思']}，{item['推出']}。")
    # Which side leads decides the verdict, as the book puts host against guest.
    good = strong * 2 + len(helps) + sum(m[-1] != '忌' for m in marks)
    bad = weak * 2 + len(presses) + 2 * sum(m[-1] == '忌' for m in marks)
    if good > bad + 1:
        verdict = '助力占上风：长处容易发挥，压力多是过程里的磨。'
    elif bad > good + 1:
        verdict = '压力占上风：长处要费力才出得来，先处理上面说的卡点。'
    else:
        verdict = '两边相当：有本事也有阻力，结果看用在什么场合。'
    return dict(宫=name, 步骤=steps, 合起来=verdict)


def change(row):
    """Why one 四化 does what it does: what the mark is, brought to the palace's matter."""
    item = WHY['四化'][row['化']]
    return f"{row['星']}本来管“{WHY['星'].get(row['星'], {}).get('核心', row['星'])}”，化{row['化']}是{item['意思']}，落到“{WHY['宫'][row['宫']]}”上，{item['推出']}。"


def lines(parts):
    out = ['### 为什么这样看', '', WHY['说明'], '']
    out += [f"- {v['白话']}（书里：“{v['原文']}”）" for v in WHY['总则'].values()]
    out.append('- “合起来”按帮手、压力、庙陷和四化各占多少粗分，这个分法是本项目定的，书里没有算法。')
    for part in parts:
        if part['宫'] in MAIN:
            out += ['', f"**{part['宫']}宫**"] + [f'{i}. {t}' for i, t in enumerate(part['步骤'], 1)]
            out.append(f"→ {part['合起来']}")
    out += ['', '其余六宫：']
    out += [f"- {p['宫']}宫（{WHY['宫'][p['宫']]}）：{p['合起来']}" for p in parts if p['宫'] not in MAIN]
    return out
