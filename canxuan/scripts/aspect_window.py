"""Sample one fixed aspect in valid civil-time branches. No event interpolation."""
from datetime import datetime, timedelta
from decimal import Decimal
from functools import lru_cache
import json
import sys
from aspect_trend import OFFSETS, evaluate
from aspects import ANGLES, NAMES, number
from calendar_core import UTC, TimeInputError
from input_guard import unique_pairs
from motion import classify, delta
from planets import at_utc
from time_window import window

SECOND = timedelta(seconds=1)
MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)
NOTE = ('当地时段起含止不含。各有效分支按一分钟采样，补取末秒。'
        '相位趋势参考中心前后各三小时，运动趋势参考前后各十二小时。'
        '辅助点不计入出生时段。样本一致不保证点间不变，不推定精确成相或转向时刻。')


def spans(rows):
    # Ignore unrelated calendar sector changes but never bridge a gap or a fold.
    out = []
    last = {}
    for row in rows:
        key = tuple(row.get(k) for k in ('fold','UTC偏移秒','重复时段'))
        if key in last and last[key]['止不含']==row['起']:
            last[key]['止不含']=row['止不含']
        else:
            item = {k:v for k,v in row.items() if k in
                    ('起','止不含','fold','重复时段','UTC偏移秒','状态')}
            out.append(item)
            last[key]=item
    return out


def centers(start, stop):
    t = start
    while t < stop:
        yield t
        t += MINUTE
    if t-MINUTE != stop-SECOND:
        yield stop-SECOND


def sample(utc, lookup, bodies, target, orb):
    points = [lookup(utc+h*HOUR) for h in OFFSETS]
    trend = evaluate(points,target,orb)
    before, after = lookup(utc-12*HOUR), lookup(utc+12*HOUR)
    motion = {body:classify(before[i],points[2][i],after[i]) for i,body in enumerate(bodies)}
    return dict(中心UTC=utc.isoformat(),黄经=dict(zip(bodies,points[2])),
                短弧度=trend['采样'][2]['短弧度'],偏差度=trend['采样'][2]['偏差度'],
                状态=trend['中心时刻状态'],方向=trend['几何方向'],条件判定=trend['条件判定'],
                趋势待核原因=trend['待核原因'],运动=motion)


def summarize(rows, bodies):
    if not rows:
        return None
    states=sorted({p['状态'] for p in rows})
    labels={p['条件判定'] for p in rows}
    fixed=states[0] if len(states)==1 and states[0] in ('范围内','范围外') else None
    def extreme(fn):
        p=fn(rows,key=lambda x:x['偏差度'])
        return {k:p[k] for k in ('偏差度','中心UTC','当地时间','fold')}
    return dict(采样数=len(rows),已见状态=states,样本一致状态=fixed,
                样本一致趋势=next(iter(labels)) if len(labels)==1 else None,
                最小偏差样本=extreme(min),最大偏差样本=extreme(max),
                运动趋势={b:sorted({p['运动'][b]['区间趋势'] for p in rows}) for b in bodies})


def transitions(rows, bodies):
    events=[]
    for a,b in zip(rows,rows[1:]):
        def add(kind, **fields):
            events.append(dict(前样本=a['当地时间'],后样本=b['当地时间'],类型=kind,**fields))
        if a['状态']!=b['状态']:
            add('容许度状态改变',此前=a['状态'],此后=b['状态'])
        for body in bodies:
            x,y=a['黄经'][body],b['黄经'][body]
            if abs(y-x)>180:
                add('黄经跨零',天体=body,有向变化度=round(delta(x,y),6))
    return events


def calculate(start,end,zone,bodies,target,**options):
    if (set(options)-{'orb','fold'} or not isinstance(bodies,list) or len(bodies)!=2
        or bodies[0]==bodies[1] or any(b not in NAMES for b in bodies)
        or type(target) is not int or target not in ANGLES):
        raise ValueError()
    orb=number(options.pop('orb'),180) if 'orb' in options else None
    base=window(start,end,zone,**options)
    groups=spans(base.pop('区间'))
    @lru_cache(maxsize=8192)
    def lookup(utc):
        if not 1901<=utc.year<=2099:
            raise TimeInputError('全部中心和辅助 UTC 样本须在 1901–2099 年内。')
        values=at_utc(utc,True,selected=bodies)['天体']
        return tuple(values[b]['黄经'] for b in bodies)

    all_rows=[]
    for group in groups:
        if 'fold' not in group:
            continue
        offset=timedelta(seconds=group['UTC偏移秒'])
        rows=[]
        for t in centers(datetime.fromisoformat(group['起']),datetime.fromisoformat(group['止不含'])):
            utc=(t-offset).replace(tzinfo=UTC)
            p=sample(utc,lookup,bodies,target,orb)
            rows.append(dict(当地时间=t.isoformat(),fold=group['fold'],**p))
        group.update(摘要=summarize(rows,bodies),变化区间=transitions(rows,bodies),采样=rows)
        all_rows.extend(rows)
    all_rows.sort(key=lambda p:p['中心UTC'])
    base.update(天体=bodies,目标度=target,相位=ANGLES[target],容许度=None if orb is None else float(orb),
                区间=groups,有效样本摘要=summarize(all_rows,bodies),说明=NOTE)
    if options:
        base['选定fold']=options['fold']
    return base


def runs(rows,bodies):
    last=None
    for p in rows:
        key=(p['状态'],p['方向'],p['条件判定'] or '未判',
             *(p['运动'][b]['区间趋势'] for b in bodies))
        if last and key!=last:
            yield first,previous,last
        if key!=last:
            first=p['当地时间']
        previous=p['当地时间']
        last=key
    if last:
        yield first,previous,last


def report(data):
    bodies=data['天体']
    orb='未设' if data['容许度'] is None else str(data['容许度'])+'°'
    lines=['# '+'与'.join(bodies)+'的相位时段对照','',
           f"{data['相位']} {data['目标度']}°，容许度{orb}。", '',NOTE,'']
    summary=data['有效样本摘要']
    if not summary:
        return '\n'.join(lines+['所给当地时间不存在，没有可用样本。'])
    if '选定fold' in data:
        lines.extend([f"重复钟点只取 fold={data['选定fold']}。",''])
    lines += [f"有效样本 {summary['采样数']} 个。已见状态为{'、'.join(summary['已见状态'])}。",
              '全部有效样本的共同趋势　'+(summary['样本一致趋势'] or '未判定'),'']
    for key in ('最小偏差样本','最大偏差样本'):
        x=summary[key]
        lines.append(f"- {key}　{x['偏差度']}°，当地 {x['当地时间']}，fold={x['fold']}")
    for g in data['区间']:
        lines.extend(['',f"## {g['起']} 至 {g['止不含']}",''])
        if 'fold' not in g:
            lines.append('当地时间不存在，跳过。')
            continue
        lines += [f"fold={g['fold']}，UTC 偏移 {g['UTC偏移秒']} 秒。表内首末均为采样点。",'',
                  '|首样本|末样本|范围|几何方向|相位趋势|'+'|'.join(bodies)+'|',
                  '|---|---|---|---|---|---|---|']
        for start,stop,key in runs(g['采样'],bodies):
            lines.append('|'+'|'.join((start,stop,*key))+'|')
        lines.append('')
        for event in g['变化区间']:
            desc=event['类型']
            if '天体' in event:
                desc=event['天体']+desc+f"（有向变化 {event['有向变化度']}°）"
            else:
                desc+='（'+event['此前']+' → '+event['此后']+'）'
            lines.append(f"- {event['前样本']} 至 {event['后样本']}　{desc}")
        reasons={reason for p in g['采样'] for reason in p['趋势待核原因']}
        if reasons:
            lines.append('\n相位待核原因　'+'、'.join(sorted(reasons)))
        for b in bodies:
            reasons={s for p in g['采样'] for s in p['运动'][b]['待核原因']}
            if reasons:
                lines.append('\n'+b+'运动待核原因　'+'、'.join(sorted(reasons)))
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=calculate(**json.load(sys.stdin,object_pairs_hook=unique_pairs,parse_float=Decimal))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except ImportError:
        sys.exit('有效时段的相位试算需已有 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,OverflowError,RecursionError,OSError):
        sys.exit('请核对 start、end、zone、两个不同天体 bodies、整数 target 及可选 orb、fold。')
