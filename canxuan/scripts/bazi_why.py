"""Say why each character in a 八字 chart reads as it does, without splitting by gender."""
from ten_gods import BRANCH_ELEMENTS, ELEMENTS, HIDDEN, relation
from pillars import BRANCHES, STEMS

# 《三命通会》卷五〈论古人立印食官财名义〉: the five relations and why each is named so.
LINKS = {
    '生我': ('生我', '有力量在供养我，像长辈护着晚辈，所以是支持、学习和凭证', '生我者，有父母之义，故立名印绶'),
    '我生': ('我生', '这是从我身上出去的东西，所以是表达和成果，同时也在消耗我', '我生者，有子孙之义，故立名食神'),
    '我克': ('我克', '是我能支配、要花力气管住的东西，所以是钱物和经营', '我克者，是人受制于我之义，故立名妻财'),
    '克我': ('克我', '我要受它管，所以是规则、职责和压力', '克我者，我受制于人之义，故立名官煞'),
    '同我': ('同我', '和我是一类，能帮我扛事，也会来分同一份东西', '兄见弟，弟能败兄之财'),
}
PAIR = {'同性': '阴阳相同，直来直去、缓冲少', '异性': '阴阳相配，有牵制也有配合'}
CLASH = {a: BRANCHES[(i + 6) % 12] for i, a in enumerate(BRANCHES)}
SIX = dict(zip('子丑寅亥卯戌辰酉巳申午未', '丑子亥寅戌卯酉辰申巳未午'))


def explain(pillars):
    """pillars maps 年柱/月柱/日柱/时柱 to two characters; 时柱 and others may be missing."""
    day_stem, day_branch = pillars['日柱']
    me = ELEMENTS[STEMS.index(day_stem) // 2]
    steps = [f'参照点是日干{day_stem}（{me}）。子平法用出生那天的天干代表本人，其余的字都按“和我什么关系”命名。']
    support = drain = 0
    if '月柱' in pillars:
        branch = pillars['月柱'][1]
        season = BRANCH_ELEMENTS[BRANCHES.index(branch)]
        gap = (ELEMENTS.index(season) - ELEMENTS.index(me)) % 5
        if gap in (0, 4):
            support += 2
            steps.append(f"生在{branch}月，当令的是{season}，{'和我同类' if gap == 0 else '正好生我'}，所以先天这股气借得到季节的力。")
        else:
            drain += 2
            steps.append(f'生在{branch}月，当令的是{season}，不生我也不是我的同类，所以季节不帮忙，要看别处有没有支援。')
    for position, value in pillars.items():
        stems = [(value[0], '天干')] if position != '日柱' else []
        stems.append((HIDDEN[value[1]][0] if len(HIDDEN[value[1]]) == 1 else main_qi(value[1]), '地支主气'))
        for stem, where in stems:
            r = relation(day_stem, stem)
            link = r['相对日干']
            why = LINKS[link][1]
            support += link in ('生我', '同我')
            drain += link not in ('生我', '同我')
            head = '伴侣位（日支）' if position == '日柱' else f'{position}{where}'
            steps.append(f"{head}{stem}（{r['五行']}）：对{day_stem}是“{link}”，{r['阴阳关系']}，所以叫{r['十神']}。{why}；{PAIR[r['阴阳关系']]}。")
    steps.append(f'日支是贴着自己坐的那个字，这里拿它看亲密关系里的处境（按宫位概念推断）。不分性别：财和官杀两面都是关系里的内容。')
    others = [(p, v[1]) for p, v in pillars.items() if p != '日柱']
    for position, branch in others:
        if branch == CLASH[day_branch]:
            steps.append(f'{position}{branch}和日支{day_branch}隔六位正对，方向相反，叫冲：这两处容易互相拉扯、带来变动。')
        if branch == SIX[day_branch]:
            steps.append(f'{position}{branch}和日支{day_branch}是六合：这两处容易牵在一起。合是牵连，不自动等于好事。')
    if support >= drain:
        verdict = '帮我的（印、比劫和季节）不比消耗我的少：自己有底子，关键是把力气使到哪里。'
    else:
        verdict = '消耗我的（食伤、财、官杀）比帮我的多：事情和要求多过手里的支援，先补支持再加担子。'
    return dict(步骤=steps, 合起来=verdict + '这是数字多少的粗看，不是定身强身弱。')


def main_qi(branch):
    """本气 is the hidden stem sharing the branch's own element and polarity of use."""
    own = BRANCH_ELEMENTS[BRANCHES.index(branch)]
    return next(s for s in HIDDEN[branch] if ELEMENTS[STEMS.index(s) // 2] == own)


def lines(pillars):
    part = explain(pillars)
    quotes = '；'.join(f'“{v[2]}”' for v in LINKS.values())
    return (['### 为什么这样看', '',
             f'命名理由出自《三命通会》卷五和《渊海子平》：{quotes}。推到现实的部分是本项目按这些概念的推断，未经验证。', '']
            + [f'{i}. {t}' for i, t in enumerate(part['步骤'], 1)] + [f"→ {part['合起来']}", ''])
