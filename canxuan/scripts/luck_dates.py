"""Civil calendar sensitivity checks. No implicit resolution of gaps or folds."""
from calendar import monthrange
from datetime import datetime, timedelta
from itertools import combinations
from calendar_core import wall_choices
from bazi_compare import day_hour
from pillar_patterns import GROUPS
import branch_relations

METHODS = ('先年后月', '合计月数')


def shift_month(t, n):
    y, m = divmod(t.year * 12 + t.month - 1 + n, 12)
    return t.replace(year=y, month=m+1, day=min(t.day, monthrange(y, m+1)[1]))


def boundary(wall, age, method):
    local = wall.replace(tzinfo=None, fold=0)
    months = age['年'] * 12
    if method == METHODS[0]:
        local = shift_month(local, months)
        months = 0
    elif method != METHODS[1]:
        raise ValueError()
    target = shift_month(local, months + age['月']) + timedelta(
        days=age['日'], hours=age['时'], minutes=age['分'])
    choices = wall_choices(target, wall.tzinfo)
    return dict(当地=target.isoformat(), UTC=[u.isoformat() for u in choices.values()],
                状态=('跳时空缺', '可定位', '回拨重叠')[len(choices)])


def links(chart, luck, annual):
    slots = dict(chart, 大运=luck, 流年=annual)
    found = []
    for name, (index, groups) in GROUPS.items():
        for sites in combinations(slots, len(groups[0])):
            if all(k in chart for k in sites):
                continue
            chars = {k: slots[k][index] for k in sites}
            for group in groups:
                if sorted(chars.values()) == sorted(group):
                    found.append(dict(类型=name, 组合=group, 位置=chars))
    return found


def extended(chart,luck,annual):
    slots=dict(chart,大运=luck,流年=annual)
    records,_=branch_relations.collect({k:v[1] for k,v in slots.items()},branch_relations.SLOTS+('大运','流年'))
    branch_relations.interpret(records)
    extras=[]
    for x in records:
        sources=[p for p in ('大运','流年') if p in x['位置']]
        if not sources or x['类别'] in ('六合','六冲','三合齐字'):
            continue
        row=dict(类别=x['类别'],组合=x['组合'],位置=x['位置'],来源=sources)
        if x['类别']=='刑向':
            row.update(起位=x['起位'],止位=x['止位'],三刑齐字=bool(x['所属齐字编号']))
        extras.append(row)
    return extras


def extras_text(items):
    def name(x):
        pos=x['位置']
        if x['类别']=='刑向':
            return '刑向'+'→'.join(k+pos[k] for k in (x['起位'],x['止位']))+('（三刑齐）' if x['三刑齐字'] else '（逐对）')
        return '、'.join(k+z for k,z in pos.items())+x['类别']
    return '。'.join(map(name,items))


def overlay(wall, row, period, annual):
    base = day_hour(wall)
    hour = base['连续子时时柱示例']['时柱']
    views = []
    for rule, day in base['日柱对照'].items():
        if views and views[0]['本命']['日柱'] == day:
            views[0]['日界'] = '两种日界相同'
            continue
        chart = dict(年柱=row['年柱'], 月柱=row['月柱'], 日柱=day, 时柱=hour)
        views.append(dict(日界=rule, 本命=chart, 运干=period['按日干'][day[0]]['明干'],
                          岁干=annual['按日干'][day[0]]['明干'],
                          新见组合=links(chart, period['干支'], annual['流年']),扩展地支=extended(chart,period['干支'],annual['流年'])))
    return views


def timeline(wall, row, annual, method):
    periods = row['大运']
    result = dict(算法=method, 边界=[], 流年分段=[])
    if row['交节待核']:
        return dict(result, 状态='交节待核')
    last = periods[-1]['起始折龄']
    ages = [p['起始折龄'] for p in periods] + [dict(last, 年=last['年']+10)]
    bounds = result['边界'] = [boundary(wall, a, method) for a in ages]
    if not annual:
        return dict(result, 状态='未指定流年')
    start, stop = (datetime.fromisoformat(annual[k]) for k in ('立春UTC','止不含UTC'))
    # An unresolved boundary only affects the adjacent periods.
    for i, p in enumerate(periods):
        left, right = bounds[i:i+2]
        if len(left['UTC']) != 1 or len(right['UTC']) != 1:
            continue
        lo = max(start, datetime.fromisoformat(left['UTC'][0]))
        hi = min(stop, datetime.fromisoformat(right['UTC'][0]))
        if lo < hi:
            result['流年分段'].append(dict(起UTC=lo.isoformat(), 止不含UTC=hi.isoformat(),
                序号=i+1, 大运=p['干支'], 对读=overlay(wall, row, p, annual)))
    segments = result['流年分段']
    if segments and segments[0]['起UTC']==annual['立春UTC'] and segments[-1]['止不含UTC']==annual['止不含UTC']:
        status = '全年覆盖'
    elif segments:
        status = '部分覆盖'
    elif bounds[0]['UTC'] and stop <= min(map(datetime.fromisoformat, bounds[0]['UTC'])):
        status = '首运前'
    elif bounds[-1]['UTC'] and start >= max(map(datetime.fromisoformat, bounds[-1]['UTC'])):
        status = '超出所列步数'
    else:
        status = '边界待核'
    return dict(result, 状态=status)


def describe(tables):
    if not tables[0]['边界']:
        return []
    lines = ['公历交运按出生地钟表列示，末行是所列范围的右端点。','',
             '|步次|先年后月|合计月数|','|---|---|---|']
    def label(b):
        return b['当地'] + ('' if b['状态']=='可定位' else '（'+b['状态']+'）')
    for i,(a,b) in enumerate(zip(*(t['边界'] for t in tables)),1):
        number = str(i) if i < len(tables[0]['边界']) else '止（不含）'
        lines.append(f'|{number}|{label(a)}|{label(b)}|')
    lines.append('')
    if tables[0]['状态']=='未指定流年':
        return lines
    same = tables[0]['流年分段']==tables[1]['流年分段'] and tables[0]['状态']==tables[1]['状态']
    for t in tables[:1] if same else tables:
        lines.extend([('两法分段相同' if same else t['算法'])+' · '+t['状态'],''])
        for s in t['流年分段']:
            lines.append(f"第{s['序号']}步 {s['大运']}，从 {s['起UTC']} 至 {s['止不含UTC']} 前。")
            for v in s['对读']:
                names = ['、'.join(k+z for k,z in x['位置'].items())+' '+x['类型'] for x in v['新见组合']]
                lines.append("- "+v['日界']+'（'+' '.join(v['本命'].values())+'），运干为'+v['运干']+'，岁干为'+v['岁干']+'。'+('；'.join(names) or '未新增所查组合')+'。')
                if v['扩展地支']:
                    lines.append('  - '+extras_text(v['扩展地支'])+'。')
            lines.append('')
    return lines


def differences(tables, annual):
    if not annual:
        return []
    start, stop = annual['立春UTC'], annual['止不含UTC']
    result = []
    for i, (a, b) in enumerate(zip(*(t['边界'] for t in tables))):
        if len(a['UTC']) != 1 or len(b['UTC']) != 1:
            continue
        x, y = a['UTC'][0], b['UTC'][0]
        lo, hi = max(start, min(x,y)), min(stop, max(x,y))
        if lo >= hi:
            continue
        def step(bound):
            n = i + int(bound <= lo)
            if n == 0:
                return '首运前'
            if n == len(tables[0]['边界']):
                return '所列范围外'
            return f'第{n}步'
        result.append(dict(起UTC=lo, 止不含UTC=hi, 先年后月=step(x), 合计月数=step(y)))
    return result
