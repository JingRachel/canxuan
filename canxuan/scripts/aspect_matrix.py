"""Compare fixed geocentric aspect targets across alternative windows and orb tables."""
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import combinations
import json
import sys
from aspect_window import centers, spans
from aspects import ANGLES, MODEL_MARGIN, NAMES, number, orb_state
from calendar_core import UTC, TimeInputError
from input_guard import unique_pairs
from planets import at_utc
from time_window import window

NOTE = ('每个有效分支按分钟采样并补末秒。相同 UTC 共用地心黄经。'
        '不同配对、目标及方案不是独立证据。只比较有效采样点，不推断点间状态或事件。')


def records(items, required, optional=()):
    if not isinstance(items,list) or not items:
        raise ValueError()
    seen=set()
    for item in items:
        if not isinstance(item,dict) or not required<=set(item)<=required|set(optional):
            raise ValueError()
        key=item['id']
        if type(key) is not int or key<=0 or key in seen:
            raise ValueError()
        seen.add(key)
        yield item


def timeline(scenarios):
    sources={}
    cases=[]
    for item in records(scenarios,{'id','start','end','zone'},['fold']):
        args={k:v for k,v in item.items() if k!='id'}
        data=window(**args)
        segments=spans(data.pop('区间'))
        ids=set()
        for segment in segments:
            if 'fold' not in segment:
                continue
            offset=timedelta(seconds=segment['UTC偏移秒'])
            start,stop=(datetime.fromisoformat(segment[k]) for k in ('起','止不含'))
            for local in centers(start,stop):
                utc=(local-offset).replace(tzinfo=UTC)
                if not 1901<=utc.year<=2099:
                    raise TimeInputError('有效 UTC 样本须在 1901–2099 年内。')
                sources.setdefault(utc,[]).append(dict(情境=item['id'],当地时间=local.isoformat(),
                                                      fold=segment['fold']))
                ids.add(utc)
        cases.append(dict(编号=item['id'],区间=segments,时刻=ids,**{k:data[k] for k in
                          ('不存在秒数','单一秒数','重复秒数')}))
    order=sorted(sources)
    index={t:i for i,t in enumerate(order,1)}
    for case in cases:
        case['样本编号']=sorted(index[t] for t in case.pop('时刻'))
    return cases, [dict(编号=index[t],UTC=t.isoformat(),来源=sources[t]) for t in order]


def summarize(states, indices):
    seen=sorted({states[i-1] for i in indices})
    fixed=seen[0] if len(seen)==1 and seen[0] in ('范围内','范围外') else None
    return dict(已见状态=seen,样本一致状态=fixed)


def compare_pair(pair, samples, cases, targets, profiles):
    a,b=pair
    arcs=[]
    for point in samples:
        lon=point['黄经']
        distance=abs(Decimal(str(lon[a]))-Decimal(str(lon[b])))
        arcs.append(min(distance,360-distance))
    indices=range(1,len(samples)+1)
    deviations={t:[abs(x-t) for x in arcs] for t in targets}
    matrix=[]
    for ident,orbs in profiles:
        checks=[]
        columns={}
        for t,values in deviations.items():
            orb=orbs.get(str(t))
            states=[orb_state(d,orb,MODEL_MARGIN) for d in values]
            columns[t]=states
            checks.append(dict(目标度=t,容许度=None if orb is None else float(orb),
                               **summarize(states,indices),
                               分情境=[dict(编号=c['编号'],**summarize(states,c['样本编号']))
                                      for c in cases if c['样本编号']]))
        # A signature applies only to the exact samples listed, never an interval.
        signatures={}
        for i in indices:
            key=tuple(columns[t][i-1] for t in targets)
            signatures.setdefault(key,[]).append(i)
        matches=[]
        for key,ids in signatures.items():
            inside=[t for t,state in zip(targets,key) if state=='范围内']
            edge=[t for t,state in zip(targets,key) if state=='临界待核']
            matches.append(dict(样本编号=ids,范围内=inside,临界待核=edge,
                                同时多目标=len(inside)>1))
        matrix.append(dict(编号=ident,核对=checks,同点组合=matches))
    sensitivity=[]
    for j,t in enumerate(targets):
        # Evaluate the same point under all supplied rules before summarizing.
        supplied=[(pid,o[str(t)]) for pid,o in profiles if str(t) in o]
        changed=[]
        if len(supplied)>1:
            for i,d in enumerate(deviations[t],1):
                if len({orb_state(d,v,MODEL_MARGIN) for _,v in supplied})>1:
                    changed.append(i)
        fixed={m['核对'][j]['样本一致状态'] for m in matrix}
        sensitivity.append(dict(目标度=t,相位=ANGLES[t],最小偏差度=float(min(deviations[t])),
                                最大偏差度=float(max(deviations[t])),可比方案=[p for p,_ in supplied],
                                同点方案分歧编号=changed,全方案样本一致状态=next(iter(fixed)) if len(fixed)==1 else None))
    return dict(天体=list(pair),目标对照=sensitivity,方案=matrix)


def calculate(scenarios,bodies,targets,profiles):
    if (not isinstance(bodies,list) or len(bodies)<2 or any(n not in NAMES for n in bodies)
        or len(set(bodies))!=len(bodies) or not isinstance(targets,list) or not targets
        or any(type(t) is not int or t not in ANGLES for t in targets) or len(set(targets))!=len(targets)):
        raise ValueError()
    bodies=[b for b in NAMES if b in bodies]
    targets=sorted(targets)
    rules=[]
    for p in records(profiles,{'id','orbs'}):
        orbs=p['orbs']
        if not isinstance(orbs,dict) or not set(orbs)<={str(t) for t in targets}:
            raise ValueError()
        rules.append((p['id'],{k:number(v,180) for k,v in orbs.items()}))
    cases,samples=timeline(scenarios)
    for point in samples:
        values=at_utc(datetime.fromisoformat(point['UTC']),True,selected=bodies)['天体']
        point['黄经']={b:values[b]['黄经'] for b in bodies}
    pairs=[compare_pair(pair,samples,cases,targets,rules)
           for pair in combinations(bodies,2)] if samples else []
    return dict(情境=cases,无有效时刻=[c['编号'] for c in cases if not c['样本编号']],
                部分跳时=[c['编号'] for c in cases if c['样本编号'] and c['不存在秒数']],
                来源记录数=sum(len(p['来源']) for p in samples),不同UTC数=len(samples),
                样本=samples,配对=pairs,说明=NOTE)


def report(result):
    lines=['# 多天体与容许度方案对照','',NOTE,'',
           f"采样记录 {result['来源记录数']} 条，按 UTC 合并为 {result['不同UTC数']} 个时刻，共 {len(result['配对'])} 对天体。",'']
    for name in ('无有效时刻','部分跳时'):
        if result[name]:
            lines.append(name+'的情境　'+'、'.join(map(str,result[name])))
    if not result['配对']:
        return '\n'.join(lines+['没有有效时刻，未计算相位。'])
    lines += ['','## 范围与方案分歧','',
              '|天体对|目标|偏差范围（度）|各方案已见状态|相同样本上方案有分歧的点数|',
              '|---|---|---|---|---|']
    overlaps=[]
    for pair in result['配对']:
        label='、'.join(pair['天体'])
        for j,item in enumerate(pair['目标对照']):
            statuses=[]
            for rule in pair['方案']:
                check=rule['核对'][j]
                orb='未设' if check['容许度'] is None else str(check['容许度'])+'°'
                statuses.append(f"{rule['编号']}（{orb}）"+'、'.join(check['已见状态']))
            count=str(len(item['同点方案分歧编号'])) if len(item['可比方案'])>=2 else '不足两套'
            lines.append(f"|{label}|{item['目标度']}°|{item['最小偏差度']}–{item['最大偏差度']}|{' / '.join(statuses)}|{count}|")
        for rule in pair['方案']:
            for match in rule['同点组合']:
                if match['同时多目标']:
                    targets='、'.join(str(n)+'°' for n in match['范围内'])
                    ids=match['样本编号']
                    overlaps.append(f"- {label}，方案 {rule['编号']}，{targets} 同时在范围内，共 {len(ids)} 点，首例 #{ids[0]}。")
    lines += ['', '## 各方案和有效样本都一致的判断', '']
    fixed=[]
    for pair in result['配对']:
        for target in pair['目标对照']:
            state=target['全方案样本一致状态']
            if state:
                fixed.append(f"- {'、'.join(pair['天体'])} {target['目标度']}°　{state}")
    lines.extend(fixed or ['没有同时满足全部条件的明确判断。'])
    lines += ['', '## 同一时刻的多目标重叠','',*(overlaps or ['未见两个目标同时落在范围内。临界点另列。']),
              '', '## 各情境的差异','']
    for pair in result['配对']:
        for rule in pair['方案']:
            for check in rule['核对']:
                groups=check['分情境']
                if len({tuple(c['已见状态']) for c in groups})>1:
                    parts=[str(c['编号'])+' 号情境 '+ '、'.join(c['已见状态']) for c in groups]
                    lines.append(f"- {'、'.join(pair['天体'])} {check['目标度']}°，方案 {rule['编号']}　"+' / '.join(parts))
    if lines[-1]=='':
        lines.append('没有可列的状态集合差异。只有一个有效情境时无法跨组比较。')
    shared=[p for p in result['样本'] if len(p['来源'])>1]
    if shared:
        first=shared[0]
        origins='、'.join(str(x['情境']) for x in first['来源'])
        lines += ['',f"有 {len(shared)} 个 UTC 时刻被重复引用。首例 #{first['编号']} 为 {first['UTC']}，来自情境 {origins}。"]
    lines += ['', '样本编号只在本次结果中有效。详细 UTC、当地时间、回拨分支和黄经见 JSON。']
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        data=calculate(**json.load(sys.stdin,object_pairs_hook=unique_pairs,parse_float=Decimal))
        print(report(data) if sys.argv[1:] else json.dumps(data,ensure_ascii=False))
    except ImportError:
        sys.exit('多天体试算需已有 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对 scenarios、bodies、targets 和 profiles。情境与方案分别使用唯一正整数编号。')
