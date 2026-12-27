"""Join by actual stem position and monthly origin, preserving alternative readings."""
from itertools import product
from strength_synthesis import MODES


def inspect(balance,usage,premises):
    visible=balance['明干逐位']
    synthesis=balance['判据核验']['三项合看']
    modes=synthesis['根位对照']
    origins={x['月藏']:x for x in usage['月藏对照']}
    stems={}
    for p,x in visible.items():
        key=p+'明'+x['干']
        daily=usage['日主逐位'][key]
        side=daily['方向']
        roots={m:v['明干根位'][side].get(p,[]) for m,v in modes.items()}
        stable=synthesis['各根法共同位置'][side].get(p,[])
        threats=x['另受克']
        stems[p]=dict(位置=key,十神=x['十神'],方向=side,各法根位=roots,共同根=stable,
            另受克=threats,另受生=x['另受生'],涉合=x['涉合'],
            克者再受克={q:visible[q]['另受克'] for q in threats},
            克者与本干同字根共支={q:[r for r in roots['同字'] if r in visible[q]['根位']['同字']] for q in threats},
            改向月藏=[a for a,v in origins.items() if key in v['明干不同方向']],
            调候同位=daily['调候同位'])
    links=[]
    for path in premises['逐项']:
        positions=path['配合位']
        origin=path['月藏']
        within=[p for p in positions if origin in stems[p]['改向月藏']]
        # A witness must be a simultaneous assignment. Do not merge across modes.
        roots={}
        for m in MODES:
            sets=[stems[p]['各法根位'][m] for p in positions]
            matches=[a for a in product(*sets) if len(set(a))==len(a)]
            roots[m]=dict(缺根位=[p for p,rs in zip(positions,sets) if not rs],
                          异支配对=matches,避开月支=[a for a in matches if '月柱' not in a])
        routes={}
        for hypothesis,side in [('若身强','抑泄耗'),('若身弱','扶助')]:
            open_ids=[i for i,t in enumerate(path['条件分路'],1) if t[hypothesis]=='仍待核实']
            routes[hypothesis]=dict(待核条件号=open_ids,
                同方向配合位=[p for p in positions if stems[p]['方向']==side],
                同条件未决组=[(x['参考组号'],x['条件号']) for x in path['逐组对照']
                            if x[hypothesis]=='仍待核实' and x['条件号'] in open_ids])
        links.append(dict(前提号=path['编号'],配合=path['配合'],月藏=origin,起点=origins[origin]['起点'],
            配合位=positions,透位=path['透位'],根位复核=roots,改向位=within,
            调候同位=[p for p in positions if stems[p]['调候同位']],分路=routes,成格=None))
    return dict(明干=stems,逐条=links,缺柱=synthesis['缺柱'],取用=None,定格=None)


def describe(v):
    lines=[]
    for row in v['逐条']:
        x=row['根位复核']['同字']
        if not x['缺根位'] and not x['异支配对']:
            lines.append(row['起点']+'查'+row['配合']+'，'+'、'.join(row['配合位'])+'各见同字根，但已知根位无法分配到不同支。')
            break
    for row in v['逐条']:
        same=[p for p in row['改向位'] if p in row['调候同位']]
        if same:
            p=same[0]
            item=v['明干'][p]
            lines.append(item['位置']+'对日主属'+item['方向']+'，改从'+row['起点']+'看方向相反。调候也引用此干，只记一个位置。')
            break
    return lines
