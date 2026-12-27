"""Month on a salary or blade position, keeping the alternate earth table separate."""
from pattern_review import SEAL,WEALTH

FIELDS=('建禄月劫阳刃位置','禄劫刃明干','禄劫刃配合','禄劫刃反查')
PATHS=(('官得财助',('正官',),WEALTH),('官得印护',('正官',),SEAL),
       ('财逢食伤',WEALTH,('食神','伤官')),('杀逢食制',('七杀',),('食神',)))
BLADE=(('官杀见财',('正官','七杀'),WEALTH),('官杀见印',('正官','七杀'),SEAL),
       ('食伤见印',('食神','伤官'),SEAL))


def inspect(d):
    stems={p:r['明干']['十神'] for p,r in d['逐柱'].items() if p!='日柱'}
    ctx=d['推演核对']['透干合局核对']
    def sites(roles):
        return [p for p,t in stems.items() if t in roles]
    def paired(choices):
        return [dict(条件=k,起点=sites(a),配合=sites(b)) for k,a,b in choices if sites(a) and sites(b)]
    profiles=[]
    for item in d['十二长生']['条件']:
        m=next((x for x in item['逐柱'] if x['柱位']=='月柱'),None)
        if not m:
            continue
        kind={'临官':'建禄','帝旺':'阳刃' if d['日主']['阴阳']=='阳' else '月劫'}.get(m['阶段'])
        if not kind:
            continue
        paths=paired(BLADE if kind=='阳刃' else PATHS)
        watch=paired((('官见伤',('正官',),('伤官',)),('财见杀',WEALTH,('七杀',)),
                      ('官杀并见',('正官',),('七杀',))))
        if kind=='阳刃':
            watch+=paired((('官杀遇食伤',('正官','七杀'),('食神','伤官')),))
        for row in paths+watch:
            row['涉合']=[x['编号'] for x in ctx['五合'] if set(row['起点']+row['配合'])&x['两端'].keys()]
        removal=[]
        for row in watch:
            if row['条件'] in ('官见伤','财见杀') and kind!='阳刃':
                for p in row['配合']:
                    for x in ctx['五合']:
                        if p in x['两端']:
                            removal.append(dict(待查干=p,编号=x['编号'],日干参与=x['含日干']))
        profiles.append(dict(取法=item['取法'],月支=m['地支'],位置=kind,配合=paths,反查=watch,
                             合伤合杀待核=removal,明见官杀=sites(('正官','七杀')),明见财官=sites(WEALTH+('正官',)),
                             印干位置=sites(SEAL),成格=None))
    absent='缺月柱' if '月柱' not in d['逐柱'] else '未入所查位置'
    empty='缺干待核' if ctx['缺明干'] else '未见'
    def tags(k):
        return '、'.join(dict.fromkeys(v['条件'] for r in profiles for v in r[k])) or empty
    flags=dict.fromkeys(FIELDS,absent)
    if profiles:
        flags.update(建禄月劫阳刃位置='、'.join(r['取法']+r['位置'] for r in profiles),
                     禄劫刃明干='、'.join(p+t for p,t in stems.items()) or empty,
                     禄劫刃配合=tags('配合'),禄劫刃反查=tags('反查'))
    return dict(核查项=flags,取法对照=profiles,明干=stems,缺干=ctx['缺明干'])


def render(v):
    lines=[]
    for x in v['取法对照']:
        s=x['取法']+'　'+x['月支']+'月处于'+x['位置']+'位置。'
        if x['位置']=='阳刃' and not x['明见官杀']:
            s+='已知明干未见官杀。'
        if x['位置']!='阳刃' and not x['明见财官']:
            s+='已知明干未见财或正官。'
        if v['缺干']:
            s+='缺干待核。'
        lines.append(s+'只标位置，未定格。')
        for k in ('配合','反查'):
            for r in x[k]:
                points='、'.join(p+v['明干'][p] for p in r['起点']+r['配合'])
                note='，另涉五合第'+'、'.join(map(str,r['涉合']))+'组' if r['涉合'] else ''
                lines.append(k+'　'+r['条件']+'，'+points+note+'。')
        for r in x['合伤合杀待核']:
            lines.append(r['待查干']+'涉第'+str(r['编号'])+'组，'+('日干本身参与，' if r['日干参与'] else '')+'不能直接按合去论。')
    return lines
