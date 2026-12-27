"""Conditional chapter checks. All evidence belongs to the same chart and lookup table."""
from itertools import product
import blade_editions, blade_officer
from pillars import BRANCHES,STEMS
from pillar_patterns import GROUPS
from life_stages import START
from stem_context import SLOTS

FUNDS=('正财','偏财')
SEALS=('正印','偏印')
PEERS=('劫财','比肩')
OUTPUT=('食神','伤官')
WEALTH_READINGS=(('财已足','分查食、印和助身'),('财未足','分查财旺与七杀明透'))
BLADE_READINGS=(('杀轻刃重','助杀'),('刃轻杀重','制杀'))
MONTH_READINGS=(('杀不甚旺','助杀'),('杀太重','身旺、印绶与食伤另查'))


def assumptions(items):
    return [dict(假设=a,查向=b,成立=None) for a,b in items]


def pair(key,a,b):
    return a+b in GROUPS[key][1] or b+a in GROUPS[key][1]


def blade_tables(day):
    if STEMS.index(day)%2:
        return []
    starts=[('土随火' if day=='戊' else '十干表',START[day])]
    if day=='戊':
        starts.append(('戊土附水起申，按阳顺推演','申'))
    return [(name,BRANCHES[(BRANCHES.index(start)+4)%12]) for name,start in starts]


def inspect(slots,day,role,hidden,layer=None):
    # A transit can touch the natal month but can never replace it.
    tops={p:z[0] for p,z in slots.items() if p!='日柱'}
    branches={p:z[1] for p,z in slots.items()}
    known=[(p,h) for p,b in branches.items() for h in hidden[b]]
    names={p:role(a) for p,a in tops.items()}
    gaps=[p for p in SLOTS if p not in slots]
    def shown(*kinds):
        return [p for p,n in names.items() if n in kinds]
    def buried(*kinds):
        return [(p,a) for p,a in known if role(a) in kinds]
    def touches(p,kind):
        return [q for q,b in branches.items() if q!=p and pair(kind,branches[p],b)]
    def bonds(p):
        return [q for q,z in slots.items() if q!=p and pair('天干五合',tops[p],z[0])]
    cash=shown(*FUNDS)
    killers=shown('七杀')
    officials=shown('正官')
    seals=shown(*SEALS)
    rivals=shown(*PEERS)
    food=shown('食神')
    injury=shown('伤官')
    buried_k=buried('七杀')
    buried_f=buried('食神')
    has_k=bool(killers or buried_k)
    rows=[]
    for m in cash:
        letter=tops[m]
        roots=[p for p,a in known if a==letter]
        other=[(p,a) for p,a in known if a!=letter and role(a) in FUNDS]
        transfers=[dict(泄位=f,类别=names[f],财位=m,杀位=k,成立=None)
                   for f,k in product(food+injury,killers)]
        counter=[dict(财位=m,印位=s,食位=f,食伤=names[f],财印兼合=s in bonds(m),
                      印食兼合=f in bonds(s),去印存食=None) for s,f in product(seals,food+injury)]
        rows.append(dict(财位=m,财干=letter,十神=names[m],同字根=roots,异字财根=other,
            根涉冲={p:touches(p,'地支六冲') for p in roots},
            未涉冲根=[p for p in roots if not touches(p,'地支六冲')],
            五合位=bonds(m),受克位=rivals,克印位=seals,生杀位=killers,生官位=officials,
            受生食神=food,受生伤官=injury,食伤财杀=transfers,财印食伤=counter,财足=None))
    fire={b:[p for p,z in branches.items() if z==b] for b in '寅午戌'}
    fire_sets=[list(ps) for ps in product(*fire.values())]
    fire_view=dict(原月戊午=day=='戊' and branches['月柱']=='午' if '月柱' in branches else None,
                   火局位置=fire_sets,缺支=[b for b,ps in fire.items() if not ps],
                   丙透=[p for p,a in tops.items() if a=='丙'],丁透=[p for p,a in tops.items() if a=='丁'],
                   官杀透位=officials+killers,化刃为印=None)
    protects=[dict(印位=s,泄位=f,类别=names[f],兼合=f in bonds(s),护官成立=None)
              for s,f in product(seals,food+injury)]
    tables=[]
    for rule,blade in blade_tables(day):
        sites=[p for p,b in branches.items() if b==blade]
        natal_sites=[p for p in sites if p in SLOTS]
        month=branches.get('月柱')==blade if '月柱' in branches else None
        reason=('食神明见' if food else '食神仅藏' if buried_f else '缺柱待核' if gaps else '明藏未见食神')
        tables.append(dict(口径=rule,帝旺支=blade,月令阳刃=month,原局帝旺位=natal_sites,
            非月原局位=[p for p in natal_sites if p!='月柱'],运岁帝旺位=[p for p in sites if p not in SLOTS],
            逐位=[dict(位置=p,冲位=touches(p,'地支六冲'),合位=touches(p,'地支六合')) for p in sites],
            食神复核=reason,伤官另查=injury,
            偏官用刃反查=assumptions(BLADE_READINGS) if has_k and natal_sites and not food else [],
            月刃用杀反查=assumptions(MONTH_READINGS) if has_k and month else [],
            透劫合杀=[dict(劫位=p,杀位=k,合去=None) for p,k in product(shown('劫财'),killers) if k in bonds(p)],
            用刃成立=None,刃重=None))
    data=dict(午月火局=fire_view,印制食伤=protects,明财=rows,藏财=buried(*FUNDS),明杀=killers,藏杀=buried_k,明官=officials,藏官=buried('正官'),
              明食=food,藏食=buried_f,明伤=injury,明印=seals,比劫=rivals,
              财足反查=assumptions(WEALTH_READINGS) if cash and has_k else [],
              月刃口径=tables,缺柱=gaps,财足=None,杀重=None,取用=None)
    data['月刃用官']=blade_officer.inspect(data,tops,bonds,touches,layer)
    if layer:
        a,b=slots[layer]
        data['本层']=dict(位置=layer,十神=names[layer],
            旧财增根=[r['财位'] for r in rows if r['财位']!=layer and layer in r['同字根']],
            旧财根被冲=[(r['财位'],p) for r in rows if r['财位']!=layer for p in r['同字根']
                     if p!=layer and layer in r['根涉冲'][p]],
            旧财受克=[p for p in cash if p!=layer and names[layer] in PEERS],
            旧杀新财=[k for k in killers if k!=layer and names[layer] in FUNDS],
            旧财新杀=[m for m in cash if m!=layer and names[layer]=='七杀'],
            旧帝旺位受冲=[(t['口径'],s['位置']) for t in tables for s in t['逐位'] if layer in s['冲位']],
            新到帝旺=[t['口径'] for t in tables if b==t['帝旺支']])
    return data


def natal(d):
    from ten_gods import HIDDEN
    day=d['日主']['天干']
    roles={x['天干']:x['十神'] for r in d['逐柱'].values() for x in r['藏干']}
    for p,r in d['逐柱'].items():
        if p!='日柱':
            roles[r['明干']['天干']]=r['明干']['十神']
    chart={p:r['干支'] for p,r in d['逐柱'].items()}
    data=inspect(chart,day,roles.__getitem__,HIDDEN)
    data['章例']=blade_editions.lookup(chart)
    return data


def describe(v,short=False):
    lines=[]
    example=v['章例']
    if example:
        lines.append(example['例名']+'（'+example['出处']+'）　'+example['核对']+'。')
    if short:
        return lines
    fire=v['午月火局']
    if fire['原月戊午']:
        status='寅午戌齐字' if fire['火局位置'] else '寅午戌缺'+''.join(fire['缺支'])
        lines.append('戊日午月　'+status+'，'+('丙透' if fire['丙透'] else '丙未透')+'，'+('丁透' if fire['丁透'] else '丁未透')+'。未判化刃为印。')
    for x in v['明财'] if v['财足反查'] else []:
        roots='、'.join(x['同字根']) or '已知支未见'
        attacks='、'.join(x['受克位'])
        lines.append('财助杀反查　'+x['财位']+x['财干']+x['十神']+'，同字根位为'+roots+
            ('，受'+attacks+'比劫所克' if attacks else '')+
            ('。七杀仅藏，不能写成露杀' if not v['明杀'] else '。明杀在'+'、'.join(v['明杀']))+'。')
    if v['财足反查']:
        lines.append('若取财助杀，财足查食、印与助身，未足查财旺与杀透。未以根数判足。')
    for t in v['月刃口径']:
        if not t['原局帝旺位'] and len(v['月刃口径'])==1:
            continue
        loc='、'.join(t['原局帝旺位']) or '已知支未见'
        status={True:'月支在帝旺',False:'月支不在帝旺',None:'月支待核'}[t['月令阳刃']]
        lines.append(t['口径']+'　帝旺支'+t['帝旺支']+'，位置为'+loc+'，'+status+'。')
        if t['偏官用刃反查']:
            lines.append(t['食神复核']+'。若按偏官用刃，杀轻刃重查助杀，刃轻杀重查制杀。未判用刃。')
        if t['月刃用杀反查']:
            lines.append('月刃用杀另查杀不甚旺与杀太重两种前提，不由月刃直接判身旺。')
        if t['月令阳刃'] and t['透劫合杀']:
            lines.append('明劫与七杀五合，须复核七杀制刃条件，未作合去。')
    lines.extend(blade_officer.describe(v['月刃用官']))
    return lines


def layer_notes(data):
    v=data['本层']
    p=v['位置']
    text=blade_officer.layer_notes(data['月刃用官'])
    for m,q in v['旧财根被冲']:
        text.append(p+'冲'+m+'财在'+q+'的同字根，未删根')
    for rule,q in v['旧帝旺位受冲']:
        text.append(rule+'下'+p+'冲'+q+'帝旺位')
    return text


def hours(rows,views):
    cash={}
    rules={}
    for r,v in zip(rows,views):
        n=r['盘号']
        x=v['印杀分章']['财刃复核']
        c=('财透' if x['明财'] else '财藏' if x['藏财'] else '财缺')
        k=('杀透' if x['明杀'] else '杀藏' if x['藏杀'] else '杀缺')
        cash.setdefault(c+k,[]).append(n)
        for t in x['月刃口径']:
            g=rules.setdefault(t['口径'],dict(月令阳刃=t['月令阳刃'],时支帝旺=[],月刃杀见=[],杀见食未透=[],官透=[],官仅藏=[],食神合官=[],印伤兼合=[]))
            a=x['月刃用官']
            if t['月令阳刃'] and a:
                if a['明官']:
                    g['官透'].append(n)
                elif a['官同字根']:
                    g['官仅藏'].append(n)
                if any(y['十神']=='食神' and y['兼合'] for y in a['食伤与官']):
                    g['食神合官'].append(n)
                if any(y['类别']=='伤官' and y['印泄兼合'] for y in a['印护复核']):
                    g['印伤兼合'].append(n)
            if '时柱' in t['原局帝旺位']:
                g['时支帝旺'].append(n)
            if t['月刃用杀反查']:
                g['月刃杀见'].append(n)
            if t['偏官用刃反查']:
                g['杀见食未透'].append(n)
    return dict(财杀明藏=cash,按表分查=rules,实际时柱=None)


def hour_lines(v):
    lines=[]
    for rule,t in v['按表分查'].items():
        if len(v['按表分查'])==2:
            lines.append(rule+'下，时支落帝旺的补时号为'+('、'.join(map(str,t['时支帝旺'])) or '所选未见')+'，原月支不随补时改变。')
        notes=[k+'见于'+ '、'.join(map(str,t[k]))+'号' for k in ('官透','官仅藏','食神合官','印伤兼合') if t[k]]
        if notes:
            lines.append(rule+'月刃补时　'+'。'.join(notes)+'。仅同号可合查。')
    return lines
