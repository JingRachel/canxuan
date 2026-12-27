"""Month-blade officer readings. A contact is never a removal or a depth verdict."""
from stem_context import SLOTS


def inspect(v, tops, bonds, touches, layer):
    rules=[t['口径'] for t in v['月刃口径'] if t['月令阳刃']]
    if not rules:
        return None
    exact=[p for p,a in v['藏官']]
    other=[p for p,a in v['藏杀']]
    visible=v['明官']
    cash=[m['财位'] for m in v['明财']]
    clashes={p:touches(p,'地支六冲') for p in exact}
    clean=[p for p in exact if not clashes[p]]
    state='明透' if visible else '仅藏' if exact else '缺柱待核' if v['缺柱'] else '未见'
    base=any(p in SLOTS for p in visible+exact)
    paths=[]
    for o in visible:
        for f in v['明食']+v['明伤']:
            paths.append(dict(官位=o,官干=tops[o],泄位=f,泄干=tops[f],
                十神='食神' if f in v['明食'] else '伤官',克官=True,兼合=o in bonds(f),
                官另合=[q for q in bonds(o) if q!=f],泄干另合=[q for q in bonds(f) if q!=o],
                印制该干=[x['印位'] for x in v['印制食伤'] if x['泄位']==f],合去=None))
    protections=[]
    if exact or visible:
        for x in v['印制食伤']:
            s=x['印位']
            f=x['泄位']
            protections.append(dict(印位=s,印干=tops[s],泄位=f,泄干=tops[f],类别=x['类别'],
                印泄兼合=x['兼合'],印另合=[q for q in bonds(s) if q!=f],
                财克此印=[m['财位'] for m in v['明财'] if s in m['克印位']],
                对应明官=visible,对应藏官=exact,护官成立=None))
    result=dict(口径=rules,官状态=state,原局见官=base,明官=visible,官同字根=exact,
                原局同字根=[p for p in exact if p in SLOTS],异字杀根=other,根涉冲=clashes,
                未涉六冲根=clean,食伤与官=paths,印护复核=protections,
                官杀并透=bool(visible and v['明杀']),明财生官位=cash if visible else [],
                官根深=None,用官成立=None,取清成立=None)
    if layer:
        result['本层']=dict(位置=layer,旧官新增同字根=layer in exact and any(p!=layer for p in visible),
            新冲旧官根=[p for p in exact if p!=layer and layer in clashes[p]],
            新官透旧藏=layer in visible and any(p!=layer for p in exact) and len(visible)==1,
            新克官=[x for x in paths if layer in (x['泄位'],x['官位'])],
            新印泄关系=[x for x in protections if layer in (x['印位'],x['泄位'])],
            新财克旧印=[(x['印位'],x['泄位']) for x in protections if layer in x['财克此印']],
            新印克合官食神=[(x['泄位'],x['官位']) for x in paths if x['兼合'] and x['十神']=='食神'
                    and layer in x['印制该干'] and x['官位']!=layer and x['泄位']!=layer])
        a=result['本层']
        a['并透合官反查']=[
            dict(食位=f,官位=o,杀位=k,印位=layer,印干=tops[layer],
                 财克印兼生杀=[m['财位'] for m in v['明财']
                           if layer in m['克印位'] and k in m['生杀位']],取清失效=None)
            for f,o in a['新印克合官食神'] for k in v['明杀'] if k!=layer]
        a['后财克印生杀']=[
            dict(财位=layer,印位=s,食位=f,官位=o,杀位=k,财印兼合=s in bonds(layer),
                 财另受克=m['受克位'],财兼生官=o in m['生官位'],取清恢复=None)
            for m in v['明财'] if m['财位']==layer
            for s,f in a['新财克旧印']
            for t in paths if t['泄位']==f and t['十神']=='食神' and t['兼合']
            for o in [t['官位']] for k in m['生杀位']]
    return result


def contact(x):
    return x['泄位']+x['泄干']+x['十神']+('与' if x['兼合'] else '克')+x['官位']+x['官干']+'正官'+('既合又克' if x['兼合'] else '，两干不合')


def protection(x):
    return x['印位']+x['印干']+'印克'+x['泄位']+x['泄干']+x['类别']+('，两干亦合' if x['印泄兼合'] else '')


def describe(v):
    if not v or v['官状态'] not in ('明透','仅藏'):
        return []
    roots='、'.join(v['官同字根']) or '已知支未见'
    extra='，另有同五行七杀藏于'+'、'.join(v['异字杀根']) if v['异字杀根'] else ''
    lines=['月刃查官　'+v['口径'][0]+'，正官'+v['官状态']+'，同字根位为'+roots+extra+'。未定根深。']
    lines.extend(contact(x)+'。' for x in v['食伤与官'])
    lines.extend(protection(x)+'。未判护官成立。' for x in v['印护复核'])
    return lines


def layer_notes(v):
    if not v:
        return []
    a=v['本层']
    p=a['位置']
    lines=[contact(x) for x in a['新克官']]
    lines.extend(protection(x) for x in a['新印泄关系'] if x['泄位']==p)
    if a['新官透旧藏']:
        lines.append(p+'使此前仅藏的正官明透')
    if a['旧官新增同字根']:
        lines.append(p+'给既有明官增同字根，未判根深')
    if a['新冲旧官根']:
        lines.append(p+'冲'+'、'.join(a['新冲旧官根'])+'正官同字根')
    for s,f in a['新财克旧印']:
        lines.append(p+'财克原制'+f+'食伤的'+s+'印')
    for r in a['后财克印生杀']:
        extra='，财印又合' if r['财印兼合'] else ''
        lines.append(p+'财克'+r['印位']+'印，兼生'+r['杀位']+'杀与'+r['官位']+'官'+extra+
                     '。该印原克合官的'+r['食位']+'食神，未判取清恢复')
    for f,o in a['新印克合官食神']:
        rows=[r for r in a['并透合官反查'] if (r['食位'],r['官位'])==(f,o)]
        if not rows:
            lines.append(f+'食神原与'+o+'官合，本层另受印克，未判取清失效')
            continue
        kills='、'.join(r['杀位'] for r in rows)
        cash=rows[0]['财克印兼生杀']
        extra='，'+'、'.join(cash)+'财克此印兼生杀' if cash else ''
        lines.append(f+'食神原合'+o+'官，亦克'+kills+'杀。'+p+rows[0]['印干']+'印克该食神'+extra+'，未判取清失效')
    return lines
