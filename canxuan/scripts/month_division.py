"""Named comparison only. Never mutate hidden stems or choose a strength rule."""
from datetime import datetime,timedelta
from calendar_core import UTC,instant
from luck_cycle import around
from ten_gods import HIDDEN,relation

SOURCE='三命首表'
DAY=86400
# Numerical day lengths from the first list in 论人元司事. Ambiguous labels
# remain unassigned to a stem. The fourth month is indexed by ordinal.
TABLE={
    '寅':(('艮土',5),('丙',5),('甲',20)),
    '卯':(('甲',7),('乙',23)),
    '辰':(('乙',7),('壬',5),('戊',18)),
    '巳':(('戊',7),('庚',5),('丙',18)),
    '午':(('丙',7),('丁',23)),
    '未':(('丁',7),('甲',5),('已土待校',18)),
    '申':(('坤土',5),('壬',5),('庚',20)),
    '酉':(('庚',7),('辛',23)),
    '戌':(('辛',7),('丙',5),('戊',18)),
    '亥':(('戊',5),('甲',5),('壬',20)),
    '子':(('壬',7),('癸',23)),
    '丑':(('癸',7),('庚',5),('已土待校',18)),
}


def boundaries(branch,length):
    cuts={}
    days=0
    for label,n in TABLE[branch]:
        days+=n
        # First integral second on or after each threshold.
        cuts[days]=(days*DAY,(days*length+29)//30)
    return cuts


def spans(branch,length,lo,hi):
    if not 0<=lo<hi<=length:
        raise ValueError()
    cuts=boundaries(branch,length)
    points=sorted({lo,hi}|{t for pair in cuts.values() for t in pair if lo<t<hi})
    for a,b in zip(points,points[1:]):
        values=[]
        for i in (0,1):
            values.append(next((item[0] for item,pair in zip(TABLE[branch],cuts.values())
                                if a<pair[i]),'表外余段'))
        yield a,b,values


def evidence(label,branch,ids,charts):
    if len(label)!=1:
        return dict(标记=label,见于月藏=None,逐盘十神={})
    return dict(标记=label,见于月藏=label in HIDDEN[branch],
                逐盘十神={i:relation(charts[i-1]['四柱']['日柱'][0],label)['十神'] for i in ids})


def inputs(payload,result):
    if 'local' in payload:
        start=instant(**payload)
        yield start,start+timedelta(seconds=1),result['交节待核'],result['候选'][0]['起节'],list(range(1,len(result['候选'])+1))
    else:
        for part in result['区间']:
            if 'fold' not in part:
                continue
            def utc(key):
                return (datetime.fromisoformat(part[key])-timedelta(seconds=part['UTC偏移秒'])).replace(tzinfo=UTC)
            ids=sorted({i for row in part['条件行'] for i in row['盘号'].values()})
            yield utc('起'),utc('止不含'),part['交节待核'],part['条件行'][0]['起节'],ids


def compare(payload,result):
    rows=[]
    charts=result['候选']
    for start,stop,held,name,ids in inputs(payload,result):
        if not held:
            ends=around(start,name)
            left,right=ends['逆'][1],ends['顺'][1]
            held=not left<=start<stop<=right
        if held:
            rows.append(dict(盘号=ids,起UTC=start.isoformat(),止不含UTC=stop.isoformat(),状态='交节待核'))
            continue
        branch,={charts[i-1]['四柱']['月柱'][1] for i in ids}
        length=int((right-left).total_seconds())
        lo,hi=(int((t-left).total_seconds()) for t in (start,stop))
        for a,b,(x,y) in spans(branch,length,lo,hi):
            rows.append(dict(盘号=ids,起UTC=(left+timedelta(seconds=a)).isoformat(),
                             止不含UTC=(left+timedelta(seconds=b)).isoformat(),月支=branch,
                             起节=name,交节UTC=left.isoformat(),下节UTC=right.isoformat(),
                             状态='两法同标记' if x==y else '分段有别',
                             实足日=evidence(x,branch,ids,charts),节月等比=evidence(y,branch,ids,charts)))
    return dict(来源=SOURCE,区间=rows,裁定=None)


def describe(data):
    if not data:
        return []
    lines=['','## 月令分日对照','',
           '《三命通会·论人元司事》首表。两种算法均从参考交节起算，区间含起不含止。原篇另有不按固定日数划分的意见。分日不改月藏，不据此定旺衰。','']
    def text(v):
        result=v['标记']
        if v['见于月藏'] is not None:
            result+='（'+('月藏有同字' if v['见于月藏'] else '月藏无同字')+'，'+'、'.join(
                f'盘{i}为{role}' for i,role in v['逐盘十神'].items())+'）'
        return result
    for r in data['区间']:
        line=f"- {r['起UTC']} 至 {r['止不含UTC']} 前，盘"+'、'.join(map(str,r['盘号']))
        if r['状态']=='交节待核':
            lines.append(line+'交节待核，暂不分日。')
            continue
        line+='，'+r['月支']+'月。'
        if r['状态']=='两法同标记':
            line+='实足日与节月等比均为'+text(r['实足日'])
        else:
            line+='实足日为'+text(r['实足日'])+'，节月等比为'+text(r['节月等比'])
        lines.append(line+'。')
    return lines
