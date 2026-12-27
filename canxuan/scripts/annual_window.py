"""Civil birth-second sweep. Preserve gaps, folds and half-open annual edges."""
from datetime import datetime, timedelta
from calendar_core import wall_choices, UTC
from luck_cycle import age, series
from luck_dates import boundary

DAY = timedelta(days=1)


def sweep(first, duration, zone, initial, side, method, month, count, year, *, track=False):
    start, stop = (datetime.fromisoformat(year[k]) for k in ('立春UTC','止不含UTC'))
    low, high = start.replace(tzinfo=None)-DAY, stop.replace(tzinfo=None)+DAY
    names = series(month, side, count)
    sign = -1 if side == '顺' else 1
    rate = 1 + 120*sign
    rows = []
    previous = None
    until = 0
    for n in range(duration):
        if n == until:
            # Re-anchor at every change of whole age-month. Birth date and offset
            # are constant within the civil chart segment supplied by chart_window.
            seconds = initial + sign*n
            until = min(duration,n+(seconds%21600+1 if sign<0 else 21600-seconds%21600))
            local = (first+timedelta(seconds=n)).replace(tzinfo=zone)
            a = age(seconds)
            base = [datetime.fromisoformat(boundary(local,dict(a,年=a['年']+10*i),method)['当地'])
                    for i in range(count+1)]
            anchor = n
            delta = timedelta(seconds=rate*(until-n-1))
            # UTC offsets have magnitude below one day. Keep both endpoints
            # of every decade that could intersect the target annual interval.
            possible = [i for i in range(count) if min(base[i],base[i]+delta)<high
                        and max(base[i+1],base[i+1]+delta)>low]
            needed = sorted({k for i in possible for k in (i,i+1)} | {0,count})
        shift = timedelta(seconds=rate*(n-anchor))
        choices = {i:tuple(wall_choices(base[i]+shift,zone).values()) for i in needed}
        periods = []
        for i in possible:
            left,right = choices[i],choices[i+1]
            if len(left)==len(right)==1 and left[0]<stop and right[0]>start:
                periods.append((i+1,names[i],left[0]<=start,right[0]>=stop))
        if periods:
            state = '全年覆盖' if periods[0][2] and periods[-1][3] else '部分覆盖'
        elif choices[0] and stop<=min(choices[0]):
            state = '首运前'
        elif choices[count] and start>=max(choices[count]):
            state = '超出所列步数'
        else:
            state = '边界待核'
        issues = [(i, '跳时空缺' if not v else '回拨重叠') for i,v in choices.items()
                  if len(v)!=1 and any(i in (j,j+1) for j in possible)]
        signature = (state,periods,issues)
        if track:
            # Split at every discontinuity in a boundary inside the target interval.
            offsets={str(j+1):choices[j][0] for i,_,_,_ in periods for j in (i-1,i)
                     if start<choices[j][0]<stop}
            signature+=(tuple((k,t-timedelta(seconds=n*rate)) for k,t in offsets.items()),)
        if signature != previous:
            if rows:
                rows[-1]['止不含']=(first+timedelta(seconds=n)).isoformat()
            rows.append(dict(起=(first+timedelta(seconds=n)).isoformat(),状态=state,
                             大运=[dict(步次=i,干支=p,含年初=l,覆盖至年末=r) for i,p,l,r in periods],
                             待核=[dict(端点=i+1,原因=v) for i,v in issues],交运范围UTC={}))
            if track:
                rows[-1].update(段首交运UTC={k:t.isoformat() for k,t in offsets.items()},每出生秒位移秒=rate)
            previous = signature
        for i,p,l,r in periods:
            for j in (i-1,i):
                t=choices[j][0]
                if start<t<stop:
                    stamp=t.isoformat()
                    limits=rows[-1]['交运范围UTC'].setdefault(str(j+1),[stamp,stamp])
                    limits[0]=min(limits[0],stamp)
                    limits[1]=max(limits[1],stamp)
    rows[-1]['止不含']=(first+timedelta(seconds=duration)).isoformat()
    return rows


def summary(spans):
    lines=['','### 出生时间怎样影响流年归属','',
           '按出生地钟表逐秒核对，区间含起点、不含终点。交运上下界用 UTC，界内可能有跳跃。']
    for a,b in zip(spans[::2],spans[1::2]):
        same=a['逐秒归属']==b['逐秒归属']
        for span in ([a] if same else [a,b]):
            label='两法' if same else span['算法']
            ids='、'.join(map(str,span['盘号']))
            for row in span['逐秒归属']:
                parts=[f"第{p['步次']}步{p['干支']}" for p in row['大运']]
                details=[' → '.join(parts)] if parts else []
                for k,(lo,hi) in row['交运范围UTC'].items():
                    which='所列末运结束' if int(k)>span['步数'] else '第'+k+'步开始'
                    details.append(which+' '+lo+(' 至 '+hi if lo!=hi else ''))
                details.extend('第'+str(v['端点'])+'个端点'+v['原因'] for v in row['待核'])
                lines.append(f"- 盘 {ids}，{span['方向']}排{label}，{row['起']} 至 {row['止不含']} 前（fold={span['fold']}），"+'，'.join([row['状态']]+details)+'。')
    return lines+['']
