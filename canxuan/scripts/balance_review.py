"""Position-specific counterchecks. A sensitivity experiment never edits the chart."""
from stem_context import relation,SLOTS
import strength_findings

FIELDS=('春秋木论例','印比同字根复查','官杀同字根复查','食伤同字根复查','财同字根复查',
        '明干另受克','日主未涉冲同字根','旺衰口径分歧','扶抑相反线索','制约再受制')
GROUP={'同类':'印比','受生于':'印比','受克于':'官杀','生':'食伤','克':'财'}
EXAMPLES=(('寅卯','春木受金克','庚辛','酉丑','火土'),('寅卯','春木泄于火','丙丁','巳午','水木'),
          ('申酉','秋木得助','甲乙','寅卯','金水'))


def wood(d):
    rows=d['逐柱']
    if d['日主']['五行']!='木' or '月柱' not in rows:
        return []
    result=[]
    for months,title,stems,branches,other in EXAMPLES:
        if rows['月柱']['地支'] not in months:
            continue
        hits={}
        gaps={}
        for idx,letters in enumerate((stems,branches)):
            missing=[p for p in d['未提供'] if idx or p!='日柱']
            for a in letters:
                hits[a]=[p for p,r in rows.items() if (idx or p!='日柱') and r['干支'][idx]==a]
            gaps[idx]=[a for a in letters if not hits[a]],missing
        left=[a for a in hits if not hits[a]]
        state='齐见' if not left else '缺柱待核'
        if any(len(need)>len(room) for need,room in gaps.values()):
            state='柱位不足' if d['未提供'] else '未齐'
        extra={}
        for e in other:
            shown=[p+r['干支'][0] for p,r in rows.items() if p!='日柱' and r['明干']['五行']==e]
            hidden=[p+h['天干'] for p,r in rows.items() for h in r['藏干'] if h['五行']==e]
            extra[e]=dict(明干=shown,藏位=hidden)
        result.append(dict(论例=title,列举位置=hits,缺字=left,状态=state,另查=extra))
    return result


def inspect(d):
    rows=d['逐柱']
    gaps=d['未提供']
    ctx=d['推演核对']['透干合局核对']
    day=d['日主']['天干']
    tops={p:r['干支'][0] for p,r in rows.items() if p!='日柱'}
    hidden=[(p,h['天干']) for p,r in rows.items() for h in r['藏干']]
    relations=d['地支复核']['关系']
    def affected(kinds):
        return {p for x in relations if x['类别'] in kinds for p in x['位置']}
    clash=affected(('六冲',))
    penalty=affected(('刑向','自刑','三刑齐字','子卯互刑'))
    def mark(items,missing):
        return '已见' if items else ('缺位待核' if missing else '未见')
    def roots(a):
        same=[p for p,h in hidden if h==a]
        other=[p for p,h in hidden if h!=a and relation(a,h)=='同类']
        return dict(同字=same,异字=other,未涉冲=[p for p in same if p not in clash],
                    未涉刑冲=[p for p in same if p not in clash|penalty],
                    未涉刑冲同五行=[p for p in SLOTS if p in same+other and p not in clash|penalty])
    root=roots(day)
    visible={}
    chains=[]
    for p,a in tops.items():
        control=[q for q,b in tops.items() if relation(b,a)=='克']
        feed=[q for q,b in tops.items() if relation(b,a)=='生']
        for q in control:
            for k,b in tops.items():
                if k not in (p,q) and relation(b,tops[q])=='克':
                    chains.append(dict(起点=k,中间=q,终点=p,干序=b+tops[q]+a))
        visible[p]=dict(干=a,类别=GROUP[relation(day,a)],十神=rows[p]['明干']['十神'],
                        根位=roots(a),另受克=control,另受生=feed,
                        涉合=[x['编号'] for x in ctx['五合'] if p in x['两端']])
    by_group={}
    for group in ('印比','官杀','食伤','财'):
        sites=[p for p,x in visible.items() if x['类别']==group]
        by_group[group]={key:[p for p in sites if visible[p]['根位'][key]] for key in root}
        by_group[group]['明位']=sites
    profiles=[]
    for season in d['时令对照']['条件']:
        phase=season['日主五行状态']
        for criterion,inside in [('仅旺',phase=='旺'),('旺相',phase in '旺相')]:
            targets=('官杀','食伤','财') if inside else ('印比',)
            for label,key in (('同字','同字'),('同五行','宽'),('暂不计冲位','未涉冲'),('暂不计刑冲位','未涉刑冲')):
                def keep(r):
                    if key=='宽':
                        return [p for p in SLOTS if p in r['同字']+r['异字']]
                    return r[key]
                counter={p:keep(x['根位']) for p,x in visible.items() if x['类别'] in targets and keep(x['根位'])}
                my=keep(root)
                signs=[]
                if inside and not my and not gaps:
                    signs.append('本口径未见日主根位')
                if not inside and my:
                    signs.append('本口径仍见日主根位')
                signs.extend(p+tops[p]+'另有藏位' for p in counter)
                profiles.append(dict(时令=season['前提'],时态=phase,筛法=criterion,入选=inside,根位口径=label,
                                     日主根位=my,反向明干与根位=counter,反查=signs,
                                     状态='有反向线索' if signs else ('缺位待核' if gaps else '未见所查线索')))
    examples=wood(d)
    flags=dict(春秋木论例='、'.join(x['论例']+x['状态'] for x in examples) or ('缺月柱' if '月柱' in gaps else '非论例月日'),
               明干另受克=mark(any(x['另受克'] for x in visible.values()),ctx['缺明干']),
               日主未涉冲同字根=mark(root['未涉冲'],gaps),
               旺衰口径分歧=('缺月柱' if not profiles else '反查状态有别' if len({x['状态'] for x in profiles})>1 else '反查状态一致'),
               扶抑相反线索=mark(by_group['印比']['同字'] and any(by_group[k]['同字'] for k in ('官杀','财','食伤')),gaps),
               制约再受制=mark(chains,ctx['缺明干']))
    for k,r in by_group.items():
        flags[k+'同字根复查']=('另有未涉刑冲根' if r['未涉刑冲'] else '所见同字根均涉刑冲' if r['同字'] else
                          '缺位待核' if gaps else '仅异字见根' if r['异字'] else '未见同字根' if r['明位'] else '未明见')
    return dict(判据核验=strength_findings.inspect(d,profiles,examples,visible,root),核查项=flags,日主根位=root,明干逐位=visible,分组=by_group,日干以外相克链=chains,
                反查条件=profiles,木论例=examples,缺柱=gaps,全局强弱=None)


def render(v):
    lines=strength_findings.describe(v['判据核验'])
    if v['反查条件']:
        lines.append('单查是否有反向线索　'+v['核查项']['旺衰口径分歧']+'。暂不计冲位或刑冲位仅作比较，不删除原根。')
    for p,x in v['明干逐位'].items():
        notes=[]
        for name,verb in [('另受克','克'),('另受生','生')]:
            for q in x[name]:
                notes.append(q+v['明干逐位'][q]['干']+verb+'此干')
        if x['涉合']:
            notes.append('涉五合第'+'、'.join(map(str,x['涉合']))+'组')
        if x['根位']['同字'] and not x['根位']['未涉刑冲']:
            notes.append('所见同字藏位均涉刑冲')
        if notes:
            lines.append(p+x['干']+x['十神']+'　'+'，'.join(notes)+'。')
    for x in v['日干以外相克链']:
        lines.append('明干制约　'+'克'.join(x['干序'])+'，不能据此抵消其中一重关系。')
    for x in v['木论例']:
        if x['状态']!='齐见' and x['论例']!='春木泄于火':
            continue
        check='，'.join(k+'在明干'+('、'.join(t['明干']) or '暂未见')+'，藏位'+('、'.join(t['藏位']) or '暂未见') for k,t in x['另查'].items())
        lines.append(x['论例']+'列举字'+x['状态']+('，缺'+'、'.join(x['缺字']) if x['缺字'] else '')+'。'+check+'。')
    return lines
