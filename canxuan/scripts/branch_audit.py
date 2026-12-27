"""Structural sensitivity only. Unknown positions never become actual pillars."""
from collections import Counter
from itertools import combinations_with_replacement, combinations
from pillars import BRANCHES, STEMS
from branch_relations import SLOTS, collect


def possibilities(known, day):
    """Order-free for counts only. A supplied day stem constrains missing day parity."""
    missing=[p for p in SLOTS if p not in known]
    if not missing:
        yield {}
        return
    days=[None]
    if '日柱' in missing:
        missing.remove('日柱')
        days=BRANCHES[STEMS.index(day)%2::2]
    for d in days:
        for other in combinations_with_replacement(BRANCHES,len(missing)):
            extra=dict(zip(missing,other))
            if d:
                extra['日柱']=d
            yield extra


def counts(records):
    return Counter((r['类别'],r['组合']) for r in records)


def limits(info,day):
    known=info['已知地支']
    base=counts(info['关系'])
    if not info['缺柱']:
        return {k:(v,v,{}) for k,v in base.items()}
    low=high=None
    witnesses={}
    for extra in possibilities(known,day):
        values=counts(collect({**known,**extra})[0])
        for key,n in values.items():
            if high is None or n>high[key]:
                witnesses[key]=extra
        low=values if low is None else low & values
        high=values if high is None else high | values
    return {k:(low[k],high[k],witnesses[k]) for k in high}


def sensitivity(info,day):
    bounds=limits(info,day)
    current=counts(info['关系'])
    return [dict(类别=k[0],组合=k[1],已见=current[k],最少=a,最多=b,上限补字示例=w)
            for k,(a,b,w) in sorted(bounds.items()) if b>current[k]]


def compare_types(index):
    """Compare multiplicity separately from exact slot identity."""
    keys=sorted({(r['类别'],r['组合']) for info in index.values() for r in info['关系']})
    groups=[]
    for key in keys:
        hits=[]; impossible=[]; unknown=[]; positions=set()
        for i,info in index.items():
            rows=[r for r in info['关系'] if (r['类别'],r['组合'])==key]
            if rows:
                hits.append(dict(盘号=i,次数=len(rows),本盘编号=[r['编号'] for r in rows]))
                positions.add(tuple(tuple(r['位置'].items()) for r in rows))
            elif any((r['类别'],r['组合'])==key for r in info['缺柱敏感性']):
                unknown.append(i)
            else:
                impossible.append(i)
        groups.append(dict(类别=key[0],组合=key[1],已见=hits,可排除=impossible,待补=unknown,
                           各盘均见=len(hits)==len(index),已见位置有变=len(positions)>1,
                           已见次数有变=len({h['次数'] for h in hits})>1))
    return groups


def dependencies(info):
    """Minimum sets of known positions whose removal hides all current matches."""
    output=[]
    for group in info['同类归并']:
        sites=[info['关系'][i-1]['位置'] for i in group['对应编号']]
        for size in range(1,len(info['已知地支'])+1):
            choices=[list(c) for c in combinations(info['已知地支'],size)
                     if all(set(c).intersection(s) for s in sites)]
            if choices:
                output.append(dict(**group,最少遮蔽柱数=size,全部最小方案=choices))
                break
    return output


def shifts(periods,charts):
    """Only compare adjacent local segments within the same clock, rule and fold."""
    previous={}
    changes=[]
    cache={}
    for row in periods:
        key=tuple(row[k] for k in ('钟面','日界','fold','UTC偏移秒'))
        ids=tuple(row['盘号'])
        if ids not in cache:
            events=[{r['类别']+'〔'+'、'.join(p+b for p,b in r['位置'].items())+'〕'
                     for r in charts[i-1]['分类']['地支复核']['关系']} for i in ids]
            cache[ids]=(set.intersection(*events),set.union(*events))
        definite,possible=cache[ids]
        if key in previous:
            old,a,b=previous[key]
            if old['止不含']==row['起'] and (a,b)!=(definite,possible):
                changes.append(dict(交界=row['起'],钟面=key[0],日界=key[1],fold=key[2],UTC偏移秒=key[3],
                    前盘=old['盘号'],后盘=row['盘号'],新增必见=sorted(definite-b),消失=sorted(a-possible),
                    转为待定=sorted((possible-definite)-(b-a)),脱离待定=sorted((b-a)-(possible-definite)),
                    涉及保护带=any(s['交节待核'] or s['太阳时待核'] for s in (old,row))))
        previous[key]=(row,definite,possible)
    return changes


def shift_lines(rows):
    if not rows:
        return []
    lines=['','### 相邻时段的地支变化','','只比较同一钟面、日界、fold 和 UTC 偏移。保护带内的变化须复核。','']
    for row in rows:
        detail='。'.join(k+'　'+'、'.join(row[k]) for k in ('新增必见','消失','转为待定','脱离待定') if row[k])
        held='（待核）' if row['涉及保护带'] else ''
        lines.append(f"- {row['交界']} · {row['钟面']} · {row['日界']} · fold={row['fold']}{held}　{detail}")
    return lines+['']
