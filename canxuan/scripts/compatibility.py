"""Scope partial contradictions to a single origin, pattern, witness and remedy."""
from itertools import product
from pattern_review import WEALTH,SEAL
from stem_context import SLOTS

FIELDS=('带杀无财明藏分歧','带杀另有财透','偏印克食','正印克食','财印紧邻','财印隔比劫','官月支刑冲害',
        '官月支六破参照','同起点有条件冲突','配合与救应共位','同链财印食','同起点未决')
STRESS=('六冲','六害','子卯互刑','自刑','刑向','三刑齐字')


def absence(found,missing):
    return '不符' if found else '缺位待核' if missing else '所查范围未见'


def inspect(d,patterns,needed,controls):
    rows=d['逐柱']
    roles={p:x['明干']['十神'] for p,x in rows.items() if p!='日柱'}
    gaps=d['未提供']
    missing=[p for p in gaps if p!='日柱']
    money=[p for p,r in roles.items() if r in WEALTH]
    hidden=[p+x['天干'] for p,t in rows.items() for x in t['藏干'] if x['十神'] in WEALTH]
    wealth=dict(明位=money,藏位=hidden,只查明干=absence(money,missing),明藏同查=absence(money or hidden,gaps))
    groups={'印制食':[],'财制印':[]}
    for i,e in enumerate(controls['逐对'],1):
        p,q=e['施克'],e['受克']
        if p not in roles or q not in roles:
            continue
        if roles[p] in SEAL and roles[q]=='食神':
            name='印制食'
        elif roles[p] in WEALTH and roles[q] in SEAL:
            name='财制印'
        else:
            continue
        groups[name].append(dict(克制号=i,施克=p,受克=q,两干=e['干序'],施克十神=roles[p],
            紧邻=e['相邻'],间隔比劫=[s for s in e['间隔明干'] if roles.get(s) in ('比肩','劫财')],
            间隔缺位=e['间隔缺位'],互合号=e['两端互合'],中间转生=e['间隔内转生']))
    food=groups['印制食']
    seal=groups['财制印']
    chains=[dict(财=u['施克'],印=u['受克'],食=v['受克'],克制号=[u['克制号'],v['克制号']])
            for u in seal for v in food if u['受克']==v['施克']]
    records=d['地支复核']['关系']
    officer=any(h['十神']=='正官' for h in rows.get('月柱',{}).get('藏干',[]))
    monthly=[x for x in records if '月柱' in x['位置']] if officer else []
    stress=[x for x in monthly if x['类别'] in STRESS]
    broken=[x['编号'] for x in monthly if x['类别']=='六破参照']
    joins=[x for x in records if x['类别'] in ('六合','三合齐字')]
    notes=[dict(关系号=x['编号'],类别=x['类别'],位置=x['位置'],
                同位合会={p:[y['编号'] for y in joins if p in y['位置']] for p in x['位置']}) for x in stress]
    guard=dict(月藏见官=officer,刑冲害=notes,破参照=broken,解除=None,
               不计破=absence(stress,gaps) if officer else None,计入破=absence(stress or broken,gaps) if officer else None)
    checks=[]
    witnesses=[]
    for i,t in enumerate(patterns['路径'],1):
        if t['配合明干']!='明干齐见':
            continue
        a=t['月藏']
        title=t['条件']
        limits=[]
        if '查无财' in title:
            limits.append(dict(条件='无财',基本=wealth['只查明干'],扩展=wealth['明藏同查']))
        if title=='官见财印':
            limits.append(dict(条件='月支未涉刑冲害，扩展另查破',基本=guard['不计破'],扩展=guard['计入破']))
        checks.append(dict(配合号=i,月藏=a,配合=title,限制=limits))
        for sites in product(*(g['明位'] for g in t['所需'])):
            for x in needed['分支']:
                if x['月藏']!=a or x['状态']!='明干条件齐见':
                    continue
                involved={x['待查位'],x['救应位'],x['食神位']}-{None}
                conflict=[]
                if title in ('食神生财','食带杀查无财') and x['方向']=='弃食就杀':
                    conflict.append('保留食神与弃食不能同时采用')
                if title=='食杀见印' and x['方向']=='护食':
                    conflict.append('弃食路线与护食不能同时采用')
                if x['规则']=='食遇枭查财' and x['杀透明位']:
                    conflict.append('杀透，不符徐注无杀透例')
                single=[s for s in sites if s in involved]
                used=set(sites)|involved
                links={k:[e['克制号'] for e in rows_ if {e['施克'],e['受克']}<=used]
                       for k,rows_ in groups.items()}
                both=[z for z in chains if {z['财'],z['印'],z['食']}<=used]
                def state(scope):
                    if conflict or any(z[scope]=='不符' for z in limits):
                        return '所查前提冲突'
                    return '缺柱待核' if gaps else '其余前提未决'
                witnesses.append(dict(编号=len(witnesses)+1,月藏=a,配合号=i,配合=title,配合位=list(sites),
                    救应编号=x['编号'],救应=x['规则'],待查位=x['待查位'],救应位=x['救应位'],食神位=x['食神位'],
                    共用位=single,制约号=links,财印食=both,限制=limits,取向反查=conflict,
                    基本=state('基本'),扩展=state('扩展'),成败=None))
    def mark(found):
        return '已见' if found else '缺月柱' if '月柱' not in rows else '缺柱待核' if gaps else '未见'
    no_money=any(x['限制'] and x['限制'][0]['条件']=='无财' for x in checks)
    tests=[no_money and wealth['只查明干']=='所查范围未见' and hidden,no_money and money,
           any(x['施克十神']=='偏印' for x in food),any(x['施克十神']=='正印' for x in food),
           any(x['紧邻'] for x in seal),any(x['间隔比劫'] for x in seal),stress,broken,
           any(x['扩展']=='所查前提冲突' for x in witnesses),any(x['共用位'] for x in witnesses),chains,
           any(x['扩展']=='其余前提未决' for x in witnesses)]
    return dict(财位=wealth,明干制约=groups,财印食=chains,官月支=guard,配合前提=checks,逐组=witnesses,
                核查项=dict(zip(FIELDS,map(mark,tests))),格局成败=None)


def describe(v,short=False):
    lines=[]
    for x in v['配合前提']:
        for c in x['限制']:
            if c['条件']=='无财':
                lines.append('月藏'+x['月藏']+'带杀查无财，单查明干为“'+c['基本']+'”，连藏干同查为“'+c['扩展']+'”。')
                if not short and (v['财位']['明位'] or v['财位']['藏位']):
                    lines.append('财星明位'+('、'.join(v['财位']['明位']) or '暂未见')+'，藏位'+('、'.join(v['财位']['藏位']) or '暂未见')+'。')
            elif c['基本']!=c['扩展']:
                lines.append('月藏'+x['月藏']+'查官格，月支刑冲害为“'+c['基本']+'”，加入六破参照为“'+c['扩展']+'”。')
    seen=set()
    for x in v['逐组']:
        reasons=list(x['取向反查'])
        for z in x['限制']:
            if z['扩展']!='不符':
                continue
            if z['条件']=='无财':
                reasons.append('财星明透' if v['财位']['明位'] else '藏干见财')
            else:
                reasons.append('月支另见'+'、'.join(dict.fromkeys(a['类别'] for a in v['官月支']['刑冲害']))
                               if v['官月支']['刑冲害'] else '仅加入六破参照时出现冲突')
        if reasons:
            key=(x['月藏'],x['配合'],x['救应'],tuple(reasons))
            if key not in seen:
                lines.append('月藏'+x['月藏']+'，'+x['配合']+'与'+x['救应']+'并查。'+'，'.join(reasons)+'。仅限这组前提。')
                seen.add(key)
    if short:
        return lines[:2]
    for x in v['财印食']:
        lines.append(x['财']+'财克'+x['印']+'印，该印又克'+x['食']+'食神。不能据此认定已救食。')
    for x in v['明干制约']['财制印']:
        if x['间隔比劫']:
            lines.append(x['施克']+'财与'+x['受克']+'印之间另见'+'、'.join(x['间隔比劫'])+'比劫，未判是否阻隔。')
    return lines


def hours(rows,views):
    index={}
    for r,v in zip(rows,views):
        for x in v['相容复核']['逐组']:
            key=x['月藏'],x['配合'],x['救应']
            item=index.setdefault(key,dict(月藏=key[0],配合=key[1],救应=key[2],基本={},扩展={}))
            for mode in ('基本','扩展'):
                ids=item[mode].setdefault(x[mode],[])
                if r['盘号'] not in ids:
                    ids.append(r['盘号'])
    return list(index.values())


def hour_lines(table):
    lines=[]
    for x in table:
        if len(x['扩展'])>1 or x['基本']!=x['扩展']:
            modes=[]
            for mode in ('基本','扩展'):
                modes.append(mode+'检查'+ '、'.join(s+'见补时号'+'、'.join(map(str,ids)) for s,ids in x[mode].items()))
            lines.append('月藏'+x['月藏']+'，'+x['配合']+'与'+x['救应']+'。'+'。'.join(modes)+'。')
    return lines
