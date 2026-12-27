"""Compare synthetic batches against saved plans before pooling distinct events."""
import json
import sys
from input_guard import unique_pairs
from outcome_review import PLAN, OBS, count, keyed, prepare, run, report, Mismatch

META={'版本','条件号'}


def snapshot(rows):
    fields=PLAN | META
    if isinstance(rows,list) and rows and isinstance(rows[0],dict) and '源号' in rows[0]:
        fields=fields | {'源号'}
    items=keyed(rows,fields)
    for row in items.values():
        for field in fields-PLAN:
            count(row[field],1)
    plain=[{k:v for k,v in row.items() if k in PLAN} for row in rows]
    plans,_=prepare(plain)
    return items,plans


def overlap(events):
    """Sweep half-open UTC windows, retaining transitive links across groups."""
    windows={}
    unknown=[]
    for i,(row,_) in sorted(events.items()):
        if '源号' not in row:
            unknown.append(i)
            continue
        windows.setdefault(row['源号'],[]).append((row['开始UTC'],row['截止UTC'],i))
    clusters=[]
    for source,spans in sorted(windows.items()):
        current=[]
        end=None
        for start,stop,i in sorted(spans):
            if end is None or start>=end:
                if len(current)>1:
                    clusters.append(dict(源号=source,事件号=current))
                current=[]
                end=stop
            current.append(i)
            end=max(end,stop)
        if len(current)>1:
            clusters.append(dict(源号=source,事件号=current))
    return dict(缺源号=unknown,重叠组=clusters)


def review(data):
    if type(data) is not dict or set(data)!={'批次'}:
        raise ValueError()
    batches=keyed(data['批次'],{'序号','存档','登记','复盘'})
    events={}
    sources={}
    for batch,b in sorted(batches.items()):
        original,_=snapshot(b['存档'])
        current,plan=snapshot(b['登记'])
        if original!=current:
            raise Mismatch('停止计分。登记与存档的版本、条件或内容不一致。')
        obs=keyed(b['复盘'],OBS)
        # Validate every copy before comparing it (in Python True == 1).
        run(dict(登记=list(plan.values()),复盘=b['复盘']))
        for i,row in current.items():
            pair=(row,obs[i])
            if i in events and events[i]!=pair:
                raise Mismatch('停止计分。同一事件的登记或复盘记录冲突。')
            events[i]=pair
            sources.setdefault(i,[]).append(batch)
    check=overlap(events)
    flagged={i for cluster in check['重叠组'] for i in cluster['事件号']}
    check['涉及事件数']=len(flagged)
    groups={}
    for i,(row,actual) in sorted(events.items()):
        group=groups.setdefault((row['条件号'],row['版本']),dict(登记=[],复盘=[]))
        group['登记'].append({k:v for k,v in row.items() if k in PLAN})
        group['复盘'].append(actual)
    return dict(同源核对=check,原始条数=sum(map(len,sources.values())),事件数=len(events),
                来源=[dict(事件号=i,批次=sources[i]) for i in sorted(sources)],
                分组=[dict(条件号=c,版本=v,核对=run(group)) for (c,v),group in sorted(groups.items())])


def markdown(result):
    lines=['# 多批次合成复盘','',f"原始 {result['原始条数']} 条，去重后 {result['事件数']} 个事件。",
           '仅核对所给存档与登记的一致性，无法证明事前登记或各事件独立。','']
    check=result['同源核对']
    lines.append('## 同源时段检查')
    lines.append('')
    if check['缺源号']:
        lines.append('缺少源号，以下事件无法核对来源关系：'+'、'.join(map(str,check['缺源号']))+'。')
    lines.append(f"已知同源时段重叠涉及 {check['涉及事件数']} 个事件。原始计分保留，不能当作独立验证。")
    for cluster in check['重叠组']:
        lines.append(f"- 源 {cluster['源号']} 直接或间接相连的事件 "+'、'.join(map(str,cluster['事件号'])))
    lines+=['','## 事件来源','']
    for src in result['来源']:
        lines.append(f"- 事件 {src['事件号']} 来自批次 "+'、'.join(map(str,src['批次'])))
    for group in result['分组']:
        heading=f"条件 {group['条件号']}，版本 {group['版本']}"
        body=report(group['核对']).splitlines()[1:]
        lines+=['','## '+heading]+['#'+s if s.startswith('#') else s for s in body]
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=review(json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(markdown(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except Mismatch as error:
        sys.exit(str(error))
    except (ValueError,TypeError,OverflowError,RecursionError):
        sys.exit('请核对批次、合成事件编号、存档、登记和复盘字段。')
