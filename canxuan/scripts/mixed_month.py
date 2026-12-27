"""Local examples in 论杂气如何取用. Keep simultaneous readings independent."""
from itertools import combinations

FIELDS=('月藏透出字集','月藏多透','月藏透出并三合','杂气论例')
# Day and month branch, visible stems, require complete monthly triple, reading, check.
RULES=(
 ('甲辰','癸',True,'相成','癸印与申子辰水印假设同向。'),
 ('丙辰','癸乙',False,'相成','癸官生乙印，另核辰中戊土。'),
 ('甲丑','己辛',True,'相成','己财生辛官，巳酉丑齐，另查日主能否承受。'),
 ('壬未','己',True,'相背','己官与亥卯未木局假设相克，另查印制伤或财通关的条件。'),
 ('甲辰','戊癸',False,'相背','戊财与癸印有五合关系，另核位置、争合与救应，不直接判两失。'),
 ('甲辰','戊壬',False,'相背','戊财克壬印。若分居年时，另核中间有无通关或制财条件。'),
 ('癸辰','戊',True,'相克可相成','戊官克申子辰所会之水，正文按官制劫举例，仍须核对力量。'),
 ('丙辰','戊壬',False,'相克可相成','戊食神制壬杀，须查是否制过及财印配置。'),
)


def inspect(day,rows,store):
    group=day+store['月支']
    visible={}
    for pos,row in rows.items():
        if pos!='日柱':
            visible.setdefault(row['干支'][0],[]).append(pos)
    exact={x['月藏']:x['同字透出'] for x in store['逐藏'] if x['同字透出']}
    triple=bool(store['月支三合'])
    missing=store['缺柱']
    gaps=[p for p in missing if p!='日柱']
    examples=[]
    def add(chars,kind,note):
        examples.append(dict(类型=kind,明干={s:visible[s] for s in chars},说明=note))
    for key,chars,need,kind,note in RULES:
        if key==group and all(s in visible for s in chars) and (not need or triple):
            add(chars,kind,note)
    if group=='甲戌' and '辛' in visible and '丁' in visible:
        add('辛丁','原例未齐','辛官与丁伤官并见。按干支阴阳配对，年时两支均为阴，日支不能同时补寅和午，不按三合齐字处理。')
    if group=='甲辰' and '壬' in visible:
        if '丙' in visible:
            note=('申子辰齐，正文可再议丙泄秀，徐注仍要求看干位。' if triple else
                  '丙可泄秀，也可能助辰中戊，申子辰尚未齐。')
            if rows.get('年柱',{}).get('干支','').startswith('丙') and '月柱' in visible['壬']:
                note+='徐注特举丙年壬辰月，壬制丙须另核。'
            add('壬丙','位置待核',note)
        elif store['月支六冲']:
            add('壬','冲根待核','辰戌冲，'+('缺明干，不能确认不露丙。' if gaps else
                                   '未露丙，另核壬的根位，不径断印格失效。'))
    def mark(hit,pending):
        return '已见' if hit else ('缺柱待核' if pending else '未见')
    flags=dict(月藏透出字集='、'.join(exact) or '暂未见',
               月藏多透=mark(len(exact)>=2,gaps),
               月藏透出并三合=mark(exact and triple,missing),
               杂气论例='、'.join(''.join(x['明干'])+'·'+x['类型'] for x in examples) or
                       ('缺柱待核' if missing else '未匹配'))
    return dict(同字透位=exact,并透字对=list(map(''.join,combinations(exact,2))),
                论例=examples,核查项=flags,全局喜忌=None)


def render(v):
    lines=[]
    if v['并透字对']:
        lines.append('月藏并透　'+'、'.join(v['并透字对'])+'。按不同藏干配对，同字多见只计一次。')
    for e in v['论例']:
        positions='、'.join(k+'在'+'及'.join(p) for k,p in e['明干'].items())
        lines.append('《论杂气如何取用》'+e['类型']+'　'+positions+'。'+e['说明'])
    if v['论例']:
        lines.append('以上只核局部条件，论例可并存，不据此定全局喜忌。')
    return lines
