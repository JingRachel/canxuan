"""Month hypotheses stay separate. Textual matches never select a winning pattern."""
from itertools import combinations
from stem_context import SLOTS,relation

# day (or wildcard), month, required visible, excluded visible, complete triple, reading
CHANGE=(
 ('*','寅','丙','甲','','寅月甲不透而丙透'),
 ('丁','亥','','','亥卯未','丁亥官与印'),
 ('己','申','壬','庚','','己申伤官与财'),
 ('辛','寅','丙','','','辛寅财与官'),
 ('壬','戌','辛','','','壬戌杀与印'),
 ('癸','寅','丙','甲','寅午戌','癸寅伤官与财'),
 ('乙','寅','戊','','寅午戌','乙寅劫与食伤生财'),
 ('丙','寅','','甲','寅午戌','丙寅印与劫'),
 ('丙','申','壬','庚','申子辰','丙申财与杀'))
PAIRS=(('辛','寅','甲丙','财生官','通根与官势'),('戊','申','庚壬','食生财','日主能否任泄'),
       ('癸','未','乙己','食制杀','身强与制杀是否适宜'),('壬','未','乙己','伤克官','官伤有无通关'),
       ('甲','辰','戊壬','财克印','壬为外透，另查财印间隔'))
FIELDS=('月令变化例','月令并透例','配合与救应同起点','配合与救应仅分见','明透限定未收救应','月藏起点有救应')


def inspect(d,patterns,needed):
    rows=d['逐柱']
    day=d['日主']['天干']
    month=rows.get('月柱',{})
    b=month.get('地支')
    visible={p:r['明干']['天干'] for p,r in rows.items() if p!='日柱'}
    gaps=[p for p in SLOTS if p not in visible and p!='日柱']
    def sites(a):
        return [p for p in visible if visible[p]==a]
    origins={}
    for h in month.get('藏干',[]):
        a=h['天干']
        fits=[x for x in patterns['路径'] if x['月藏']==a and x['配合明干']=='明干齐见']
        choices=[x for x in needed['分支'] if x['月藏']==a and x['状态']=='明干条件齐见']
        origins[a]=dict(十神=h['十神'],同字透位=sites(a),配合=[x['条件'] for x in fits],
                        配合待核=[x['仍待核'] for x in fits],救应编号=[x['编号'] for x in choices],
                        救应规则=[x['规则'] for x in choices],定格=None)
    changes=[]
    branches={r['地支'] for r in rows.values()}
    for who,mo,want,exclude,trio,name in CHANGE:
        if b!=mo or who not in ('*',day):
            continue
        missing=[a for a in want if not sites(a)]
        blocked=[a for a in exclude if sites(a)]
        absent=[z for z in trio if z not in branches]
        refs=[x['编号'] for x in d['地支复核']['关系'] if x['类别']=='三合齐字'
              and x['组合']==trio and '月柱' in x['位置']]
        state=('不符' if blocked or len(missing)>len(gaps) or len(absent)>len(d['未提供'])
               else '缺柱待核' if missing or absent or (exclude and gaps) else '字位齐见')
        changes.append(dict(论例=name,须透={a:sites(a) for a in want},须不透=exclude,反例明干=blocked,
                            三合=trio,三合号=refs,缺支=absent,状态=state,变化成立=None))
    pairs=[]
    for who,mo,chars,name,pending in PAIRS:
        if (day,b)!=(who,mo):
            continue
        miss=[a for a in chars if not sites(a)]
        pairs.append(dict(论例=name,并透={a:sites(a) for a in chars},外透字=[a for a in chars if a not in origins],
                         关系=relation(*chars),待核=pending,纯杂=None,
                         状态='字位齐见' if not miss else '缺柱待核' if len(miss)<=len(gaps) else '不符'))
    fit={a for a,v in origins.items() if v['配合']}
    saved={a for a,v in origins.items() if v['救应编号']}
    matched=[a for a in origins if a in fit & saved]
    separate=bool(fit and saved and not matched)
    removed=[a for a in origins if a in saved and not sites(a)]
    diffs=[]
    for x,y in combinations(origins,2):
        def only(a,c):
            return [k for k in origins[a]['救应规则'] if k not in origins[c]['救应规则']]
        diffs.append(dict(两起点=[x,y],独有规则={x:only(x,y),y:only(y,x)},
                          共用规则=sorted(set(origins[x]['救应规则']) & set(origins[y]['救应规则']))))
    def mark(values):
        return '、'.join(values) or ('缺月柱' if not b else '缺柱待核' if d['未提供'] else '未见')
    flags=[mark(x['论例'] for x in group if x['状态']=='字位齐见') for group in (changes,pairs)]
    flags.extend([mark(matched),mark(['已见'] if separate else []),mark(removed),mark(a for a in origins if a in saved)])
    return dict(逐藏=origins,变化例=changes,并透例=pairs,两两对照=diffs,配合救应同见=matched,
                仅分见=separate,限同字透出未收=removed,核查项=dict(zip(FIELDS,flags)),定格=None)


def describe(v,short=False):
    lines=[]
    if v['仅分见']:
        fit='、'.join(a for a,x in v['逐藏'].items() if x['配合'])
        saved='、'.join(a for a,x in v['逐藏'].items() if x['救应编号'])
        lines.append('月藏'+fit+'见配合，月藏'+saved+'见救应候选。两者起点不同，不能合判。')
    if short:
        return lines
    for x in v['变化例']:
        if x['状态']=='字位齐见':
            lines.append('《论用神变化》'+x['论例']+'的字位齐见，未判变化成立。')
    for x in v['并透例']:
        if x['状态']=='字位齐见':
            lines.append('《论用神纯杂》'+x['论例']+'，'+'、'.join(a+'见于'+'及'.join(p) for a,p in x['并透'].items())+
                         '。仍查'+x['待核']+'。')
    if v['限同字透出未收']:
        lines.append('若只查同字透出的月藏，所见救应中以'+'、'.join(v['限同字透出未收'])+'为起点的路径暂不纳入。此为对照，未选取格法。')
    return lines


def hours(rows,views):
    result={}
    for r,v in zip(rows,views):
        for a,x in v['月令起点复核']['逐藏'].items():
            z=result.setdefault(a,dict(同字透出=[],配合=[],救应=[],三项同见=[],逐时=[]))
            no=r['盘号']
            for k in ('配合','救应'):
                if x['配合' if k=='配合' else '救应编号']:
                    z[k].append(no)
            if x['同字透位']:
                z['同字透出'].append(no)
            if x['同字透位'] and x['配合'] and x['救应编号']:
                z['三项同见'].append(no)
            z['逐时'].append(dict(补时号=no,时柱=r['时柱'],透位=x['同字透位'],配合=x['配合'],救应=x['救应规则']))
    return result


def hour_lines(table):
    lines=[]
    for a,x in table.items():
        if not all(x[k] for k in ('同字透出','配合','救应')):
            continue
        match='、'.join(map(str,x['三项同见']))
        lines.append('月藏'+a+'的同字透出、配合和救应候选'+('同见于补时号'+match if match else '分别可见，但没有一个补时号兼具三项')+'。')
    return lines
