"""Three readings, one ledger. No strength score or final element selection."""
from stem_context import relation

# Seasonal lookups are reading prompts. They never assert heat, cold or suitability.
TOPICS={
 '冬木':('火','食神、伤官与温暖线索并读，另核身印条件','原文及评注'),
 '夏木':('水','水印与火食伤并读，未判火盛或印轻','原文及评注'),
 '冬金':('火','须先查金水伤官前提，官杀不可直接作喜','原文及评注'),
 '冬土':('火','仅对读冬土温暖例，未推广为一律用火','评注例'),
 '冬水':('木','核对伤官生财的限制，木是被检视的环节','原文例'),
 '春木':('火','对照夏木，不能套用冬木温暖说','季节对读'),
 '秋金':('水','对照冬金，同为食伤也不能照搬','季节对读'),
}
DIRECTIONS={'同类':'同类','受生于':'生扶','生':'泄','克':'耗','受克于':'克制'}


def inspect(data):
    rows=data['逐柱']
    day=data['日主']
    month=rows.get('月柱')
    ledger={}
    for p,r in rows.items():
        def record(h,layer):
            key=p+layer+h['天干']
            ledger[key]=dict(柱位=p,层次=layer,干=h['天干'],五行=h['五行'],十神=h['十神'])
        if p!='日柱':
            record(r['明干'],'明')
        for h in r['藏干']:
            record(h,r['地支']+'藏')
    def group(stem,exclude=None):
        result={v:[] for v in DIRECTIONS.values()}
        for k,v in ledger.items():
            if k!=exclude:
                result[DIRECTIONS[relation(stem,v['干'])]].append(k)
        return result
    daily=group(day['天干'])
    alternatives=[]
    for k,v in ledger.items():
        if v['柱位']=='月柱' and v['层次']!='明':
            shown=[i for i,x in ledger.items() if x['层次']=='明' and x['干']==v['干']]
            alternatives.append(dict(起点=k,月藏=v['干'],十神=v['十神'],明透=shown,
                                     相对该月藏=group(v['干'],k)))
    key=data['时令对照']['季节']+day['五行'] if month else None
    climate=dict(主题=key,状态='未收录' if month else '缺月柱',明干=[],藏干=[],交叉引用=[])
    if key in TOPICS:
        element,note,source=TOPICS[key]
        climate.update(状态='有对读条目',核查五行=element,限制=note,依据层次=source)
        for k,v in ledger.items():
            if v['五行']!=element:
                continue
            climate['明干' if v['层次']=='明' else '藏干'].append(k)
            climate['交叉引用'].append(dict(位置=k,相对日干=next(g for g,ids in daily.items() if k in ids),
                月藏本位=[x['起点'] for x in alternatives if x['起点']==k],
                所透月藏=[x['起点'] for x in alternatives if k in x['明透']]))
        climate['明见状态']='已见' if climate['明干'] else (
            '待补' if any(p not in rows for p in ('年柱','月柱','时柱')) else '未见')
        climate['藏见状态']='已见' if climate['藏干'] else ('待补' if data['未提供'] else '未见')
        if key=='冬金':
            climate['月藏伤官']=[x['起点'] for x in alternatives if x['十神']=='伤官']
        if key=='冬水':
            climate['伤官与财']={t:[k for k,v in ledger.items() if v['十神']==t] for t in ('伤官','正财','偏财')}
        if key=='夏木':
            climate['食伤']=[k for k,v in ledger.items() if v['五行']=='火']
    return dict(证据索引=ledger,月令起点=alternatives if month else None,日干扶抑=daily,
                季节对读=climate,缺柱=data['未提供'],身强弱=None,取用=None)


def summary(a):
    def names(keys):
        return '、'.join(keys) or '已知未见'
    month=a['月令起点']
    text='缺月柱' if month is None else '，'.join(x['起点']+'（'+x['十神']+'）'+('透于'+names(x['明透']) if x['明透'] else ('明透待补' if set(a['缺柱']) & {'年柱','时柱'} else '未见明透')) for x in month)
    d=a['日干扶抑']
    support='，'.join(k+'见'+names([i for i in ids if a['证据索引'][i]['层次']=='明']) for k,ids in d.items() if any(a['证据索引'][i]['层次']=='明' for i in ids))
    c=a['季节对读']
    climate=(c['主题'] or '')+c['状态']
    if '核查五行' in c:
        climate=c['主题']+'查'+c['核查五行']+'，明干'+('待补' if c['明见状态']=='待补' else names(c['明干']))+'，藏干'+('待补' if c['藏见状态']=='待补' else names(c['藏干']))
        if '月藏伤官' in c:
            climate+='，月藏伤官'+names(c['月藏伤官'])
        if '食伤' in c:
            climate+='，火食伤'+names(c['食伤'])
        if '伤官与财' in c:
            climate+='，'+'，'.join(t+names(v) for t,v in c['伤官与财'].items())
    missing='缺'+'、'.join(a['缺柱'])+'，' if a['缺柱'] else ''
    relative=[]
    for item in month or []:
        visible=[]
        for direction,ids in item['相对该月藏'].items():
            points=[i for i in ids if a['证据索引'][i]['层次']=='明']
            if points:
                visible.append(direction+'见'+names(points))
        relative.append('以'+item['月藏']+'为起点，'+('，'.join(visible) or '其他明干未提供'))
    return dict(月令起点=text,日干扶抑明干=missing+(support or '已知未见'),
                月藏扶抑明干='；'.join(relative) or '缺月柱',季节对读=climate)


def render(a):
    fields=summary(a)
    lines=['### 月令、扶抑与调候对读','']
    for k,v in fields.items():
        lines.append('- '+k+'　'+v)
    c=a['季节对读']
    if '限制' in c:
        lines.append('- '+c['依据层次']+'　'+c['限制'])
        for x in c['交叉引用']:
            lines.append('- '+x['位置']+'相对日干为'+x['相对日干']+'，同时用于季节对读，只计一个位置。')
    return lines+['','日干和各个月藏分别核对。未收录表示没有相应对读条目，未据此指定喜用。','']
