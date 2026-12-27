"""Joint evidence under explicit filters. No scoring or implicit school selection."""
from itertools import product
from stem_context import SLOTS

MODES=('同字','同五行','暂不计冲位','暂不计刑冲位','同五行暂不计刑冲位')
SIDES=('扶助','抑泄耗')


def select(r,mode):
    if mode=='同五行':
        return [p for p in SLOTS if p in r['同字'] or p in r['异字']]
    key=dict(zip(MODES,('同字',None,'未涉冲','未涉刑冲','未涉刑冲同五行')))[mode]
    return r[key]


def root_view(root,visible,mode):
    day=select(root,mode)
    groups={side:{} for side in SIDES}
    for p,x in visible.items():
        roots=select(x['根位'],mode)
        if roots:
            groups[SIDES[0] if x['类别']=='印比' else SIDES[1]][p]=roots
    left,right=groups.values()
    pairs=[(p,r,q,s) for p,rs in left.items() for q,ss in right.items()
           for r,s in product(rs,ss)]
    return dict(日主=day,明干根位=groups,
                与日主共支=[(p,r) for g in groups.values() for p,rs in g.items() for r in rs if r in day],
                双方共支=[(p,r,q) for p,r,q,s in pairs if r==s],
                双方异支=[pair for pair in pairs if pair[1]!=pair[3]],
                三方异支=[(d,)+pair for pair in pairs for d in day if len({d,pair[1],pair[3]})==3])


def direction(inside,v):
    left,right=v['明干根位'].values()
    if left and right:
        return '两方明干均见根'
    if inside and v['日主'] and left:
        return '入选、有根、仅扶助方明干见根'
    if not inside and not v['日主'] and right:
        return '未入选、未见根、仅抑泄耗方明干见根'
    if not left and not right:
        return '两方明干均未见根'
    return '时令、日主根与明干未同向'


def inspect(root,visible,seasons,missing):
    modes={m:root_view(root,visible,m) for m in MODES}
    rows=[]
    for season in seasons:
        phase=season['日主五行状态']
        for criterion in ('仅旺','旺相'):
            inside=phase=='旺' or (criterion=='旺相' and phase=='相')
            for m,v in modes.items():
                rows.append(dict(时令=season['前提'],时态=phase,筛法=criterion,入选=inside,根法=m,
                                 对读=direction(inside,v) if not missing else '缺柱待核'))
    common={}
    for side in SIDES:
        common[side]={}
        for p in visible:
            same=[r for r in SLOTS if all(r in v['明干根位'][side].get(p,[]) for v in modes.values())]
            if same:
                common[side][p]=same
    states=list(dict.fromkeys(x['对读'] for x in rows))
    status=('缺月柱' if not rows else '缺柱待核' if missing else
            states[0] if len(states)==1 else '对读随口径变化')
    return dict(根位对照=modes,逐项=rows,所见状态=states,汇总=status,各根法共同位置=common,
                缺柱=missing,全局强弱=None)


def describe(v,short):
    if v['缺柱']:
        return ['三项合看还缺'+'、'.join(v['缺柱'])+'，仅保留已知位置。']
    lines=['三项合看　'+v['汇总']+'。']
    if short:
        return lines
    first=v['逐项'][0]
    change=next((x for x in v['逐项'] if x['对读']!=first['对读']),None)
    def label(x):
        return '／'.join(x[k] for k in ('时令','筛法','根法'))+'下为“'+x['对读']+'”'
    if change:
        # The first different row always has an earlier neighbor on one axis.
        baseline=next(x for x in v['逐项'] if x['对读']==first['对读'] and
                      sum(x[k]!=change[k] for k in ('时令','筛法','根法'))==1)
        lines.append(label(baseline)+'，'+label(change)+'。')
    m=v['根位对照']['同字']
    if m['双方共支']:
        a,b,c=m['双方共支'][0]
        lines.append('按同字查，'+a+'与'+c+'明干都在'+b+'见根，不能把同一支算作两支。')
    if m['三方异支']:
        d,a,b,c,e=m['三方异支'][0]
        lines.append('同字异支例　日主根在'+d+'，扶助方'+a+'干见于'+b+'，抑泄耗方'+c+'干见于'+e+'。')
    return lines
