"""Elapsed-time comparisons, never an automatic change of the month command."""
from datetime import timedelta
from month_division import inputs
from luck_cycle import around
from seasonal import phases
from calendar_core import resolve_zone

NEXT={'辰':'立夏','未':'立秋','戌':'立冬','丑':'立春'}
MODE='四立前十八日对照'


def cuts(branch,left,right):
    before=right-timedelta(days=18)
    after=left+timedelta(days=12) if branch=='辰' else None
    return before,after


def compare(payload,result):
    rows=[]
    zone=resolve_zone(payload['zone'])
    clocks=([result.get('时制联表',[])] if 'local' in payload else
            [part['条件行'] for part in result['区间'] if 'fold' in part])
    for index,(a,b,guard,start,ids) in enumerate(inputs(payload,result)):
        source=clocks[index]
        info=dict(钟面条件=source,盘号=ids,起UTC=a.isoformat(),止不含UTC=b.isoformat())
        if guard:
            rows.append(dict(**info,状态='交节待核'))
            continue
        branch,={result['候选'][i-1]['四柱']['月柱'][1] for i in ids}
        if branch not in NEXT:
            rows.append(dict(**info,月支=branch,状态='非四季末月'))
            continue
        bounds=around(a,start)
        left,right=bounds['逆'][1],bounds['顺'][1]
        if not left<=a<b<=right or bounds['顺'][0]!=NEXT[branch]:
            rows.append(dict(**info,状态='交节待核'))
            continue
        first,second=cuts(branch,left,right)
        delta=int((first-second).total_seconds()) if second else None
        edges=sorted({a,b,*[t for t in (first,second) if t and a<t<b]})
        for x,y in zip(edges,edges[1:]):
            elapsed=x>=first
            spring=x>=second if second else None
            charts=[]
            for i in ids:
                chart=result['候选'][i-1]
                d=chart['分类']
                element=d['日主']['五行']
                ordinary=d['时令对照']['条件'][0]['日主五行状态']
                earth=phases('土')[element]
                charts.append(dict(盘号=i,四时=ordinary,四立前法=earth if elapsed else ordinary,
                              辰月十二日参照=(earth if spring else ordinary) if second else None,
                              旺相筛选改变=(ordinary in '旺相')!=(earth in '旺相') and elapsed))
            rows.append(dict(钟面条件=source,状态='分界有别' if second and elapsed!=spring else '可对照',月支=branch,盘号=ids,
                       起UTC=x.isoformat(),止不含UTC=y.isoformat(),起当地=x.astimezone(zone).isoformat(),
                       止不含当地=y.astimezone(zone).isoformat(),起节=start,起节UTC=left.isoformat(),
                       下节=NEXT[branch],下节UTC=right.isoformat(),四立前十八日起UTC=first.isoformat(),
                       清明后十二日UTC=second.isoformat() if second else None,前法减后法秒=delta,
                       四立前法进入土段=elapsed,辰月已满十二日=spring,逐盘=charts))
    return dict(口径=MODE,分段=rows,司令裁定=None)


def describe(v):
    if v is None:
        return []
    lines=['','## 土旺时段对照','','四立前倒推十八个实足日。仅辰月另把清明后满十二日作为试算分界，未改月柱、藏干或司令。']
    for r in v['分段']:
        lead='- 盘 '+ '、'.join(map(str,r['盘号']))+'，'
        if '逐盘' not in r:
            lines.append(lead+r['状态']+'。')
            continue
        text=lead+r['起当地']+' 至 '+r['止不含当地']+' 前。'+r['下节']+'前十八日分界为 '+r['四立前十八日起UTC']+'。'
        if r['清明后十二日UTC']:
            secs=r['前法减后法秒']
            h,rem=divmod(abs(secs),3600)
            text+='清明后十二日分界为 '+r['清明后十二日UTC']+'。前一分界'+('晚' if secs>0 else '早' if secs<0 else '相同')+(f'{h}小时{rem//60}分{rem%60}秒' if secs else '')+'。'
        lines.append(text)
        for c in r['逐盘']:
            extra='，辰月十二日参照为'+c['辰月十二日参照'] if c['辰月十二日参照'] else ''
            lines.append(f"  - 盘 {c['盘号']}，四时为{c['四时']}，四立前法为{c['四立前法']}"+extra+'。')
    return lines
