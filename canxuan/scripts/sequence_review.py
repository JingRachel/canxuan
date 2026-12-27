"""Position-level alternatives, never delete a branch or confirm a remedy."""
from itertools import permutations
from stem_context import SLOTS,positions

FIELDS=('重复支另见刑冲','六合外另有同类刑冲','六合三合共位','甲日子月印财次序','壬日甲食财枭次序',
        '救应另受克','救应与待查干互合','救应另见五合','救应另受克且同字根均涉刑冲','救应与待查干共用同字根位')


def branches(d):
    records=d['地支复核']['关系']
    slots={p:r['地支'] for p,r in d['逐柱'].items()}
    pairs=[r for r in records if r['类别'] in ('六冲','子卯互刑','刑向')]
    joins=[r for r in records if r['类别']=='六合']
    trios=[r for r in records if r['类别']=='三合齐字']
    duplicates=[]
    for a,b in permutations(pairs,2):
        if (a['类别'],a['组合'])!=(b['类别'],b['组合']):
            continue
        left,right=a['位置'].keys(),b['位置'].keys()
        if len(left & right)!=1:
            continue
        common,=left & right
        p,=left-right
        q,=right-left
        for j in joins:
            if p not in j['位置'] or right & j['位置'].keys():
                continue
            duplicates.append(dict(重复支相邻=abs(SLOTS.index(p)-SLOTS.index(q))==1,合位=p,同字另位=q,共用位=common,六合号=j['编号'],原刑冲号=a['编号'],
                另一刑冲号=b['编号'],组合=b['组合'],类别=b['类别'],六合=j['组合'],
                甲日子月二卯例=(d['日主']['天干']=='甲' and common=='月柱' and slots[common]=='子'
                                and slots[p]=='卯' and j['组合']=='卯戌')))
    compete=[]
    for j in joins:
        for t in trios:
            shared=j['位置'].keys() & t['位置'].keys()
            if shared:
                compete.append(dict(六合号=j['编号'],三合号=t['编号'],共用位=[p for p in SLOTS if p in shared],
                                    六合=j['组合'],三合=t['组合']))
    restrictions=[]
    head=''.join(slots.get(p,'-') for p in SLOTS[:3])
    for prefix,need in [('子午丑','巳酉'),('子卯戌','寅午')]:
        if head==prefix:
            restrictions.append(dict(前三支=head,另需=need,已见时支=slots.get('时柱'),
                                     未见=[b for b in need if b not in slots.values()],
                                     限制='单一时支不能补足两字'))
    repeated=any(sum(v==c for v in slots.values())>1 for x in pairs for c in x['位置'].values())
    return dict(重复支涉刑冲=repeated,六合与另一刑冲=duplicates,六合三合共位=compete,
                时支限制=restrictions,解除=None,先后裁定=None)


def inspect(d,rescue,controls,roots):
    br=branches(d)
    tops=positions(d)
    rows=d['逐柱']
    month=rows.get('月柱',{})
    links=d['推演核对']['透干合局核对']['五合']
    paths=[]
    for i,r in enumerate(rescue['逐对'],1):
        issue=r['待查位']
        for a in r['明干']:
            slot=a['柱位']
            attacks=[x['施克'] for x in controls['逐对'] if x['受克']==slot]
            mutual=[x['编号'] for x in links if slot in x['两端'] and issue in x['两端']]
            other=[n for n in a['五合编号'] if n not in mutual]
            sites=roots['逐干'][slot]
            free=sites['未涉刑冲同字位']
            shared=[p for p in a['同字藏位'] if any(x['根位']==p and x['口径']=='同字'
                         for x in roots['逐干'][issue]['逐根'])]
            paths.append(dict(明干路径号=len(paths)+1,原路径号=i,规则=r['规则'],月藏=r['月藏'],待查位=issue,救应位=slot,
                    柱序='救应在前' if SLOTS.index(slot)<SLOTS.index(issue) else '救应在后',
                    另受克=[p for p in attacks if p not in (issue,'日柱')],日干克救应='日柱' in attacks,待查干克救应=issue in attacks,
                    互合号=mutual,另合号=other,同字根=a['同字藏位'],未涉刑冲同字根=free,
                    共用藏支=shared,救应成立=None))
    examples=[]
    for key,applies,first,last in [
        ('甲日子月',tops['日柱']=='甲' and month.get('地支')=='子','己','癸'),
        ('壬日月藏甲',tops['日柱']=='壬' and any(h['天干']=='甲' for h in month.get('藏干',[])),'庚','丙')]:
        if not applies:
            continue
        for p,q in permutations(tops,2):
            if tops[p]!=first or tops[q]!=last:
                continue
            u,v=sorted((p,q),key=SLOTS.index)
            examples.append(dict(范围=key,前位=u,后位=v,次序=tops[u]+'先'+tops[v]+'后',后干在时=v=='时柱',
                反序且末干在时=p==v and v=='时柱',
                救应路径=[x['明干路径号'] for x in paths if key=='壬日月藏甲' and x['月藏']=='甲'
                    and x['规则']=='食遇枭查财' and x['待查位']==p and x['救应位']==q]))
    def mark(cond):
        return '已见' if cond else '缺柱待核' if d['未提供'] else '未见'
    flags=[mark(br[k]) for k in ('重复支涉刑冲','六合与另一刑冲','六合三合共位')]
    for key in ('甲日子月','壬日月藏甲'):
        flags.append('、'.join(dict.fromkeys(x['次序']+('末干在时' if x['后干在时'] else '末干非时')
                    for x in examples if x['范围']==key)) or mark(False))
    flags.extend(mark(any(x[k] for x in paths)) for k in ('另受克','互合号','另合号'))
    flags.extend([mark(any(x['另受克'] and x['同字根'] and not x['未涉刑冲同字根'] for x in paths)),
                  mark(any(x['共用藏支'] for x in paths))])
    return dict(支位对照=br,明干先后=examples,逐条救应=paths,核查项=dict(zip(FIELDS,flags)))


def describe(v,short=False):
    lines=[]
    br=v['支位对照']
    for x in br['六合与另一刑冲']:
        lines.append(('甲日子月二卯例字位相符，两卯不相邻。' if x['甲日子月二卯例'] else '重复支对照，')+
            '若单看'+x['合位']+x['六合']+'合，'+x['同字另位']+'与'+x['共用位']+'仍有'+(x['类别'] if x['类别']=='子卯互刑' else x['组合']+x['类别'])+'的字位。')
    for x in br['六合三合共位']:
        lines.append(x['六合']+'六合与'+x['三合']+'三合齐字共用'+'、'.join(x['共用位'])+'，不能凭出现顺序取舍。')
    for x in br['时支限制']:
        lines.append('前三支为'+x['前三支']+'，若要求另见'+x['另需']+'，单一时支不能补足两字。')
    for x in v['明干先后']:
        lines.append(x['范围']+'，'+x['前位']+'与'+x['后位']+'为'+x['次序']+
                     ('，后干在时柱。' if x['后干在时'] else '，后干不在时柱。'))
    if not short:
        for x in v['逐条救应']:
            details=[]
            if x['另受克']:
                details.append('另受'+'、'.join(x['另受克'])+'克')
            if x['互合号']:
                details.append('与待查干五合')
            if x['另合号']:
                details.append('另涉五合')
            if x['共用藏支']:
                details.append('两干同藏于'+'、'.join(x['共用藏支']))
            if x['同字根'] and not x['未涉刑冲同字根']:
                details.append('所见同字根均涉刑冲')
            if details:
                lines.append('月藏'+x['月藏']+x['规则']+'，对'+x['待查位']+'查'+x['救应位']+'，'+x['柱序']+'，'+'、'.join(details)+'。')
    if lines:
        lines.append('只核同盘位置，未判刑冲解除或救应成立。')
    return lines
