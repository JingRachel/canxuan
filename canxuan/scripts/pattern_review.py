"""Conditional checks of selected textual examples, not final pattern assignments."""
from stem_context import pair_text,multi_text

WEALTH=('正财','偏财')
SEAL=('正印','偏印')
# A tuple of roles means alternatives. Absence in visible stems does not exclude hidden roles.
RULES=(
    ('官遇伤查印',('正官',),('伤官',),SEAL),
    ('财遇劫查食',WEALTH,('劫财',),('食神',)),
    ('财遇劫查官',WEALTH,('劫财',),('正官',)),
    ('印遇财查劫',SEAL,WEALTH,('劫财',)),
    ('食遇枭查财',('食神',),('偏印',),WEALTH),
    ('财遇杀查食',WEALTH,('七杀',),('食神',)),
)


# Visible co-occurrences only. The third column is a countercheck, never a veto.
REVIEW={
    '正官':(WEALTH+SEAL,('伤官','七杀'),'财印位置、官杀取舍及刑冲破害'),
    '正财':(('正官','食神'),('比肩','劫财','七杀'),'财与日主强弱、比劫及制化'),
    '偏财':(('正官','食神'),('比肩','劫财','七杀'),'财与日主强弱、比劫及制化'),
    '正印':(('正官',),WEALTH,'印的轻重及财印位置'),
    '偏印':(('正官',),WEALTH,'偏正印取法、印的轻重及财印位置'),
    '食神':(WEALTH,('偏印','七杀'),'护食与制杀是否可兼顾'),
    '七杀':(('食神',),WEALTH,'日主强弱及食神是否有力'),
    '伤官':(WEALTH+SEAL,('正官','七杀'),'金水例外、印根及财印是否互碍'),
}


def pathways(data):
    info=data['明藏定位']['月令资料']
    if not info:
        return []
    rows=[]
    for item in info['月支所藏']:
        role=item['相对日主']
        if role not in REVIEW:
            continue
        positive,negative,check=REVIEW[role]
        def find(roles):
            return [dict(柱位=p,干=r['明干']['天干'],十神=r['明干']['十神'])
                    for p,r in data['逐柱'].items() if p!='日柱' and r['明干']['十神'] in roles]
        left,right=find(positive),find(negative)
        if left or right:
            rows.append(dict(月藏=item['藏干'],十神=role,相配线索=left,反查线索=right,
                             两类并见=bool(left and right),另核=check))
    return rows


def inspect(data,context):
    info=data['明藏定位']['月令资料']
    if not info:
        return []
    visible=[]
    for pos,r in data['逐柱'].items():
        if pos=='日柱':
            continue
        top=r['明干']
        links=[x['编号'] for x in context['五合'] if pos in x['两端']]
        visible.append(dict(柱位=pos,干=top['天干'],十神=top['十神'],五合编号=links))
    def select(roles):
        return [x for x in visible if x['十神'] in roles]
    rows=[]
    for source in info['月支所藏']:
        name=source['相对日主']
        for title,targets,problems,remedies in RULES:
            if name not in targets:
                continue
            issues=select(problems)
            responses=select(remedies)
            if not issues:
                continue
            base=[x for x in visible if x['柱位'] in source['年月时同字位置']]
            review=[x['柱位'] for x in base+issues+responses if x['五合编号']]
            hidden=[dict(柱位=pos,支=r['地支'],干=h['天干'],十神=h['十神'])
                    for pos,r in data['逐柱'].items() for h in r['藏干'] if h['十神'] in remedies]
            rows.append(dict(假设月藏=source['藏干'],假设十神=name,规则=title,月藏明透=base,
                             待查明干=issues,拟查救应=list(remedies),救应明干=responses,
                             同类藏干另列=hidden,涉合位置=review,其余明干齐全=not context['缺明干'],
                             救应成立=None,格局成败=None))
    return rows


def evidence(items):
    return '、'.join(x['柱位']+x['干']+'（'+x['十神']+'）' for x in items) or '已知明干未见'


def rule_text(row):
    head=row['假设月藏']+'（'+row['假设十神']+'）'+('透于'+'、'.join(x['柱位'] for x in row['月藏明透']) if row['月藏明透'] else '未见明透')
    hidden='、'.join(x['柱位']+x['支']+'藏'+x['干'] for x in row['同类藏干另列'])
    return head+'，'+row['规则']+'，见'+evidence(row['待查明干'])+'，救应线索为'+evidence(row['救应明干'])+(
           '，另核五合位置'+'、'.join(row['涉合位置']) if row['涉合位置'] else '')+('，藏干另见'+hidden+'（不计明透）' if hidden else '')


def path_text(r):
    return (r['月藏']+'（'+r['十神']+'）若作取格起点，相配线索为'+evidence(r['相配线索'])+
            '，反查线索为'+evidence(r['反查线索'])+'。另核'+r['另核']+'。')


def summary(ctx,rules,paths):
    prefix='缺'+'、'.join(ctx['缺明干'])+'，' if ctx['缺明干'] else ''
    return dict(取格条件=prefix+(' '.join(path_text(x) for x in paths).rstrip('。') or '所查条件未触发'),
                明干五合='；'.join(pair_text(x) for x in ctx['五合']) or '已知明干未见',
                多透关系='；'.join(multi_text(x) for x in ctx['多透关系']) or '已知明干未见',
                救应线索=prefix+('；'.join(rule_text(x) for x in rules) or '所查条件未触发'))


def render(ctx,rules,paths):
    if not (ctx['五合'] or ctx['多透关系'] or rules or paths):
        return []
    lines=['### 透干、五合与救应核查','']
    if ctx['日干单独提供']:
        lines+=['单给日干只用于定位日干，日支仍未知。','']
    if ctx['缺明干']:
        lines+=['缺少以下柱位的明干，未见项暂不能排除。'+'、'.join(ctx['缺明干']),'']
    for x in ctx['五合']:
        lines.append('- 第'+str(x['编号'])+'组　'+pair_text(x))
    for x in ctx['月令透干逐位']:
        if any(y['五合编号'] for y in x['逐位']):
            labels=[y['柱位']+('涉及第'+'、'.join(map(str,y['五合编号']))+'组' if y['五合编号'] else '未涉及') for y in x['逐位']]
            lines.append('- 月藏'+x['干']+'透出　'+'，'.join(labels))
    for x in ctx['多透关系']:
        lines.append('- '+multi_text(x)+'，位置为'+'、'.join(a+'与'+b for a,b in x['位置配对']))
    if paths:
        lines+=['','月藏逐项假设，列出年、月、时干的配合与反例。','']
        lines+=['- '+path_text(x) for x in paths]
    if rules:
        lines+=['','逐一假设按下列月藏取格。只核对年、月、时明干，未透的月藏也单独注明。','']
        lines+=['- '+rule_text(x) for x in rules]
    return lines+['','五合仅列字面配对，不删除原字。救应线索仍需核定取格、力量和位置，不能直接判成败。','']
