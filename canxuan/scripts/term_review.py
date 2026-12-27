"""Attach solar-term context to each occurrence, not to a deduplicated chart."""
from datetime import datetime,timedelta
from math import ulp
from calendar_core import TERMS,GUARD,UTC,longitude,instant
from usage_window import SEASONAL
from usage_review import TOPICS

MONTHS='卯辰辰巳巳午午未未申申酉酉戌戌亥亥子子丑丑寅寅卯'
AUTUMN={'立秋':'寒露前','处暑':'寒露前','白露':'寒露前','秋分':'寒露前',
        '寒露':'寒露至霜降前','霜降':'霜降后'}


def options(angle):
    i,r=divmod(angle%360,15)
    i=int(i)
    margin=GUARD+ulp(360.0)
    ids=[i]
    boundary=None
    if r<=margin:
        boundary=i
        ids.insert(0,(i-1)%24)
    elif 15-r<=margin:
        boundary=(i+1)%24
        ids.append(boundary)
    return dict(临界节气=TERMS[boundary] if boundary is not None else None,
                临界类别=('节' if boundary%2 else '中气') if boundary is not None else None,
                节段=[dict(起点=TERMS[j],月支=MONTHS[j],秋段=AUTUMN.get(TERMS[j])) for j in ids])


def sources(data):
    c=data['推演核对']['取用对读']['季节对读']
    key=c['主题']
    if key is None:
        return None
    elements,note=SEASONAL[key]
    target=TOPICS[key][0] if key in TOPICS else None
    return dict(主题=key,子平核查=target,四时核查=elements,
                同查=target if target and target in elements else None,
                四时另查=''.join(e for e in elements if e!=target),
                子平另查=target if target and target not in elements else None,
                可对读=bool(target),限制=note)


def position(data,part):
    key=data['四时对读']['主题']
    stage=part['秋段']
    focus=None
    if key=='秋木':
        focus={'寒露前':'查火，初秋与中秋另核','寒露至霜降前':'未套用寒露前或霜降后的条件',
               '霜降后':'查水，不能仅凭出现就判水盛'}[stage]
    elif key=='秋土':
        focus='另核同类帮扶是否仍为必要条件' if stage=='霜降后' else '保留同类帮扶的讨论'
    return dict(节段起点=part['起点'],月支=part['月支'],主题=key,秋段=stage,分段提示=focus)


def match(charts,ids,edge):
    out=[]
    for i in ids:
        d=charts[i-1]['分类']
        m=d['逐柱']['月柱']['地支']
        linked=[position(d,part) for part in edge['节段'] if part['月支']==m]
        if not linked:
            raise ValueError('节段与月柱不一致')
        out.append(dict(盘号=i,可能节段=linked))
    return out


def single(local,zone,fold,charts):
    edge=options(longitude(instant(local,zone,fold)))
    return dict(**edge,逐盘=match(charts,range(1,len(charts)+1),edge))


def timeline(rows,charts):
    cache={}
    last={}
    for row in rows:
        moment=(row['起'],row['UTC偏移秒'])
        if moment not in cache:
            utc=(datetime.fromisoformat(moment[0])-timedelta(seconds=moment[1])).replace(tzinfo=UTC)
            cache[moment]=options(longitude(utc))
        edge=cache[moment]
        row['节段临界']=edge['临界节气']
        row['中气待核']=edge['临界类别']=='中气'
        row['节段逐盘']=match(charts,row['盘号'],edge)
        row['待核'] |= bool(edge['临界节气'])
        key=tuple(row[k] for k in ('钟面','日界','fold','UTC偏移秒'))
        terms=[s['起点'] for s in edge['节段']]
        old=last.get(key)
        row['节段变化']=None if not old or old[0]!=row['起'] else old[1]!=terms
        last[key]=(row['止不含'],terms)
    return rows


def details(matches):
    cells=[]
    for item in matches:
        desc=[]
        for s in item['可能节段']:
            label=s['节段起点']+'起（'+s['月支']+'月）'
            if s['秋段']:
                label+=' · '+s['秋段']
            if s['分段提示']:
                label+=' · '+s['分段提示']
            desc.append(label)
        cells.append('盘'+str(item['盘号'])+'　'+' / '.join(desc))
    return '；'.join(cells)


def lines(rows):
    out=[]
    seen=set()
    for r in rows:
        if not (r['节段临界'] or r['节段变化'] or any(s['秋段'] for a in r['节段逐盘'] for s in a['可能节段'])):
            continue
        text=details(r['节段逐盘'])
        tag=(r['起'],r['止不含'],r['fold'],text,r['节段临界'])
        if tag in seen:
            continue
        seen.add(tag)
        flag=(r['节段临界']+('中气待核，月支不变' if r['中气待核'] else '交节待核')) if r['节段临界'] else '节段对照'
        out.append(f"- {r['起']} 至 {r['止不含']} · fold={r['fold']} · {flag}　{text}")
    return ['','### 节段与月柱','',*out,'','相同时间和盘号的节段说明合并显示，钟面与日界对应关系见原条件行。',''] if out else []


def hours(base,rows):
    """Classify what a missing hour can actually add, keeping all 13 alternatives."""
    by_stem={}
    by_role={}
    for row in rows:
        top=row['分类']['逐柱']['时柱']['明干']
        by_stem.setdefault(top['天干'],[]).append(row['盘号'])
        by_role.setdefault(top['十神'],[]).append(row['盘号'])
    items=[]
    for item in base['推演核对']['取用对读']['月令起点']:
        ids=by_stem.get(item['月藏'],[])
        items.append(dict(月藏=item['月藏'],已有明透=item['明透'],时干同字盘号=ids,
                          首次明透盘号=[] if item['明透'] else ids))
    elements={}
    for e in '木火土金水':
        groups={k:[] for k in ('仅明','仅藏','明藏皆见','均未见')}
        for row in rows:
            pos=row['分类']['逐柱']['时柱']
            visible=pos['明干']['五行']==e
            hidden=any(x['五行']==e for x in pos['藏干'])
            key=('均未见','仅明','仅藏','明藏皆见')[int(visible)+2*int(hidden)]
            groups[key].append(row['盘号'])
        elements[e]=groups
    return dict(月藏时透=items,时干十神=by_role,时柱五行=elements)


def hour_lines(audit):
    join=lambda ids:'、'.join(map(str,ids)) or '无'
    lines=['','## 哪些时柱会改变月藏明透','','|月藏|已有明透|时干同字盘号|首次明透盘号|','|---|---|---|---|']
    for r in audit['月藏时透']:
        lines.append('|'+r['月藏']+'|'+join(r['已有明透'])+'|'+join(r['时干同字盘号'])+'|'+join(r['首次明透盘号'])+'|')
    lines+=['','## 只看时柱新增的五行位置','','|五行|仅明|仅藏|明藏皆见|均未见|','|---|---|---|---|---|']
    for e,groups in audit['时柱五行'].items():
        lines.append('|'+e+'|'+'|'.join(join(ids) for ids in groups.values())+'|')
    return lines+['','表内数字均为盘号。均未见只指时柱，不能据此判断全盘缺失。','']
