"""Descriptive paired comparisons for the synthetic outcome exercise."""
from collections import Counter

RULES=('甲组','乙组','沿用上期','总判达标','总判未达标')
GROUPS=('未提前看过','看过且改变行为','看过未改变行为','看过但行为未知','是否看过未知')


def exposure(row):
    if row['提前看过'] is None:
        return GROUPS[4]
    if not row['提前看过']:
        return GROUPS[0]
    return {True:GROUPS[1],False:GROUPS[2],None:GROUPS[3]}[row['据此改变行为']]


def compare(rows, a, b):
    # Contribution to the paired difference is -1, 0 or 1. Removing one
    # observation changes both denominators identically.
    outcomes=Counter(int(hits[a])-int(hits[b]) for _,hits in rows)
    n=len(rows)
    diff=outcomes[1]-outcomes[-1]
    remaining=[diff-k for k in outcomes] if n>1 else []
    return dict(判断=a,对照=b,仅判断命中=outcomes[1],仅对照命中=outcomes[-1],
                同得分=outcomes[0],净命中差=diff if n else None,
                留一净差范围=[min(remaining),max(remaining)] if remaining else None,
                留一改变胜负或平局=any((v>0)-(v<0)!=(diff>0)-(diff<0) for v in remaining)
                if remaining else None)


def audit_unit(items, plan):
    common=[]
    misses={k:[] for k in RULES[:2]}
    missing=[]
    abstain=[]
    exposed={g:[] for g in GROUPS}
    eligible=[]
    both_wrong=[]
    for row in items:
        i=row['序号']
        p=plan[i]
        group=exposure(row)
        exposed[group].append(i)
        actual=row['结果']
        forecasts=(p['甲组'],p['乙组'],p['上期计数']>=p['阈值'],True,False)
        if actual is None:
            missing.append(i)
        if None in forecasts:
            abstain.append(i)
        else:
            eligible.append(i)
        if actual is None:
            continue
        hits={name:prediction==actual for name,prediction in zip(RULES,forecasts)}
        for name in misses:
            if p[name] is not None and not hits[name]:
                misses[name].append(i)
        if None not in forecasts:
            common.append((i,hits))
            if not hits['甲组'] and not hits['乙组']:
                both_wrong.append(i)
    def totals(rows):
        return {k:sum(h[k] for _,h in rows) for k in RULES} if rows else None
    by_id=dict(common)
    buckets={}
    for g,ids in exposed.items():
        sub=[(i,by_id[i]) for i in ids if i in by_id]
        buckets[g]=dict(全部编号=ids,共同样本=len(sub),命中=totals(sub))
    n=len(common)
    counts=totals(common)
    bounds={}
    if eligible:
        for k in RULES:
            known=counts[k] if counts else 0
            bounds[k]=[known,known+len(eligible)-n]
    pairs=[('甲组','乙组')]+[(a,b) for a in RULES[:2] for b in RULES[2:]]
    return dict(登记数=len(items),共同编号=list(by_id),缺失编号=missing,至少一组未判断编号=abstain,
                已知未中编号=misses,两组均未中编号=both_wrong,共同样本命中=counts,
                按提前获知分层=buckets,配对比较=[compare(common,a,b) for a,b in pairs],
                双方已判断数=len(eligible),补齐缺失后的命中数界限=bounds)


def audit(result,plan):
    groups={}
    for row in result['逐项']:
        groups.setdefault((row['指标'],row['阈值'],row['观察分钟']),[]).append(row)
    return [dict(指标=m,阈值=t,观察分钟=minutes,**audit_unit(rows,plan)) for (m,t,minutes),rows in groups.items()]


def render(groups):
    lines=['## 多基准与反例核对','',
           '按指标、阈值和观察时长分开比较。以下列出命中条数，留一检查只做敏感性分析，原记录全部保留。']
    def ids(seq):
        return '、'.join(map(str,seq)) or '无'
    def scores(values):
        return '，'.join(k+' '+str(v) for k,v in values.items()) if values else '无法比较'
    for g in groups:
        n=len(g['共同编号'])
        lines+=['',f"### {g['指标']}（至少 {g['阈值']}，观察 {g['观察分钟']} 分钟）",'',
                f"登记 {g['登记数']} 条，可共同比较 {n} 条。缺失编号 {ids(g['缺失编号'])}，至少一组未判断编号 {ids(g['至少一组未判断编号'])}。",
                '', '已知未中（含另一组未判断的记录）　'+'，'.join(k+' '+ids(v) for k,v in g['已知未中编号'].items())+'。',
                '', '两组均未中编号　'+ids(g['两组均未中编号']),'']
        for label,sub in g['按提前获知分层'].items():
            if sub['全部编号']:
                lines.append(f"- {label}　编号 {ids(sub['全部编号'])}，共同样本 {sub['共同样本']} 条。"+scores(sub['命中']))
        if g['双方已判断数']>n:
            bounds=g['补齐缺失后的命中数界限']
            lines+=['',f"若补齐双方已判断的全部 {g['双方已判断数']} 条结果，各方法分别可能命中 "+
                    '，'.join(f"{k} {v[0]}–{v[1]}" for k,v in bounds.items())+'。各自的上限未必能同时达到。']
        if not n:
            lines+=['','没有共同样本，不能比较。']
            continue
        lines+=['','共同样本命中　'+scores(g['共同样本命中']),'',
                '|判断|对照|仅判断命中|仅对照命中|净命中差|留一净差范围|',
                '|---|---|---|---|---|---|']
        for p in g['配对比较']:
            span=p['留一净差范围']
            text=f'{span[0]} 至 {span[1]}' if span else '样本不足'
            lines.append(f"|{p['判断']}|{p['对照']}|{p['仅判断命中']}|{p['仅对照命中']}|{p['净命中差']}|{text}|")
        if n==1:
            lines+=['','只有一条共同记录，无法做留一比较。']
        elif any(p['留一改变胜负或平局'] for p in g['配对比较']):
            lines+=['','至少一项比较去掉单条记录后会改变领先或持平关系。']
    return '\n'.join(lines+['','分层只描述观察记录。无法据此证明心理暗示、自我实现或预测有效。留一范围和缺失界限均非置信区间。'])
