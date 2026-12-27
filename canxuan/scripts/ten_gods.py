"""Conditional stem relationships. No strength scores or personal predictions."""
from collections import Counter
import json
import chart_reasoning
import branch_relations
import sys
from input_guard import unique_pairs
from pillar_patterns import patterns
from stem_links import locate
from life_stages import compare as compare_stages
from root_review import inspect as inspect_roots
from seasonal import review as season_review
from pillars import STEMS,BRANCHES,_index,month_pillar,hour_pillar

ELEMENTS='木火土金水'
BRANCH_ELEMENTS='水土木木土火火土金金土水'
# Membership only. Never infer precedence from verse or implementation order.
HIDDEN=dict(zip(BRANCHES,('癸','癸辛己','甲丙戊','乙','乙戊癸','庚丙戊','丁己','乙己丁','庚壬戊','辛','辛丁戊','壬甲')))
RELATIONS=(('同我','比肩','劫财'),('我生','食神','伤官'),('我克','偏财','正财'),
           ('克我','七杀','正官'),('生我','偏印','正印'))
POSITIONS=('年柱','月柱','日柱','时柱')


def stem_info(stem):
    idx=_index(stem,STEMS)
    return dict(天干=stem,阴阳='阳阴'[idx%2],五行=ELEMENTS[idx//2])


def relation(day,other):
    i,j=_index(day,STEMS),_index(other,STEMS)
    link,same,different=RELATIONS[(j//2-i//2)%5]
    equal=(i%2==j%2)
    return dict(**stem_info(other),相对日干=link,阴阳关系='同性' if equal else '异性',
                十神=same if equal else different)


def validate(pillar):
    if not isinstance(pillar,str) or len(pillar)!=2:
        raise ValueError()
    if _index(pillar[0],STEMS)%2 != _index(pillar[1],BRANCHES)%2:
        raise ValueError()


def analyze(pillars,day_stem=None):
    if not isinstance(pillars,dict) or not set(pillars)<=set(POSITIONS):
        raise ValueError()
    for pillar in pillars.values():
        validate(pillar)
    if '日柱' in pillars:
        if day_stem is not None and day_stem!=pillars['日柱'][0]:
            raise ValueError()
        day_stem=pillars['日柱'][0]
    day=stem_info(day_stem)
    rows={}
    visible=Counter()
    hidden=Counter()
    counts=Counter()
    checks=[]
    for pos in POSITIONS:
        if pos not in pillars:
            continue
        p=pillars[pos]
        stem,branch=p
        top=relation(day_stem,stem) if pos!='日柱' else dict(**day,角色='日主')
        if pos!='日柱':
            visible[top['十神']]+=1
        subs=[relation(day_stem,x) for x in STEMS if x in HIDDEN[branch]]
        hidden.update(x['十神'] for x in subs)
        element=BRANCH_ELEMENTS[BRANCHES.index(branch)]
        counts.update([top['五行'],element])
        rows[pos]=dict(干支=p,明干=top,地支=branch,地支五行=element,藏干=subs)
    if '年柱' in pillars and '月柱' in pillars:
        month=pillars['月柱']
        if month_pillar(pillars['年柱'][0],month[1])!=month:
            checks.append('按年干推月干不符，请核对年界与月柱。')
    if '时柱' in pillars:
        hour=pillars['时柱']
        if hour[1]=='子':
            if hour not in (hour_pillar(day_stem,'子'),hour_pillar(STEMS[(STEMS.index(day_stem)+1)%10],'子')):
                checks.append('子时干与本日或次日推算均不符，请核对。')
            else:
                checks.append('子时须另核早晚、日界和推时条件。')
        elif hour_pillar(day_stem,hour[1])!=hour:
            checks.append('按日干推时干不符，请核对时柱。')
    matches=patterns(pillars)
    result=dict(日主=day,逐柱=rows,未提供=[p for p in POSITIONS if p not in pillars],
                表层五行计数={e:counts[e] for e in ELEMENTS if counts[e] or len(rows)==4},其他明干十神=dict(visible),
                藏干十神=dict(hidden),明字组合=matches,根助对照=inspect_roots(rows,day,matches),明藏定位=locate(rows,day_stem),
                十二长生=compare_stages(rows,day),时令对照=season_review(rows,day),待核=checks,
                说明='仅分类输入。合冲只列共现，不判合化。表层每个已知干支各记一次。藏干按天干序列展示，无权重。未齐四柱只列已见项。零次不等于缺失，次数不能判断旺衰、喜忌或人生结果。')
    result['推演核对']=chart_reasoning.inspect(result)
    result['地支复核']=branch_relations.inspect(result)
    import usage_window
    result['四时对读']=usage_window.reading(result)
    import term_review
    result['两书取用对照']=term_review.sources(result)
    return result


def run(payload):
    if not isinstance(payload,dict):
        raise ValueError()
    if set(payload)=={'day_stem'}:
        day=payload['day_stem']
        return dict(日主=stem_info(day),关系表=[relation(day,s) for s in STEMS])
    if set(payload)=={'day_stem','target'}:
        return dict(日主=stem_info(payload['day_stem']),目标=relation(payload['day_stem'],payload['target']))
    if set(payload) in ({'pillars'},{'pillars','day_stem'}) and payload['pillars']:
        if 'day_stem' in payload:
            stem_info(payload['day_stem'])
        return analyze(**payload)
    raise ValueError()


if __name__=='__main__':
    try:
        print(json.dumps(run(json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except (ValueError,TypeError,RecursionError):
        sys.exit('需明确日干及合法干支。请核对日干是否一致、六十甲子配对、字段和重复键。')
