"""Trace month conflicts to supporting sites. Matches never remove evidence."""
from itertools import product
from collections import Counter
from pillars import STEMS,BRANCHES
from stem_context import SLOTS

CONFLICT=('六冲','子卯互刑','刑向','自刑')
LINK=('六合','三合齐字')
# Section, title, day stem, fixed slots in calendar order, additional required branches.
TEXT=(
 ('2a','卯端合戌','甲','-酉--','卯戌'),
 ('2b','酉端合辰','甲','-酉--','卯辰'),
 ('2c','卯端会木','甲','-酉--','卯亥未'),
 ('2d','酉端会金','甲','-酉--','卯巳丑'),
 ('2e','卯戌合与子卯刑','丙','-子--','卯戌'),
 ('2f','子丑合与子卯刑','丙','-子--','卯丑'),
 ('2g','卯端会木与子卯刑','丙','-子--','卯亥未'),
 ('2h','子端会水与子卯刑','丙','-子--','卯申辰'),
 ('3a','二卯见子','甲','-子--','卯卯'),
 ('3b','二卯另见戌','甲','-子--','卯卯戌'),
 ('4a','丑另会巳酉',None,'子午丑-','巳酉'),
 ('4b','戌另会寅午',None,'子卯戌-','寅午'),
 ('5a','卯另冲酉','丙','-子--','卯酉'),
 ('5b','卯日另见子时','甲','-酉卯子',''),
)


def examples():
    for code,title,day,mask,needed in TEXT:
        fixed=dict((p,c) for p,c in zip(SLOTS,mask) if c!='-')
        free=[p for p in SLOTS if p not in fixed]
        reason=''
        if len(needed)>len(free):
            reason='所需支数超过四个柱位'
        elif day and '日柱' in fixed and STEMS.index(day)%2!=BRANCHES.index(fixed['日柱'])%2:
            reason='所列日干与日支阴阳不配'
        else:
            for chars in sorted(product(BRANCHES,repeat=len(free)),key=lambda t:-len(set(t).union(fixed.values()))):
                if Counter(needed)-Counter(chars):
                    continue
                places={**fixed,**dict(zip(free,chars))}
                if day and STEMS.index(day)%2!=BRANCHES.index(places['日柱'])%2:
                    continue
                break
            else:
                reason='其余柱位无法容纳与日干相配的日支'
        yield dict(例号=code,主题=title,日干=day,固定位置=fixed,另需=needed,
                   疑点=reason or None,结构示例=None if reason else ''.join(places[p] for p in SLOTS))


def trace(data,info):
    known=info['已知地支']
    if '月柱' not in known:
        return None
    records=info['关系']
    roots=data['根助对照']['逐支依据']
    rules=data['推演核对']['救应条件']
    rows=[]
    for item in records:
        sites=item['位置']
        if '月柱' not in sites or item['类别'] not in CONFLICT:
            continue
        other=next(p for p in sites if p!='月柱')
        links=[]
        for r in records:
            shared=sites.keys() & r['位置'].keys()
            if r['类别'] not in LINK or not shared:
                continue
            extra=[p for p in r['位置'] if p not in sites]
            rivals=[v['编号'] for v in records if v['类别'] in LINK and v!=r
                    and any(p in v['位置'] for p in extra)]
            links.append(dict(编号=r['编号'],类型=r['类别'],交点=[p for p in sites if p in shared],
                              外援位置=extra,外援另涉会合=rivals))
        elsewhere=[v['编号'] for v in records if v['类别'] in CONFLICT and other in v['位置']
                   and '月柱' not in v['位置']]
        same=[p for p,b in known.items() if p not in sites and b==known[other]]
        evidence=[]
        for n,rule in enumerate(rules,1):
            def touched(role):
                return [x['柱位'] for x in rule[role] if x['柱位'] in sites]
            evidence.append(dict(路径=n,规则=rule['规则'],月藏=rule['假设月藏'],
                透出同位=touched('月藏明透'),待查同位=touched('待查明干'),
                救应同位=touched('救应明干'),藏干同位=touched('同类藏干另列'),
                另位透出=[x['柱位'] for x in rule['月藏明透'] if x['柱位'] not in sites],
                另位待查=[x['柱位'] for x in rule['待查明干'] if x['柱位'] not in sites],
                另位救应=[x['柱位'] for x in rule['救应明干'] if x['柱位'] not in sites],
                救应涉五合=[x['柱位'] for x in rule['救应明干'] if x['五合编号']],
                明干待补=not rule['其余明干齐全']))
        rows.append(dict(原编号=item['编号'],类型=item['类别'],位置=sites,对端=other,
                         同字另位=same,会合=links,对端另涉刑冲=elsewhere,
                         同位根=[r for r in roots if r['柱位'] in sites],
                         另位同字根=[r['柱位'] for r in roots if r['柱位'] not in sites and r['同字']],
                         救应逐条=evidence,刑冲解除=None))
    return dict(月支=known['月柱'],待补=info['缺柱'],逐对=rows)


def describe(result):
    if result is None:
        return '缺月柱'
    lines=[]
    for row in result['逐对']:
        parts=[row['类型']+'（'+'、'.join(p+b for p,b in row['位置'].items())+'）']
        for link in row['会合']:
            parts.append('、'.join(link['交点'])+'另见'+link['类型']+'于'+'、'.join(link['外援位置'])+
                         ('，外援另涉会合' if link['外援另涉会合'] else ''))
        if row['同字另位']:
            parts.append('对端同字另见'+'、'.join(row['同字另位']))
        if row['对端另涉刑冲']:
            parts.append('对端另涉刑冲')
        for root in row['同位根']:
            parts.append(root['柱位']+('同字根' if root['同字'] else '同五行异字根'))
        if row['另位同字根']:
            parts.append('另位同字根在'+'、'.join(row['另位同字根']))
        for path in row['救应逐条']:
            details=[k+'在'+'、'.join(path[k]) for k in ('透出同位','待查同位','救应同位','藏干同位','另位透出','另位待查','另位救应','救应涉五合') if path[k]]
            if details:
                parts.append('月藏'+path['月藏']+'按'+path['规则']+'，'+'，'.join(details))
        lines.append('，'.join(parts))
    return ('缺'+'、'.join(result['待补'])+'，' if result['待补'] else '')+('；'.join(lines) or '已知柱未见月支刑冲')
