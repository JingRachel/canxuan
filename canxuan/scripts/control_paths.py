"""Keep every controller, intervening slot and return path distinct."""
from stem_context import positions,relation,SLOTS

FIELDS=('日干受克','克日干者另受制','克日干者涉合','制者与受制者五合','明干通生路径','甲酉财伤次序','甲酉伤官近辛','甲酉伤官见印','制日干与再制者同有根','两层制约同有未涉刑冲根')


def inspect(d,balance):
    tops=positions(d)
    bonds=d['推演核对']['透干合局核对']['五合']
    gaps=[p for p in SLOTS if p not in tops]
    def incoming(p,kind):
        return [q for q in tops if q!=p and relation(tops[q],tops[p])==kind]
    def paired(p):
        return [x['编号'] for x in bonds if p in x['两端']]
    edges=[]
    for b in tops:
        for a in incoming(b,'克'):
            i,j=sorted((SLOTS.index(a),SLOTS.index(b)))
            between=SLOTS[i+1:j]
            feed=[p for p in incoming(b,'生') if relation(tops[a],tops[p])=='生']
            root=balance['日主根位'] if a=='日柱' else balance['明干逐位'][a]['根位']
            edges.append(dict(施克=a,受克=b,干序=tops[a]+tops[b],相邻=j==i+1,
                              间隔明干={p:tops[p] for p in between if p in tops},
                              间隔缺位=[p for p in between if p not in tops],
                              施克者另受克=incoming(a,'克'),施克者受生=incoming(a,'生'),
                              施克者同字根=root['同字'],施克者未涉刑冲同字根=root['未涉刑冲'],
                              施克者涉合=paired(a),受克者涉合=paired(b),
                              两端互合=[n for n in paired(a) if n in paired(b)],
                              转生中介=feed,间隔内转生=[p for p in feed if p in between]))
    hits=[x for x in edges if x['受克']=='日柱']
    scope=tops['日柱']=='甲' and d['逐柱'].get('月柱',{}).get('地支')=='酉'
    cases=[]
    if scope:
        for p in tops:
            if tops[p]!='丁':
                continue
            def sites(chars):
                return [q for q in tops if tops[q] in chars]
            order={q:'丁先戊后' if SLOTS.index(p)<SLOTS.index(q) else '戊先丁后' for q in sites('戊')}
            cases.append(dict(伤官=p,戊次序=order,另见己=sites('己'),近辛=[q for q in sites('辛') if abs(SLOTS.index(p)-SLOTS.index(q))==1],
                              壬合丁=sites('壬'),癸制丁=sites('癸'),
                              印再受制={q:incoming(q,'克') for q in sites('壬癸')}))
    def flag(b):
        return '已见' if b else '缺干待核' if gaps else '未见'
    marks=[flag(z) for z in (hits,any(x['施克者另受克'] for x in hits),any(x['施克者涉合'] for x in hits),
                             any(x['两端互合'] for x in edges),any(x['转生中介'] for x in edges))]
    orders=list(dict.fromkeys(t for c in cases for t in c['戊次序'].values()))
    absent='缺月柱' if '月柱' not in d['逐柱'] else '非此例'
    marks.extend(['、'.join(orders) or flag(False),flag(any(x['近辛'] for x in cases)),
                  flag(any(x['印再受制'] for x in cases))] if scope else [absent]*3)
    chains=[]
    for hit in hits:
        for q in hit['施克者另受克']:
            previous=next(x for x in edges if x['施克']==q and x['受克']==hit['施克'])
            def evidence(k):
                return {x['施克']:x[k] for x in (previous,hit)}
            roots=evidence('施克者同字根')
            free=evidence('施克者未涉刑冲同字根')
            chains.append(dict(顺序=[q,hit['施克'],'日柱'],干序=tops[q]+hit['干序'],
                               同字根=roots,未涉刑冲同字根=free,各有根=all(roots.values()),
                               各有未涉刑冲根=all(free.values()),涉合号=evidence('施克者涉合')))
    for k in ('各有根','各有未涉刑冲根'):
        marks.append('已见' if any(x[k] for x in chains) else
                     '缺柱待核' if d.get('未提供',gaps) else '未见')
    return dict(日干两层制约=chains,逐对=edges,甲酉对照=cases,缺明干=gaps,核查项=dict(zip(FIELDS,marks)),制化有效=None,合去=None)


def describe(v,short=False):
    lines=[]
    for e in v['逐对']:
        if e['受克']!='日柱' and (short or not (e['施克者另受克'] or e['转生中介'] or e['两端互合'])):
            continue
        a,b=e['干序']
        parts=[e['施克']+a+'克'+e['受克']+b,'紧邻' if e['相邻'] else '隔位']
        if e['间隔缺位']:
            parts.append('中间缺'+'、'.join(e['间隔缺位']))
        if e['施克者另受克']:
            parts.append(a+'另受'+'、'.join(e['施克者另受克'])+'克')
        if e['两端互合']:
            parts.append('两干亦有五合')
        elif e['施克者涉合']:
            parts.append(a+'另涉五合')
        if e['转生中介']:
            outside=[p for p in e['转生中介'] if p not in e['间隔内转生']]
            if e['间隔内转生']:
                parts.append('两干之间有'+'、'.join(e['间隔内转生'])+'可列连续相生')
            if outside:
                parts.append('两干之外另有'+'、'.join(outside)+'可列连续相生')
        lines.append('，'.join(parts)+'。')
    if not short:
        for chain in v['日干两层制约']:
            proof=[]
            for slot,stem in zip(chain['顺序'][:2],chain['干序']):
                roots=chain['同字根'][slot]
                free=chain['未涉刑冲同字根'][slot]
                proof.append(slot+stem+'同字根'+('在'+'、'.join(roots) if roots else '暂未见')+
                             ('，未涉刑冲的有'+'、'.join(free) if free else '，所见均涉刑冲' if roots else ''))
            lines.append('克'.join(chain['干序'])+'。'+'。'.join(proof)+'。')
    for c in v['甲酉对照']:
        parts=[c['伤官']+'丁']
        parts.extend(q+'戊（'+order+'）' for q,order in c['戊次序'].items())
        for k in ('另见己','近辛','壬合丁','癸制丁'):
            if c[k]:
                parts.append(k+'在'+'、'.join(c[k]))
        for q,sites in c['印再受制'].items():
            if sites:
                parts.append(q+'印另受'+'、'.join(sites)+'克')
        lines.append('甲日酉月财伤对照　'+'，'.join(parts)+'。')
    if lines:
        lines.append('以上只核位置，合克并存或另受克均不自动抵消。')
    return lines
