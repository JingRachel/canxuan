"""Opposing readings of one position ledger. No ranking or implicit pattern selection."""
from itertools import product
from pillars import STEMS
from stem_context import SLOTS
from branch_relations import TRIOS
from pillar_patterns import GROUPS

DISPUTES={
    '壬辰 甲辰 丙戌 戊戌':('第84至116行','徐注否定戊申以后诸运','林注另查申辰缺子、辰酉合及甲己合，反对一概否定'),
    '戊戌 甲子 丁未 庚戌':('第155至187行','徐注取庚财，认为甲印有碍','林注取甲印，认为庚财有碍')}
BRANCHES=(
    ('杀重食轻','助食','食神能否制杀，印是否克食，财是否泄食生杀'),
    ('杀轻食重','助杀','财能否承食生杀，是否另受比劫克制'),
    ('杀食均而日主根轻','助身','印比能否扶身，印是否同时克食'))
NAMES=('日主','食神','七杀')


def letters(day):
    i=STEMS.index(day)
    return dict(zip(NAMES,(day,STEMS[(i+2)%10],STEMS[(i+6)%10])))


def natal(d):
    rows=d['逐柱']
    day=d['日主']['天干']
    clash=[r for r in d['地支复核']['关系'] if r['类别']=='六冲']
    profiles={}
    for name,a in letters(day).items():
        same=[]
        other=[]
        for p,r in rows.items():
            for h in r['藏干']:
                b=h['天干']
                if STEMS.index(a)//2!=STEMS.index(b)//2:
                    continue
                hit=dict(位置=p,地支=r['地支'],天干=b,十神=h['十神'],
                         六冲号=[x['编号'] for x in clash if p in x['位置']])
                (same if b==a else other).append(hit)
        visible=[p for p,r in rows.items() if r['明干']['天干']==a and (p=='日柱')==(name=='日主')]
        profiles[name]=dict(天干=a,明位=visible,同字=same,异字=other,
            月支同字=any(x['位置']=='月柱' for x in same) if '月柱' in rows else None,
            未涉六冲同字位=[x['位置'] for x in same if not x['六冲号']],轻重=None)
    missing=[k for k in ('七杀','食神') if not profiles[k]['明位'] and not profiles[k]['同字']]
    state='已知同见' if not missing else '缺柱待核' if d['未提供'] else '未同见'
    options=[dict(假设=h,原文方向=a,反查=q,成立=None) for h,a,q in BRANCHES] if not missing else []
    return dict(三方=profiles,明藏状态=state,未见同字=missing,条件对照=options,
                缺柱=d['未提供'],食制杀成立=None,日主强弱=None,选择=None)


def describe(v):
    if not v['条件对照'] or not v['三方']['食神']['明位']:
        return []
    pieces=[]
    for name,x in v['三方'].items():
        same='、'.join(t['位置'] for t in x['同字'])
        extra='、'.join(t['位置']+t['天干'] for t in x['异字'])
        hit='、'.join(t['位置'] for t in x['同字'] if t['六冲号'])
        pieces.append(name+x['天干']+('藏于'+same if same else '在已知地支中未见同字')+('，其中涉冲'+hit if hit else '')+
                      ('，同五行异字另见'+extra if extra else ''))
    return ['杀食轻重　'+'。'.join(pieces)+'。',
            '仅在食制杀前提下，杀重食轻查助食，杀轻食重查助杀，杀食均而日主根轻查助身。未按位置数量定轻重。']


def arrivals(slots,layer,role,hidden):
    """Separate new roots, new exposure, combinations and actual prior positions."""
    day=slots['日柱'][0]
    a,b=slots[layer]
    prev={p:z for p,z in slots.items() if p!=layer}
    changes={}
    for name,t in letters(day).items():
        same=[p for p,z in prev.items() if t in hidden[z[1]]]
        shown=[p for p,z in prev.items() if z[0]==t and p!='日柱']
        changes[name]=dict(天干=t,原同字藏位=same,原同字明位=shown,
            新同字根=t in hidden[b],新异字根=[s for s in hidden[b] if s!=t and STEMS.index(t)//2==STEMS.index(s)//2],
            首见同字根=t in hidden[b] and not same,
            新透原藏=name!='日主' and a==t and bool(same) and not shown,
            新冲同字根=[p for p in same if any({b,prev[p][1]}==set(pair) for pair in GROUPS['地支六冲'][1])])
    groups=[]
    for code,element in TRIOS['三合'].items():
        if b not in code:
            continue
        others=[c for c in code if c!=b]
        choices=[[p for p,z in prev.items() if z[1]==c] for c in others]
        if all(choices):
            for pair in product(*choices):
                groups.append(dict(组合=code,位置={p:slots[p][1] for p in (*pair,layer)},
                    首次齐字=all(z[1]!=b for z in prev.values()),假设五行=element,成化=None))
    def sites(*names):
        return [p for p,z in slots.items() if p!='日柱' and role(z[0]) in names]
    money=sites('偏财','正财')
    food=sites('食神')
    killers=sites('七杀')
    rivals=sites('劫财','比肩')
    chains=[]
    for f,m,k in product(food,money,killers):
        if layer in (f,m,k) or layer in rivals:
            chains.append(dict(食位=f,财位=m,杀位=k,克财位=rivals,本层作用='新增克财' if layer in rivals else '三干同见',
                财滋弱杀=None))
    dual=[]
    for p,z in prev.items():
        if (any({a,z[0]}==set(pair) for pair in GROUPS['天干五合'][1]) and
            any({b,z[1]}==set(pair) for pair in GROUPS['地支六合'][1])):
            dual.append(dict(位置=p,原柱=z,来柱=slots[layer],合化=None))
    return dict(根位变化=changes,三合齐字=groups,同柱干支双合=dual,食财杀=chains,轻重变化=None)


def layer_notes(row):
    audit=row['杀食递查']
    name=row['层']
    texts=[]
    for kind in ('食神','七杀'):
        x=audit['根位变化'][kind]
        if x['新透原藏']:
            texts.append(name+x['天干']+kind+'首透，此前藏于'+'、'.join(x['原同字藏位']))
    for x in audit['同柱干支双合']:
        texts.append(name+row['干支']+'与'+x['位置']+x['原柱']+'干支均合，未判合化')
    seen=set()
    for x in audit['三合齐字']:
        if x['首次齐字'] and x['组合'] not in seen:
            seen.add(x['组合'])
            texts.append(name+'补齐'+x['组合']+'，只记齐字')
    if audit['食财杀']:
        if audit['食财杀'][0]['本层作用']=='新增克财':
            texts.append(name+row['十神']+'克原有食生财、财生杀所用之财')
        else:
            texts.append(name+'加入后食神、财、七杀三干同见，未判杀轻')
    return texts


def hours(rows,views):
    """Keep all evidence indexed by a single hypothetical hour, including both zi policies."""
    seen={}
    roots={name:{} for name in NAMES}
    same=[]
    for row,view in zip(rows,views):
        n=row['盘号']
        profiles=view['印杀分章']['杀食轻重']['三方']
        def status(name):
            x=profiles[name]
            return '透' if x['明位'] else '藏' if x['同字'] else '缺'
        key='杀'+status('七杀')+'食'+status('食神')
        seen.setdefault(key,[]).append(n)
        for name,x in profiles.items():
            condition=('无同字根' if not x['同字'] else
                       '同字根全涉冲' if not x['未涉六冲同字位'] else '有未涉冲同字根')
            roots[name].setdefault(condition,[]).append(n)
        if (status('食神')=='透' and status('七杀')!='缺' and
            all(x['未涉六冲同字位'] for x in profiles.values())):
            same.append(n)
    return dict(明藏分组=seen,三方根位=roots,食透杀见且三方均有未冲同字根=same,实际时柱=None)


def hour_lines(table):
    groups=table['明藏分组']
    if len(groups)<2 or not any('缺' not in k for k in groups):
        return []
    def fmt(values):
        return '、'.join(map(str,values))
    hits=table['食透杀见且三方均有未冲同字根']
    return ['杀食补时　'+'。'.join(k+'对应'+fmt(v)+'号' for k,v in groups.items())+'。透可兼藏，藏指仅藏，缺指明藏均未见同字。',
            '食透、杀见且日主食杀各有未涉六冲同字根的补时'+('为'+fmt(hits)+'号' if hits else '未见')+'。不据此推定强弱。']
