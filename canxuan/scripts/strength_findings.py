"""Source-specific necessary checks, with one-factor sensitivity comparisons."""
from itertools import combinations
from stem_context import SLOTS
import strength_synthesis

READINGS = {
    '春木受金克': ('太乙书局、浮生命书', '金克木，得时仍须核金势和火制'),
    '春木泄于火': ('浮生命书', '木生火，得时仍须核泄气'),
    '秋木得助': ('太乙书局', '木有扶助，失时仍须核根气'),
}


def support_pairs(visible, key):
    # A pair of distinct non-day stems, each linked to a different non-month branch.
    sites = [p for p in SLOTS if p in visible and visible[p]['类别']=='印比']
    roots = {}
    for p in sites:
        r = visible[p]['根位']
        choices = r['同字'] + (r['异字'] if key=='同五行' else [])
        roots[p] = [q for q in SLOTS if q!='月柱' and q in choices]
    return [{p:a,q:b} for p,q in combinations(sites,2)
            for a in roots[p] for b in roots[q] if a!=b]


def inspect(d, profiles, examples, visible, root):
    missing = d['未提供']
    checks = []
    for e in examples:
        title = e['论例']
        source, implication = READINGS[title]
        checks.append(dict(来源=source,论例=title,条件=e['状态'],位置=e['列举位置'],
                           反查方向=implication if e['状态']=='齐见' else None))
    autumn = any(x['论例']=='秋木得助' for x in examples)
    links = {}
    if autumn:
        for mode in ('同字','同五行'):
            paths = support_pairs(visible, mode)
            links[mode] = dict(配对=paths,状态='配对成立' if paths else '缺柱待核' if missing else '未配成')
    # Keep all other dimensions fixed. Never count simultaneous changes as one effect.
    fields = ('时令','筛法','根位口径')
    by_key = {tuple(x[k] for k in fields): x for x in profiles}
    flips = []
    for key, x in by_key.items():
        for idx, target in ((0,None),(1,'旺相'),(2,'同五行'),(2,'暂不计冲位'),(2,'暂不计刑冲位')):
            if idx==0:
                if key[0]!=profiles[0]['时令']:
                    continue
                target=profiles[-1]['时令']
            if idx==2 and key[2]!='同字':
                continue
            new = key[:idx]+(target,)+key[idx+1:]
            y = by_key.get(new)
            if not y or x['状态']==y['状态']:
                continue
            flips.append(dict(改变项=fields[idx],固定条件={k:key[j] for j,k in enumerate(fields) if idx!=j},
                              原值=key[idx],改为=target,原状态=x['状态'],新状态=y['状态'],
                              原依据=x['反查'],新依据=y['反查']))
    return dict(三项合看=strength_synthesis.inspect(root,visible,d['时令对照']['条件'],missing),
                资料状态='缺柱待核' if missing else '四柱齐列',缺柱=missing,
                论例核查=checks,秋木比印双根试验=links,单项变化=flips,
                检索状态='缺月柱' if not profiles else '缺柱待核' if missing else
                   '反查结果随口径变化' if flips else '各口径均有反向线索' if profiles[0]['反查'] else '均未触发所查反例',
                全局强弱判据='未实现',全局强弱=None)


def describe(v, short=False):
    lines = ['旺衰依据　'+v['资料状态']+'，'+v['检索状态']+'。全局强弱判据未实现。']
    lines.extend(strength_synthesis.describe(v['三项合看'],short))
    for c in v['论例核查']:
        if c['反查方向']:
            lines.append(c['来源']+'转录例　'+c['反查方向']+'。')
    links = v['秋木比印双根试验']
    if links:
        lines.append('秋木比印双根试验　'+'，'.join(k+x['状态'] for k,x in links.items())+'。配对只查两干两支。')
    if not short:
        seen = set()
        for x in v['单项变化']:
            k = (x['改变项'],x['改为'])
            if k in seen:
                continue
            seen.add(k)
            basis = '、'.join(x['固定条件'].values())
            lines.append('固定'+basis+'，'+x['原值']+'改为'+x['改为']+'，'+x['原状态']+'变为'+x['新状态']+'。')
    return lines
