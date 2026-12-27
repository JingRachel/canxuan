"""Compare alternative windows. Only whole charts share IDs across scenarios."""
import branch_compare
import usage_window
import term_review
from branch_audit import shifts, shift_lines
from chart_window import calculate, stability
from ten_gods import POSITIONS

NOTE = ('情境为备选。只比较有效记录中的完整四柱，盘号仅在本次输出中通用。'
        '同盘不证明同一瞬间，不能跨行拼盘、投票或按数量估算概率。')


def compare_groups(items):
    charts, index, groups = [], {}, []
    invalid, missing, partial = [], [], []
    rules = {}
    guards = set()
    for number, args, parts, options in items:
        group = dict(编号=number, 经度分段=[])
        if options:
            group['选定fold'] = options['fold']
        used = set()
        for pos, part in enumerate(parts or [None], 1):
            request = dict(options)
            if part is not None:
                request['longitude_east'] = list(part)
            data = calculate(*args, **request)
            for key in ('不存在秒数','单一秒数','重复秒数'):
                group[key] = data[key]
            mapping = {}
            for chart in data['候选']:
                key = tuple(chart['四柱'][p] for p in POSITIONS)
                if key not in index:
                    index[key] = len(charts)+1
                    charts.append(dict(chart, 编号=index[key], 来源=[]))
                idx = index[key]
                charts[idx-1]['来源'].append(dict(情境=number, 分段=pos))
                mapping[chart['编号']] = idx
                used.add(idx)
            for segment in data['区间']:
                for branch in segment.get('条件行', []):
                    for clock, local_id in branch['盘号'].items():
                        idx = mapping[local_id]
                        branch['盘号'][clock] = idx
                        rules.setdefault((clock,branch['日界']),{}).setdefault(number,set()).add(idx)
            guards.update(data['待核边界'])
            group['经度分段'].append(dict(分段=pos, 经度范围=list(part) if part else None,
                                         盘号=sorted(mapping.values()), 取用时段=usage_window.periods(branch_compare.periods(data["区间"]),charts), 地支变化点=shifts(branch_compare.periods(data['区间']),charts), 地支时段索引=branch_compare.periods(data['区间']), 区间=data['区间'],
                                         待核边界=data['待核边界'], 黄经分类=data['黄经分类']))
        if not used:
            invalid.append(number)
        else:
            if not parts:
                missing.append(number)
            if group['不存在秒数']:
                partial.append(number)
        group['组内对照'] = stability(charts, used) if used else None
        groups.append(group)
    by_rule = {}
    for (clock, policy), grouped in rules.items():
        if missing and clock!='民用时':
            continue
        summary = stability(charts, set.union(*grouped.values()))
        summary['有效组共有盘号'] = sorted(set.intersection(*grouped.values()))
        by_rule.setdefault(clock,{})[policy] = summary
    valid = [set(g['组内对照']['候选编号']) for g in groups if g['组内对照']]
    return dict(模式='charts', 情境=groups, 候选=charts, 无有效时刻编号=invalid,
                部分跳时编号=partial, 缺经度编号=missing, 待核边界=sorted(guards),
                有效组共有盘号=sorted(set.intersection(*valid)) if valid else [],
                有效组合并对照=stability(charts,index.values()) if charts else None,
                跨组按口径对照=by_rule, 说明=NOTE)


def render(result):
    def join(values):
        return '、'.join(map(str,values)) or '无'
    lines = ['# 多地点四柱对照', '', NOTE, '']
    for key in ('无有效时刻编号','部分跳时编号','缺经度编号','待核边界'):
        if result[key]:
            lines.append('- '+key+'　'+join(result[key]))
    if result['缺经度编号']:
        lines.append('部分有效组未给经度，跨组固定口径只比较民用时。')
    if not result['候选']:
        return '\n'.join(lines+['','所有时段均无有效瞬间，无法比较。'])
    lines += ['', '有效组共有盘号（允许各组口径不同）　'+join(result['有效组共有盘号']),
              '', '## 各范围内哪些柱保持不变', '',
              '|范围|年柱|月柱|日柱|时柱|日主|盘号|','|---|---|---|---|---|---|---|']
    def row(title, summary):
        fields = [summary['一致项'].get(k,'有变化') for k in (*POSITIONS,'日主')]
        lines.append('|'+title+'|'+'|'.join(fields)+'|'+join(summary['候选编号'])+'|')
    row('全部已算条件',result['有效组合并对照'])
    for clock, choices in result['跨组按口径对照'].items():
        for policy, summary in choices.items():
            row(clock+' · '+policy,summary)
    for group in result['情境']:
        if group['组内对照']:
            row('情境 '+str(group['编号'])+' 全部口径',group['组内对照'])
    lines += ['', '固定口径后各有效组都能出现的完整盘号', '']
    for clock, choices in result['跨组按口径对照'].items():
        for policy, summary in choices.items():
            lines.append('- '+clock+' · '+policy+'　'+join(summary['有效组共有盘号']))
    lines += ['', '## 整盘与来源', '', '|盘号|年 月 日 时|明干十神（年 月 时）|情境 / 经度分段|',
              '|---|---|---|---|']
    for chart in result['候选']:
        sources = join(f"{s['情境']} / {s['分段']}" for s in chart['来源'])
        gods = ' '.join(chart['分类']['逐柱'][p]['明干']['十神'] for p in ('年柱','月柱','时柱'))
        lines.append(f"|{chart['编号']}|{' '.join(chart['四柱'].values())}|{gods}|{sources}|")
    lines += ['', '## 各组保留条件', '']
    for g in result['情境']:
        label = '情境 '+str(g['编号'])
        if not g['组内对照']:
            lines.append('- '+label+'　无有效时刻')
            continue
        if '选定fold' in g:
            label += f"（仅重复钟点取 fold={g['选定fold']}）"
        for part in g['经度分段']:
            held = join(part['待核边界'])
            lines.append(f"- {label} · 分段 {part['分段']}　盘号 {join(part['盘号'])}，待核边界 {held}")
            lines+=term_review.lines(part['取用时段'])
            lines+=shift_lines(part['地支变化点'])
    lines+=usage_window.render(result["有效组合并对照"]["取用对照"])
    lines+=branch_compare.lines(result['有效组合并对照']['地支对照'],'跨情境地支关系')
    return '\n'.join(lines+['','逐段时间、回拨分支、日界及同一经度配对见 JSON 条件行。'])
