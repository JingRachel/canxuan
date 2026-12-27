"""Say why each character in a 八字 chart reads as it does, without splitting by gender."""
from ten_gods import BRANCH_ELEMENTS, ELEMENTS, HIDDEN, relation
from pillars import BRANCHES, STEMS

# Why each relation is named so (《三命通会》卷五〈论古人立印食官财名义〉).
NAMES = {
    '生我': '生我者，有父母之义，故立名印绶',
    '我生': '我生者，有子孙之义，故立名食神',
    '我克': '我克者，是人受制于我之义，故立名妻财',
    '克我': '克我者，我受制于人之义，故立名官煞',
}
LINK = dict(生我='它生我，是在供养我', 我生='我生它，从我身上出去', 我克='我克它，是我要花力气管住的',
            克我='它克我，我要受它管', 同我='和我同类')
# What each god means, what it looks like on the partner seat. Modern wording is this project's.
GODS = dict(
    正印=('稳定的支持、学习和凭证', '在关系里想被照顾、被认可'),
    偏印=('另一路的支持和偏门学问；书里说它会克掉食神，也就是打断表达和产出', '在关系里需要自己的空间，心思不容易说出口'),
    食神=('温和的表达和享受；书里看重它能制住七杀，替我挡压力', '在关系里愿意付出、讲究相处舒服'),
    伤官=('锋利的表达和才艺；它正好克正官，所以容易和规矩顶上', '在关系里有话直说，也容易挑剔'),
    正财=('自己经营、稳稳到手的钱物', '在关系里务实，看重过日子和投入回报'),
    偏财=('流动的钱和机会；阴阳相同，抓得猛也散得快', '在关系里大方、重新鲜，也不爱被绑住'),
    正官=('合乎规矩的约束，名分和职位；阴阳相配，管得有分寸', '在关系里看重名分、承诺和分寸'),
    七杀=('硬碰硬的压力和竞争；阴阳相同，没有缓冲', '在关系里张力大，容易较劲或一方管得紧'),
    比肩=('同辈和帮手，能扶我一把', '在关系里像搭档，各有主见'),
    劫财=('也是同辈，但会来分同一份东西', '在关系里容易为钱或主导权争'),
)
CLASH = {a: BRANCHES[(i + 6) % 12] for i, a in enumerate(BRANCHES)}
SIX = dict(zip('子丑寅亥卯戌辰酉巳申午未', '丑子亥寅戌卯酉辰申巳未午'))


def main_qi(branch):
    """本气: the hidden stem of the branch's own element."""
    if len(HIDDEN[branch]) == 1:
        return HIDDEN[branch]
    own = BRANCH_ELEMENTS[BRANCHES.index(branch)]
    return next(s for s in HIDDEN[branch] if ELEMENTS[STEMS.index(s) // 2] == own)


def explain(pillars):
    """pillars maps 年柱/月柱/日柱/时柱 to two characters; some may be missing."""
    day_stem, day_branch = pillars['日柱']
    me = ELEMENTS[STEMS.index(day_stem) // 2]
    steps = [f'参照点是日干{day_stem}（{me}）。子平法用出生那天的天干代表本人，其余的字按“和我什么关系”命名。']
    season_helps = None
    if '月柱' in pillars:
        branch = pillars['月柱'][1]
        season = BRANCH_ELEMENTS[BRANCHES.index(branch)]
        gap = (ELEMENTS.index(season) - ELEMENTS.index(me)) % 5
        season_helps = gap in (0, 4)
        steps.append(f"生在{branch}月，当令的是{season}，{('和我同类' if gap == 0 else '正好生我') + '，这个季节帮我（得令）' if season_helps else '不生我也不是同类，这个季节不帮我（不得令）'}。")
    found, links = {}, {}
    for position, value in pillars.items():
        places = [] if position == '日柱' else [(value[0], f'{position}天干')]
        places.append((main_qi(value[1]), '日支（伴侣位）' if position == '日柱' else f'{position}地支'))
        for stem, where in places:
            r = relation(day_stem, stem)
            found.setdefault(r['十神'], []).append(f'{where}{stem}')
            links[r['十神']] = r['相对日干']
    for god, places in found.items():
        link = links[god]
        steps.append(f"{god}（{'、'.join(places)}）：{LINK[link]}，所以代表{GODS[god][0]}。")
    seat = relation(day_stem, main_qi(day_branch))['十神']
    steps.append(f'伴侣位看日支（按宫位概念推断，不分性别）：这里是{seat}，{GODS[seat][1]}。')
    for position, value in pillars.items():
        if position == '日柱':
            continue
        if value[1] == CLASH[day_branch]:
            steps.append(f'{position}{value[1]}和日支{day_branch}隔六位正对，叫冲：{position}代表的那一块和亲密关系容易互相拉扯。')
        if value[1] == SIX[day_branch]:
            steps.append(f'{position}{value[1]}和日支{day_branch}是六合：这两处容易牵在一起。合是牵连，不自动等于好事。')
    order = sorted(found, key=lambda g: -len(found[g]))
    top = [g for g in order if len(found[g]) == len(found[order[0]])]
    missing = [name for name in ('生我', '我生', '我克', '克我', '同我') if name not in links.values()]
    verdict = f"这张盘出现最多的是{'、'.join(top)}，先从“{GODS[top[0]][0]}”这条线读。"
    if missing:
        verdict += '天干和地支主气里没有' + '、'.join(dict(生我='印', 我生='食伤', 我克='财', 克我='官杀', 同我='比劫')[m] for m in missing) + '，这几方面不能说成没有，只是不在明面上。'
    if season_helps is not None:
        verdict += '季节' + ('帮我。' if season_helps else '不帮我。')
    return dict(步骤=steps, 合起来=verdict + '身强身弱这里不下结论，以下面的专项核查为准。')


def lines(pillars):
    part = explain(pillars)
    return (['### 为什么这样看', '',
             '命名理由（《三命通会》卷五）：' + '；'.join(f'“{v}”' for v in NAMES.values())
             + '。各十神的现代说法是本项目按这些概念的推断，未经验证。', '']
            + [f'{i}. {t}' for i, t in enumerate(part['步骤'], 1)] + [f"→ {part['合起来']}", ''])
