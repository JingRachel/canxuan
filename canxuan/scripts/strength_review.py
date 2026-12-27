"""Candidate-local tests of explicit predicates. No aggregation into strength."""

import month_origins
import compatibility
import pattern_premises
import source_premises
import root_depth
import root_interactions
import control_paths
import sequence_review
import remedy_conditions
import balance_review
import strength_links
import depth_alignment
import usage_paths
import store_review
import stem_review
import peer_month
import rescue_review
import pattern_conditions

HELP=('比肩','劫财','正印','偏印')
CHECK=('正官','七杀')
FIELDS=('日主','四时时态','同字根','同五行根','印比透出','克泄耗透出','印比有同字藏干','官杀有同字藏干','根位遇六冲')+root_depth.FIELDS+store_review.FIELDS+stem_review.FIELDS+peer_month.FIELDS+rescue_review.FIELDS+pattern_conditions.FIELDS+balance_review.FIELDS+usage_paths.FIELDS+root_interactions.FIELDS+control_paths.FIELDS+sequence_review.FIELDS+remedy_conditions.FIELDS+month_origins.FIELDS+compatibility.FIELDS+pattern_premises.FIELDS+source_premises.FIELDS


def state(found,missing):
    return '已见' if found else ('缺柱待核' if missing else '未见')


def wood_example(d):
    """Check literal components of two examples, not their sufficiency."""
    rows=d['逐柱']
    if d['日主']['五行']!='木' or '月柱' not in rows:
        return None
    month=rows['月柱']['地支']
    if month in '寅卯':
        name,stems,branches='春木遇金','庚辛','酉丑'
    elif month in '申酉':
        name,stems,branches='秋木有助','甲乙','寅卯'
    else:
        return None
    items=[]
    for label,chars,index in [('明干',stems,0),('地支',branches,1)]:
        for char in chars:
            sites=[pos for pos,r in rows.items() if (index or pos!='日柱') and r['干支'][index]==char]
            pending=[p for p in d['未提供'] if index or p!='日柱']
            items.append(dict(层次=label,字=char,位置=sites,状态=state(sites,pending)))
    # A missing slot cannot show two different stems or two different branches.
    gaps={layer:[r['字'] for r in items if r['层次']==layer and not r['位置']] for layer in ('明干','地支')}
    room={'明干':sum(p!='日柱' for p in d['未提供']),'地支':len(d['未提供'])}
    if not any(gaps.values()):
        status='列举字齐见'
    elif any(len(gaps[k])>room[k] for k in gaps):
        status='柱位不足以补齐'
    else:
        status='缺柱待核'
    return dict(论例=name,逐字=items,尚缺=gaps,状态=status)


def inspect(d):
    rows=d['逐柱']
    missing=d['未提供']
    missing_top=[p for p in missing if p!='日柱']
    roots=d['根助对照']['逐支依据']
    links=d['地支复核']['关系']
    visible=[]
    hidden=[]
    for pos,row in rows.items():
        for h in row['藏干']:
            hidden.append(dict(位置=pos+row['地支']+'藏'+h['天干'],柱位=pos,干=h['天干'],
                               五行=h['五行'],十神=h['十神']))
    for pos,row in rows.items():
        if pos=='日柱':
            continue
        top=row['明干']
        exact=[x['位置'] for x in hidden if x['干']==top['天干']]
        partial=[x['位置'] for x in hidden if x['干']!=top['天干'] and x['五行']==top['五行']]
        visible.append(dict(位置=pos+'明'+top['天干'],十神=top['十神'],同字藏位=exact,
                            同字状态=state(exact,missing),同五行异字藏位=partial,
                            五合位置=[m['位置'] for m in d['明字组合'] if m['类型']=='天干五合' and pos in m['位置']]))
    aids=[x for x in visible if x['十神'] in HELP]
    limits=[x for x in visible if x['十神'] not in HELP]
    def backed(group):
        return [v['位置'] for v in group if v['同字藏位']]
    officers=[v for v in limits if v['十神'] in CHECK]
    exact=[x['柱位'] for x in roots if x['同字']]
    broad=list(dict.fromkeys(x['柱位'] for x in roots))
    ties=[dict(类别=v['类别'],位置=v['位置']) for v in links if set(broad).intersection(v['位置'])]
    clashes=[v for v in ties if v['类别']=='六冲']
    land=dict(同字根=state(exact,missing),同五行根=state(broad,missing),
              同字位置=exact,同五行位置=broad,根位关系=ties,
              仅异字见根=not exact and bool(broad) if exact or not missing else None)
    force=dict(印比透出=state(aids,missing_top),克泄耗透出=state(limits,missing_top),
               印比有同字藏干=state(backed(aids),missing),官杀有同字藏干=state(backed(officers),missing),
               印比明干有同字藏位=backed(aids),官杀明干有同字藏位=backed(officers),
               明干逐位=visible,缺明干=missing_top,两类明干并见=bool(aids and limits) if (aids and limits) or not missing_top else None)
    conditions=[]
    for item in d['时令对照']['条件']:
        phase=item['日主五行状态']
        season='同令' if phase=='旺' else ('受令气所生' if phase=='相' else '非旺相')
        reasons=[]
        if phase in ('旺','相'):
            if limits:
                reasons.append('明见克泄耗')
            if backed(officers):
                reasons.append('官杀透出且另有同字藏位')
            if not broad and not missing:
                reasons.append('全盘藏干未见日主同五行')
            claim='仅据旺相断强'
        else:
            if exact:
                reasons.append('日干有同字根')
            elif broad:
                reasons.append('同五行异字可作宽口径根')
            if aids:
                reasons.append('明见印比')
            if backed(aids):
                reasons.append('印比明干另有同字藏位')
            claim='仅据非旺相断弱'
        conditions.append(dict(前提=item['前提'],时态=phase,关系=season,
                               仅旺列入=phase=='旺',旺相均列入=phase in ('旺','相'),
                               待反查命题=claim,反查依据=reasons,
                               状态='有反向线索' if reasons else ('缺柱待核' if missing else '本项未见反向线索')))
    facts=dict(日主=d['日主']['天干'],四时时态=conditions[0]['时态'] if conditions else '缺月柱',
               同字根=land['同字根'],同五行根=land['同五行根'],
               根位遇六冲=state(clashes,missing))
    facts.update({k:force[k] for k in FIELDS if k in force})
    depth=root_depth.inspect(d)
    facts.update(depth['核查项'])
    store=store_review.query(d)
    facts.update(store['核查项'])
    stems=stem_review.inspect(d)
    facts.update(stems["核查项"])
    peer=peer_month.inspect(d)
    rescue=rescue_review.inspect(d)
    facts.update(peer['核查项'])
    facts.update(rescue['核查项'])
    conditions_view=pattern_conditions.inspect(d)
    facts.update(conditions_view['核查项'])
    balance=balance_review.inspect(d)
    use=usage_paths.inspect(d,balance)
    facts.update(balance['核查项'])
    facts.update(use['核查项'])
    roots=root_interactions.inspect(d)
    controls=control_paths.inspect(d,balance)
    facts.update(roots['核查项'])
    facts.update(controls['核查项'])
    seq=sequence_review.inspect(d,rescue,controls,roots)
    facts.update(seq["核查项"])
    needed=remedy_conditions.inspect(d,rescue,seq)
    facts.update(needed["核查项"])
    origins=month_origins.inspect(d,conditions_view,needed)
    facts.update(origins["核查项"])
    compat=compatibility.inspect(d,conditions_view,needed,controls)
    facts.update(compat["核查项"])
    premises=pattern_premises.inspect(d,conditions_view,roots,controls,compat)
    facts.update(premises["核查项"])
    source=source_premises.inspect(d,premises)
    facts.update(source["核查项"])
    return dict(同向与根气=depth_alignment.inspect(depth,balance,controls),旺衰与格局取用=strength_links.inspect(balance,use,premises),印杀分章=source,格局前提=premises,相容复核=compat,月令起点复核=origins,救应前提=needed,先后复核=seq,根位刑冲=roots,明干制化=controls,旺衰对读=balance,取用分支=use,格局条件=conditions_view,禄劫刃=peer,救应对读=rescue,五合对读=stems,墓库刑冲=store,根气对照=depth,论例核对=wood_example(d),得令条件=conditions,得地线索=land,得势线索=force,核查项=facts,
                缺柱=missing,输入待核=d['待核'],全局强弱=None)


def contrast(views,ids):
    if not views:
        return None
    if len(views)!=len(ids) or len(set(ids))!=len(ids):
        raise ValueError()
    same,changed={},{}
    for k in FIELDS:
        groups={}
        for name,v in zip(ids,views):
            groups.setdefault(v['核查项'][k],[]).append(name)
        if len(groups)==1:
            same[k]=next(iter(groups))
        else:
            changed[k]=groups
    return dict(共同=same,变化=changed,同向方法=depth_alignment.contrast(views,ids))


def explain(v):
    lines=[]
    for x in v['得令条件']:
        rule='仅旺与旺相两法均列入' if x['仅旺列入'] else (
              '仅旺相并看时列入' if x['旺相均列入'] else '两种口径均未列入')
        reason='、'.join(x['反查依据']) or x['状态']
        lines.append(f"得令　{x['前提']}，日主为{x['时态']}，{rule}。反查“{x['待反查命题']}”时，{reason}。")
    if not v['得令条件']:
        lines.append('得令　缺月柱，暂不判断。')
    land=v['得地线索']
    line='得地　同字根'+land['同字根']+'，同五行根'+land['同五行根']+'。'
    if land['仅异字见根']:
        line+='只有放宽到同五行才见根。'
    if land['根位关系']:
        line+='根位另见'+'、'.join(dict.fromkeys(x['类别'] for x in land['根位关系']))+'，保留原根。'
    lines.append(line)
    lines.extend(balance_review.render(v['旺衰对读']))
    lines.extend(depth_alignment.describe(v['同向与根气']))
    lines.extend(strength_links.describe(v['旺衰与格局取用']))
    lines.extend(root_interactions.describe(v['根位刑冲']))
    lines.extend(source_premises.describe(v["印杀分章"]))
    lines.extend(pattern_premises.describe(v["格局前提"]))
    lines.extend(compatibility.describe(v["相容复核"]))
    lines.extend(month_origins.describe(v["月令起点复核"]))
    lines.extend(remedy_conditions.describe(v["救应前提"]))
    lines.extend(sequence_review.describe(v['先后复核']))
    lines.extend(control_paths.describe(v['明干制化']))
    lines.extend(usage_paths.render(v['取用分支']))
    lines.extend(root_depth.render(v['根气对照']))
    lines.extend(store_review.render(v['墓库刑冲']))
    lines.extend(stem_review.render(v["五合对读"]))
    lines.extend(peer_month.render(v['禄劫刃']))
    lines.extend(pattern_conditions.render(v['格局条件']))
    lines.extend(rescue_review.render(v['救应对读']))
    force=v['得势线索']
    proof=[x['位置']+'见于'+'、'.join(x['同字藏位']) for x in force['明干逐位'] if x['同字藏位']]
    line='得势　印比明干'+force['印比透出']+'，克泄耗明干'+force['克泄耗透出']+'。'
    if proof:
        line+='同字核对　'+'；'.join(proof)+'。'
    lines.append(line)
    example=v['论例核对']
    if example:
        parts=[x['层次']+x['字']+'在'+'、'.join(x['位置']) for x in example['逐字'] if x['位置']]
        gaps=[k+''.join(chars) for k,chars in example['尚缺'].items() if chars]
        lines.append('《子平真诠》'+example['论例']+'逐字对照　'+example['状态']+'。'+
                     ('、'.join(parts)+'。' if parts else '')+('尚缺'+'、'.join(gaps)+'。' if gaps else '')+
                     '仅核字位，未据此判强弱。')
    return lines


def differences(compare,hours=False):
    if not compare:
        return []
    head='固定年月日后的补时对照' if hours else '候选盘之间的差异'
    if not compare['变化']:
        return [head+'中，所查条件标签一致，具体位置仍需逐盘核对。']
    result=[head+'（只列改变的条件，次数不代表概率）']
    for key,groups in compare['变化'].items():
        items=[label+'〔'+('' if hours else '盘')+'、'.join(map(str,ids))+'〕' for label,ids in groups.items()]
        result.append('- '+key+'　'+' / '.join(items))
    return result
