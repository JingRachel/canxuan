"""Position-preserving branch matches. Structural observations, never cancellations."""
from itertools import combinations,product
from collections import defaultdict
from pillar_patterns import GROUPS
import month_review

SLOTS=('年柱','月柱','日柱','时柱')
PAIRS={'六合':GROUPS['地支六合'][1],'六冲':GROUPS['地支六冲'][1],
       '六害':('子未','丑午','寅巳','卯辰','申亥','酉戌'),
       '六破参照':('子酉','丑辰','寅亥','卯午','巳申','未戌')}
CYCLES=('寅巳申','丑戌未')
SELF='辰午酉亥'
TRIOS={'三合':dict(zip(GROUPS['地支三合齐字'][1],'水木火金')),
       '三方':dict(zip(('寅卯辰','巳午未','申酉戌','亥子丑'),'木火金水')),
       '三刑':dict.fromkeys(CYCLES)}
PAIR_LOOKUP=defaultdict(list)
for kind,patterns in PAIRS.items():
    for pattern in patterns:
        PAIR_LOOKUP[frozenset(pattern)].append((kind,pattern))
for cycle in CYCLES:
    for i,a in enumerate(cycle):
        edge=a+cycle[(i+1)%3]
        PAIR_LOOKUP[frozenset(edge)].append(('刑向',edge))
PAIR_LOOKUP[frozenset('子卯')].append(('子卯互刑','子卯'))


def collect(slots, order=SLOTS):
    by_branch=defaultdict(list)
    for pos in order:
        if pos in slots:
            by_branch[slots[pos]].append(pos)
    records=[]
    def add(kind,code,sites,**attrs):
        where={p:slots[p] for p in order if p in sites}
        records.append(dict(编号=len(records)+1,类别=kind,组合=code,位置=where,**attrs))
    for a,b in combinations([p for p in order if p in slots],2):
        x,y=slots[a],slots[b]
        if x==y:
            if x in SELF:
                add('自刑',x+x,[a,b])
            continue
        for kind,code in PAIR_LOOKUP.get(frozenset((x,y)),()):
            attrs={}
            if kind=='刑向':
                attrs=dict(起位=a if x==code[0] else b,止位=b if x==code[0] else a)
            add(kind,code,[a,b],**attrs)
    incomplete=[]
    for kind,patterns in TRIOS.items():
        for code,element in patterns.items():
            missing=[c for c in code if c not in by_branch]
            if not missing:
                for sites in product(*(by_branch[c] for c in code)):
                    add(kind+'齐字',code,sites,假设五行=element)
            elif len(missing)==1:
                sites={p:slots[p] for p in order if p in slots and slots[p] in code}
                item=dict(类别=kind,组合=code,已见位置=sites,缺字=missing[0])
                if kind=='三合':
                    item['缺字阶段']=('生','旺','墓')[code.index(missing[0])]
                incomplete.append(item)
    return records,incomplete


def interpret(records):
    complete=[x for x in records if x['类别']=='三刑齐字']
    for x in records:
        if x['类别']=='刑向':
            x['所属齐字编号']=[y['编号'] for y in complete if x['位置'].keys()<=y['位置'].keys()]
    return dict(逐对刑向=[x['编号'] for x in records if x['类别']=='刑向'],
                仅三字齐时保留的刑向=[x['编号'] for x in records if x.get('所属齐字编号')],
                六破参照编号=[x['编号'] for x in records if x['类别']=='六破参照'])


def intersections(records):
    by_site=defaultdict(list)
    for x in records:
        for p in x['位置']:
            by_site[p].append(x['编号'])
    links=[]
    for a,b in combinations(records,2):
        common=[p for p in a['位置'] if p in b['位置']]
        if not common:
            continue
        kinds={a['类别'],b['类别']}
        if kinds=={'刑向','三刑齐字'} and len(common)==2:
            kind='同一三刑的组成'
        elif a['位置']==b['位置']:
            kind='同位多种关系'
        elif kinds & {'六合','三合齐字','三方齐字'} and kinds & {'刑向','子卯互刑','自刑','三刑齐字','六冲','六害','六破参照'}:
            kind='会合与刑冲害破并见'
        else:
            kind='共用位置'
        links.append(dict(编号对=[a['编号'],b['编号']],交集=common,性质=kind))
    return dict(by_site),links


def inspect(data):
    slots={p:r['地支'] for p,r in data['逐柱'].items()}
    records,partial=collect(slots)
    policies=interpret(records)
    index,links=intersections(records)
    roots=data['根助对照']['逐支依据']
    root_refs=[dict(柱位=r['柱位'],藏干=r['藏干'],相关编号=index.get(r['柱位'],[])) for r in roots]
    related=[]
    for i,rule in enumerate(data['推演核对']['救应条件'],1):
        pos={x['柱位'] for x in rule['待查明干']+rule['救应明干']+rule['月藏明透']}
        related.append(dict(路径序号=i,规则=rule['规则'],月支编号=index.get('月柱',[]),
                            同柱地支编号={p:index.get(p,[]) for p in SLOTS if p in pos}))
    result=dict(已知地支=slots,缺柱=[p for p in SLOTS if p not in slots],
                重复地支={b:[p for p,v in slots.items() if v==b] for b in dict.fromkeys(slots.values()) if list(slots.values()).count(b)>1},
                关系=records,缺一字=partial,口径对照=policies,逐位编号=index,交叠=links,
                月支编号=index.get('月柱',[]) if '月柱' in slots else None,根位关联=root_refs,救应关联=related,
                冲合解除=None,说明='编号仅在本盘有效。按实际柱位保留所有字，六破另列。共位不代表已合化或已解除。')

    import branch_compare
    result.update(逐柱遮蔽=branch_compare.exclusions(result),条件对照=branch_compare.alternatives(result),
                  同类归并=branch_compare.partition(result),刑冲遇会合=branch_compare.ambiguity(result))
    import branch_audit
    result['缺柱敏感性']=branch_audit.sensitivity(result,data['日主']['天干'])
    result['最小遮蔽']=branch_audit.dependencies(result)
    result["月令刑冲复核"]=month_review.trace(data,result)
    return result


def label(x):
    suffix='（'+x['起位']+'刑'+x['止位']+'）' if x['类别']=='刑向' else ''
    return x['类别']+'〔'+'、'.join(k+v for k,v in x['位置'].items())+'〕'+suffix


def summary(info):
    rows=info['关系']
    def selected(fn):
        return '、'.join(label(x) for x in rows if fn(x)) or '已知柱未见'
    return dict(月令刑冲复核=month_review.describe(info['月令刑冲复核']),刑向与自刑=selected(lambda x:'刑' in x['类别']),
                六害与六破参照=selected(lambda x:x['类别'] in ('六害','六破参照')),
                三方齐字=selected(lambda x:x['类别']=='三方齐字'),
                月支关联=selected(lambda x:'月柱' in x['位置']) if info['月支编号'] is not None else '缺月柱')


def render(info):
    lines=['### 地支关系与重叠','',info['说明'],'']
    if info['缺柱']:
        lines+=['缺少'+'、'.join(info['缺柱'])+'，仅核已知位置。','']
    for x in info['关系']:
        text=label(x)
        if x['类别']=='刑向':
            text+='，'+('三字已齐' if x['所属齐字编号'] else '仅见两字')
        if x.get('假设五行'):
            text+='，对应'+x['假设五行']+'，未判化局'
        lines.append(f"- 第{x['编号']}组　"+text)
    if not info['关系']:
        lines.append('已知柱未见所查组合。')
    for kind in ('同位多种关系','会合与刑冲害破并见'):
        pairs=['与'.join(map(str,x['编号对'])) for x in info['交叠'] if x['性质']==kind]
        if pairs:
            lines+=['',kind+'　'+'、'.join(pairs)+'。']
    if info['缺一字']:
        lines+=['','已知柱尚未齐字　'+'、'.join(x['类别']+x['组合']+'缺'+x['缺字'] for x in info['缺一字'])+'。']
    if info['缺柱敏感性']:
        lines+=['','补齐未知位置后，以下组合的次数可能增加。仅列结构上限，未反推生日。','']
        for r in info['缺柱敏感性']:
            lines.append(f"- {r['类别']}{r['组合']}　已见{r['已见']}，可能范围{r['最少']}至{r['最多']}")
    for r in info['最小遮蔽']:
        if len(r['对应编号'])>1:
            lines.append(f"- {r['类别']}{r['组合']}重复出现，至少遮住{r['最少遮蔽柱数']}柱才会全部隐去。")
    audit=info['月令刑冲复核']
    if audit and audit['逐对']:
        lines+=['','### 月令刑冲与根、救应','',month_review.describe(audit)+'。','',
                '同位只表示位于同一柱。三方、六破未列作解法。会合或另见刑冲均不自动删根、解冲或判定救应。']
    return lines+['']
