"""Compare matched solar-year/month and day/hour candidates without voting."""
import json
import branch_compare
import usage_window
import term_review
import chart_reasoning
from seasonal import describe
from life_stages import render as render_stages
from root_review import render as render_roots
import sys
from bazi_compare import compare
from calendar_core import TimeInputError
from input_guard import unique_pairs
from ten_gods import analyze,POSITIONS


def chart_facts(row):
    facts=dict(row['四柱'])
    facts['日主']=row['分类']['日主']['天干']
    for pos,item in row['分类']['逐柱'].items():
        if pos!='日柱':
            facts[pos+'明干十神']=item['明干']['十神']
        facts[pos+'藏干']='、'.join(h['天干'] for h in item['藏干'])
        facts[pos+'藏干及十神']='、'.join(h['天干']+'（'+h['十神']+'）' for h in item['藏干'])
    return facts


def contrast(rows):
    # Keep candidate indices even when several different conditions agree.
    columns={}
    for index,row in enumerate(rows,1):
        for name,value in chart_facts(row).items():
            columns.setdefault(name,{}).setdefault(value,[]).append(index)
    stable={k:next(iter(v)) for k,v in columns.items() if len(v)==1}
    changes={k:[dict(取值=value,候选编号=ids) for value,ids in groups.items()]
             for k,groups in columns.items() if len(groups)>1}
    return dict(一致项=stable,差异项=changes)


def summary_lines(summary):
    stable=summary['一致项']
    fixed='、'.join(pos+stable[pos] for pos in POSITIONS if pos in stable)
    lines=['## 哪些判断受条件影响','',
           '干支相同的柱位　'+(fixed or '无'),'']
    if '日主' in stable:
        lines.extend(['各候选的日主均为'+stable['日主']+'。',''])
    else:
        lines.extend(['日主随日界改变。即使干支相同，也要按各自日主重查十神。',''])
    lines.extend(['|变化项|取值及对应候选编号|','|---|---|'])
    for name,groups in summary['差异项'].items():
        if name.endswith('藏干'):
            continue  # the next row includes both stems and their labels
        labels=[g['取值']+'〔候选 '+ '、'.join(map(str,g['候选编号']))+'〕' for g in groups]
        lines.append('|'+name+'|'+' / '.join(labels)+'|')
    lines.extend(['','同一组判断须有共同的候选编号。合冲与明藏位置见各盘。',''])
    return lines


def compare_charts(local,zone,fold=None):
    base=compare(local,zone,fold)
    hour=base['连续子时时柱示例']
    grouped={}
    for ym in base['立春交节换年并按十二节换月']:
        for policy,day in base['日柱对照'].items():
            key=(ym['年柱'],ym['月柱'],day,hour['时柱'])
            if key not in grouped:
                pillars=dict(zip(POSITIONS,key))
                grouped[key]=dict(四柱=pillars,起节=ym['起节'],日界条件=[],分类=analyze(pillars))
            grouped[key]['日界条件'].append(policy)
    rows=list(grouped.values())
    summary=contrast(rows)
    changes=[pos for pos in POSITIONS if pos+'明干十神' in summary['差异项']]
    return dict(节段复核=term_review.single(local,zone,fold,rows),交节待核=base['交节待核'],推时所用日干=hour['推时所用日干'],候选=rows,
                明干十神变化位置=changes,候选对照=summary,取用对照=usage_window.compare(rows),地支对照=branch_compare.comparison(rows),推演对照=chart_reasoning.contrast(x['分类'] for x in rows),
                说明='仅按立春交节、十二节换月、当地钟表、连续子时比较。相同四柱合并保留日界条件。不是流派裁决，候选行数不代表概率。')


def report(result):
    lines=['# 合成四柱分类对照','',result['说明'],'']
    edge=result['节段复核']
    if edge['临界节气'] or any(x['秋段'] for x in edge['节段']):
        lines+=[(edge['临界节气']+'（'+edge['临界类别']+'）待核　' if edge['临界节气'] else '')+term_review.details(edge['逐盘']),'']
    if result['交节待核']:
        lines.extend(['**处于交节保护带，年柱与月柱按原配对保留。**',''])
    lines.extend(['推算时干采用的日干为'+result['推时所用日干']+'。',''])
    if len(result['候选'])>1:
        lines+=usage_window.render(result["取用对照"])
        lines.extend(summary_lines(result['候选对照']))
        lines.extend(branch_compare.lines(result['地支对照'],'跨候选地支关系'))
        lines.extend(chart_reasoning.differences(result['推演对照']))
    for index,row in enumerate(result['候选'],1):
        data=row['分类']
        lines.extend([f"## 候选 {index} · {'、'.join(row['日界条件'])}",'',
                      '|位置|干支|明干阴阳五行|相对日主|藏干及十神|',
                      '|---|---|---|---|---|'])
        for pos,item in data['逐柱'].items():
            top=item['明干']
            hidden='、'.join(x['天干']+'（'+x['十神']+'）' for x in item['藏干'])
            label=top.get('十神','日主')
            lines.append(f"|{pos}|{item['干支']}|{top['阴阳']}{top['五行']}|{label}|{hidden}|")
        lines.extend(['','表层计数　'+'、'.join(f'{k} {v}' for k,v in data['表层五行计数'].items()),''])
        lines.extend(chart_reasoning.render(data))
        lines.extend(describe(data))
        lines.extend(render_roots(data))
        lines.extend(render_stages(data['十二长生']))
        links=data['明藏定位']
        month=links['月令资料']
        lines.extend(['月支为'+month['月支']+'，以下仅核对明藏位置。','',
                      '|月支藏干|年、月、时干同字位置|与日干同字|','|---|---|---|'])
        for h in month['月支所藏']:
            matches='、'.join(h['年月时同字位置']) or '未见'
            lines.append(f"|{h['藏干']}|{matches}|{'是' if h['与日干同字'] else '否'}|")
        lines.append('')
        for group in ('明藏同字','同五行异字'):
            matches=[f"{m['明干位置']}{m['明干']} 对 {m['藏干位置']}{m['地支']}藏{m['藏干']}" for m in links[group]]
            lines.extend([group+'　'+('、'.join(matches) or '未见'),''])
        lines.extend(['同五行异字不作同字透出，不按条数评定通根强弱。',''])
        lines.append('明字组合（仅列共现，不判合化）')
        lines.append('')
        for match in data['明字组合']:
            detail='、'.join(k+v for k,v in match['位置'].items())
            lines.append('- '+match['类型']+'　'+detail)
        if not data['明字组合']:
            lines.append('四类检索均未匹配。')
        lines.append('')
    if result['明干十神变化位置']:
        lines.extend(['不同候选中，明干十神发生变化的位置有'+'、'.join(result['明干十神变化位置'])+'。',''])
    lines.append('藏干按天干顺序展示，不赋权重。表层计数不含藏干，不能据此判定旺衰、喜忌或现实吉凶。')
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=compare_charts(**json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError):
        sys.exit('请核对当地时间、时区、重复时段选项及字段。')
