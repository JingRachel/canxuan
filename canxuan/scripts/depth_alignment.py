"""Confront same-profile alignment with named examples. Never infer a score."""
from strength_synthesis import direction, SIDES
from stem_context import SLOTS


def aligned(view,inside):
    a,b=view['明干根位'].values()
    if inside and view['日主'] and a and not b:
        return '扶助'
    if not inside and not view['日主'] and b and not a:
        return '抑泄耗'
    return None


def inspect(depth,balance,controls):
    v=balance['判据核验']['三项合看']
    items={x['柱位']:x for x in depth['逐位']}
    examples={p:x['正文例'] for p,x in items.items() if x['正文例']}
    heavy=[p for p,e in examples.items() if '重根' in e]
    light=[p for p,e in examples.items() if '轻根' in e]
    yin=[p for p,x in items.items() if x['异说']]
    strict={p for p,x in items.items() if any(t['类别']!='刑向' for t in x['刑冲对照'])}
    loose={p for p,x in items.items() if x['刑冲对照']}
    visible=balance['明干逐位']
    edges=controls['逐对']
    modes=v['根位对照']
    variants={}
    for m,ref in modes.items():
        group=ref['明干根位']
        day=ref['日主']
        roots={'日柱':day,**group['扶助'],**group['抑泄耗']}
        anchored={p:rs for p,rs in roots.items() if p!='日柱' and rs}
        joint={p:[r for r in rs if r in day] for p,rs in anchored.items()}
        paths=[]
        for e in edges:
            a,b=e['施克'],e['受克']
            if b not in anchored and b!='日柱':
                continue
            paths.append(dict(施克=a,受克=b,施克根=roots.get(a,[]),受克根=roots.get(b,[]),
                              再制根={q:roots.get(q,[]) for q in e['施克者另受克']},
                              转生根={q:roots.get(q,[]) for q in e['转生中介']},
                              两端互合=e['两端互合'],相邻=e['相邻']))
        variants[m]=dict(重例入选=[p for p in heavy if p in day],轻例入选=[p for p in light if p in day],
            明干与日主共支=joint,明干另有根={p:[r for r in rs if r not in day] for p,rs in anchored.items()},
            受克路径=paths,入选干涉合=[p for p in anchored if visible[p]['涉合']])
    rows=[]
    for i,t in enumerate(v['逐项'],1):
        if v['缺柱']:
            break
        m=t['根法']
        ref=modes[m]
        inside=t['入选']
        side=aligned(ref,inside)
        # All alternatives start from the original row, not the previous experiment.
        alternatives=[]
        def compare(label,other):
            new=direction(inside,other)
            alternatives.append(dict(试验=label,日主根位=other['日主'],明干根位=other['明干根位'],
                                    对读=new,同向=aligned(other,inside),改变=new!=t['对读']))
        if m in ('同五行','同五行暂不计刑冲位') and yin:
            add=[q for q in yin if m=='同五行' or q not in loose]
            compare('仅日主加阴长生例',dict(明干根位=ref['明干根位'],
                                      日主=[q for q in SLOTS if q in ref['日主'] or q in add]))
        if m in ('暂不计刑冲位','同五行暂不计刑冲位'):
            base=modes['同字' if m=='暂不计刑冲位' else '同五行']
            def keep(rs):
                return [q for q in rs if q not in strict]
            compare('三刑须齐',dict(日主=keep(base['日主']),明干根位={
                k:{q:keep(rs) for q,rs in g.items() if keep(rs)} for k,g in base['明干根位'].items()}))
        if side:
            for q in ref['明干根位'][side]:
                remaining={k:{p:rs for p,rs in g.items() if p!=q} for k,g in ref['明干根位'].items()}
                compare('暂不计'+q+'明干',dict(日主=ref['日主'],明干根位=remaining))
        if side or alternatives:
            rows.append(dict(原行=i,根法=m,时令=t['时令'],筛法=t['筛法'],同向=side,原对读=t['对读'],对照=alternatives))
    sides=list(dict.fromkeys(t['同向'] for t in rows if t['同向']))
    return dict(正文定位=examples,重例=heavy,轻例=light,阴例=yin,逐法=variants,逐行=rows,
                同向方向=sides,缺柱=v['缺柱'],根气权重=None,制化成立=None,全局强弱=None)


def describe(info):
    if info['缺柱']:
        return []
    out=[]
    for x in info['逐行']:
        alt=next((t for t in x['对照'] if t['改变'] and t['试验'] in ('三刑须齐','仅日主加阴长生例')),None)
        if alt:
            label='仅把正文阴长生例加入日主位置' if alt['试验']=='仅日主加阴长生例' else '仅将三刑改为齐字才计'
            out.append('／'.join(x[k] for k in ('时令','筛法','根法'))+'，'+label+'，由“'+x['原对读']+'”变为“'+alt['对读']+'”。原藏干不变。')
            break
    for x in info['逐行']:
        if not x['同向']:
            continue
        z=info['逐法'][x['根法']]
        if z['轻例入选'] or z['重例入选']:
            notes='、'.join(p+info['正文定位'][p] for p in z['重例入选']+z['轻例入选'])
            out.append('／'.join(x[k] for k in ('时令','筛法','根法'))+'下三项同向于'+x['同向']+'，见'+notes+'。例中轻重不作全局定论。')
            break
    return out


def contrast(views,ids):
    """All candidates individually vs one identical policy across candidates."""
    result={}
    for side in SIDES:
        by_method={}
        seen=[]
        missing=[]
        for name,v in zip(ids,views):
            a=v['同向与根气']
            if a['缺柱']:
                missing.append(name)
                continue
            if side in a['同向方向']:
                seen.append(name)
            for x in a['逐行']:
                if x['同向']==side:
                    key=tuple(x[k] for k in ('时令','筛法','根法'))
                    by_method.setdefault(key,[]).append(name)
        policies=[dict(时令=s,筛法=f,根法=m,候选=names) for (s,f,m),names in by_method.items()]
        shared=[x for x in policies if len(x['候选'])==len(ids)]
        result[side]=dict(已见=seen,缺柱=missing,按方法=policies,共同方法=shared,
            各自均见=None if missing else len(seen)==len(ids),
            须换方法=None if missing else len(seen)==len(ids) and not shared)
    return result
