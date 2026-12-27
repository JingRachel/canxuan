"""Inspect positions of visible stems. Never consume or transform an endpoint."""
from itertools import product
from stem_context import SLOTS,positions,relation,pair_text

FIELDS=('日干参与五合','年月时互合','五合隔位','五合中间克端','五合中间通生','共用合干','两侧紧邻争合例','财印年时分居','财印中隔明干')


def inspect(d):
    stems=positions(d)
    ctx=d['推演核对']['透干合局核对']
    links=ctx['五合']
    def state(hit):
        return '已见' if hit else ('缺干待核' if ctx['缺明干'] else '未见')
    bridge=[]
    for x in links:
        a,b=x['两端'].values()
        for mid in x['间隔']:
            m=mid['天干']
            for start,end in ((a,b),(b,a)):
                if relation(start,m)==relation(m,end)=='生':
                    bridge.append(dict(编号=x['编号'],柱位=mid['柱位'],生序=start+m+end))
    shared=[]
    for pos in stems:
        others=[p for x in links if pos in x['两端'] for p in x['两端'] if p!=pos]
        if len(others)<2:
            continue
        near=[p for p in others if abs(SLOTS.index(p)-SLOTS.index(pos))==1]
        shared.append(dict(共用位置=pos,共用干=stems[pos],另一端={p:stems[p] for p in others},
                           紧邻=near,两侧夹合=len(near)==2))
    roles={p:r['明干']['十神'] for p,r in d['逐柱'].items() if p!='日柱'}
    wealth=[p for p,r in roles.items() if r in ('正财','偏财')]
    seal=[p for p,r in roles.items() if r in ('正印','偏印')]
    paths=[]
    for w,i in product(wealth,seal):
        left,right=sorted((SLOTS.index(w),SLOTS.index(i)))
        middle=SLOTS[left+1:right]
        crossing={p:stems[p] for p in middle if p in stems}
        checks=[]
        for p in crossing:
            if p=='日柱':
                continue
            if roles[p]=='正官':
                checks.append('正官通关')
            if roles[p]=='劫财':
                checks.append('劫财制财')
            if any(set(x['两端'])=={p,i} for x in links):
                checks.append('中干与印五合')
        endpair={w,i}=={'年柱','时柱'}
        example=(endpair and stems['日柱']=='甲' and stems[w]=='戊' and stems[i]=='壬'
                 and d['逐柱'].get('月柱',{}).get('地支')=='辰')
        paths.append(dict(财位=w,印位=i,年时分居=endpair,间隔=crossing,缺位=[p for p in middle if p not in stems],
                          待核=checks,甲辰论例=example,中干涉合=[x['编号'] for x in links
                            if '月柱' in middle and '月柱' in x['两端']]))
    apart=[x for x in paths if x['年时分居']]
    flags=dict(日干参与五合=state(any(x['含日干'] for x in links)),
               年月时互合=state(any(not x['含日干'] for x in links)),
               五合隔位=state(any(not x['相邻'] for x in links)),
               五合中间克端=state(any(m['克制位置'] for x in links for m in x['间隔'])),
               五合中间通生=state(bridge),共用合干=state(shared),
               两侧紧邻争合例=state(any(x['两侧夹合'] for x in shared)),
               财印年时分居='已见' if apart else ('缺干待核' if not {'年柱','时柱'}<=stems.keys() else '未见'),
               财印中隔明干=('、'.join(apart[0]['待核']) or ('缺月干' if apart[0]['缺位'] else '未见所列条件'))
                   if apart else ('缺干待核' if not {'年柱','时柱'}<=stems.keys() else '未分居年时'))
    return dict(五合=links,中间通生=bridge,共用=shared,财印逐对=paths,核查项=flags,合去=None,合化=None,救应成立=None)


def render(v):
    lines=[]
    for x in v['五合']:
        text='五合第'+str(x['编号'])+'组　'+pair_text(x)+'。'
        if x['含日干']:
            text+='日干本身参与，不据此论合去。'
        for m in v['中间通生']:
            if m['编号']==x['编号']:
                text+=m['柱位']+'可另查'+'生'.join(m['生序'])+'。'
        lines.append(text)
    for x in v['共用']:
        text='、'.join(p+a for p,a in x['另一端'])+'共用'+x['共用位置']+x['共用干']+'。'
        lines.append(text+('两侧紧邻，符合夹合例的位置，争合待核。' if x['两侧夹合'] else
                           '有隔位，未见两侧紧邻夹合，不直接判争合。'))
    for x in v['财印逐对']:
        if not x['年时分居']:
            continue
        text='财在'+x['财位']+'，印在'+x['印位']+'。'
        if x['缺位']:
            lines.append(text+'缺月干，救应待核。')
            continue
        text+='月干'+x['间隔']['月柱']+'，日干本位另列。'
        if x['待核']:
            text+='另查'+'、'.join(x['待核'])+'，未定救应成立。'
        elif x['甲辰论例']:
            text+='辰月干为阳，徐注列举的辛、乙、丁不能按月干原字重现。'
        else:
            text+='未见所查的月干通关、制财或合印条件。'
        if x['中干涉合']:
            text+='月干另涉五合第'+'、'.join(map(str,x['中干涉合']))+'组。'
        lines.append(text)
    return lines
