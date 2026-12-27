"""Visible co-occurrences only. Preserve positions and all overlapping matches."""
from itertools import combinations

GROUPS = {
    '天干五合':(0,('甲己','乙庚','丙辛','丁壬','戊癸')),
    '地支六合':(1,('子丑','寅亥','卯戌','辰酉','巳申','午未')),
    '地支六冲':(1,('子午','丑未','寅申','卯酉','辰戌','巳亥')),
    '地支三合齐字':(1,('申子辰','亥卯未','寅午戌','巳酉丑')),
}


def patterns(pillars):
    result=[]
    positions=[k for k in ('年柱','月柱','日柱','时柱') if k in pillars]
    for name,(index,groups) in GROUPS.items():
        for keys in combinations(positions,len(groups[0])):
            chars=''.join(pillars[k][index] for k in keys)
            for group in groups:
                if sorted(chars)==sorted(group):
                    result.append(dict(类型=name,组合=group,位置=dict(zip(keys,chars))))
    return result
