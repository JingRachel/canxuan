"""Occurrence-level comparisons. Keep source, clock policy and global chart ID."""
from pillars import hour_pillar,STEMS,BRANCHES
from usage_review import summary

# Selected elements for a textual comparison, never a ranking.
SEASONAL={
 '春木':('火水','余寒与润泽同查，另辨水多水少'),
 '夏木':('水火土','区分润燥与土厚薄'),
 '秋木':('水土金火','初秋、中秋、寒露与霜降条件不同，须另核具体节段'),
 '冬木':('土水火','分开看培根、过湿和温暖'),
 '春火':('木水','生扶与制约均有过量条件'),
 '夏火':('水木金土','金土的讨论受有无水影响'),
 '秋火':('木水火','分开看木生、水克与同类'),
 '冬火':('木水土火','并查木生、土制水及同类'),
 '春土':('火木金','分开看火生、木克与金制木'),
 '夏土':('水火金','查润燥以及金生水条件'),
 '秋土':('金木火土','泄耗与同类并查，霜降前后另核'),
 '冬土':('火土水','温暖与同类条件均保留'),
 '春金':('火土水','余寒、土生与水盛分别讨论'),
 '夏金':('水火土','土厚薄的条件不能由数量替代'),
 '秋金':('火水金','锻炼、泄秀和过刚分别查'),
 '冬金':('火土水','火生土与土制水须分步核对'),
 '春水':('土金火','先查约束，再看生扶与寒暖'),
 '夏水':('金水火','并查来源、同类和火势'),
 '秋水':('金土水','土旺与水多时的条件不能混用'),
 '冬水':('火土水','温暖与约束分列，强弱未定'),
}


def reading(data):
    usage=data['推演核对']['取用对读']
    key=usage['季节对读']['主题']
    if key is None:
        return None
    elements,note=SEASONAL[key]
    ledger=usage['证据索引']
    refs={e:[k for k,v in ledger.items() if v['五行']==e] for e in elements}
    return dict(主题=key,逐项位置=refs,限制=note,缺柱=data['未提供'],来源='命理探原转引穷通宝鉴')


def view(data):
    usage=data['推演核对']['取用对读']
    c=usage['季节对读']
    other=reading(data)
    out=dict(日干=data['日主']['天干'],月支=data['时令对照']['月支'] or '缺月柱',
             季节主题=c['主题'] or '缺月柱',子平条目=c['状态'],
             **summary(usage))
    out['四时对读']='缺月柱' if not other else other['主题']+'　'+'，'.join(
        e+'〔'+('、'.join(v) or ('待补' if other['缺柱'] else '未见'))+'〕' for e,v in other['逐项位置'].items())
    return out


def compare(charts,ids=None):
    chosen=sorted(set(ids)) if ids is not None else list(range(1,len(charts)+1))
    if not chosen:
        return None
    cols={}
    ledger={}
    for i in chosen:
        d=charts[i-1]['分类']
        for field,value in view(d).items():
            cols.setdefault(field,{}).setdefault(value,[]).append(i)
        for k,v in d['推演核对']['取用对读']['证据索引'].items():
            ledger.setdefault(k,{}).setdefault(v['十神'],[]).append(i)
    common={k:next(iter(v)) for k,v in cols.items() if len(v)==1}
    different={k:[dict(取值=x,盘号=group) for x,group in v.items()] for k,v in cols.items() if len(v)>1}
    changes=[]
    for k,groups in ledger.items():
        if len(groups)<2:
            continue
        seen=set().union(*groups.values())
        absent=[i for i in chosen if i not in seen]
        unknown=[i for i in absent if k[:2] in charts[i-1]['分类']['未提供']]
        changes.append(dict(位置=k,各十神盘号=groups,缺柱盘号=unknown,该处不同盘号=[i for i in absent if i not in unknown]))
    return dict(盘号=chosen,一致=common,变化=different,同位十神改变=changes)


def periods(index,charts):
    from term_review import timeline
    previous={}
    cache={}
    result=[]
    for item in index:
        ids=tuple(item['盘号'])
        if ids not in cache:
            cache[ids]=compare(charts,ids)
        data=cache[ids]
        key=tuple(item[k] for k in ('钟面','日界','fold','UTC偏移秒'))
        old=previous.get(key)
        diff=None
        if old and old['止不含']==item['起']:
            def values(row,k):
                return {row['一致'][k]} if k in row['一致'] else {x['取值'] for x in row['变化'][k]}
            before=cache[tuple(old['盘号'])]
            diff=[k for k in (*data['一致'],*data['变化']) if values(before,k)!=values(data,k)]
        previous[key]=item
        result.append(dict(**item,待核=item['交节待核'] or item['太阳时待核'],
                           段内分歧=list(data['变化']),相邻变化=diff))
    return timeline(result,charts)


def render(data,segments=()):
    if not data:
        return []
    lines=['','## 取用依据随条件的变化','','盘号沿用候选表。保护带内即使各盘一致也须复核。','']
    for field in ('月支','日干','季节主题','子平条目','月令起点','季节对读','四时对读'):
        if field in data['一致']:
            text='各盘均为'+data['一致'][field]
        else:
            text='；'.join('盘'+'、'.join(map(str,r['盘号']))+'为'+r['取值'] for r in data['变化'][field])
        lines.append('- '+field+'　'+text)
    for r in data['同位十神改变']:
        lines.append('- '+r['位置']+'　'+'，'.join(t+'见于盘'+'、'.join(map(str,ids)) for t,ids in r['各十神盘号'].items()))
    from term_review import lines as term_lines
    lines+=term_lines(segments)
    for row in segments:
        if row['相邻变化'] or row['段内分歧'] or row['待核']:
            head=f"{row['起']} 至 {row['止不含']} · {row['钟面']} · {row['日界']} · fold={row['fold']}"
            notes=['待核'] if row['待核'] else []
            if row['相邻变化']:
                notes.append('相邻变化为'+'、'.join(row['相邻变化']))
            if row['段内分歧']:
                notes.append('段内分歧为'+'、'.join(row['段内分歧']))
            lines.append('- '+head+'　'+'，'.join(notes))
    return lines+['','四时对读取自《命理探原》转引材料。只列所查位置，未据此判定强弱或喜用。','']


def hour_options(data, *, strength=False, branches=None):
    if data['未提供']!=['时柱']:
        raise ValueError('仅用于已知年月日而缺时柱的结构核对')
    from ten_gods import analyze
    day=data['日主']['天干']
    base={p:r['干支'] for p,r in data['逐柱'].items()}
    rows=[]
    import hour_review
    selected=hour_review.validate(branches) if branches is not None else BRANCHES
    for index,b in enumerate(BRANCHES+'子'):
        if b not in selected:
            continue
        late=index==12
        stem=STEMS[(STEMS.index(day)+1)%10] if late else day
        hour=hour_pillar(stem,b)
        d=analyze(dict(base,时柱=hour))
        rows.append(dict(盘号=len(rows)+1,时柱=hour,推时日干=stem,次日干推子时=late,分类=d))
    import term_review
    extras={}
    if strength:
        import strength_review
        views=[strength_review.inspect(r['分类']) for r in rows]
        extras['补时交集']=hour_review.inspect(data,rows,views)
        extras['补时旺衰']=strength_review.contrast(
            views,
            [r['时柱']+('（次日干推子时）' if r['次日干推子时'] else '') for r in rows])
    return dict(**extras,时柱增量=term_review.hours(data,rows),条件=[{k:v for k,v in r.items() if k!='分类'} for r in rows],对照=compare(rows),
                说明='年月日固定，所选含子时则另列次日干推法。未反查历日，不覆盖换日或交节造成的年月日变化。')


if __name__=='__main__':
    import json,sys
    from input_guard import unique_pairs
    from ten_gods import run
    try:
        payload=json.load(sys.stdin,object_pairs_hook=unique_pairs)
        if sys.argv[1:] not in ([],['--report']) or type(payload)!=dict or set(payload)!={'pillars'} or type(payload['pillars'])!=dict or set(payload['pillars'])!={'年柱','月柱','日柱'}:
            raise ValueError()
        output=hour_options(run(payload))
        if sys.argv[1:]:
            lines=['# 缺时柱的条件对照','',output['说明'],'','|盘号|时柱|推时日干|子时条件|','|---|---|---|---|']
            for row in output['条件']:
                rule='次日干' if row['次日干推子时'] else ('本日干' if row['时柱'][1]=='子' else '—')
                lines.append(f"|{row['盘号']}|{row['时柱']}|{row['推时日干']}|{rule}|")
            import term_review
            lines+=term_review.hour_lines(output['时柱增量'])
            print('\n'.join(lines+render(output['对照'])))
        else:
            print(json.dumps(output,ensure_ascii=False))
    except (ValueError,TypeError,RecursionError,OverflowError):
        sys.exit('请仅提供合法的年、月、日三柱。')
