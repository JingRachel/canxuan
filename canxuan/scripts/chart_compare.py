"""Compare explicitly supplied pillar alternatives. Candidate numbers follow input order."""
import json
import branch_compare
import usage_window
import sys
from input_guard import unique_pairs
from ten_gods import POSITIONS,run
from chart_reasoning import contrast,differences,render,summarize


def compare(data):
    if type(data) is not dict or set(data)!={'charts'} or type(data['charts']) is not list or len(data['charts'])<2:
        raise ValueError()
    charts=[]
    for spec in data['charts']:
        if type(spec) is not dict or 'pillars' not in spec:
            raise ValueError()
        charts.append(run(spec))
    baseline=charts[0]
    out=[]
    for i,chart in enumerate(charts,1):
        changes=[]
        for p in POSITIONS:
            old=baseline['逐柱'].get(p,{}).get('干支')
            new=chart['逐柱'].get(p,{}).get('干支')
            if old!=new:
                changes.append(dict(柱位=p,原值=old,现值=new))
        out.append(dict(候选编号=i,相对首盘变化=changes,分类=chart))
    return dict(候选=out,取用对照=usage_window.compare(out),地支对照=branch_compare.comparison(out),推演对照=contrast(charts))


def report(result):
    lines=['# 已知四柱的条件对照','',
           '按输入顺序编号。未提供的柱位保留为空，未反查出生日期。内容相同的行不代表独立证据。','',
           '|候选|年柱|月柱|日柱|时柱|日干|相对首盘变化的柱位|','|---|---|---|---|---|---|---|']
    for item in result['候选']:
        d=item['分类']
        values=[d['逐柱'].get(p,{}).get('干支','未提供') for p in POSITIONS]
        changes='、'.join(x['柱位'] for x in item['相对首盘变化']) or '无'
        lines.append('|'+str(item['候选编号'])+'|'+'|'.join(values+[d['日主']['天干'],changes])+'|')
    lines+=['']+differences(result['推演对照'])
    lines+=branch_compare.lines(result['地支对照'],'跨候选地支关系')
    lines+=usage_window.render(result["取用对照"])
    stable=result['推演对照']['一致项']
    if stable:
        lines+=['### 各盘相同的依据','']+['- '+k+'　'+v for k,v in stable.items()]+['']
    for item in result['候选']:
        d=item['分类']
        view=summarize(d)
        lines+=[f"## 候选 {item['候选编号']}",'']
        lines+=['- '+k+'　'+view[k] for k in ('印比明干','克泄耗明干','根位冲合','月支冲合')]
        lines+=['']+render(d)
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=compare(json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except (ValueError,TypeError,OverflowError,RecursionError):
        sys.exit('请提供至少两份含已知柱位的候选，核对字段、重复键、日干和干支配对。')
