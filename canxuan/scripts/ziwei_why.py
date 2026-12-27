"""Say why a palace reads as it does: concept first, then strength, then what helps or presses."""
import json
from pathlib import Path

WHY = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_why.json').read_text(encoding='utf-8'))
STRONG = ('庙', '旺')
WEAK = ('陷', '不')
MAIN = ('命', '官禄', '财帛', '迁移', '夫妻', '福德')
EFFECT = dict(禄='容易有收获', 权='要你自己拿主意、担责任', 科='容易理出条理、被人认可', 忌='容易反复操心、卡住')


def meaning(star):
    if star in WHY['星']:
        return WHY['星'][star]['核心']
    return WHY['帮手'].get(star, star)


def explain(chart, name, around, brightness):
    """Reasoning steps for one palace. `around` is its 三方四正, `brightness` the 庙旺 lookup."""
    palaces = chart['十二宫']
    own = around[0]
    stars, borrowed = own['主星'], None
    if not stars:
        stars, borrowed = around[1]['主星'], around[1]['宫']
    branch = palaces[borrowed or name]['干支'][1]
    matter = WHY['宫'][name]
    steps = [f'这一宫问的是：{matter}。']
    if name == '疾厄':
        steps.append('这一宫的长短处只理解成压力从哪里来，不推断得什么病。')
    if borrowed:
        steps.append(f'本宫没有主星，书里讲子女宫时看对宫，这里推广到本宫：借{borrowed}宫的星，庙陷只按一半算。')
    weight = 1 if borrowed else 2
    good = bad = 0
    ups, downs = [], []
    for s in stars:
        star = WHY['星'][s]
        level = brightness(s, branch)
        if level in STRONG:
            good += weight
            ups.append(f"{s}的“{star['长处']}”")
            force = f"在{branch}是{level}，使得上力，先看到长处：{star['长处']}。"
        elif level in WEAK:
            bad += weight
            downs.append(f"{s}的“{star['代价']}”")
            force = f"在{branch}是{'不得地' if level == '不' else level}，使不上力，代价容易先出来：{star['代价']}。"
        else:
            ups.append(f"{s}的“{star['长处']}”")
            force = f"力度中等，两面都会有：{star['长处']}；{star['代价']}。"
        steps.append(f"{s}。书里说：{star['依据']}。本项目的理解：{star['理解']}。核心是“{star['核心']}”。{force}")
    if len(stars) == 2:
        steps.append(f"两颗同坐，是“{WHY['星'][stars[0]]['核心']}”和“{WHY['星'][stars[1]]['核心']}”叠在一件事上。怎么分主次这里没有规则可推，有组合条文的见“合起来看”。")
    # 四化 anywhere in the 三方四正 counts; in the palace itself it counts double.
    marks = [(m[:-2], m[-1], r['关系']) for r in around for m in r['四化'] if m[-2:-1] == '化']
    jinxed = {s for s, k, _ in marks if k == '忌'}
    seen = [(s, r['关系']) for r in around for s in r['辅星'] + r['煞星']]
    helps = [(s, r) for s, r in seen if s in WHY['帮手'] and s not in jinxed]
    presses = [(s, r) for s, r in seen if s in WHY['压力']]
    mixed = [(s, r) for s, r in seen if s in WHY['帮手'] and s in jinxed]
    for label, rows, table in (('来帮忙的', helps, WHY['帮手']), ('来施压的', presses, WHY['压力'])):
        if rows:
            steps.append(label + '：' + '、'.join(f'{s}（{r}，{table[s]}）' for s, r in rows) + '。')
    if mixed:
        steps.append('带着化忌的帮手，帮忙里夹着麻烦，两边都不计分：' + '、'.join(f'{s}（{r}）' for s, r in mixed) + '。')
    good += len(helps)
    bad += len(presses)
    for star, kind, relation in marks:
        item = WHY['四化'][kind]
        steps.append(f"{star}化{kind}（{relation}）：{star}管“{meaning(star)}”，化{kind}是{item['意思']}，所以这方面的事{EFFECT[kind]}。")
        points = 2 if relation == '本宫' else 1
        if kind == '忌':
            bad += points
            downs.append(f'{star}化忌')
        else:
            good += points
            ups.append(f'{star}化{kind}')
    ups += [s for s, _ in helps]
    downs += [s for s, _ in presses]
    plus = '、'.join(ups[:3]) or '没有明显的助力'
    minus = '、'.join(downs[:3]) or '没有明显的压力'
    if good - bad > 1:
        verdict = f'偏顺。靠得上的是{plus}；要留心的是{minus}。'
    elif bad - good > 1:
        verdict = f'偏费力。先会碰到{minus}；能借力的是{plus}。'
    else:
        verdict = f'有帮有压，分不出哪边占上风。帮的是{plus}；压的是{minus}。'
    return dict(宫=name, 步骤=steps, 合起来=verdict)


def change(row):
    """Why one 四化 does what it does: what the star stands for, then what the mark adds."""
    item = WHY['四化'][row['化']]
    return f"{row['星']}管“{meaning(row['星'])}”，化{row['化']}是{item['意思']}；在“{WHY['宫'][row['宫']]}”上，和{row['星']}有关的事{EFFECT[row['化']]}。"


def lines(parts):
    out = ['### 为什么这样看', '', WHY['说明'], '']
    out += [f"- {v['白话']}（书里：“{v['原文']}”）" for v in WHY['总则'].values()]
    out.append('- 结论按帮手、压力、庙陷和四化粗分，这个分法是本项目定的，书里没有算法。')
    for part in parts:
        if part['宫'] in MAIN:
            out += ['', f"**{part['宫']}宫**"] + [f'{i}. {t}' for i, t in enumerate(part['步骤'], 1)]
            out.append(f"→ {part['合起来']}")
    out += ['', '其余六宫（要看推理过程可以单独问）：']
    out += [f"- {p['宫']}宫（{WHY['宫'][p['宫']]}）：{p['合起来']}" for p in parts if p['宫'] not in MAIN]
    return out
