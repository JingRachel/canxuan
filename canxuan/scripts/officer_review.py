"""Position evidence for competing officer readings. No stem or branch is removed."""
from stem_context import SLOTS,relation

ROLES=('正官','七杀')


def inspect(d,links):
    rows=d['逐柱']
    clashes=[x for x in d['地支复核']['关系'] if x['类别']=='六冲']
    tops={p:rows[p]['明干'] for p in SLOTS if p in rows}
    hidden=[(p,h) for p in tops for h in rows[p]['藏干']]
    def at(p):
        return [x for x in links if p in x['两端']]
    def evidence(role):
        shown=[]
        for p,t in tops.items():
            if t.get('十神')!=role:
                continue
            blockers=[dict(位置=q,天干=u['天干'],十神=u['十神'],涉合号=[l['编号'] for l in at(q)])
                      for q,u in tops.items() if q!='日柱' and relation(u['天干'],t['天干'])=='克']
            shown.append(dict(位置=p,天干=t['天干'],受克于=blockers,五合=at(p)))
        roots=[dict(位置=p,地支=rows[p]['地支'],天干=h['天干'],
                    六冲=[x for x in clashes if p in x['位置']]) for p,h in hidden if h['十神']==role]
        return dict(明位=shown,藏位=roots,月藏=any(x['位置']=='月柱' for x in roots) if '月柱' in rows else None,
                    未涉合克明位=[x['位置'] for x in shown if not x['五合'] and not x['受克于']],
                    未涉六冲藏位=[x['位置'] for x in roots if not x['六冲']])
    sides={r:evidence(r) for r in ROLES}
    present=all(x['明位'] or x['藏位'] for x in sides.values())
    shown=all(x['明位'] for x in sides.values())
    status=('官杀并透' if shown else '官明杀藏' if sides['正官']['明位'] else
            '杀明官藏' if sides['七杀']['明位'] else '官杀仅藏') if present else (
            '缺柱待核' if d['未提供'] else '未同见')
    origins=[h['十神'] for p,h in hidden if p=='月柱' and h['十神'] in ROLES]
    seals=[h['天干'] for p,h in hidden if p=='月柱' and h['十神'] in ('正印','偏印')]
    def reasons(side):
        return [kind for kind,flag in (
            ('明干受克',any(x['受克于'] for x in side['明位'])),
            ('明干五合',any(x['五合'] for x in side['明位'])),
            ('藏支六冲',any(x['六冲'] for x in side['藏位']))) if flag]
    paths=[]
    if present:
        for name,a,b in [('去官留杀','正官','七杀'),('去杀留官','七杀','正官')]:
            left,right=sides[a],sides[b]
            paths.append(dict(假设=name,拟去=a,拟留=b,拟去方线索=reasons(left),拟留方反查=reasons(right),
                拟去方另见明位=left['未涉合克明位'],拟去方另见藏位=left['未涉六冲藏位'],
                月藏拟去方=left['月藏'],月藏拟留方=right['月藏'],成立=None))
    common=set.intersection(*[{c['位置'] for x in v['明位'] for c in x['受克于']} for v in sides.values()])
    return dict(分布=status,逐神=sides,月藏官杀=origins,月藏印=seals,缺柱=d['未提供'],
                同干克官杀=[p for p in SLOTS if p in common],去留对照=paths,混杂成立=None,取清=None)


def describe(v):
    if not v['去留对照'] or v['分布']=='官杀仅藏':
        return []
    notes=[]
    for role,side in v['逐神'].items():
        for x in side['明位']:
            t=x['位置']+x['天干']+role
            for c in x['受克于']:
                notes.append(c['位置']+c['天干']+'克'+t)
            for l in x['五合']:
                q,=[p for p in l['两端'] if p!=x['位置']]
                notes.append(t+'与'+q+l['两端'][q]+'五合'+('（共用）' if l['共用柱位的其他编号'] else ''))
        for x in side['藏位']:
            for c in x['六冲']:
                notes.append(x['位置']+x['地支']+'藏'+x['天干']+role+'，见'+c['组合']+'冲')
    if v['同干克官杀']:
        notes.append('同一明干兼克官杀')
    if not notes:
        notes.append('已知明位未见克合，已知藏位未见六冲')
    return ['官杀去留　'+v['分布']+'。'+'。'.join(notes)+'。未判混杂或取清。']


def hours(rows,views):
    groups={}
    for row,view in zip(rows,views):
        v=view['印杀分章']['官杀去留']
        parts=[v['分布']]
        for x in v['去留对照']:
            if x['拟去方线索']:
                parts.append(x['拟去']+'、'.join(x['拟去方线索']))
        groups.setdefault('，'.join(parts),[]).append(row['盘号'])
    return groups


def hour_lines(groups):
    if len(groups)<2:
        return []
    return ['官杀补时　'+'。'.join(k+'对应补时号'+'、'.join(map(str,ids)) for k,ids in groups.items())+'。不据补时判取清。']
