"""Run separate chart and aspect pipelines, then join by source, fold and instant."""
from bisect import bisect_right
from datetime import datetime, timedelta
from decimal import Decimal
import json
import sys
from aspect_matrix import calculate as matrix, report as matrix_report
from calendar_core import TimeInputError
from chart_groups import render as chart_report
from input_guard import unique_pairs
from scenarios import analyze

NOTE = ('两条计算路径分别运行，共用出生时间与时区。节气与太阳星座共用历法黄经，'
        '地心相位另算坐标。十神与相位没有共同量尺，不合并打分或投票。')


def join(east,west):
    # Keep the original row as the only authority for clock and day-rule pairings.
    lookup={}
    for case in east['情境']:
        parts=[]
        for part in case['经度分段']:
            tracks={}
            for n,seg in enumerate(part['区间'],1):
                if 'fold' in seg:
                    starts,rows=tracks.setdefault(seg['fold'],([],[]))
                    starts.append(seg['起'])
                    rows.append((n,seg))
            parts.append((part['分段'],tracks))
        lookup[case['编号']]=parts
    linked=[]
    civil={}
    seen=set()
    for sample in west['样本']:
        sid=sample['编号']
        for origin in sample['来源']:
            group,t,fold=origin['情境'],origin['当地时间'],origin['fold']
            for part,tracks in lookup[group]:
                starts,rows=tracks[fold]
                i=bisect_right(starts,t)-1
                if i<0 or t>=rows[i][1]['止不含']:
                    raise ValueError('unmatched branch')
                n,seg=rows[i]
                utc=datetime.fromisoformat(t)-timedelta(seconds=seg['UTC偏移秒'])
                if utc!=datetime.fromisoformat(sample['UTC']).replace(tzinfo=None):
                    raise ValueError('UTC mismatch')
                linked.append(dict(样本=sid,情境=group,分段=part,区间序号=n,fold=fold))
                seen.add((group,part,n))
                for branch in seg['条件行']:
                    if not seg['交节待核']:
                        key=(sid,branch['日界'])
                        civil.setdefault(key,{})[group]=branch['盘号']['民用时']
    omitted=[]
    for case in east['情境']:
        for part in case['经度分段']:
            for n,seg in enumerate(part['区间'],1):
                key=(case['编号'],part['分段'],n)
                if 'fold' in seg and key not in seen:
                    omitted.append(dict(情境=key[0],分段=key[1],区间序号=n))
    examples=[]
    for (sid,policy),groups in civil.items():
        if len(set(groups.values()))>1:
            examples.append(dict(样本=sid,日界=policy,分组=[dict(情境=g,民用时盘号=c) for g,c in groups.items()]))
    return linked,omitted,examples


def calculate(scenarios,bodies,targets,profiles):
    # Match the clock API's floating longitude and the matrix API's exact decimal orbs.
    def longitude(v):
        return float(v) if isinstance(v,Decimal) else v
    if not isinstance(scenarios,list) or any(not isinstance(s,dict) for s in scenarios):
        raise ValueError()
    scenarios=[dict(s) for s in scenarios]
    for s in scenarios:
        if 'longitude_east' in s:
            x=s['longitude_east']
            s['longitude_east']=[longitude(v) for v in x] if isinstance(x,list) else longitude(x)
    east=analyze(scenarios,'charts')
    clocks=[{k:v for k,v in s.items() if k not in ('longitude_east','cross_180')} for s in scenarios]
    west=matrix(clocks,bodies,targets,profiles)
    links,omitted,examples=join(east,west)
    differences=[]
    for pair in west['配对']:
        for target in pair['目标对照']:
            ids=target['同点方案分歧编号']
            if ids:
                differences.append(dict(天体=pair['天体'],目标度=target['目标度'],样本编号=ids))
    return dict(四柱=east,相位=west,同点索引=links,未覆盖有效区间=omitted,
                同刻民用盘分歧=examples,同点容许度分歧=differences,说明=NOTE)


def report(data):
    east,west=data['四柱'],data['相位']
    lines=['# 四柱与相位联合复核','',NOTE,'','## 输入与分歧','',
           f"有效 UTC 样本 {west['不同UTC数']} 个，关联到四柱区间的记录 {len(data['同点索引'])} 条。"
           '跨经线分段和重复来源会增加关联条数，不增加观测次数。','']
    if data['未覆盖有效区间']:
        lines.append(f"有 {len(data['未覆盖有效区间'])} 个有效四柱区间没有相位采样点，不能借用相邻结果。")
    if data['同刻民用盘分歧']:
        example=data['同刻民用盘分歧'][0]
        parts='、'.join(f"情境 {p['情境']} 对应盘 {p['民用时盘号']}" for p in example['分组'])
        lines.append(f"同刻反例　样本 #{example['样本']} 按{example['日界']}，{parts}。"
                     '同一份地心坐标可以对应不同的当地四柱。')
    if data['同点容许度分歧']:
        example=data['同点容许度分歧'][0]
        lines.append(f"方案反例　样本 #{example['样本编号'][0]} 的{'、'.join(example['天体'])}"
                     f"对 {example['目标度']}° 的偏差相同，改变容许度后状态不同。")
    if east['待核边界']:
        lines.append('四柱边界待核　'+'、'.join(east['待核边界'])+'。')
    lines += ['', '## 同点来源举例','',
              '每个情境及经度分段列首个样本。区间序号从 1 起，详细日界、钟面与盘号见该区间条件行。','',
              '|样本|UTC|情境|当地时间|fold|经度分段|区间序号|','|---|---|---|---|---|---|---|']
    shown=set()
    for ref in data['同点索引']:
        key=(ref['情境'],ref['分段'],ref['fold'])
        if key in shown:
            continue
        shown.add(key)
        point=west['样本'][ref['样本']-1]
        local=next(s['当地时间'] for s in point['来源'] if s['情境']==ref['情境'] and s['fold']==ref['fold'])
        lines.append(f"|{point['编号']}|{point['UTC']}|{key[0]}|{local}|{key[2]}|{key[1]}|{ref['区间序号']}|")
    if not shown:
        lines=lines[:lines.index('## 同点来源举例')]+['没有可关联的有效样本。']
    for section in (chart_report(east),matrix_report(west)):
        lines.append('')
        lines.extend('#'+s if s.startswith('#') else s for s in section.splitlines())
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=calculate(**json.load(sys.stdin,object_pairs_hook=unique_pairs,parse_float=Decimal))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except ImportError:
        sys.exit('未完成联合复核。有效时段的相位计算需已有 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,IndexError,RecursionError):
        sys.exit('请核对情境、经度、时段、天体、目标角和容许度方案。')
