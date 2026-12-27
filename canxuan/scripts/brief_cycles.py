"""Attach civil-time examples only to their own complete natal charts."""
import officer_cycles
from datetime import datetime, timedelta
from luck_cycle import compute, age, around
from annual_window import sweep, summary
from luck_dates import METHODS, boundary, links, extended, extras_text
from ten_gods import relation,HIDDEN
from brief_clocks import bindings
from calendar_core import UTC, resolve_zone


def samples(payload, result):
    if 'local' in payload:
        yield payload, result.get('民用盘号',range(1, len(result['候选'])+1)),result.get('时制联表',[])
        return
    for segment in result['区间']:
        if 'fold' not in segment:
            continue
        ids = sorted({r['盘号']['民用时'] for r in segment['条件行']})
        last = datetime.fromisoformat(segment['止不含']) - timedelta(seconds=1)
        for stamp in dict.fromkeys((segment['起'], last.isoformat())):
            yield dict(local=stamp, zone=payload['zone'], fold=segment['fold']), ids,segment['条件行']


def step_view(i,chart,period,year):
    day=chart['日柱'][0]
    luck=period['干支']
    def hidden(p):
        return {a:relation(day,a)['十神'] for a in HIDDEN[p[1]]}
    return dict(盘号=i,步次=period['步次'],大运=luck,运干=relation(day,luck[0])['十神'],
                岁干=relation(day,year[0])['十神'],运藏=hidden(luck),岁藏=hidden(year),
                官杀递查=officer_cycles.trace(chart,luck,year),新见组合=links(chart,luck,year),扩展地支=extended(chart,luck,year))


def step_text(view):
    parts=['、'.join(k+z for k,z in c['位置'].items())+c['类型'] for c in view['新见组合']]
    if view['扩展地支']:
        parts.append(extras_text(view['扩展地支']))
    extra=officer_cycles.notes(view['官杀递查'],('大运','流年'))
    if extra:
        parts.append(extra)
    return '。'.join(parts) or '未新增所查组合'


def alternative(rows,ids,result,period,year):
    return [dict(**link,对读=step_view(link['盘号'],result['候选'][link['盘号']-1]['四柱'],period,year))
            for link in bindings(rows) if link['民用盘号'] in ids]


def ranges(payload, result, options, year, *, track=False):
    """Within a fixed civil date, UTC offset and age-month, local start is affine."""
    if 'start' not in payload:
        return []
    zone = resolve_zone(payload['zone'])
    output = []
    for seg in result['区间']:
        if 'fold' not in seg or seg['交节待核']:
            continue
        first = datetime.fromisoformat(seg['起'])
        duration = int((datetime.fromisoformat(seg['止不含'])-first).total_seconds())
        utc = (first-timedelta(seconds=seg['UTC偏移秒'])).replace(tzinfo=UTC)
        ids = sorted({r['盘号']['民用时'] for r in seg['条件行']})
        endpoints = around(utc, seg['条件行'][0]['起节'])
        if not endpoints['逆'][1] <= utc <= utc+timedelta(seconds=duration-1) < endpoints['顺'][1]:
            continue
        for side in ('顺','逆'):
            if options.get('direction','并列') not in ('并列',side):
                continue
            sign = -1 if side=='顺' else 1
            initial = abs(int((endpoints[side][1]-utc).total_seconds()))
            # The first sample in a new age-month needs its preceding second too.
            change = initial%21600+1 if sign < 0 else 21600-initial%21600
            points = {0,duration-1}
            for i in range(change,duration,21600):
                points.update((i-1,i))
            for method in METHODS:
                trials = []
                for n in sorted(points):
                    local = first+timedelta(seconds=n)
                    b = boundary(local.replace(tzinfo=zone),age(initial+sign*n),method)
                    trials.append(dict(出生=local.isoformat(), **b))
                count=options.get('count',8)
                month=result['候选'][ids[0]-1]['四柱']['月柱']
                rows=sweep(first,duration,zone,initial,side,method,month,count,year,track=track)
                for row in rows:
                    row['逐步对读']=[step_view(i,result['候选'][i-1]['四柱'],p,year['流年'])
                                      for p in row['大运'] for i in ids]
                    row['太阳时对读']=[x for p in row['大运'] for x in alternative(seg['条件行'],ids,result,p,year['流年'])]
                output.append(dict(逐秒归属=rows,步数=count,盘号=ids, 起=seg['起'], 止不含=seg['止不含'], fold=seg['fold'],
                    方向=side, 算法=method, 最小=min(trials,key=lambda v:v['当地']),
                    最大=max(trials,key=lambda v:v['当地']), 核查点=trials))
    return output


def attach(payload, result, options):
    examples = []
    for point, ids,clock_rows in samples(payload, result):
        cycle = compute(dict(point, **options))
        year = cycle['流年对照']
        for row in cycle['条件']:
            charts = {i:result['候选'][i-1]['四柱'] for i in ids
                      if all(result['候选'][i-1]['四柱'][k]==row[k] for k in ('年柱','月柱'))}
            if not charts:
                raise ValueError()
            methods = []
            for table in row['公历对照']:
                segments = []
                for s in table['流年分段']:
                    views = []
                    for v in s['对读']:
                        i, = [i for i, chart in charts.items() if chart == v['本命']]
                        views.append(step_view(i,charts[i],dict(步次=s['序号'],干支=s['大运']),year['流年']))
                    segments.append(dict(起=s['起UTC'], 止不含=s['止不含UTC'], 大运=s['大运'],
                                         步次=s['序号'], 逐盘=views,太阳时对读=alternative(clock_rows,charts,result,
                                             dict(步次=s['序号'],干支=s['大运']),year['流年'])))
                bounds = table['边界']
                methods.append(dict(算法=table['算法'], 状态=table['状态'], 首运=bounds[0] if bounds else None,
                                    异常端点=[b for b in bounds if b['状态']!='可定位'], 分段=segments))
            examples.append(dict(当地=point['local'], fold=point.get('fold',0), 盘号=list(charts),
                                 方向=row['方向'], 所取节=row['所取节'], 算法对照=methods,
                                 归属差异=row['流年归属差异']))
    if not examples:
        return None
    return dict(首运钟面范围=ranges(payload,result,options,year), 时区=payload['zone'], 时段采样='start' in payload, 流年=year['流年'],
                起=year['立春UTC'], 止不含=year['止不含UTC'], 试算=examples)


def describe(data):
    if not data:
        return []
    lines = ['', '## 本命与运年', '',
             f"{data['流年']}流年从 {data['起']} 至 {data['止不含']} 前。分段使用 UTC，出生与首运按 {data['时区']} 民用时列示。",'']
    if data['时段采样']:
        lines += ['交节待核段不归运。首运钟面另查折龄跨月前后，按整秒求上下界，区间内可能有跳跃。钟面范围未剔除未来跳时或回拨，不能当作 UTC 范围。太阳时盘共用民用时交运边界，按各自日干重算十神。','']
        spans=data['首运钟面范围']
        for a,b in zip(spans[::2],spans[1::2]):
            together=all(a[k]==b[k] for k in ('最小','最大'))
            for span in ([a] if together else [a,b]):
                method='两法' if together else span['算法']
                lines.append(f"- {span['起']} 至 {span['止不含']} 前（fold={span['fold']}），{span['方向']}排{method}首运钟面 {span['最小']['当地']} 至 {span['最大']['当地']}。")
        if spans:
            lines.extend(summary(spans))
            lines.extend(['### 时段内各步对读','按盘号、步次和大运列一次。适用的出生区间、方向及算法见上表。',''])
            seen=set()
            for span in spans:
                for row in span['逐秒归属']:
                    for v in row['逐步对读']+[x['对读'] for x in row['太阳时对读']]:
                        key=(v['盘号'],v['步次'],v['大运'])
                        if key in seen:
                            continue
                        seen.add(key)
                        lines.append(f"- 盘 {key[0]} 第{key[1]}步{key[2]}，运干{v['运干']}，岁干{v['岁干']}。"+step_text(v)+'。')
            lines.extend(['','### 首尾时刻的十神与组合示例',''])
    for r in data['试算']:
        who = '、'.join(map(str,r['盘号']))
        lines += [f"### 盘 {who} · {r['方向']}排取{r['所取节']} · {r['当地']}（fold={r['fold']}）",'']
        for d in r['归属差异']:
            lines += [f"**归属有分歧**　{d['起UTC']} 至 {d['止不含UTC']} 前，先年后月为{d['先年后月']}，合计月数为{d['合计月数']}。",'']
        a,b = r['算法对照']
        same = all(a[k]==b[k] for k in a if k!='算法')
        for m in ([a] if same else [a,b]):
            label = '两法所列结果相同' if same else m['算法']
            first = m['首运']
            if not first:
                lines += ['交节待核，暂不归运。','']
                continue
            lines += [f"{label}，首运 {first['当地']}，流年{m['状态']}。"]
            for bound in m['异常端点']:
                lines.append(f"- {bound['当地']} {bound['状态']}，相邻步留空。")
            for s in m['分段']:
                lines.append(f"- {s['起']} 至 {s['止不含']} 前，第{s['步次']}步{s['大运']}。")
                for view in s['逐盘']:
                    lines.append(f"  - 盘 {view['盘号']}，运干为{view['运干']}，岁干为{view['岁干']}。"+step_text(view)+'。')
                seen_solar=set()
                for alt in s['太阳时对读']:
                    v=alt['对读']
                    if v['盘号'] in seen_solar or v['盘号'] in r['盘号']:
                        continue
                    seen_solar.add(v['盘号'])
                    lines.append(f"  - 太阳时盘 {v['盘号']} 共用民用时交运边界，运干{v['运干']}，岁干{v['岁干']}。"+step_text(v)+'。')
            lines.append('')
    return lines + ['折龄参见《三命通会·论大运》转录。公历两法为计算对照，详见 references/luck_cycle.md。组合核对干合、支合、冲、刑、害、破及三合三方齐字，不判合化或吉凶。']
