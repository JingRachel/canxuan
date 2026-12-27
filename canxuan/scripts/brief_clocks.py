"""Joint point candidates and their links to civil-clock annual boundaries."""
from calendar_core import instant
from solar_pillars import limits
from joint_window import split_pairs,describe
from ten_gods import analyze,POSITIONS
from chart_window import CLOCKS


def point(payload,result):
    utc=instant(**{k:v for k,v in payload.items() if k!='longitude_east'})
    rows=result['候选']
    civil=list(enumerate(rows,1))
    ids={tuple(x['四柱'][p] for p in POSITIONS):i for i,x in civil}
    labels={i:['民用时／'+policy for policy in x['日界条件']] for i,x in civil}
    joint=[]
    for keys,near,witness in split_pairs(utc,*limits(payload['longitude_east'])):
        sources=[describe(k) for k in keys]
        for i,x in civil:
            for policy in x['日界条件']:
                mapping={'民用时':i}
                for clock,src in zip(CLOCKS[1:],sources):
                    pillars=dict(x['四柱'],日柱=src['日柱对照'][policy],时柱=src['连续子时时柱示例']['时柱'])
                    key=tuple(pillars[p] for p in POSITIONS)
                    if key not in ids:
                        ids[key]=len(rows)+1
                        rows.append(dict(四柱=pillars,起节=x['起节'],分类=analyze(pillars)))
                    idx=ids[key]
                    mapping[clock]=idx
                    tag=clock+'／'+policy
                    if tag not in labels.setdefault(idx,[]):
                        labels[idx].append(tag)
                joint.append(dict(日界=policy,盘号=mapping,例证东经度=witness,
                                  太阳时待核=[c for c,held in zip(CLOCKS[1:],near) if held]))
    result['时制联表']=joint
    result['民用盘号']=[i for i,_ in civil]
    return {k:'、'.join(v) for k,v in labels.items()}


def bindings(rows):
    found=[]
    for row in rows:
        for clock,i in row['盘号'].items():
            if clock=='民用时':
                continue
            record=dict(钟面=clock,日界=row['日界'],盘号=i,民用盘号=row['盘号']['民用时'],
                        边界待核=clock in row['太阳时待核'])
            if record not in found:
                found.append(record)
    return found
