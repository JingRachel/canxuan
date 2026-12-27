"""Intersect a solar month or target civil instant with already resolved annual spans."""
from datetime import datetime,timedelta
from itertools import combinations
from luck_cycle import jie,CYCLE,annual
from pillars import month_pillar,BRANCHES
from calendar_core import instant,resolve_zone,longitude
from bazi_compare import solar_options,day_hour
from ten_gods import relation,HIDDEN
from pillar_patterns import GROUPS
import branch_relations, officer_cycles

NAMES=('立春','惊蛰','清明','立夏','芒种','小暑','立秋','白露','寒露','立冬','大雪','小寒')


def months(y):
    year=CYCLE[(y-4)%60]
    bounds=[jie(y+int(i==11),name) for i,name in enumerate(NAMES)]+[jie(y+1,'立春')]
    return [dict(序号=i+1,起节=name,流月=month_pillar(year[0],BRANCHES[(i+2)%12]),
                 起=bounds[i].isoformat(),止不含=bounds[i+1].isoformat()) for i,name in enumerate(NAMES)]


def added(chart,luck,year,month,day):
    slots=dict(chart,大运=luck,流年=year,流月=month)
    if day:
        slots['流日']=day
    new={'流月','流日'}
    links=[]
    for p,q in combinations(slots,2):
        if not new.intersection((p,q)):
            continue
        a,b=slots[p][0],slots[q][0]
        if a+b in GROUPS['天干五合'][1] or b+a in GROUPS['天干五合'][1]:
            links.append(dict(类别='天干五合',位置={p:a,q:b}))
    items,_=branch_relations.collect({p:v[1] for p,v in slots.items()},tuple(slots))
    branch_relations.interpret(items)
    for x in items:
        if not new.intersection(x['位置']):
            continue
        row={k:v for k,v in x.items() if k not in ('编号','所属齐字编号')}
        if x['类别']=='刑向':
            row['三刑齐字']=bool(x['所属齐字编号'])
        links.append(row)
    def profile(pillar):
        stem=chart['日柱'][0]
        return dict(干支=pillar,明干=relation(stem,pillar[0])['十神'],
                    藏干={a:relation(stem,a)['十神'] for a in HIDDEN[pillar[1]]})
    return dict(月=profile(month),日=profile(day) if day else None,新增位置=links,官杀递查=officer_cycles.trace(chart,luck,year,month,day))


def review(y,cycles,charts,request,window=None):
    if cycles is None:
        yr=annual(y,[])
        cycles=dict(流年=yr["流年"],起=yr["立春UTC"],止不含=yr["止不含UTC"])
    table=months(y)
    target=None
    days={'仅流月':None}
    if 'annual_month' in request:
        n=request['annual_month']
        if type(n)!=int or not 1<=n<=12:
            raise ValueError()
        select=table[n-1]
    else:
        point=request['flow_at']
        if not isinstance(point,dict) or not {'local','zone'}<=point.keys()<={'local','zone','fold'}:
            raise ValueError()
        target=instant(**point)
        wall=target.astimezone(resolve_zone(point['zone']))
        opts=solar_options(wall,longitude(target))
        days=day_hour(wall)['日柱对照']
        if wall.year not in (y,y+1):
            raise ValueError()
        if len(opts)>1:
            if not any(x['年柱']==cycles['流年'] for x in opts):
                raise ValueError()
            return dict(状态='目标交节待核',节月候选=opts,流日候选=days,目标=point,分段=[])
        if not cycles['起']<=target.isoformat()<cycles['止不含']:
            raise ValueError()
        select,=[r for r in table if r['起']<=target.isoformat()<r['止不含']]
        if opts[0]['月柱']!=select['流月']:
            return dict(状态='两种节界计算待核',节月候选=opts,流日候选=days,目标=point,分段=[])
    if window is not None:
        return interval(window,cycles,select,days,request.get('flow_at'),target)
    result=[]
    gaps=[]
    for trial in cycles['试算']:
        for method in trial['算法对照']:
            keys=dict(方向=trial['方向'],算法=method['算法'],民用盘号=trial['盘号'])
            covered=[]
            for seg in method['分段']:
                a=max(seg['起'],select['起'])
                b=min(seg['止不含'],select['止不含'])
                if a>=b or (target and not a<=target.isoformat()<b):
                    continue
                covered.append((a,b))
                ids=sorted(set(trial['盘号'])|{t['盘号'] for t in seg['太阳时对读']})
                for i in ids:
                    for policy,day in days.items():
                        data=added(charts[i-1]['四柱'],seg['大运'],cycles['流年'],select['流月'],day)
                        result.append(dict(**keys,起=a,止不含=b,步次=seg['步次'],大运=seg['大运'],
                                           盘号=i,目标日界=policy,**data))
            if target:
                if not covered:
                    gaps.append(dict(**keys,状态=method['状态'],目标UTC=target.isoformat()))
            else:
                cursor=select['起']
                for start,end in sorted(covered)+[(select['止不含'],select['止不含'])]:
                    if start>cursor:
                        gaps.append(dict(**keys,状态=method['状态'],起=cursor,止不含=start))
                    cursor=max(cursor,end)
    return dict(状态='有未覆盖区间' if gaps else '已核对',节月=select,目标=request.get('flow_at'),
                目标UTC=target.isoformat() if target else None,分段=result,未覆盖=gaps)


def describe(v):
    if v is None:
        return []
    lines=['','## 流月与流日','','以立春为寅月起点，按节换月。交运和节月区间使用 UTC，含起点、不含终点。']
    if '节月' not in v:
        return lines+[v['状态']+'，暂不归运。候选为'+'、'.join(x['年柱']+'年'+x['月柱']+'月' for x in v['节月候选'])+'。']
    m=v['节月']
    lines.append(f"第{m['序号']}月{m['流月']}，从{m['起节']} {m['起']} 到 {m['止不含']} 前。")
    if '出生分段' in v:
        return lines+describe_interval(v)
    if v['目标']:
        lines.append('只查目标瞬间 '+v['目标UTC']+'，流日以目标地民用时分日。下列区间是所在运月交集。')
    for x in v['分段']:
        label=x['目标日界']+x['日']['干支']+'日，日干为'+x['日']['明干'] if x['日'] else '仅查流月'
        lines.append(f"- 盘 {x['盘号']}，{x['方向']}排，{x['算法']}，第{x['步次']}步{x['大运']}，{x['起']} 至 {x['止不含']} 前。月干为{x['月']['明干']}，{label}。")
        extra=officer_cycles.notes(x['官杀递查'],('流月','流日'))
        if extra:
            lines.append('  - '+extra+'。')
        if x['新增位置']:
            lines.append('  - '+'。'.join('、'.join(p+a for p,a in r['位置'].items())+r['类别'] for r in x['新增位置'])+'。')
    for x in v['未覆盖']:
        span=x['目标UTC'] if '目标UTC' in x else x['起']+' 至 '+x['止不含']+' 前'
        lines.append('- '+x['方向']+'排，'+x['算法']+'，'+span+' 未归运。流年核查状态为'+x['状态']+'。')
    return lines


def interval(window,cycles,month,days,point,target):
    from brief_cycles import ranges
    payload,result,options=window
    # Calendrical endpoints and disambiguated target instants are whole seconds.
    lo=target.isoformat() if target else month['起']
    hi=(target+timedelta(seconds=1)).isoformat() if target else month['止不含']
    bounds=dict(立春UTC=lo,止不含UTC=hi,流年=cycles['流年'])
    spans=ranges(payload,result,options,bounds,track=True)
    records=[]
    pending=[]
    lookup={}
    views=[]
    covered={(s['起'],s['止不含'],s['fold']) for s in spans}
    for seg in result['区间']:
        if (seg['起'],seg['止不含'],seg.get('fold')) not in covered:
            pending.append(dict(起=seg['起'],止不含=seg['止不含'],fold=seg.get('fold'),
                                原因='当地时刻不存在' if 'fold' not in seg else '出生交节待核'))
    for span in spans:
        for row in span['逐秒归属']:
            items=[]
            for step in row['大运']:
                index=step['步次']
                solar=[{k:v for k,v in a.items() if k!='对读'} for a in row['太阳时对读'] if a['对读']['步次']==index]
                ids=sorted(set(span['盘号'])|{x['盘号'] for x in solar})
                refs=[]
                for i,policy in ((i,p) for i in ids for p in days):
                    key=(i,index,step['干支'],policy)
                    if key not in lookup:
                        chart=result['候选'][i-1]['四柱']
                        facts=added(chart,step['干支'],cycles['流年'],month['流月'],days[policy])
                        lookup[key]=len(views)+1
                        views.append(dict(编号=len(views)+1,盘号=i,目标日界=policy,步次=index,大运=step['干支'],**facts))
                    refs.append(lookup[key])
                items.append(dict(步次=index,大运=step['干支'],从目标起点覆盖=step['含年初'],
                                 覆盖至目标末尾=step['覆盖至年末'],对读编号=refs,太阳时绑定=solar))
            status=row['状态'].replace('全年覆盖','目标已覆盖')
            records.append(dict(出生起=row['起'],出生止不含=row['止不含'],fold=span['fold'],方向=span['方向'],
                                算法=span['算法'],民用盘号=span['盘号'],归属=items,状态=status,待核=row['待核'],
                                段首交运UTC=row['段首交运UTC'],每出生秒位移秒=row['每出生秒位移秒']))
    ok=records and not pending and all(r['状态']=='目标已覆盖' for r in records)
    return dict(状态='已核对' if ok else '有未覆盖区间',节月=month,目标=point,目标UTC=lo if target else None,
                目标起UTC=lo,目标止不含UTC=hi,出生分段=records,未覆盖=pending,分段=views)


def describe_interval(v):
    lines=['以下按出生地钟表分段，逐段查运。序号只指本节的对读记录。']
    if v['目标']:
        lines.append('指定瞬间 '+v['目标UTC']+'，流日按目标地民用时换日。')
    for gap in v['未覆盖']:
        lines.append('- '+gap['起']+' 至 '+gap['止不含']+' 前，'+gap['原因']+'。')
    for r in v['出生分段']:
        text=f"- {r['出生起']} 至 {r['出生止不含']} 前（fold={r['fold']}），{r['方向']}排，{r['算法']}，{r['状态']}。"
        for step in r['归属']:
            text+=f"第{step['步次']}步{step['大运']}见记录"+'、'.join(map(str,step['对读编号']))+'。'
        for k,t in r['段首交运UTC'].items():
            text+=f"出生段首对应第{k}步边界 {t}，段内出生每晚一秒，边界移动 {r['每出生秒位移秒']:+d} 秒。"
        for issue in r['待核']:
            text+=f"端点{issue['端点']}{issue['原因']}。"
        lines.append(text)
    for x in v['分段']:
        day=x['目标日界']+'为'+x['日']['干支']+'日，日干'+x['日']['明干'] if x['日'] else '仅查流月'
        lines.append(f"- 记录{x['编号']}，盘 {x['盘号']}，第{x['步次']}步{x['大运']}，月干{x['月']['明干']}，{day}。")
        extra=officer_cycles.notes(x['官杀递查'],('流月','流日'))
        if extra:
            lines.append('  - '+extra+'。')
        if x['新增位置']:
            lines.append('  - '+'。'.join('、'.join(p+a for p,a in r['位置'].items())+r['类别'] for r in x['新增位置'])+'。')
    return lines
