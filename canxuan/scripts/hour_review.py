"""Intersect conditions on the same hypothetical hour, never infer a real birth time."""
import wealth_blade
import month_origins, killer_balance
import compatibility
import pattern_premises, source_premises, officer_review
from itertools import combinations
from pillars import BRANCHES
from calendar_core import TimeInputError


def validate(request):
    if (type(request)!=list or not request or len(request)>12 or
            any(type(x)!=str or len(x)!=1 or x not in BRANCHES for x in request) or len(set(request))!=len(request)):
        raise TimeInputError('hour_branches 需要不重复的时支列表，例如 ["午","未","申"]。')
    return tuple(b for b in BRANCHES if b in request)


def inspect(base,rows,views):
    baseline=base['推演核对']['取用对读']['月令起点']
    unseen=[x['月藏'] for x in baseline if not x['明透']]
    cases=[]
    for r,v in zip(rows,views):
        d=r['分类']
        pos=d['逐柱']['时柱']
        a=r['时柱'][0]
        flags=v['核查项']
        month_links=[x['类别'] for x in d['地支复核']['关系'] if {'时柱','月柱'}<=x['位置'].keys()]
        remedies=[x['月藏']+x['规则'] for x in v['救应对读']['逐对']
                  if any(b['位置'].startswith('时柱') for b in x['明干'])]
        triggers=[x['月藏']+x['规则'] for x in v['救应对读']['逐对'] if x['待查'].startswith('时柱')]
        marks=[]
        if a in unseen:
            marks.append(a+'首次明透')
        marks.extend('月时'+x for x in dict.fromkeys(month_links))
        if '时柱' in v['旺衰对读']['日主根位']['同字']:
            marks.append('时支有日主同字根')
        if any('时柱' in x['两端'] and x['含日干'] for x in v['五合对读']['五合']):
            marks.append('日时五合')
        marks.extend('时干提供'+k for k in dict.fromkeys(remedies))
        marks.extend('时干触发'+k for k in dict.fromkeys(triggers))
        cases.append(dict(编号=r['盘号'],时柱=r['时柱'],推时日干=r['推时日干'],次日干推子时=r['次日干推子时'],
                          十神=pos['明干']['十神'],时藏=[h['天干'] for h in pos['藏干']],
                          条件=marks,月藏并透=flags['月藏多透'],时干涉合=v['旺衰对读']['明干逐位']['时柱']['涉合']))
    by={}
    for c in cases:
        for k in c['条件']:
            by.setdefault(k,[]).append(c['编号'])
    pairs=[dict(两项=[a,b],同一补时=[n for n in by[a] if n in by[b]]) for a,b in combinations(by,2)]
    return dict(财刃分组=wealth_blade.hours(rows,views),杀食分组=killer_balance.hours(rows,views),官杀分组=officer_review.hours(rows,views),印杀分组=source_premises.hours(rows,views),格局根位=pattern_premises.hours(rows,views),相容分组=compatibility.hours(rows,views),月藏交集=month_origins.hours(rows,views),补时表=cases,条件索引=by,两项交集=pairs,
                所列补时均成立=[k for k,ids in by.items() if len(ids)==len(cases)],
                所列补时均未透=[h for h in unseen if h+'首次明透' not in by],实际时柱=None)


def describe(v):
    if not v:
        return []
    lines=['','## 同一时柱能否兼有这些条件','','仅按已知三柱补时。编号只用于本表，不是反推结果。','',
           '|补时号|时柱|时干十神|时藏|可核条件|','|---|---|---|---|---|']
    for x in v['补时表']:
        label=x['时柱']+('（次日干推）' if x['次日干推子时'] else '')
        lines.append(f"|{x['编号']}|{label}|{x['十神']}|"+'、'.join(x['时藏'])+'|'+('、'.join(x['条件']) or '未触发所查项')+'|')
    lines.append('')
    for key,title in [('所列补时均成立','全部候选共同见到'),('所列补时均未透','全部候选仍未明透的月藏')]:
        if v[key]:
            lines.append(title+'　'+'、'.join(v[key])+'。')
    for yes in (False,True):
        x=next((p for p in v['两项交集'] if bool(p['同一补时'])==yes),None)
        if x:
            lines.append('与'.join(x['两项'])+('同见于补时号'+'、'.join(map(str,x['同一补时'])) if yes else '不能在所列同一时柱同时出现')+'。')
    return lines
