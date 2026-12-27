"""Read conditional support/suppression and counteraction under named premises only."""
from stem_context import relation

FIELDS=('日主扶助明干','日主抑泄耗明干','月藏与日主取向相反','扶助干另受克','抑泄耗干另受克','调候与扶抑同位')
SIDE={'生':'抑泄耗','同类':'扶助','克':'抑泄耗','受生于':'扶助','受克于':'抑泄耗'}


def inspect(d,balance):
    usage=d['推演核对']['取用对读']
    ledger=usage['证据索引']
    climate=usage['季节对读']
    shared=set(climate['明干']+climate['藏干'])
    visible=balance['明干逐位']
    def view(a,exclude=None):
        out={}
        for key,x in ledger.items():
            if key==exclude:
                continue
            rel=relation(a,x['干'])
            out[key]=dict(方向=SIDE[rel],关系=rel,明干=x['层次']=='明',调候同位=key in shared)
        return out
    day=view(d['日主']['天干'])
    comparisons=[]
    for m in usage['月令起点'] or []:
        check=view(m['月藏'],m['起点'])
        diff=[k for k,t in check.items() if day[k]['方向']!=t['方向']]
        comparisons.append(dict(起点=m['起点'],月藏=m['月藏'],相对月藏=check,不同方向=diff,
                                 明干不同方向=[k for k in diff if check[k]['明干']],明透=m['明透']))
    options={}
    top_missing=[p for p in d['未提供'] if p!='日柱']
    for side in ('扶助','抑泄耗'):
        keys=[k for k,r in day.items() if r['方向']==side]
        shown=[k for k in keys if day[k]['明干']]
        rows=[]
        for k in shown:
            p=ledger[k]['柱位']
            x=visible[p]
            threats=[]
            for q in x['另受克']:
                threats.append(dict(克制位=q,克制干=visible[q]['干'],涉合=visible[q]['涉合'],
                                    再受克=[r for r in visible[q]['另受克'] if r!=p]))
            rows.append(dict(位置=k,同字根=x['根位']['同字'],未涉刑冲同字根=x['根位']['未涉刑冲'],
                             涉合=x['涉合'],受制=threats))
        options[side]=dict(前提='若另有依据判身弱' if side=='扶助' else '若另有依据判身强',
                           明干=rows,仅查藏位=[k for k in keys if not day[k]['明干']],取用=None)
    def label(items):
        return '、'.join(items) or ('缺干待核' if top_missing else '未见')
    flags={}
    for s,path in options.items():
        flags['日主'+s+'明干']=label(r['位置'] for r in path['明干'])
        flags[s+'干另受克']=label(r['位置'] for r in path['明干'] if r['受制'])
    flags['月藏与日主取向相反']=label(r['月藏'] for r in comparisons if r['明干不同方向']) if comparisons else '缺月柱'
    flags['调候与扶抑同位']=('、'.join(k+day[k]['方向'] for k in day if k in shared) or
                         ('缺柱待核' if d['未提供'] else '未见')) if climate['状态']=='有对读条目' else climate['状态']
    return dict(核查项=flags,日主逐位=day,扶抑假设=options,月藏对照=comparisons,调候主题=climate['主题'],
                取用=None,病药成立=None)


def render(v):
    out=[]
    for side,path in v['扶抑假设'].items():
        if path['明干']:
            label='、'.join(t['位置'] for t in path['明干'])
            out.append(path['前提']+'，可查'+side+'方向的'+label+'，尚未确定适用。')
    for p in v['月藏对照']:
        if p['明干不同方向']:
            k=p['明干不同方向'][0]
            out.append('以'+k+'为例，对日主列入'+v['日主逐位'][k]['方向']+'，对'+p['起点']+'列入'+p['相对月藏'][k]['方向']+'。')
    overlap=[k for k,t in v['日主逐位'].items() if t['调候同位']]
    if overlap:
        out.append(v['调候主题']+'调候与扶抑共用'+'、'.join(overlap)+'，不重复计证。')
    return out
