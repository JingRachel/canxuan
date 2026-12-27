"""Trace new contacts with natal or earlier positions, without resolving removal."""
import wealth_blade
import killer_balance
from ten_gods import HIDDEN,relation
from pillar_patterns import GROUPS
from stem_context import SLOTS,relation as action

OFFICE=('正官','七杀')
OUTPUT=('食神','伤官')
LAYERS=('大运','流年','流月','流日')


def match(group,a,b):
    return a+b in GROUPS[group][1] or b+a in GROUPS[group][1]


def support(slots,layer,role):
    # Only report pairs involving this layer. Earlier contacts remain in their own rows.
    stems={p:z[0] for p,z in slots.items() if p!='日柱'}
    def select(*names):
        return [p for p,a in stems.items() if role(a) in names]
    seals=select('正印','偏印')
    wealth=select('正财','偏财')
    food=select('食神')
    killers=select('七杀')
    def edge(p,q):
        a,b=stems[p],stems[q]
        return dict(起位=p,起干=a,止位=q,止干=b,关系=action(a,b),兼合=match('天干五合',a,b))
    def pairs(xs,ys):
        return [edge(p,q) for p in xs for q in ys if layer in (p,q)]
    chains=[dict(财克印=edge(m,s),印克食=edge(s,f),财生杀=[edge(m,k) for k in killers],
                 去印存食=None) for m in wealth for s in seals for f in food if layer in (m,s,f)]
    return dict(印生日主=layer in seals,比劫同类=layer in select('比肩','劫财'),
                食神明见=layer in food,伤官明见=layer in select('伤官'),
                印克食=pairs(seals,food),财克印=pairs(wealth,seals),财生杀=pairs(wealth,killers),
                食生财=pairs(food,wealth),同印财食=chains,身轻=None,食轻=None,夺食成立=None)


def trace(chart,luck,year=None,month=None,day=None):
    daystem=chart['日柱'][0]
    roles={}
    def role(a):
        if a not in roles:
            roles[a]=relation(daystem,a)['十神']
        return roles[a]
    slots={p:chart[p] for p in SLOTS if p in chart}
    def targets():
        return [(p,h,role(h)) for p,z in slots.items() for h in HIDDEN[z[1]] if role(h) in OFFICE]
    def shown():
        return {p:role(z[0]) for p,z in slots.items() if p!='日柱' and role(z[0]) in OFFICE}
    initial=shown()
    buried=targets()
    result=[]
    for layer,z in zip(LAYERS,(luck,year,month,day)):
        if z is None:
            break
        a,b=z
        name=role(a)
        before=shown()
        old=targets()
        roots={h:role(h) for h in HIDDEN[b] if role(h) in OFFICE}
        bonds=[]
        clashes=[]
        attacks=[]
        checks=[]
        for p,t in slots.items():
            u,v=t
            r=role(u) if p!='日柱' else '日主'
            if match('天干五合',a,u):
                others=[q for q,w in slots.items() if q!=p and match('天干五合',u,w[0])]
                bonds.append(dict(位置=p,天干=u,十神=r,原合位=others))
            if match('地支六冲',b,v):
                clashes.append(dict(位置=p,地支=v,原藏官杀=[h for q,h,_ in old if q==p],
                                    原冲位=[q for q,w in slots.items() if q!=p and match('地支六冲',v,w[1])]))
            for src,s,sr,dst,d,dr in ((layer,a,name,p,u,r),(p,u,r,layer,a,name)):
                if sr in OUTPUT and dr in OFFICE and action(s,d)=='克':
                    attacks.append(dict(制位=src,制干=s,类别=sr,受位=dst,受干=d,官杀=dr))
            if r in OUTPUT and action(a,u)=='克':
                checked=[q for q in before if action(u,slots[q][0])=='克']
                checks.append(dict(位置=p,天干=u,十神=r,原克明位=checked,
                    原可克藏位=[q for q,h,_ in old if action(u,h)=='克'],兼合=match('天干五合',a,u)))
        slots[layer]=z
        now=shown()
        result.append(dict(层=layer,干支=z,十神=name,新藏官杀=roots,明位=now,
            首次明见=name if name in OFFICE and name not in before.values() else None,
            原藏同字=[p for p,h,_ in old if h==a],新增并透=len(set(now.values()))==2 and len(set(before.values()))<2,
            财刃复核=wealth_blade.inspect(slots,daystem,role,HIDDEN,layer),杀食递查=killer_balance.arrivals(slots,layer,role,HIDDEN),助身助食=support(slots,layer,role),新合=bonds,新冲=clashes,食伤克官杀=attacks,食伤受克=checks,
            取清受损=None,制杀成败=None))
    return dict(原局明位=initial,原局藏位=[dict(位置=p,天干=h,十神=r) for p,h,r in buried],
                逐层=result,混杂成立=None,吉凶=None)


def notes(data,levels):
    lines=[]
    for row in data['逐层']:
        if row['层'] not in levels:
            continue
        lead=row['层']+row['干支'][0]
        parts=killer_balance.layer_notes(row)+wealth_blade.layer_notes(row['财刃复核'])
        if row['新增并透']:
            parts.append(lead+'使正官与七杀同时明见')
        audit=row['助身助食']
        if audit['印生日主'] and audit['印克食']:
            parts.append(lead+'生扶日主，也克明食神，未判夺食')
        if audit['财克印'] and audit['财生杀'] and row['十神'] in ('正财','偏财'):
            parts.append(lead+'既克印又生明杀'+('，未判去印存食' if audit['同印财食'] else '，未见明食神'))
        for x in row['食伤受克']:
            if x['原克明位'] or x['原可克藏位']:
                parts.append(lead+'克'+x['位置']+x['天干']+x['十神']+('，两干亦合' if x['兼合'] else ''))
        for x in row['新合']:
            if x['原合位'] and (x['十神'] in OFFICE+OUTPUT or row['十神'] in OFFICE+OUTPUT):
                parts.append(lead+'合'+x['位置']+x['天干']+'，该位已与'+'、'.join(x['原合位'])+'有合')
        for x in row['新冲']:
            if x['原藏官杀']:
                parts.append(row['层']+row['干支'][1]+'冲'+x['位置']+x['地支']+'，该支藏官杀干'+'、'.join(x['原藏官杀']))
        lines.extend(parts)
    return '。'.join(lines+['未判取清成败']) if lines else ''
