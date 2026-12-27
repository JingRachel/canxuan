"""Named conditional readings. A hypothetical strength is not a chart verdict."""
from itertools import product
from stem_context import relation,SLOTS
from pattern_review import WEALTH,SEAL

# M is the monthly hidden stem, D the day, A/B ordered visible witnesses.
# Line numbers refer to the web transcription in references/pattern_premises.md.
RULES={
 '财生官':('M生A A克D',(('', '财与官的旺衰，另查伤官与涉合'),),'21、68'),
 '食神生财':('D生M M生A',(('', '财能否受生，另查枭、杀'),),'29、124–135'),
 '食带杀查无财':('M克A A克D',(('', '财是否助杀，食能否制杀'),),'29、127'),
 '伤官带杀查无财':('M克A A克D',(('', '财是否助杀，制伏是否适宜'),),'37、171–175'),
 '伤官见官':('M克A A克D',(('', '金水条件和调候差异'),),'226'),
 '官见财印':('A生M M生B B生D A克B',(('强','官轻，财能生官'),('弱','官重，印能化官')),'17、53'),
 '财遇食比':('D生A A生M B生A B克M',(('强','食神能转生财，另查比肩争财'),),'21、72–76'),
 '财印并见':('M克A A生D',(('','财印位置是否相碍'),),'21、80–88'),
 '印遇杀':('A生M M生D A克D',(('','印轻，杀能生印'),),'25、92、214'),
 '印遇官':('A生M M生D A克D',(('','官印能否相生'),),'25、96'),
 '印见食伤':('M生D D生A M克A',(('强','印旺，食伤能否泄秀'),),'25、100'),
 '印多用财':('A克M M生D',(('','印多且财根轻，另防财旺伤印'),),'25、104–116'),
 '食杀见印':('M克A A生B B克M B生D',(('','杀旺，能否弃食转查杀印'),),'29、131–135'),
 '杀遇食制':('A克M M克D D生A',(('强','身杀是否两停及印夺食'),),'33、139–143'),
 '伤官生财':('D生M M生A',(('强','财能否受生，另查带杀'),),'37、147、226'),
 '伤官佩印':('A克M A生D D生M',(('弱','伤官旺且印有根，另核财对印的制约'),),'37、151–155、226'),
 '伤官见杀印':('A生B B克M B生D A克D',(('弱','伤官旺，印能否制伤化杀'),),'37、163')}
FIELDS=tuple('前提复核'+k for k in RULES)+('佩印根位口径分歧','用财根位口径分歧','同月藏身强弱分路','逐组未决可追溯')
REQUIRED={'伤官佩印':'印','印多用财':'财'}


def roots_for(slot,roots,gaps):
    v=roots['逐干'][slot]
    exact=[x['根位'] for x in v['逐根'] if x['口径']=='同字']
    other=[x['根位'] for x in v['逐根'] if x['口径']=='异字']
    free=v['未涉刑冲同字位']
    def status(ss):
        return '已见' if ss else '缺支待核' if gaps else '未见'
    return dict(天干=v['明干'],同字=exact,异字=other,未涉刑冲同字=free,
                同字检查=status(exact),同五行检查=status(exact+other),根轻重=None)


def inspect(d,patterns,roots,controls,compat):
    rows=d['逐柱']
    gaps=d['未提供']
    day=d['日主']['天干']
    tops={p:x['明干']['天干'] for p,x in rows.items() if p!='日柱'}
    roles={p:rows[p]['明干']['十神'] for p in tops}
    evidence={p:roots_for(p,roots,gaps) for p in roots['逐干']}
    paths=[]
    groups={}
    for x in compat['逐组']:
        groups.setdefault((x['配合号'],tuple(x['配合位'])),[]).append(x)
    for i,t in enumerate(patterns['路径'],1):
        name=t['条件']
        if name not in RULES:
            continue
        formula,tests,source=RULES[name]
        m=t['月藏']
        for sites in product(*(g['明位'] for g in t['所需'])):
            letters=dict(M=m,D=day,**dict(zip('AB',[tops[p] for p in sites])))
            graph=[]
            for a,kind,b in formula.split():
                actual=relation(letters[a],letters[b])
                graph.append(dict(式=a+kind+b,两干=letters[a]+letters[b],实际=actual,相符=actual==kind))
            a=sites[0]
            paired=groups.get((i,sites),[])
            exposed=t['月藏同字透出']
            used=[p for p in SLOTS if p in sites or p in exposed]
            affected=[e for e in controls['逐对'] if e['受克'] in used and e['施克']!='日柱']
            # A stem serving the monthly hypothesis is not necessarily visible.
            shields=[]
            for money in (p for p in used if roles[p] in WEALTH):
                for seal in (q for q in used if roles[q] in SEAL):
                    l,r=sorted((SLOTS.index(money),SLOTS.index(seal)))
                    between=SLOTS[l+1:r]
                    shields.append(dict(财位=money,印位=seal,紧邻=not between,
                        年印时财=seal=='年柱' and money=='时柱',
                        比劫=[p for p in between if roles.get(p) in ('比肩','劫财')],
                        正官=[p for p in between if roles.get(p)=='正官'],
                        缺干=[p for p in between if p!='日柱' and p not in tops]))
            hints=[]
            if name in ('官见财印','财印并见','印多用财'):
                if not shields and name=='财印并见':
                    hints.append('未见月财同字透出，不能把藏财当成明干隔位例')
                for s in shields:
                    if s['紧邻']:
                        hints.append('财印紧邻')
                    if s['年印时财'] and s['比劫']:
                        hints.append('年印时财，中隔比劫')
                    if s['正官']:
                        hints.append('财印之间见正官')
            if name in ('财遇食比','杀遇食制','印见食伤'):
                hints.extend(e['施克']+roles[e['施克']]+'克'+a+roles[a] for e in affected
                             if e['受克']==a and roles[e['施克']] in SEAL)
            if name in ('印遇杀','印遇官','印多用财'):
                hints.extend(p+'财克月藏印，另核轻重' for p in tops if roles[p] in WEALTH)
            if name in ('食杀见印','伤官佩印','伤官见杀印','官见财印','财印并见'):
                hints.extend(e['施克']+'财克'+e['受克']+'印' for e in affected
                             if e['受克'] in sites and roles[e['受克']] in SEAL and roles[e['施克']] in WEALTH)
            if name=='财生官':
                hints.extend(p+'伤官克官' for p in tops if roles[p]=='伤官')
                if t['配合涉合']:
                    hints.append('正官另涉五合')
            if name=='食神生财':
                hints.extend(p+'另透'+roles[p] for p in tops if roles[p] in ('偏印','七杀'))
            if name=='伤官见官':
                hints.append(t['金水分支']+'，不能仅凭见官定成败')
            if '财反查' in t:
                hints.append(t['财反查']['状态'])
            if name=='伤官生财':
                hints.extend(p+'另透七杀' for p in tops if roles[p]=='七杀')
            if name=='杀遇食制':
                hints.extend(p+'财亦生杀' for p in tops if roles[p] in WEALTH)
            if name=='食杀见印':
                hints.append('弃食路线须另查杀印，不能继续按食神生财合判')
            required=REQUIRED.get(name)
            root=evidence[a] if required else None
            states=[]
            for assumption,need in tests:
                for mode in (('同字','同五行') if required else ('不限根位',)):
                    seen=root[mode+'检查'] if required else '本条未指定'
                    def decide(hyp):
                        if assumption and assumption!=hyp:
                            return '身强弱假设不符'
                        if seen=='未见':
                            return '该口径未见所需根'
                        return '缺柱待核' if gaps else '仍待核实'
                    states.append(dict(需身=assumption or '未限定',根位口径=mode,根位检查=seen,
                        若身强=decide('强'),若身弱=decide('弱'),待核=need))
            linked=[]
            for g in paired:
                for n,z in enumerate(states,1):
                    def joint(side):
                        if g['扩展']=='所查前提冲突':
                            return '原组前提冲突'
                        return z[side]
                    linked.append(dict(参考组号=g['编号'],条件号=n,若身强=joint('若身强'),若身弱=joint('若身弱')))
            paths.append(dict(逐组对照=linked,原配合限制=next(z['限制'] for z in compat['配合前提'] if z['配合号']==i),编号=len(paths)+1,配合号=i,月藏=m,十神=t['假设十神'],配合=name,配合位=list(sites),
                透位=exposed,转录行=source,字表=letters,逐项=graph,所需根=required,根位=root,
                条件分路=states,财印间隔=shields,反查=hints,同组编号=[x['编号'] for x in paired],
                未决组号=[x['编号'] for x in paired if x['扩展']=='其余前提未决'],
                冲突组号=[x['编号'] for x in paired if x['扩展']=='所查前提冲突'],成格=None))
    def flag(b):
        return '已见' if b else '缺月柱' if '月柱' not in rows else '缺柱待核' if gaps else '未见'
    checks=[flag(any(x['配合']==name for x in paths)) for name in RULES]
    checks.extend(flag(any(x['所需根']==target and x['根位']['同字检查']!=x['根位']['同五行检查']
                           for x in paths)) for target in ('印','财'))
    side={}
    for x in paths:
        side.setdefault(x['月藏'],set()).update(z['需身'] for z in x['条件分路'])
    fork=[m for m,s in side.items() if {'强','弱'}<=s]
    checks.extend((flag(fork),flag(any(x['未决组号'] for x in paths))))
    return dict(逐明干根位=evidence,日主根位=evidence['日柱'],逐项=paths,强弱分路月藏=fork,
                核查项=dict(zip(FIELDS,checks)),缺柱=gaps,身强弱=None,定格=None)


def describe(v,short=False):
    lines=[]
    if v['强弱分路月藏']:
        lines.append('月藏'+'、'.join(v['强弱分路月藏'])+'有分别依赖身强和身弱的读法，须分开核对。')
    for x in v['逐项']:
        root=x['根位']
        lead='月藏'+x['月藏']+'查'+x['配合']+'（'+'、'.join(x['配合位'])+'）'
        if root:
            text=root['天干']+'同字根'+('在'+'、'.join(root['同字']) if root['同字'] else root['同字检查'])
            text+='，同五行异字在'+'、'.join(root['异字']) if root['异字'] else '，同五行根'+root['同五行检查']
            if root['同字'] and not root['未涉刑冲同字']:
                text+='，所见同字根均涉刑冲'
            end='未见根位，不能据此称根轻。' if root['同五行检查']=='未见' else '根的轻重未定。'
            lines.append(lead+'，'+x['所需根']+text+'。'+end)
        if short:
            continue
        notes=list(dict.fromkeys(('若身'+z['需身']+'，' if z['需身']!='未限定' else '')+'另核'+z['待核'] for z in x['条件分路']))
        lines.append(lead+'。'+'。'.join(notes+x['反查'])+'。')
    return lines


def hours(rows,views):
    by={}
    for r,v in zip(rows,views):
        for x in v['格局前提']['逐项']:
            if not x['所需根']:
                continue
            key=(x['月藏'],x['配合'],x['配合位'][0],x['根位']['天干'])
            group=by.setdefault(key,dict(月藏=key[0],配合=key[1],柱位=key[2],天干=key[3],同字=[],同五行=[],仅异字=[],均未见=[]))
            no=r['盘号']
            if x['根位']['同字']:
                group['同字'].append(no)
            if x['根位']['同字'] or x['根位']['异字']:
                group['同五行'].append(no)
                if not x['根位']['同字']:
                    group['仅异字'].append(no)
            else:
                group['均未见'].append(no)
    return list(by.values())


def hour_lines(table):
    lines=[]
    for x in table:
        if not x['仅异字'] and not (x['同字'] and x['均未见']):
            continue
        notes=[k+'对应补时号'+'、'.join(map(str,x[k])) for k in ('同字','仅异字','均未见') if x[k]]
        lines.append('月藏'+x['月藏']+'查'+x['配合']+'，'+x['柱位']+x['天干']+'的根位对照。'+'。'.join(notes)+'。')
    return lines
