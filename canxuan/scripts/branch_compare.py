"""Compare source-backed events, preserving missingness and original chart IDs."""
from branch_relations import label
from branch_audit import compare_types
from pillars import STEMS, BRANCHES


def signature(x):
    return (x['类别'],x['组合'],tuple(x['位置'].items()))


def comparison(charts,ids=None):
    chosen=sorted(set(ids)) if ids is not None else list(range(1,len(charts)+1))
    if not chosen:
        return None
    entries={}
    index={}
    for i in chosen:
        info=charts[i-1]['分类']['地支复核']
        index[i]=info
        for x in info['关系']:
            key=signature(x)
            entries.setdefault(key,dict(关系=label(x),出现盘号=[],排除盘号=[],资料不足盘号=[]))['出现盘号'].append(i)
    for key,item in entries.items():
        for i in chosen:
            if i in item['出现盘号']:
                continue
            known=index[i]['已知地支']
            excluded=any(p in known and known[p]!=b for p,b in key[-1])
            if '日柱' not in known and '日柱' in dict(key[-1]):
                day=charts[i-1]['分类']['日主']['天干']
                excluded |= STEMS.index(day)%2 != BRANCHES.index(dict(key[-1])['日柱'])%2
            item['排除盘号' if excluded else '资料不足盘号'].append(i)
    common=[x['关系'] for x in entries.values() if x['出现盘号']==chosen]
    return dict(忽略柱位对照=compare_types(index),盘号=chosen,逐项=list(entries.values()),各盘均见=common,
                缺柱盘号=[i for i,x in index.items() if x['缺柱']])


def lines(summary,title):
    if not summary:
        return []
    result=['## '+title,'','同一关系须同时匹配柱位与地支。缺柱且无法排除的盘单列，不把它算作未见。','']
    if not summary['逐项']:
        return result+['所有已知柱位均未见所查关系。','']
    result+=['|关系|出现盘号|可排除盘号|缺资料盘号|','|---|---|---|---|']
    for x in summary['逐项']:
        values=['、'.join(map(str,x[k])) or '—' for k in ('出现盘号','排除盘号','资料不足盘号')]
        result.append('|'+x['关系']+'|'+'|'.join(values)+'|')
    moved=[x['类别']+x['组合'] for x in summary['忽略柱位对照'] if x['各盘均见'] and x['已见位置有变']]
    if moved:
        result+=['','各盘均见，但位置或次数有变　'+'、'.join(moved)+'。']
    return result+['']


def periods(segments):
    """Keep clock, boundary rule, fold and chart together, without crossing gaps."""
    result=[]
    for segment in segments:
        group={}
        for branch in segment.get('条件行',[]):
            for clock,number in branch['盘号'].items():
                key=(clock,branch['日界'])
                group.setdefault(key,set()).add(number)
        for (clock,rule),ids in group.items():
            result.append(dict(起=segment['起'],止不含=segment['止不含'],fold=segment['fold'],
                               UTC偏移秒=segment['UTC偏移秒'],钟面=clock,日界=rule,盘号=sorted(ids),
                               交节待核=segment['交节待核'],
                               太阳时待核=any(clock in b['太阳时待核'] for b in segment['条件行'])))
    return result


def exclusions(info):
    # One fixed slot is withheld. Never move another branch into its place.
    return {p:dict(保留编号=[x['编号'] for x in info['关系'] if p not in x['位置']],
                   依赖该柱编号=[x['编号'] for x in info['关系'] if p in x['位置']])
            for p in info['已知地支']}


def alternatives(info):
    result=[]
    for strict,with_extra in ((False,False),(False,True),(True,False),(True,True)):
        ids=[]
        for x in info['关系']:
            if x['类别']=='六破参照' and not with_extra:
                continue
            if x['类别']=='刑向' and strict and not x['所属齐字编号']:
                continue
            ids.append(x['编号'])
        result.append(dict(刑向范围='只列齐字中的刑向' if strict else '逐对',列六破=with_extra,
                           关系编号=ids,月支编号=[n for n in ids if n in (info['月支编号'] or [])]
                           if info['月支编号'] is not None else None))
    return result


def partition(info):
    group={}
    for x in info['关系']:
        key=(x['类别'],x['组合'])
        group.setdefault(key,[]).append(x['编号'])
    return [dict(类别=kind,组合=pair,对应编号=ids) for (kind,pair),ids in group.items()]


def ambiguity(info):
    # A possible structural overlap does not settle the traditional interpretation.
    rows=info['关系']
    co=[]
    for x in rows:
        if x['类别'] not in ('刑向','子卯互刑','自刑','六冲'):
            continue
        sides=[]
        for p in x['位置']:
            links=[v['编号'] for v in rows if p in v['位置'] and v['类别'] in ('六合','三合齐字','三方齐字')]
            sides.append(dict(柱位=p,会合编号=links))
        co.append(dict(原编号=x['编号'],两端=sides,两端均有会合=all(s['会合编号'] for s in sides),
                       是否解除=None))
    return co
