"""Chapter-specific readings. Never infer magnitude from occurrence counts."""
import wealth_blade
import edition_review, officer_review, killer_balance
from stem_context import SLOTS,relation
from pattern_review import WEALTH,SEAL

FIELDS=('印绶月印再透','印绶月另支藏印','用财原局未见同类根','用财食伤同透','用财劫财明透',
        '用财与印涉合','七杀仅藏食透','七杀同字与食并透','财先食后','食先财后','印先食后','食先印后',
        '财克印又生杀','同一食神两侧见财印','原例注解分歧')
EXAMPLES={
 '壬子 癸卯 丙子 己亥':('印绶第257、273行','壬子例，官杀去留分查'),
 '辛亥 庚子 甲辰 乙亥':('印绶第253、265行','辛亥例，官杀去留分查'),
 '丙子 甲午 辛亥 辛卯':('偏官第265、297行','沈郎中，官杀去留分查'),
 '癸卯 丁巳 庚寅 庚辰':('偏官第253、293行','岳统制，官杀去留分查'),
 '丙寅 戊戌 壬戌 辛丑':('偏官第131行','何参政例，杀印同通月令'),
 '戊戌 甲子 丁未 庚戌':('偏官第175行','周丞相例，去印存食须核财生杀'),
 '乙亥 乙酉 乙卯 丁丑':('影印第57页','偏官用食例，杀旺食强身健为原文条件'),
 '辛酉 丙申 壬申 辛亥':('印绶第162、194行','财印相合，财根与印根分查'),
 '庚申 戊寅 丙申 乙未':('印绶第202行','两申冲寅，核印根与比劫明藏'),
 '壬辰 甲辰 丙戌 戊戌':('偏官第96至104行','转录以辰中暗杀论壬，项目辰藏戊乙癸。年壬另查，不作同字透出'),
 '壬午 癸卯 己巳 辛未':('偏官第108至124行','徐注按身旺食制杀，林注按身弱杀印相生，未裁定')}
DISPUTED='壬午 癸卯 己巳 辛未'


def inspect(d,premises):
    rows=d['逐柱']
    roles={p:r['明干']['十神'] for p,r in rows.items() if p!='日柱'}
    tops={p:rows[p]['明干']['天干'] for p in roles}
    hidden=[(p,h) for p,r in rows.items() for h in r['藏干']]
    links=d['推演核对']['透干合局核对']['五合']
    roots=premises['逐明干根位']
    gaps=d['未提供']
    def shown(names):
        return [p for p in roles if roles[p] in names]
    def buried(names):
        return [p+h['天干'] for p,h in hidden if h['十神'] in names]
    def matched(p,q):
        return [x['编号'] for x in links if {p,q}==set(x['两端'])]
    def visible(a):
        return [p for p in tops if tops[p]==a]
    def base(a):
        return dict(月藏=a,同字透出=visible(a),同字藏位=[p for p,h in hidden if h['天干']==a],
                    异字同类=[p+h['天干'] for p,h in hidden if h['天干']!=a and relation(a,h['天干'])=='同类'])
    def bind(title,a,p):
        v,=[x for x in premises['逐项'] if x['配合']==title and x['月藏']==a and x['配合位']==[p]]
        return dict(前提号=v['编号'],原组号=v['同组编号'],原冲突号=v['冲突组号'])
    seals=shown(SEAL)
    money=shown(WEALTH)
    food=shown(('食神',))
    seals_info=dict(明印=seals,藏印=buried(SEAL),月外藏印=[p+h['天干'] for p,h in hidden if p!='月柱' and h['十神'] in SEAL],
                    明印不同字=list(dict.fromkeys(tops[p] for p in seals)),印多=None)
    peers=dict(劫财=shown(('劫财',)),比肩=shown(('比肩',)),劫财藏位=buried(('劫财',)),比肩藏位=buried(('比肩',)))
    origins=[]
    finances=[]
    killers=[]
    for h in rows.get('月柱',{}).get('藏干',[]):
        a=h['天干']
        if h['十神'] in SEAL:
            origins.append(base(a))
            for p in money:
                r=roots[p]
                feeds=shown(('食神','伤官'))
                bonds={s:matched(p,s) for s in seals if matched(p,s)}
                finances.append(dict(**base(a),**bind('印多用财',a,p),财位=p,财干=tops[p],财根=r,
                    财印合号=bonds,食伤生财=feeds,财另受克=[s for s in tops if relation(tops[s],tops[p])=='克'],
                    财根条件='同字见根' if r['同字'] else '仅异字见根' if r['异字'] else '缺支待核' if gaps else '两法未见',
                    财根轻=None,印根深=None,印重身强=None,财能损印=None))
        if h['十神']!='七杀':
            continue
        for f in food:
            orders=[]
            for q in money+seals:
                first=SLOTS.index(q)<SLOTS.index(f)
                kind='财' if q in money else '印'
                lo,hi=sorted([SLOTS.index(q),SLOTS.index(f)])
                orders.append(dict(位置=q,类别=kind,次序=kind+'先食后' if first else '食先'+kind+'后',
                        间隔=list(SLOTS[lo+1:hi]),与食五合=matched(q,f),同字根=roots[q]['同字'],
                        对食=relation(tops[q],tops[f]),对杀=relation(tops[q],a)))
            loops=[dict(财位=p,印位=s,食位=f,财印合号=matched(p,s),印食合号=matched(s,f),
                        干序=tops[p]+tops[s]+tops[f],财对杀=relation(tops[p],a)) for p in money for s in seals]
            killers.append(dict(**base(a),**bind('杀遇食制',a,f),食位=f,食干=tops[f],食根=roots[f],
                    逐位先后=orders,财印食同查=loops,食受制于=seals,财转生杀=money,
                    两侧分见=any(SLOTS.index(q)<SLOTS.index(f) for q in money+seals) and
                         any(SLOTS.index(q)>SLOTS.index(f) for q in money+seals),
                    身杀两停=None,制过=None,制杀成立=None))
    outside=[]
    month_letters=[h['天干'] for h in rows.get('月柱',{}).get('藏干',[])]
    for k in shown(('七杀',)):
        if '月柱' not in rows or tops[k] in month_letters:
            continue
        for f in food:
            outside.append(dict(杀位=k,杀干=tops[k],食位=f,食干=tops[f],月藏=month_letters,
                同五行异字=[t for t in month_letters if relation(t,tops[k])=='同类'],
                食对杀=relation(tops[f],tops[k]),杀根=roots[k],食根=roots[f],
                印先食后=[q for q in seals if SLOTS.index(q)<SLOTS.index(f)],月藏起点=None))
    text=' '.join(rows[p]['干支'] for p in SLOTS if p in rows)
    ex=EXAMPLES.get(text)
    debate=killer_balance.DISPUTES.get(text)
    disputed=text==DISPUTED or debate is not None
    tags=[origins and seals,origins and seals_info['月外藏印'],
          any(x['财根条件']=='两法未见' for x in finances),any(x['食伤生财'] for x in finances),
          finances and peers['劫财'],any(x['财印合号'] for x in finances),
          any(not x['同字透出'] for x in killers) and not any(p!='日柱' for p in gaps),
          any(x['同字透出'] for x in killers)]
    tags.extend(any(t['次序']==k for x in killers for t in x['逐位先后']) for k in FIELDS[8:12])
    tags.extend([any(x['财印食同查'] for x in killers),any(x['两侧分见'] for x in killers),disputed])
    flags={k:'已见' if flag else '缺柱待核' if gaps else '未见' for k,flag in zip(FIELDS,tags)}
    return dict(月外明杀与食=outside,印位=seals_info,比劫=peers,印月起点=origins,用财=finances,食制杀=killers,缺柱=gaps,
                财刃复核=wealth_blade.natal(d),官杀去留=officer_review.inspect(d,links),版本核对=edition_review.lookup(text),分章对读=edition_review.trace(rows,links),原例=ex,注解分歧=disputed,取运异解=debate,杀食轻重=killer_balance.natal(d),核查项=flags,全局强弱=None)


def describe(v,short=False):
    lines=[]
    if v['原例']:
        lines.append('转录例对照　'+'，'.join(v['原例'])+'。')
        e=v['版本核对']
        lines.append(f"四柱见{e['四柱出处']}，对照影印第{e['对照页']}页。{e['说明']}。")
    if v['取运异解']:
        lines.append('偏官取运　'+'。'.join(v['取运异解'])+'。未裁定。')
    lines.extend(wealth_blade.describe(v['财刃复核'],short))
    if short:
        return lines
    lines.extend(killer_balance.describe(v['杀食轻重']))
    lines.extend(officer_review.describe(v['官杀去留']))
    def fmt(s):
        return '、'.join(s) or '已知位置未见'
    for pair in v['分章对读']['杀印同通月令']:
        t=pair['杀生印']
        lines.append(f"杀印同通月令　{t['起位']}{t['起干']}生{t['止位']}{t['止干']}。另查财克印与财生杀，未判有情。")
    for path in v['分章对读']['食伤与杀']:
        label=path['十神']
        if path['印克泄干']:
            note='未判制过' if label=='食神' else '不并入食神制杀'
            lines.append(path['泄位']+path['泄干']+label+'同字藏位为'+fmt(path['泄干根'])+'，见印克'+label+'，'+note+'。')
        for chain in path['财印泄干']:
            a,b=chain['财克印'],chain['印克泄干']
            lines.append(a['起位']+a['起干']+'克'+a['止位']+a['止干']+'，该印又克'+b['止位']+b['止干']+'。该财亦生'+path['杀干']+'杀，未判去印存食。')
    if v['用财']:
        a=v['印位']
        lines.append('印绶用财　明印'+fmt(a['明印'])+'，月支以外藏印为'+fmt(a['月外藏印'])+'。同字多见不直接判印重。')
    for x in v['用财']:
        p=x['财位']
        notes=[p+x['财干']+'财，'+x['财根条件'],'月藏印'+x['月藏']+'同字在'+fmt(x['同字藏位'])]
        if x['财印合号']:
            notes.append('与'+fmt(x['财印合号'])+'印有五合')
        if x['食伤生财']:
            notes.append(fmt(x['食伤生财'])+'食伤生财')
        if x['财另受克']:
            notes.append('财另受'+fmt(x['财另受克'])+'克')
        lines.append('，'.join(notes)+'。财根轻与印根深分查。')
    for x in v['月外明杀与食']:
        if x['同五行异字']:
            lines.append(x['杀位']+x['杀干']+'七杀与'+x['食位']+x['食干']+'食神明见。月藏同五行仅见'+fmt(x['同五行异字'])+'，不计杀同字透出。')
    for x in v['食制杀']:
        lead='月藏'+x['月藏']+'杀，'+x['食位']+x['食干']+'食神'
        lead+=('，杀同字透在'+fmt(x['同字透出']) if x['同字透出'] else '，已知明干未见杀同字')
        notes=[t['位置']+t['次序'] for t in x['逐位先后']]
        if x['财印食同查']:
            notes.append('财可克印，亦可生杀')
        lines.append('，'.join([lead]+notes)+'。未判身杀两停或制过。')
    return lines


def hours(rows,views):
    result={}
    for row,v in zip(rows,views):
        data=v['印杀分章']
        for x in data['用财']:
            key=(x['月藏'],'用财',x['财位'],x['财干'])
            notes=[x['财根条件']]
            if x['食伤生财']:
                notes.append('食伤透出')
            if x['财印合号']:
                notes.append('财印涉合')
            if data['比劫']['劫财']:
                notes.append('劫财明透')
            result.setdefault(key,{}).setdefault('、'.join(notes),[]).append(row['盘号'])
        for x in data['食制杀']:
            key=(x['月藏'],'食制杀',x['食位'],x['食干'])
            notes=['杀透' if x['同字透出'] else '杀未透']
            notes.extend(t['位置']+t['次序'] for t in x['逐位先后'])
            result.setdefault(key,{}).setdefault('、'.join(notes),[]).append(row['盘号'])
    return [dict(月藏=m,所查=k,位置=p,天干=a,补时分组=groups) for (m,k,p,a),groups in result.items()]


def hour_lines(table):
    return ['月藏'+x['月藏']+'查'+x['所查']+'，固定'+x['位置']+x['天干']+'。'+
            '。'.join(k+'对应补时号'+'、'.join(map(str,ids)) for k,ids in x['补时分组'].items())+'。'
            for x in table if len(x['补时分组'])>1]
