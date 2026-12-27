"""Trace alternative readings of a single chart without weighting or voting."""
from itertools import product
import stem_context
import branch_relations
import pattern_review
import usage_review

TRIPLES={'申子辰':'水','亥卯未':'木','寅午戌':'火','巳酉丑':'金'}
CYCLE='木火土金水'


def strength(data):
    roots=data['根助对照']
    other=roots['其他明干']
    seasons=data['时令对照']['条件']
    support=[x for k in ('比劫','印星') for x in other[k]]
    limits=[x for k in ('食伤','财星','官杀') for x in other[k]]
    checks=[]
    for season,field,profile in product(seasons,('仅同字位置','同五行位置'),data['十二长生']['条件']):
        selected=roots[field]
        sites=[r for r in roots['逐支依据'] if r['柱位'] in selected]
        doubt=[r['柱位'] for r in sites if r['涉及组合']]
        markers={r['柱位']:r['阶段'] for r in profile['逐柱'] if r['阶段'] in ('长生','临官','帝旺','墓')}
        label=season['日主五行状态']
        objections=[]
        if label in ('旺','相') and limits:
            objections.append('有克泄耗明干，不能由时令直接断强')
        if label not in ('旺','相') and (selected or support):
            objections.append('另见根或印比明干，不能由时令直接断弱')
        if doubt:
            objections.append('所选根位涉及冲合，需核作用条件')
        checks.append(dict(时令前提=season['前提'],时态=label,根取法=field,根位=selected,
                           涉及冲合=doubt,长生取法=profile['取法'],长生禄旺墓位置=markers,
                           反查=objections))
    return dict(印比明干=support,克泄耗明干=limits,条件检查=checks,
                待核=data['待核']+data['时令对照']['待核']+['缺'+p for p in data['未提供']],
                全局强弱=None)


def month(data):
    info=data['明藏定位']['月令资料']
    if info is None:
        return None
    items=info['月支所藏']
    shown=[x for x in items if x['年月时同字位置']]
    complete=not any(p in data['未提供'] for p in ('年柱','时柱'))
    links=[x for x in data['明字组合'] if x['类型'].startswith('地支') and '月柱' in x['位置']]
    return dict(月支=info['月支'],已见透出=shown,未见透出=[x for x in items if not x['年月时同字位置']],
                明干已齐=complete,已见类型=('未透','单透','多透')[min(len(shown),2)],
                月支组合=links,定格=None)


def triples(data):
    day=CYCLE.index(data['日主']['五行'])
    groups=[]
    matches=data['明字组合']
    for m in matches:
        if m['类型']!='地支三合齐字':
            continue
        element=TRIPLES[m['组合']]
        link=('同我','我生','我克','克我','生我')[(CYCLE.index(element)-day)%5]
        conflicts=[x for x in matches if x['类型'] in ('地支六冲','地支六合')
                   and set(x['位置']).intersection(m['位置'])]
        groups.append(dict(组合=m['组合'],位置=m['位置'],含月柱='月柱' in m['位置'],
                           假设局五行=element,假设相对日主=link,同位冲合=conflicts,是否合化=None))
    return groups


def inspect(data):
    m=month(data)
    ctx=stem_context.inspect(data,m)
    return dict(取用对读=usage_review.inspect(data),旺衰反查=strength(data),月令取格线索=m,三合假设=triples(data),
                透干合局核对=ctx,取格条件=pattern_review.pathways(data),救应条件=pattern_review.inspect(data,ctx))


def summarize(data):
    review=data['推演核对']
    s=review['旺衰反查']
    m=review['月令取格线索']
    def join(values):
        return '、'.join(values) or '已知柱未见'
    def tops(key):
        return join(r['柱位']+r['天干']+'（'+r['十神']+'）' for r in s[key])
    def match(x):
        return x['类型']+'（'+'、'.join(p+b for p,b in x['位置'].items())+'）'
    def roots(key):
        return join(p+data['逐柱'][p]['地支'] for p in data['根助对照'][key])
    return dict(日主=data['日主']['天干'],
                **usage_review.summary(review["取用对读"]),
                **branch_relations.summary(data['地支复核']),
                **pattern_review.summary(review['透干合局核对'],review['救应条件'],review['取格条件']),
                时令=join(x['前提']+'（'+x['日主五行状态']+'）' for x in data['时令对照']['条件']) if m else '缺月柱',
                同字根=roots('仅同字位置'),
                同五行根=roots('同五行位置'),
                根位冲合=join(dict.fromkeys(match(x) for r in data['根助对照']['逐支依据'] for x in r['涉及组合'])),
                印比明干=tops('印比明干'),克泄耗明干=tops('克泄耗明干'),
                月令透出=(m['月支']+'月'+('（柱位未齐）' if not m['明干已齐'] else '')+
                      join(x['藏干']+'（'+x['相对日主']+'）见'+'、'.join(x['年月时同字位置']) for x in m['已见透出'])) if m else '缺月柱',
                月支冲合=join(match(x) for x in m['月支组合']) if m else '缺月柱',
                三合假设=join(x['组合']+'若取'+x['假设局五行']+'则'+x['假设相对日主']+'〔'+'、'.join(p+b for p,b in x['位置'].items())+'〕'
                          for x in review['三合假设']),
                十二长生='；'.join(p['取法']+' '+join(x['柱位']+x['阶段'] for x in p['逐柱']) for p in data['十二长生']['条件']),
                待核='、'.join(s['待核']) or '未触发输入提示')


def contrast(charts):
    columns={}
    for index,data in enumerate(charts,1):
        for name,value in summarize(data).items():
            columns.setdefault(name,{}).setdefault(value,[]).append(index)
    return dict(一致项={k:next(iter(v)) for k,v in columns.items() if len(v)==1},
                差异项={k:[dict(取值=a,候选编号=b) for a,b in v.items()] for k,v in columns.items() if len(v)>1})


def differences(summary):
    lines=['## 推演依据的变化','',
           '相同的比较项　'+('、'.join(summary['一致项']) or '无')+'。','']
    for field,values in summary['差异项'].items():
        lines.append('- '+field+'　'+'；'.join('候选'+ '、'.join(map(str,x['候选编号']))+'为'+x['取值'] for x in values))
    return lines+['','只比较所列项目。各盘独立核对，不跨盘拼接，也不按候选数投票。','']


def render(data):
    r=data['推演核对']
    s=r['旺衰反查']
    m=r['月令取格线索']
    lines=['### 旺衰反查与月令取格线索','']
    lines.extend('- '+x for x in s['待核'])
    if m:
        shown='、'.join(x['藏干']+'（'+x['相对日主']+'）见'+'、'.join(x['年月时同字位置']) for x in m['已见透出'])
        lines.append('- '+m['月支']+'月，'+('年月时明干齐全，' if m['明干已齐'] else '仅按已知明干，')+
                     m['已见类型']+('，'+shown if shown else '')+'。')
        lines+=['','|时令条件|根的取法|根位|长生取法|长生、临官、帝旺、墓|','|---|---|---|---|---|']
        for x in s['条件检查']:
            places='、'.join(x['根位']) or '未见'
            markers='、'.join(k+v for k,v in x['长生禄旺墓位置'].items()) or '未见'
            lines.append(f"|{x['时令前提']}（{x['时态']}）|{x['根取法']}|{places}|{x['长生取法']}|{markers}|")
        lines.append('')
        for reason in dict.fromkeys(y for x in s['条件检查'] for y in x['反查']):
            subset=[x for x in s['条件检查'] if reason in x['反查']]
            qualifier=''
            if len(subset)<len(s['条件检查']):
                qualifier='、'.join(dict.fromkeys(x['时令前提']+'／'+x['根取法'] for x in subset))+'时，'
            lines.append('- '+qualifier+reason+'。')
    for x in r['三合假设']:
        linked='、'.join(y['组合']+y['类型'] for y in x['同位冲合']) or '未见'
        lines.append('- '+x['组合']+'（'+'、'.join(p+b for p,b in x['位置'].items())+'）若按'+x['假设局五行']+'局看，相对日主为“'+
                     x['假设相对日主']+'”。同位冲合为'+linked+'。')
    return lines+['','条件行共用同一盘。病、死、墓、绝只表示传统分类，不涉及健康或寿命。透出仅作取格线索，三合齐字不判合化，未裁定身强弱或喜用神。','']+pattern_review.render(r['透干合局核对'],r['救应条件'],r['取格条件'])+branch_relations.render(data['地支复核'])+usage_review.render(r['取用对读'])
