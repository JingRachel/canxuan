"""Locate stem-pair evidence by fixed slot. No combination is removed or transformed."""
from itertools import combinations
from pillars import STEMS
from pillar_patterns import GROUPS

SLOTS=('年柱','月柱','日柱','时柱')


def relation(a,b):
    return ('同类','生','克','受克于','受生于')[(STEMS.index(b)//2-STEMS.index(a)//2)%5]


def positions(data):
    values={p:r['明干']['天干'] for p,r in data['逐柱'].items()}
    values['日柱']=data['日主']['天干']
    return {p:values[p] for p in SLOTS if p in values}


def pairs(stems):
    links=[]
    for left,right in combinations(stems,2):
        a,b=stems[left],stems[right]
        if a+b not in GROUPS['天干五合'][1] and b+a not in GROUPS['天干五合'][1]:
            continue
        mid=SLOTS[SLOTS.index(left)+1:SLOTS.index(right)]
        barriers=[]
        for p in mid:
            if p in stems:
                barriers.append(dict(柱位=p,天干=stems[p],克制位置=[q for q in (left,right) if relation(stems[p],stems[q])=='克']))
        links.append(dict(编号=len(links)+1,两端={left:a,right:b},含日干='日柱' in (left,right),
                         相邻=not mid,间隔=barriers,间隔缺位=[p for p in mid if p not in stems]))
    for link in links:
        link['共用柱位的其他编号']=[x['编号'] for x in links if x is not link and x['两端'].keys() & link['两端'].keys()]
    return links


def inspect(data,month):
    stems=positions(data)
    links=pairs(stems)
    findings=[]
    twin=[]
    if month:
        for item in month['已见透出']:
            sites=item['年月时同字位置']
            mapped=[dict(柱位=p,五合编号=[x['编号'] for x in links if p in x['两端']]) for p in sites]
            findings.append(dict(干=item['藏干'],十神=item['相对日主'],逐位=mapped,
                                 未涉及五合位置=[x['柱位'] for x in mapped if not x['五合编号']]))
        for a,b in combinations(findings,2):
            twin.append(dict(甲方=a['干'],乙方=b['干'],甲方十神=a['十神'],乙方十神=b['十神'],
                             甲对乙=relation(a['干'],b['干']),
                             位置配对=[[x['柱位'],y['柱位']] for x in a['逐位'] for y in b['逐位']]))
    return dict(五合=links,月令透干逐位=findings,多透关系=twin,缺明干=[p for p in SLOTS if p not in stems],
                日干单独提供='日柱' not in data['逐柱'],合化=None)


def pair_text(link):
    name='与'.join(p+s for p,s in link['两端'].items())
    details=['相邻' if link['相邻'] else '隔位']
    for x in link['间隔']:
        details.append('中隔'+x['柱位']+x['天干']+('克'+'、'.join(x['克制位置'])+'之干' if x['克制位置'] else ''))
    if link['间隔缺位']:
        details.append('缺'+'、'.join(link['间隔缺位']))
    if link['共用柱位的其他编号']:
        details.append('与第'+'、'.join(map(str,link['共用柱位的其他编号']))+'组共用柱位')
    return name+'（'+'，'.join(details)+'）'


def multi_text(x):
    return x['甲方']+'（'+x['甲方十神']+'）'+x['甲对乙']+x['乙方']+'（'+x['乙方十神']+'）'
