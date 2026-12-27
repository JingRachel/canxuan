"""Verify directional predicates for each proposed remedy, never a strength verdict."""
from stem_context import relation,SLOTS

# M month hypothesis, P problem, R response, F visible food god.
RULES={
 '官遇伤查印':('护官','P克M R克P M生R','印能否制伤，官是否另受损'),
 '财遇劫查食':('转生财','P克M P生R R生M','食神能否转生财，是否受枭制'),
 '财遇劫查官':('制劫','P克M M生R R克P','官能否制劫，是否另见伤官'),
 '财遇杀查食':('制杀生财','M生P R克P R生M','食神制杀与生财能否兼顾'),
 '印遇财查劫':('护印','P克M R克P M生R','劫能否制财，印是否需要保护'),
 '食遇枭查财':('护食','P克M M生R R克P','财能否制枭，另核杀是否明透'),
 '食遇枭查杀':('弃食就杀','P克M M克R R生P','是否可以弃食，杀印关系能否另立'),
 '杀逢食制又见印查财':('去印存食','F克M P克F R克P R生M','财制印时也生杀，食能否继续制杀')}
FIELDS=('救应明干条件齐见','救应仅藏待核','救应明干尚缺','救应缺位待核','护食另见杀','弃食与护食并见','救应第三干制约','同一待查位多条救应')


def inspect(d,rescue,seq):
    rows=d['逐柱']
    tops={p:r['明干']['天干'] for p,r in rows.items() if p!='日柱'}
    roles={p:rows[p]['明干']['十神'] for p in tops}
    missing=rescue['缺干']
    month=rows.get('月柱',{})
    traces=[]
    for hidden in month.get('藏干',[]):
        if hidden['十神']!='七杀':
            continue
        for p in tops:
            if roles[p] not in ('正印','偏印'):
                continue
            if '食神' not in roles.values():
                traces.append(dict(月藏=hidden['天干'],印位=p,原因='缺干待核' if missing else '未见食神明透',
                    食神藏位=[q for q,r in rows.items() if any(h['十神']=='食神' for h in r['藏干'])]))
    paths=[]
    for i,r in enumerate(rescue['逐对'],1):
        rule=r['规则']
        goal,formula,pending=RULES[rule]
        issue=r['待查位']
        killers=[p for p in tops if roles[p]=='七杀']
        for a in r['明干'] or [None]:
            response=a['柱位'] if a else None
            ref=None
            if a:
                ref,=[x for x in seq['逐条救应'] if x['原路径号']==i and x['救应位']==response]
            for food in r['附加条件'] or [None]:
                letters={'M':r['月藏'],'P':tops[issue],'R':tops.get(response),'F':tops.get(food)}
                checks=[]
                for left,kind,right in formula.split():
                    u,v=letters[left],letters[right]
                    actual=relation(u,v) if u and v else None
                    checks.append(dict(要求=left+kind+right,起干=u,止干=v,实际=actual,
                                       相符=None if actual is None else actual==kind))
                state=('关系不符' if any(x['相符'] is False for x in checks) else
                       '明干条件齐见' if response else '缺干待核' if missing else
                       '仅见藏位' if r['藏位'] else '未见所查明干')
                reverse=[]
                if ref:
                    if ref['另受克']:
                        reverse.append('另受'+'、'.join(ref['另受克'])+'克')
                    if ref['互合号']:
                        reverse.append('与待查干五合')
                    if ref['另合号']:
                        reverse.append('另有五合')
                    if ref['同字根'] and not ref['未涉刑冲同字根']:
                        reverse.append('所见同字根均涉刑冲')
                if rule=='食遇枭查财' and response:
                    reverse.append('亦见杀透，不满足徐注此例的无杀透条件' if killers else
                                   '缺干，未能排除杀透' if missing else '未见杀透，符合徐注此例的单项条件')
                if rule=='杀逢食制又见印查财' and response:
                    reverse.append('财亦生杀')
                paths.append(dict(编号=len(paths)+1,原路径号=i,明干路径号=ref['明干路径号'] if ref else None,
                    月藏=r['月藏'],同字明透=r['同字明透'],规则=rule,方向=goal,待查位=issue,
                    救应位=response,食神位=food,字表=letters,逐项=checks,状态=state,另见藏位=r['藏位'],
                    杀透明位=killers,第三干制约=ref['另受克'] if ref else [],反查=reverse,
                    待核=pending,救应成立=None))
    groups={}
    for x in paths:
        if x['救应位']:
            groups.setdefault((x['月藏'],x['待查位']),[]).append(x)
    multiple=[]
    for (m,p),items in groups.items():
        if len(items)<2:
            continue
        types={x['规则'] for x in items}
        multiple.append(dict(月藏=m,待查位=p,编号=[x['编号'] for x in items],
                         取向不同={'食遇枭查财','食遇枭查杀'}<=types))
    def mark(cond):
        return '已见' if cond else '缺月柱' if '月柱' not in rows else '缺干待核' if missing else '未见'
    flags=[any(x['状态']==k for x in paths) for k in ('明干条件齐见','仅见藏位','未见所查明干','缺干待核')]
    flags.extend([any(x['规则']=='食遇枭查财' and x['救应位'] and x['杀透明位'] for x in paths),
                  any(g['取向不同'] for g in multiple),any(x['第三干制约'] for x in paths),multiple])
    return dict(分支=paths,同位多路=multiple,食制前提未齐=traces,缺明干=missing,缺柱=d['未提供'],
                核查项=dict(zip(FIELDS,map(mark,flags))),格局成败=None)


def describe(v,short=False):
    lines=[]
    for g in v['同位多路']:
        if g['取向不同']:
            lines.append('月藏'+g['月藏']+'遇'+g['待查位']+'枭，财与杀均透。护食、弃食两路分查，不能合并。')
    if short:
        return lines
    for t in v['食制前提未齐']:
        lines.append('月藏'+t['月藏']+'七杀，见'+t['印位']+'印。'+t['原因']+'，暂不进入去印存食分支。')
    for x in v['分支']:
        if not x['救应位']:
            continue
        terms='、'.join(y['起干']+y['实际']+y['止干'] for y in x['逐项'])
        notes='。'+'，'.join(x['反查']) if x['反查'] else ''
        lines.append('月藏'+x['月藏']+'，'+x['待查位']+'对'+x['救应位']+'查'+x['方向']+'。'+terms+notes+'。仍须核对'+x['待核']+'。')
    return lines
