"""Trace each root to both ends of an interaction without cancelling either."""
from stem_context import SLOTS, positions, relation

STRESS=('六冲','子卯互刑','刑向','三刑齐字','自刑')
JOINS=('六合','三合齐字','三方齐字')
FIELDS=('日主同字根受刑冲','日主异字根受刑冲','根位本端见合会','根位对端见合会','同字另根未涉刑冲','月支刑冲原例')


def inspect(d):
    rows=d['逐柱']
    records=d['地支复核']['关系']
    stress=[x for x in records if x['类别'] in STRESS]
    joins=[x for x in records if x['类别'] in JOINS]
    touched={p for x in stress for p in x['位置']}
    def links(p):
        return [x['编号'] for x in joins if p in x['位置']]
    traces={}
    for p in rows:
        paths=[]
        for x in stress:
            if p not in x['位置']:
                continue
            other={q:links(q) for q in x['位置'] if q!=p}
            role=('起位' if x['起位']==p else '止位') if x['类别']=='刑向' else '参与'
            paths.append(dict(关系号=x['编号'],类别=x['类别'],角色=role,本端合会=links(p),对端合会=other))
        traces[p]=paths
    roots={}
    for slot,a in positions(d).items():
        sites=[]
        for p,r in rows.items():
            for h in r['藏干']:
                b=h['天干']
                if relation(a,b)=='同类':
                    sites.append(dict(根位=p,藏字=b,口径='同字' if a==b else '异字',刑冲路径=traces[p]))
        free=[x['根位'] for x in sites if x['口径']=='同字' and x['根位'] not in touched]
        roots[slot]=dict(明干=a,逐根=sites,未涉刑冲同字位=free)
    # Only the two stated month/day examples, not arbitrary permutations of the month.
    month=rows.get('月柱',{}).get('地支')
    day=d['日主']['天干']
    target={('甲','酉'):'六冲',('丙','子'):'子卯互刑'}.get((day,month))
    limits=[]
    if target:
        for trio in (('亥卯未','巳酉丑') if day=='甲' else ('亥卯未',)):
            limits.append(dict(三合=trio,必需支=month+'卯'+''.join(b for b in trio if b not in (month,'卯')),
                               范围='仅本命四支且三合齐字',限制=('酉、卯与另两支均为阴支，甲日须配阳支' if day=='甲' else '子为唯一阳支且已占月位，亥卯未均不能配丙日')))
    examples=[]
    for x in stress:
        if x['类别']!=target or '月柱' not in x['位置']:
            continue
        for p in x['位置']:
            for j in joins:
                if p in j['位置'] and j['类别']!='三方齐字':
                    examples.append(dict(刑冲号=x['编号'],合会号=j['编号'],交点=p,所涉支=x['位置'][p],
                                         合会=j['组合'],类型=j['类别']))
    own=roots['日柱']
    hit=[x for x in own['逐根'] if x['刑冲路径']]
    paths=[y for x in hit for y in x['刑冲路径']]
    def flag(b):
        return '已见' if b else '缺柱待核' if d['未提供'] else '未见'
    checks=[any(x['口径']==mode for x in hit) for mode in ('同字','异字')]
    checks.extend([any(x['本端合会'] for x in paths),any(any(x['对端合会'].values()) for x in paths),
                   checks[0] and own['未涉刑冲同字位'],examples])
    return dict(逐干=roots,月支论例=examples,齐字限制=limits,核查项=dict(zip(FIELDS,map(flag,checks))),缺柱=d['未提供'],
                解冲=None,解刑=None,根失效=None)


def describe(v,short=False):
    lines=[]
    own=v['逐干']['日柱']
    for x in own['逐根']:
        if not x['刑冲路径']:
            continue
        label=x['根位']+'藏'+x['藏字']+'（'+x['口径']+'）'
        if short:
            lines.append(label+'涉及刑冲，保留根位。')
            continue
        for r in x['刑冲路径']:
            extra=[]
            for p,ids in [(x['根位'],r['本端合会']),*r['对端合会'].items()]:
                if ids:
                    extra.append(p+'另涉合会第'+'、'.join(map(str,ids))+'项')
            lines.append(label+'涉及地支第'+str(r['关系号'])+'项'+r['类别']+
                         (r['角色'] if r['类别']=='刑向' else '')+('，'+'，'.join(extra) if extra else '')+'。')
    if lines and own['未涉刑冲同字位']:
        lines.append('所见未涉刑冲的同字根在'+'、'.join(own['未涉刑冲同字位'])+'。')
    if not short and v['齐字限制']:
        names='、'.join(x['三合'] for x in v['齐字限制'])
        lines.append('仅查本命四支，月支与卯并见时无法再齐见'+names+'。'+v['齐字限制'][0]['限制']+'。')
    for e in v['月支论例']:
        lines.append('《论刑冲会合解法》字位对照　'+e['交点']+e['所涉支']+'另见'+e['合会']+e['类型']+'，未判解除。')
    return lines
