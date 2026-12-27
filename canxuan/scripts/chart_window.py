"""Project a bounded civil time interval into linked, replayable pillar charts."""
from datetime import datetime, timedelta
import json
import branch_compare
import usage_window
from branch_audit import shifts, shift_lines
import sys
from calendar_core import TimeInputError, UTC
from conditional_chart import contrast
from input_guard import unique_pairs
from joint_window import SECOND, describe, split_pairs
from solar_pillars import limits
from ten_gods import POSITIONS, analyze
from time_window import window

CLOCKS = ('民用时', '平太阳时', '真太阳时')
YEAR_MONTH = '立春交节换年并按十二节换月'
NOTE = ('当地钟表逐秒采样，起含止不含。年、月按同一瞬间的立春及十二节条件，'
        '时柱只演示连续子时。每行共用同一日界规则，太阳时共用同一经度。'
        '编号不代表概率。保护带内即使只有一个取值也须待核。')


def slices(segment, bounds):
    """Split whenever attainable pairs or their guard flags change, within one fold."""
    if bounds is None:
        yield segment['起'], segment['止不含'], [((), (), None)]
        return
    wall = datetime.fromisoformat(segment['起'])
    end = datetime.fromisoformat(segment['止不含'])
    offset = timedelta(seconds=segment['UTC偏移秒'])
    previous = None
    while wall < end:
        utc = (wall-offset).replace(tzinfo=UTC)
        pairs = list(split_pairs(utc, *bounds))
        signature = [(key, near) for key, near, _ in pairs]
        if signature != previous:
            if previous is not None:
                yield start, wall.isoformat(), witnesses
            start, witnesses, previous = wall.isoformat(), pairs, signature
        wall += SECOND
    yield start, segment['止不含'], witnesses


def stability(charts, ids):
    ordered = sorted(ids)
    selected = [charts[i-1] for i in ordered]
    summary = contrast(selected)
    # contrast indexes its own subset. Always expose global identifiers.
    for groups in summary['差异项'].values():
        for group in groups:
            group['候选编号'] = [ordered[i-1] for i in group['候选编号']]
    return dict(取用对照=usage_window.compare(charts,ordered),候选编号=ordered, 地支对照=branch_compare.comparison(charts,ordered), **summary)


def calculate(start, end, zone, **options):
    if set(options) - {'longitude_east','fold'}:
        raise ValueError()
    bounds = limits(options['longitude_east']) if 'longitude_east' in options else None
    clocks = CLOCKS if bounds else CLOCKS[:1]
    selection = {k:options[k] for k in ('fold',) if k in options}
    base = window(start, end, zone, bazi=True, **selection)
    if selection:
        base['选定fold'] = selection['fold']
    charts, periods, ids, by_rule = [], [], {}, {}
    guards = set()
    solar = {name: [] for name in ('节气区间起点', '回归黄道太阳星座')}

    def register(ym, source, policy):
        key = (ym['年柱'], ym['月柱'], source['日柱对照'][policy],
               source['连续子时时柱示例']['时柱'])
        if key not in ids:
            pillars = dict(zip(POSITIONS, key))
            ids[key] = len(charts)+1
            charts.append(dict(编号=ids[key], 四柱=pillars, 分类=analyze(pillars)))
        return ids[key]

    for seg in base.pop('区间'):
        if 'fold' not in seg:
            periods.append(seg)
            continue
        for name, values in solar.items():
            if seg[name] not in values:
                values.append(seg[name])
        civil = seg['四柱分界对照']
        if civil['交节待核']:
            guards.add('交节')
        for first, stop, pairs in slices(seg, bounds):
            branches = []
            for key, near, witness in pairs:
                held = [c for c, flag in zip(CLOCKS[1:], near) if flag]
                guards.update(held)
                sources = [civil] + [describe(k) for k in key]
                for ym in civil[YEAR_MONTH]:
                    for policy in civil['日柱对照']:
                        mapping = {}
                        for clock, src in zip(clocks, sources):
                            idx = register(ym, src, policy)
                            mapping[clock] = idx
                            by_rule.setdefault(clock, {}).setdefault(policy, set()).add(idx)
                        branch = dict(起节=ym['起节'], 日界=policy, 盘号=mapping, 太阳时待核=held)
                        if bounds:
                            branch['段首例证东经度'] = witness
                        branches.append(branch)
            periods.append(dict(起=first, 止不含=stop, fold=seg['fold'], 重复时段=seg['重复时段'],
                                UTC偏移秒=seg['UTC偏移秒'], 交节待核=civil['交节待核'], 条件行=branches,
                                **{name: seg[name] for name in solar}))
    periods.sort(key=lambda s: (s['起'], s.get('fold', -1)))
    result = dict(**base, 区间=periods, 候选=charts, 待核边界=sorted(guards))
    result['地支时段索引']=branch_compare.periods(periods)
    result['地支变化点']=shifts(result['地支时段索引'],charts)
    result['取用时段']=usage_window.periods(result['地支时段索引'],charts)
    if any(r['中气待核'] for r in result['取用时段']):
        result['待核边界']=sorted(guards|{'中气'})
    result['说明'] = NOTE
    result['黄经分类'] = {name: dict(已见=[v for v in values if v is not None],
                                     含待核段=None in values,
                                     全程单值=values[0] if len(values)==1 else None)
                         for name,values in solar.items()} if charts else None
    result['全范围对照'] = stability(charts, ids.values()) if charts else None
    result['按口径对照'] = {clock: {policy: stability(charts, subset) for policy, subset in rules.items()}
                         for clock, rules in by_rule.items()}
    return result


def report(result):
    lines = ['# 出生时段与四柱对照', '', NOTE, '',
             '当地钟面秒数　' + '、'.join(k+' '+str(result[k]) for k in ('单一秒数','重复秒数','不存在秒数')), '']
    if '选定fold' in result:
        lines += [f"重复钟点仅取 fold={result['选定fold']}，单一钟点照常保留。", '']
    if not result['候选']:
        return '\n'.join(lines+['整个时段在该时区不存在，无法排盘。'])
    lines+=usage_window.render(result["全范围对照"]["取用对照"],result["取用时段"])
    lines+=shift_lines(result['地支变化点'])
    lines += branch_compare.lines(result['全范围对照']['地支对照'],'时段内地支关系')
    lines += ['## 节气与回归黄道', '', '两项共用太阳黄经，不能相互作证。', '']
    for name, info in result['黄经分类'].items():
        values = info['已见'] + (['含待核段'] if info['含待核段'] else [])
        lines.append('- '+name+'　'+'、'.join(values))
    lines.append('')
    if result['待核边界']:
        lines += ['**需复核边界　'+'、'.join(result['待核边界'])+'**', '']
    if len(result['按口径对照']) == 1:
        lines += ['未提供经度，仅核对民用时。', '']
    def row(title, summary):
        same = summary['一致项']
        values = [same.get(k, '有变化') for k in (*POSITIONS, '日主')]
        return '|'+title+'|'+'|'.join(values)+'|'+'、'.join(map(str,summary['候选编号']))+'|'
    lines += ['## 哪些柱位保持一致', '', '|口径|年柱|月柱|日柱|时柱|日主|盘号|',
              '|---|---|---|---|---|---|---|', row('全部条件', result['全范围对照'])]
    for clock, rules in result['按口径对照'].items():
        for policy, summary in rules.items():
            lines.append(row(clock+' · '+policy, summary))
    lines += ['', '## 各盘的明干十神', '', '|盘号|年 月 日 时|日主|年干|月干|时干|','|---|---|---|---|---|---|']
    for chart in result['候选']:
        data = chart['分类']
        gods = [data['逐柱'][p]['明干']['十神'] for p in ('年柱','月柱','时柱')]
        lines.append('|{}|{}|{}|{}|'.format(chart['编号'],' '.join(chart['四柱'].values()),data['日主']['天干'],'|'.join(gods)))
    lines += ['', '## 按当地时间查盘', '', '经度仅为段首例证。每行的盘号可一起对照，不可跨行拼盘。', '']
    for seg in result['区间']:
        title = seg['起']+' 至 '+seg['止不含']
        if 'fold' not in seg:
            lines += ['### '+title+'（当地时间不存在）','']
            continue
        lines += ['### '+title+f"（fold={seg['fold']}，UTC 偏移 {seg['UTC偏移秒']} 秒）",'']
        lines += ['节气区间起点　'+(seg['节气区间起点'] or '待核')+'　回归黄道太阳星座　'+(seg['回归黄道太阳星座'] or '待核'),'']
        if seg['交节待核']:
            lines += ['交节待核，保留两组年月。','']
        for branch in seg['条件行']:
            text = [branch['起节'], branch['日界']]
            text += [c+' #'+str(n) for c,n in branch['盘号'].items()]
            if '段首例证东经度' in branch:
                text.append('东经度 '+str(branch['段首例证东经度']))
            if branch['太阳时待核']:
                text.append('待核 '+'、'.join(branch['太阳时待核']))
            lines.append('- '+' · '.join(text))
        lines.append('')
    return '\n'.join(lines+['十神取决于日主。单值只限所列条件，不据此判定旺衰或吉凶。'])


if __name__ == '__main__':
    try:
        if sys.argv[1:] not in ([], ['--report']):
            raise ValueError()
        data = calculate(**json.load(sys.stdin, object_pairs_hook=unique_pairs))
        print(report(data) if sys.argv[1:] else json.dumps(data, ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError, TypeError, KeyError, OSError, RecursionError, OverflowError):
        sys.exit('请核对 start、end、zone 及可选 longitude_east。当地时段须大于零且不超过一天。')
