"""Explicit working hypotheses for the practical edition. No majority scoring."""
from ten_gods import ELEMENTS
from practical_topics import FAMILY

def names(values):
    return '、'.join(dict.fromkeys(values)) or '未见'


def timing_for(info,index):
    if not info:
        return None
    return [dict(起UTC=s['起UTC'],止前UTC=s['止不含UTC'],状态=s['状态'],
                 倒推土段=s.get('四立前法进入土段',False),辰月参照=s.get('辰月已满十二日'))
            for s in info['分段'] if index in s['盘号']]


def evaluate(raw,b,p,season,timing):
    rows=raw['逐柱']
    element=raw['日主']['五行']
    cycle=ELEMENTS[ELEMENTS.index(element):]+ELEMENTS[:ELEMENTS.index(element)]
    keys=[x for x in b['分路'] if x['前提']=='按四时']
    other=[x for x in b['分路'] if x['前提']!='按四时']
    missing=bool(raw['未提供'])
    guard=timing is not None and (not timing or any(t['状态']=='交节待核' for t in timing))
    use_earth=bool(other) and (timing is None or any(t['倒推土段'] or t['辰月参照'] for t in timing))
    active=keys+(other if use_earth else [])
    # Distinguish where season and anchoring agree from what the visible stems add.
    def tendency(x):
        if x['时态']=='旺' and x['日主根']:
            return '得令有根'
        if x['时态']=='相' and x['日主根']:
            return '得生有根'
        if x['时态'] not in ('旺','相') and not x['日主根']:
            return '失令无根'
        if x['日主根']:
            return '失令有根'
        return '得时无根'
    facets=list(dict.fromkeys(tendency(x) for x in active))
    roots=all(x['日主根'] for x in active)
    support=all(x['扶助'] for x in active)
    force=all(x['克泄耗'] for x in active)
    stable=[x['方向'] for x in active]
    if missing or guard:
        tag='暂缓'
        decision='交节尚未排除另一月柱，先核出生时刻。' if guard else '缺少'+names(raw['未提供'])+'，先保留已知证据。'
    elif len(set(stable))==1 and stable[0] in ('偏强线索','偏弱线索'):
        tag=stable[0][:2]
        decision='适用的时令、通根与明干口径均支持'+tag+'，以下以此为工作假设。'
    elif roots and all(x['时态'] in ('旺','相') for x in active):
        tag='有承载，宜看泄耗'
        decision='各法都见日主根，时令又有扶助。'+('克泄耗一侧也有根，先查力量流向，不能当作一味身旺。' if force else '先查已有的输出与约束能否承接，暂不追加生扶。')
    elif facets==['失令无根']:
        tag='先查生扶'
        decision='时令未入旺相，各法均未见日主根。'+('扶助方仍有根，不应直接按从弱处理。' if support else '先核生扶能否接续，不凭这一点定从格。')
    elif facets==['失令有根']:
        tag='失令仍有根'
        decision='季节不助日主，但各法仍见根。先看这些根是否同时受刑冲，再谈扶抑。'
    elif facets==['得时无根']:
        tag='得时仍需根'
        decision='季节有利而地支未见根，须查印比能否接续，不能由得令直接定旺。'
    else:
        tag='分法判断'
        decision='时令或根法会改变判断。'+names(facets)+'分别成立于不同口径，先对照分歧所在。'
    # Counterfactuals change one convention at a time.
    changes=[]
    for x in active:
        for y in active:
            fields=[k for k in ('前提','筛法','根法') if x[k]!=y[k]]
            if len(fields)!=1 or fields[0] in [z['变量'] for z in changes]:continue
            if (tendency(x),x['方向'])==(tendency(y),y['方向']):continue
            def mark(t):
                return dict(前提=t['前提'],根法=t['根法'],筛法=t['筛法'],判断=tendency(t)+'／'+t['方向'],
                            日主根=t['日主根'],扶助=list(t['扶助']),克泄耗=list(t['克泄耗']))
            changes.append(dict(变量=fields[0],原法=mark(x),另法=mark(y)))
    visible={}
    for pos,r in rows.items():
        if pos!='日柱':
            t=r['明干']
            visible.setdefault(FAMILY[t['十神']],[]).append(pos+t['天干']+t['十神'])
    resource=cycle[4]+'印、'+cycle[0]+'比劫'
    output=cycle[1]+'食伤、'+cycle[2]+'财、'+cycle[3]+'官杀'
    paths=[]
    for x in p['逐项']:
        if x['月藏']+x['十神'] not in p['候选']:continue
        for t in x['路径']:
            hard=[v['条件'] for v in t['限制'] if v['基本']=='不符']
            soft=[v['条件'] for v in t['限制'] if v['基本']!='不符' and v['扩展']=='不符']
            req=t['需身']
            opposite=(tag=='偏强' and req==['弱']) or (tag=='偏弱' and req==['强'])
            if hard:
                label='基本条件不合'
            elif guard or missing:
                label='资料待核'
            elif opposite:
                label='与当前扶抑假设不合'
            elif soft:
                label='仅基本口径保留'
            elif req and tag not in ('偏强','偏弱'):
                label='依赖强弱假设'
            else:
                label='可继续核查'
            paths.append(dict(月藏=x['月藏'],配合=t['配合'],柱位=t['柱位'],状态=label,
                             限制=hard+soft,需身=req,反查=t['反查']))
    if tag in ('偏强','有承载，宜看泄耗'):
        direction='先查'+output+'，看已有的泄、耗、制能否顺接。'+resource+'不宜仅因表层少见就补。'
        chosen=('食伤','财','官杀')
    elif tag in ('偏弱','先查生扶','得时仍需根'):
        direction='先查'+resource+'能否生扶，复核'+output+'是否已经形成负担。'
        chosen=('印','比劫')
    else:
        direction=b['取用']
        chosen=()
    observed=names(pos for k in chosen for pos in visible.get(k,[]))
    if chosen:
        direction+=('明干对应'+observed+'。' if observed!='未见' else '所查一侧未透明干，须另核藏干。')
    climate=[]
    if season:
        for e,sites in season['逐项位置'].items():
            role=('比劫','食伤','财','官杀','印')[cycle.index(e)]
            climate.append(dict(五行=e,十神组=role,位置=sites,
                 与扶抑关系='同查' if role in chosen else '另有侧重' if chosen else '待分强弱'))
    return dict(判断=tag,说明=decision,时令根位=facets,取用方向=direction,方法变化=changes,
                格局核对=paths,调候对照=climate,土段参与=use_earth,分段=timing,全局定论=None)


def compare(rows):
    tests={'日主':lambda r:r['日主'],'格局起点':lambda r:names(r['格局']['候选']),
           '扶抑初判':lambda r:r['实用判断']['判断'],'调候主题':lambda r:r['调候']['主题'],
           '配合':lambda r:r['配合摘要']}
    return {label:list(dict.fromkeys(fn(r) for r in rows)) for label,fn in tests.items()}
