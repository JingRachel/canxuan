"""Separate proposed remedies, intervening positions, root evidence and contrary links."""
from itertools import product
from stem_context import SLOTS,relation
from pattern_review import RULES,WEALTH,SEAL

FIELDS=('救应明干位置','救应仅藏','救应涉合','救应同字藏位涉冲','合去待查','带忌对照')
# These are partial conditions for rechecking, never conclusions.
CAUTIONS=(
 ('官财又见伤',('正官',),(WEALTH,('伤官',))),
 ('财生官又见伤',WEALTH,(('正官',),('伤官',))),
 ('印食又见财',SEAL,(('食神',),WEALTH)),
 ('印杀又见财',SEAL,(('七杀',),WEALTH)),
 ('食杀印又见财',('食神',),(('七杀',),SEAL,WEALTH)),
 ('杀食又见印',('七杀',),(('食神',),SEAL)),
 ('伤财又见杀',('伤官',),(WEALTH,('七杀',))),
)
COMBOS=(('官杂杀查合杀',('正官',),('七杀',),()),
        ('财遇杀查合杀',WEALTH,('七杀',),()),
        ('印遇财查合财',SEAL,WEALTH,()),
        ('伤官生财查合杀',('伤官',),('七杀',),WEALTH))
EXTRA=(('食遇枭查杀',('食神',),('偏印',),('七杀',),()),
       ('杀逢食制又见印查财',('七杀',),SEAL,WEALTH,('食神',)))


def inspect(d):
    review=d['推演核对']
    ctx=review['透干合局核对']
    rows=d['逐柱']
    missing=ctx['缺明干']
    tops={p:r['明干'] for p,r in rows.items() if p!='日柱'}
    def select(roles):
        return [p for p,v in tops.items() if v['十神'] in roles]
    def links(p):
        return [x for x in ctx['五合'] if p in x['两端']]
    def hidden(roles):
        return [(p,h['天干']) for p,r in rows.items() for h in r['藏干'] if h['十神'] in roles]
    def name(p):
        return p+tops[p]['天干']
    paths=[]
    combos=[]
    warnings=[]
    for h in rows.get('月柱',{}).get('藏干',[]):
        role=h['十神']
        stem=h['天干']
        base=[p for p,t in tops.items() if t['天干']==stem]
        for title,targets,issues,answers,require in [(*rule,()) for rule in RULES]+list(EXTRA):
            if role not in targets or (require and not select(require)):
                continue
            for problem in select(issues):
                responses=[]
                for p in select(answers):
                    roots=[q for q,a in hidden(answers) if a==tops[p]['天干']]
                    clashes=[q for q in roots if any(x['类别']=='六冲' and q in x['位置']
                                                     for x in d['地支复核']['关系'])]
                    i,j=sorted((SLOTS.index(problem),SLOTS.index(p)))
                    mid=SLOTS[i+1:j]
                    responses.append(dict(柱位=p,位置=name(p),十神=tops[p]['十神'],对待查干=relation(tops[p]['天干'],tops[problem]['天干']),
                        间隔=list(mid),缺位=[q for q in mid if q in missing],
                        夹在月透与待查干之间=[b for b in base if (SLOTS.index(b)-SLOTS.index(p))*(SLOTS.index(problem)-SLOTS.index(p))<0],
                        同字藏位=roots,涉冲藏位=clashes,五合编号=[x['编号'] for x in links(p)]))
                paths.append(dict(月藏=stem,十神=role,同字明透=base,规则=title,待查位=problem,待查=name(problem),
                    待查涉合=[x['编号'] for x in links(problem)],附加条件=select(require),
                    明干=responses,藏位=[q+a for q,a in hidden(answers)],救应成立=None))
        for title,targets,issues,require in COMBOS:
            if role not in targets or (require and not select(require)):
                continue
            for p in select(issues):
                for x in links(p):
                    combos.append(dict(月藏=stem,规则=title,对象=name(p),编号=x['编号'],本身合=x['含日干'],
                        相邻=x['相邻'],共用=x['共用柱位的其他编号'],附加条件=select(require),合去=None))
        for title,targets,needs in CAUTIONS:
            if role in targets:
                for sites in product(*(select(group) for group in needs)):
                    warnings.append(dict(月藏=stem,条件=title,位置=[name(p) for p in sites]))
        for p in (base if role=='正官' else select(WEALTH) if role=='伤官' else []):
            if links(p):
                warnings.append(dict(月藏=stem,条件='官透又涉合' if role=='正官' else '伤官生财而财涉合',
                                     位置=[name(p)],五合编号=[x['编号'] for x in links(p)]))
    def mark(items):
        return '、'.join(dict.fromkeys(items)) or ('缺干待核' if missing else '未见')
    all_visible=[(r['月藏']+r['规则']+r['待查'],a) for r in paths for a in r['明干']]
    flags=dict(救应明干位置=mark(k+'见'+a['位置'] for k,a in all_visible),
               救应仅藏=mark(r['月藏']+r['规则'] for r in paths if r['藏位'] and not r['明干']),
               救应涉合=mark(a['位置'] for _,a in all_visible if a['五合编号']),
               救应同字藏位涉冲=mark(a['位置'] for _,a in all_visible if a['涉冲藏位']),
               合去待查=mark(x['规则']+x['对象']+('本身合' if x['本身合'] else '另干合') for x in combos),
               带忌对照=mark(x['月藏']+x['条件'] for x in warnings))
    return dict(核查项=flags,逐对=paths,合去待查=combos,带忌=warnings,缺干=missing,格局成败=None)


def render(v):
    lines=[]
    for r in v['逐对']:
        lead='若取月藏'+r['月藏']+r['十神']+'，'+r['规则']+'，待查'+r['待查']+'。'
        if not r['明干']:
            detail='仅在已知支中见'+'、'.join(r['藏位'])+'，不计明透。' if r['藏位'] else '已知明藏均未见所查救应。'
            lines.append(lead+detail+('缺干待核。' if v['缺干'] else ''))
        for a in r['明干']:
            s=a['位置']+a['十神']+'与待查干'+('相邻' if not a['间隔'] else '隔'+'、'.join(a['间隔']))+'。'
            if a['夹在月透与待查干之间']:
                s+='位于月藏透出位与待查干之间。'
            s+=('同字藏于'+'、'.join(a['同字藏位']) if a['同字藏位'] else '已知支未见同字')+'。'
            if a['涉冲藏位']:
                s+='其中'+'、'.join(a['涉冲藏位'])+'涉冲，不删根。'
            if a['五合编号']:
                s+='救应干另涉五合第'+'、'.join(map(str,a['五合编号']))+'组。'
            lines.append(lead+s)
    for x in v['合去待查']:
        lines.append('月藏'+x['月藏']+'，'+x['规则']+'，'+x['对象']+'涉第'+str(x['编号'])+'组，'+
                     ('日干本身参与，不作合去证据。' if x['本身合'] else '另干配对，未确认合去。'))
    for x in v['带忌']:
        lines.append('带忌反查　月藏'+x['月藏']+'，'+x['条件']+'，见于'+'、'.join(x['位置'])+'。')
    if lines:
        lines.append('仅列月藏假设下的局部条件，未判救应成立或格局成败。')
    return lines
