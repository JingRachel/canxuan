"""Day-master evidence under two membership filters, without strength weights."""


def inspect(rows,day,patterns):
    roots=[]
    visible={'比劫':[],'印星':[],'食伤':[],'财星':[],'官杀':[]}
    kinds=dict(同我='比劫',生我='印星',我生='食伤',我克='财星',克我='官杀')
    for pos,row in rows.items():
        if pos!='日柱':
            top=row['明干']
            visible[kinds[top['相对日干']]].append(dict(柱位=pos,天干=top['天干'],十神=top['十神']))
        for h in row['藏干']:
            if h['五行']!=day['五行']:
                continue
            links=[m for m in patterns if m['类型'].startswith('地支') and pos in m['位置']]
            roots.append(dict(柱位=pos,地支=row['地支'],藏干=h['天干'],同字=h['天干']==day['天干'],
                              涉及组合=links))
    exact=[r['柱位'] for r in roots if r['同字']]
    broad=list(dict.fromkeys(r['柱位'] for r in roots))
    full=len(rows)==4
    return dict(逐支依据=roots,仅同字位置=exact,同五行位置=broad,
                放宽后新增位置=[p for p in broad if p not in exact],
                是否见根随口径变化=bool(broad) and not exact if full or exact else None,
                其他明干=visible,四柱齐全=full,
                说明='只核对藏干成员和其他明干。冲合不删根，已见不等于有力，未见不排除其他取法。')


def render(data):
    audit=data['根助对照']
    def places(seq):
        return '、'.join(seq) or '已知柱未见'
    lines=['### 日主的根与明干帮扶','',
           '只看同字　'+places(audit['仅同字位置']),
           '', '同五行也计入　'+places(audit['同五行位置']),'']
    for r in audit['逐支依据']:
        text=f"- {r['柱位']}{r['地支']}藏{r['藏干']}，"+('与日干同字' if r['同字'] else '同五行异字')
        for m in r['涉及组合']:
            text+='。另见'+m['类型']+'（'+'、'.join(p+b for p,b in m['位置'].items())+'）'
        lines.append(text+'。')
    if audit['逐支依据']:
        lines.append('')
    if not audit['四柱齐全']:
        lines+=['缺少'+'、'.join(data['未提供'])+'，只列已知柱位。','']
    elif audit['是否见根随口径变化']:
        lines+=['仅在计入同五行异字时才见根，结论依赖取法。','']
    elif audit['放宽后新增位置']:
        lines+=['两种取法都见根，放宽后新增'+places(audit['放宽后新增位置'])+'。','']
    def show(groups):
        return places([x['柱位']+x['天干']+'（'+x['十神']+'）' for k in groups for x in audit['其他明干'][k]])
    lines+=['明干比劫、印星　'+show(('比劫','印星')),'',
            '明干食伤、财星、官杀　'+show(('食伤','财星','官杀')),'',audit['说明'],'']
    return lines
