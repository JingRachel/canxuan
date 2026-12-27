"""Explicit conditional pathways, absence checks and unresolved non-positional predicates."""
from pattern_review import WEALTH,SEAL

FIELDS=('月藏条件齐见','无财反查','伤官见官分支','官格月支反查','伤官佩印根位')
# Required sets are conjunctive. A pair within a set denotes alternatives.
CASES=(
 ('官见财印',('正官',),(WEALTH,SEAL),'官星有无损伤，刑冲破害是否另有解法'),
 ('财生官',WEALTH,(('正官',),),'官是否有力，伤官和五合是否干扰'),
 ('财遇食比',WEALTH,(('食神',),('比肩',)),'身强与食神生财条件'),
 ('财印并见',WEALTH,(SEAL,),'财印位置及是否相碍'),
 ('印遇杀',SEAL,(('七杀',),),'印是否轻，杀是否生印'),
 ('印遇官',SEAL,(('正官',),),'官印是否相生，兼核季节'),
 ('印见食伤',SEAL,(('食神','伤官'),),'身印是否俱旺'),
 ('印多用财',SEAL,(WEALTH,),'印是否多，财根是否轻'),
 ('食神生财',('食神',),(WEALTH,),'是否另见七杀或偏印'),
 ('食带杀查无财',('食神',),(('七杀',),),'明藏有无财，食神能否制杀'),
 ('食杀见印',('食神',),(('七杀',),SEAL),'弃食就杀的条件与财印配置'),
 ('杀遇食制',('七杀',),(('食神',),),'身杀强弱，食神能否制杀及有无印夺食'),
 ('伤官生财',('伤官',),(WEALTH,),'伤官能否生财及财有无涉合'),
 ('伤官佩印',('伤官',),(SEAL,),'伤官强弱，印有无根与财的干扰'),
 ('伤官见杀印',('伤官',),(('七杀',),SEAL),'伤官是否旺、日主是否弱'),
 ('伤官带杀查无财',('伤官',),(('七杀',),),'明藏有无财，制杀是否适宜'),
 ('伤官见官',('伤官',),(('正官',),),'金水例外及气候条件，不据见官定成败'),
)


def inspect(d):
    rows=d['逐柱']
    tops={p:r['明干'] for p,r in rows.items() if p!='日柱'}
    gaps=d['未提供']
    def visible(roles):
        return [p for p,t in tops.items() if t['十神'] in roles]
    def hidden(roles):
        return [p+h['天干'] for p,r in rows.items() for h in r['藏干'] if h['十神'] in roles]
    ctx=d['推演核对']['透干合局核对']
    if '月柱' not in rows:
        return dict(核查项=dict.fromkeys(FIELDS,'缺月柱'),路径=[],成败=None)
    month=rows['月柱']
    by_month=[x for x in d['地支复核']['关系'] if '月柱' in x['位置'] and
              x['类别'] in ('六冲','六破参照','六害','刑向','子卯互刑','自刑','三刑齐字')]
    paths=[]
    exclusions=[]
    roots=[]
    harms=[]
    water=[]
    for h in month['藏干']:
        for title,roles,needs,pending in CASES:
            if h['十神'] not in roles:
                continue
            groups=[dict(所查=list(group),明位=visible(group),藏位=hidden(group)) for group in needs]
            sites=[p for g in groups for p in g['明位']]
            state='明干齐见' if all(g['明位'] for g in groups) else ('缺干待核' if ctx['缺明干'] else '未齐')
            entry=dict(月藏=h['天干'],假设十神=h['十神'],条件=title,所需=groups,配合明干=state,
                       月藏同字透出=[p for p,t in tops.items() if t['天干']==h['天干']],
                       配合涉合=[x['编号'] for x in ctx['五合'] if set(sites)&x['两端'].keys()],
                       仍待核=pending,成格=None)
            if title=='官见财印':
                entry['月支反查']=by_month
                harms.extend(x['类别'] for x in by_month)
            if '查无财' in title:
                v,u=visible(WEALTH),hidden(WEALTH)
                label='财明见' if v else ('财仅藏于已知支' if u else ('缺柱待核' if gaps else '明藏未见财'))
                entry['财反查']=dict(明位=v,藏位=u,状态=label,缺柱=gaps)
                if sites:
                    exclusions.append(label)
            if title=='伤官佩印':
                entry['印根']=[]
                for p in sites:
                    stem=tops[p]['天干']
                    exact=[q for q,r in rows.items() if any(t['天干']==stem for t in r['藏干'])]
                    other=[q for q,r in rows.items() if any(t['五行']==tops[p]['五行'] and t['天干']!=stem for t in r['藏干'])]
                    entry['印根'].append(dict(明位=p,干=stem,同字=exact,同五行异字=other))
                    roots.append(p+stem+('同字见根' if exact else '仅见异字' if other else '已知支未见'))
            if title=='伤官见官' and sites:
                tag='金水待核' if d['日主']['五行']=='金' and h['五行']=='水' else '非金水'
                entry['金水分支']=tag
                water.append(tag)
            paths.append(entry)
    def tags(items):
        return '、'.join(dict.fromkeys(items)) or ('缺柱待核' if gaps else '未触发')
    flags=dict(月藏条件齐见=tags(x['月藏']+x['条件'] for x in paths if x['配合明干']=='明干齐见'),
               无财反查=tags(exclusions),伤官见官分支=tags(water),官格月支反查=tags(harms),伤官佩印根位=tags(roots))
    return dict(核查项=flags,路径=paths,成败=None)


def render(v):
    lines=[]
    for x in v['路径']:
        if x['配合明干']!='明干齐见':
            continue
        sites='、'.join('/'.join(g['所查'])+'见于'+'、'.join(g['明位']) for g in x['所需'])
        line='若从月藏'+x['月藏']+'取'+x['假设十神']+'，查'+x['条件']+'。'+sites+'。'
        if x.get('月支反查'):
            line+='月支另涉'+'、'.join(dict.fromkeys(y['类别'] for y in x['月支反查']))+'。'
        if '财反查' in x:
            line+=x['财反查']['状态']+'，不能仅凭天干判断无财。'
        if '金水分支' in x:
            line+=x['金水分支']+'。'
        for r in x.get('印根',[]):
            line+=r['明位']+r['干']+'同字藏位为'+('、'.join(r['同字']) or '已知支未见')+'。'
        lines.append(line+'仍须核查'+x['仍待核']+'。')
    return lines
