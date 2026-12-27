"""Keep chart-local references local. Compare only named, fully positioned paths."""
from itertools import product

HYP=('若身强','若身弱')
SCOPES=('基本','扩展')


def context(view):
    return (view['格局前提']['逐项'],view['相容复核']['逐组'],
            view['救应前提']['分支'],view['旺衰与格局取用']['明干'],
            next((x['地支'] for x in view['根气对照']['逐位'] if x['柱位']=='月柱'),None),
            view['根位刑冲']['逐干'],{x['柱位']:x['地支'] for x in view['根气对照']['逐位']},view['相容复核'])


def evidence(raw,branches,stems,roots,remedy):
    """Use slot and character labels. Relation numbers only have local meaning."""
    out=dict(原位根=[],入选根=[],刑冲=[],第三干制约=[],克者再受克=[])
    for slot,selected in roots.items():
        for r in raw[slot]['逐根']:
            pos=r['根位']
            label=slot+'→'+pos+branches[pos]+'藏'+r['藏字']+r['口径']
            out['原位根'].append(label)
            if pos in selected:
                out['入选根'].append(label)
            for path in r['刑冲路径']:
                peers='、'.join(q+branches[q] for q in sorted(path['对端合会']))
                out['刑冲'].append(label+'·'+path['类别']+'·'+path['角色']+'·'+peers)
    for q in remedy['第三干制约']:
        name=stems[q]['位置']
        out['第三干制约'].append(name)
        for k in stems[q]['另受克']:
            out['克者再受克'].append(stems[k]['位置']+'克'+name)
    return {k:sorted(v) for k,v in out.items()}


def compare_evidence(refs):
    first=refs[0]['依据']
    return [k for k in first if any(r['依据'][k]!=first[k] for r in refs[1:])]


def trace(ctx,path,mode,sites):
    premises,groups,remedies,stems,month,raw,branches,compat=ctx
    entry=premises[path['前提号']-1]
    assert entry['配合位']==path['配合位'] and entry['月藏']==path['月藏']
    need='同五行' if '同五行' in mode else '同字'
    options=[(i,c) for i,c in enumerate(entry['条件分路'],1) if c['根位口径'] in ('不限根位',need)]
    missing=bool(entry['所需根'] and entry['配合位'][0] in sites['缺根位'])
    def reasons(c,hyp):
        out=[] if c[hyp]=='仍待核实' else [c[hyp]]
        if c['根位检查']=='未见' and '该口径未见所需根' not in out:
            out.append('该口径未见所需根')
        if missing and c['根位检查']=='已见':
            out.append('本行筛根后未见所需根')
        return out
    conditions=[dict(条件号=n,需身=c['需身'],根位口径=c['根位口径'],
                    假设阻因={hyp:reasons(c,hyp) for hyp in HYP},待核=c['待核']) for n,c in options]
    rows=[]
    for gid in entry['同组编号']:
        group=groups[gid-1]
        assert group['配合号']==entry['配合号'] and group['配合位']==entry['配合位']
        remedy=remedies[group['救应编号']-1]
        assert remedy['月藏']==entry['月藏']==group['月藏'] and remedy['规则']==group['救应']
        involved=list(dict.fromkeys(entry['配合位']+[group[k] for k in ('待查位','救应位','食神位') if group[k]]))
        roots={p:stems[p]['各法根位'][mode] for p in involved}
        assignments=[a for a in product(*roots.values()) if len(set(a))==len(a)]
        identity=dict(日干=entry['字表']['D'],月支=month,月藏=entry['月藏'],配合=entry['配合'],
                      配合位=entry['配合位'],救应=group['救应'],待查位=group['待查位'],
                      救应位=group['救应位'],食神位=group['食神位'],
                      涉及明干={q:stems[q]['位置'][-1] for q in involved})
        limits={r['条件'] for r in group['限制']}
        money=compat['财位']
        guard=compat['官月支']
        details=dict(查无财='无财' in limits,查月支='月支未涉刑冲害，扩展另查破' in limits,
                     明财=[stems[q]['位置'] for q in money['明位']],藏财=money['藏位'],
                     透杀=[stems[q]['位置'] for q in remedy['杀透明位']],
                     月支刑冲害=[r['类别']+'·'+''.join(q+b for q,b in sorted(r['位置'].items())) for r in guard['刑冲害']],
                     月支破号=guard['破参照'],取向反查=group['取向反查'])
        basis=evidence(raw,branches,stems,roots,remedy)
        for n,c in options:
            routes={}
            for hyp in HYP:
                for scope in SCOPES:
                    blocked=reasons(c,hyp)
                    if group[scope]=='所查前提冲突':
                        blocked+=group['取向反查']+[x['条件']+'不符' for x in group['限制'] if x[scope]=='不符']
                    if group[scope]=='缺柱待核':
                        blocked.append('缺柱待核')
                    routes.setdefault(hyp,{})[scope]=dict(保留待核=not blocked,阻因=list(dict.fromkeys(blocked)))
            rows.append(dict(组号=gid,救应号=group['救应编号'],条件号=n,需身=c['需身'],
                  原根法=c['根位口径'],原根位=c['根位检查'],所需根=entry['所需根'],
                  识别依据=identity,方向=remedy['方向'],共用位=group['共用位'],逐位根=roots,依据=basis,限制依据=details,
                  可分支=bool(assignments),可避开月支=any('月柱' not in z for z in assignments),
                  分路=routes,仍待核=[c['待核'],remedy['待核']],救应成立=None))
    return dict(配合=entry['配合'],配合位=entry['配合位'],适用条件号=[n for n,c in options],
                所需根=entry['所需根'],所需根缺失=missing,逐条件=conditions,逐组=rows,成格=None)


def witnesses(item):
    for x in item['逐行']:
        for t in x['配合追溯']:
            for g in t['救应复核']['逐组']:
                yield x,t,g


def signature(x,t,g):
    z=g['识别依据']
    return (x['筛法'],x['根法'],x['同向'],tuple(t['同向位']),z['日干'],z['月支'],z['月藏'],
            z['配合'],tuple(z['配合位']),z['救应'],z['待查位'],z['救应位'],z['食神位'],
            tuple(sorted(z['涉及明干'].items())),g['需身'],g['原根法'])


def summarize(records):
    results={}
    for hyp,scope in product(HYP,SCOPES):
        groups={}
        hits=[]
        for seg,item in records:
            any_hit=False
            for x,t,g in witnesses(item):
                route=g['分路'][hyp][scope]
                any_hit |= route['保留待核']
                key=signature(x,t,g)
                record=groups.setdefault(key,dict(筛法=x['筛法'],根法=x['根法'],同向=x['同向'],
                       同向位=t['同向位'],识别依据=g['识别依据'],需身=g['需身'],原根法=g['原根法'],引用=[],核查=[]))
                ref=dict(段号=seg,盘号=item['盘号'],原行=x['原行'],前提号=t['前提号'],
                         组号=g['组号'],条件号=g['条件号'],救应号=g['救应号'])
                if route['保留待核']:
                    record['引用'].append(dict(ref,依据=g['依据']))
                record['核查'].append(dict(ref,状态='保留' if route['保留待核'] else '受阻',
                                         阻因=route['阻因'],限制依据=g['限制依据']))
            if any_hit:
                hits.append([seg,item['盘号']])
        common=[z for z in groups.values() if len({(a['段号'],a['盘号']) for a in z['引用']})==len(records)]
        changes=[]
        if len(records)>1:
            for row in groups.values():
                by_id={(r['段号'],r['盘号']):r for r in row['核查']}
                if not any(r['阻因'] for r in by_id.values()):
                    continue
                trail=[by_id.get((n,v['盘号']),dict(段号=n,盘号=v['盘号'],状态='未联入',阻因=None)) for n,v in records]
                known=[r for r in trail if r['阻因'] is not None]
                if len(known)<2 or all(r['阻因']==known[0]['阻因'] for r in known):
                    continue
                sets=[set(r['阻因']) for r in known]
                changes.append(dict({k:v for k,v in row.items() if k not in ('引用','核查')},
                           逐段盘=trail,全程联入=len(known)==len(trail),保留与受阻并见=any(not r for r in sets),
                           已联入共同阻因=sorted(set.intersection(*sets)),变动阻因=sorted(set.union(*sets)-set.intersection(*sets))))
        for row in common:
            del row['核查']
            row['依据差异']=compare_evidence(row['引用'])
        results.setdefault(hyp,{})[scope]=dict(有待核组的段盘=hits,各自均见=bool(records) and len(hits)==len(records),
                                          共同待核组=common,阻因变化组=changes)
    return results


def describe(info):
    if not info:
        return []
    lines=[]
    for name,policy in info['按法汇总'].items():
        summary=policy['全段救应']
        if not summary:
            continue
        for hyp in HYP:
            z=summary[hyp]['扩展']
            title=name+'、'+hyp
            if z['阻因变化组']:
                change=max(z['阻因变化组'],key=lambda r:(r['保留与受阻并见'],r['全程联入']))
                path=change['逐段盘']
                first=next(r for r in path if r['阻因'] is not None)
                other=next(r for r in path if r['阻因'] is not None and r['阻因']!=first['阻因'])
                def status(r):
                    return f"第{r['段号']}段盘{r['盘号']}"+('因'+'、'.join(r['阻因'])+'受阻' if r['阻因'] else '保留待核')
                last=next(r for r in reversed(path) if r['阻因'] is not None)
                trail=[first,other]
                if last!=other and last['阻因']!=other['阻因']:
                    trail.append(last)
                lines.append('- '+title+'，按'+change['筛法']+'／'+change['根法']+'，'+change['识别依据']['配合']+
                             '与'+change['识别依据']['救应']+'，'+'，'.join(map(status,trail))+'。'+
                             ('' if change['全程联入'] else '另有候选未联入这条路径。'))
            if z['共同待核组']:
                x=z['共同待核组'][0]
                a=x['识别依据']
                lines.append('- '+title+'，按'+x['筛法']+'／'+x['根法']+'，月藏'+a['月藏']+
                     '的'+a['配合']+'与'+a['救应']+'可在各段各盘继续核对。待查在'+a['待查位']+'，救应在'+a['救应位']+'。')
                changing=[r for r in z['共同待核组'] if r['依据差异']]
                if changing:
                    labels=list(dict.fromkeys(k for r in changing for k in r['依据差异']))
                    lines.append('- '+title+'，综合各根法，共同待核组的依据随候选变化，涉及'+'、'.join(labels)+'。')
                    if x['依据差异']:
                        key=next(k for k in ('第三干制约','克者再受克','刑冲','入选根','原位根') if k in x['依据差异'])
                        first=x['引用'][0]
                        other=next(r for r in x['引用'] if first['依据'][key]!=r['依据'][key])
                        def location(ref):
                            return f"第{ref['段号']}段盘{ref['盘号']}"
                        def only(a,b):
                            return sorted(set(a['依据'][key])-set(b['依据'][key]))
                        left,right=only(first,other),only(other,first)
                        parts=[location(r)+'独有'+items[0] for r,items in ((first,left),(other,right)) if items]
                        lines.append('- 上例按'+x['根法']+'比较'+location(first)+'与'+location(other)+
                                     '的'+key+'，例如'+'，'.join(parts)+'。')
            elif z['各自均见']:
                lines.append('- '+title+'，每段每盘各有待核组，但没有同一组贯穿全部候选。')
            elif summary[hyp]['基本']['共同待核组']:
                lines.append('- '+title+'，基本条件下有共同待核组，扩展检查后未保留。')
    if lines:
        lines.append('- 身强、身弱均为假设。待核组只说明所查条件仍相容，不能据此断定救应有效。')
    return lines
