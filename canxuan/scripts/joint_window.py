"""Enumerate attainable clock pairs at a common UTC second and common longitude."""
import json
import sys
from datetime import datetime,timedelta
from bazi_compare import day_hour
from calendar_core import UTC,TimeInputError
from input_guard import unique_pairs
from solar_clocks import equation_seconds
from solar_pillars import limits
from time_window import window

TICK = timedelta(microseconds=1)
MINUTE = timedelta(minutes=1)
SECOND = timedelta(seconds=1)
HOUR = timedelta(hours=1)


def cuts(first,last):
    """New calendar dates and new double-hours in (first, last]."""
    t = first.replace(minute=0,second=0,microsecond=0)+HOUR
    while t <= last:
        if t.hour==0 or t.hour%2:
            yield t
        t += HOUR


def label(t):
    return (t.date(),(t.hour+1)//2)


def describe(key):
    date,slot = key
    wall = datetime.combine(date,datetime.min.time())+HOUR*max(0,slot*2-1)
    return dict(钟面日期=date.isoformat(),**day_hour(wall))


def split_pairs(utc,lo,hi):
    base = utc.replace(tzinfo=None)
    eq = timedelta(seconds=equation_seconds(utc))
    first = base+timedelta(seconds=lo*240)
    last = base+timedelta(seconds=hi*240)
    # Project both sets of transitions onto one mean-time axis. Right endpoint included.
    points = {first,last+TICK}
    points.update(cuts(first,last))
    points.update(t-eq for t in cuts(first+eq,last+eq))
    points = sorted(points)
    for a,b in zip(points,points[1:]):
        end = b-TICK
        # Boundary proximity for any location in this slice, not an extra candidate.
        near = tuple(label(a+offset-MINUTE-TICK)!=label(end+offset+MINUTE)
                     for offset in (timedelta(),eq))
        mid = a+(end-a)//2
        witness = min(hi,max(lo,(mid-base).total_seconds()/240))
        yield (label(a),label(a+eq)),near,witness


def summarize(segments):
    """Summaries describe marginal variations, never independently selectable columns."""
    columns = {}
    guards = set()
    def add(k,v):
        columns.setdefault(k,set()).add(v)
    def collect(clock,record):
        for mode,day in record['日柱对照'].items():
            add(clock+'·'+mode,day)
        add(clock+'·连续子时时柱',record['连续子时时柱示例']['时柱'])
    for segment in segments:
        if 'fold' not in segment:
            continue
        civil = segment['四柱分界对照']
        for pair in civil['立春交节换年并按十二节换月']:
            for field in ('年柱','月柱'):
                add(field,pair[field])
        if civil['交节待核']:
            guards.add('交节')
        collect('民用时',civil)
        for row in segment['同一时刻同一经度候选']:
            for clock in ('平太阳时','真太阳时'):
                collect(clock,row[clock])
                if row[clock+'触及边界保护带']:
                    guards.add(clock)
    if not columns:
        return dict(状态='范围内无有效当地时间，未排盘')
    same = {k:next(iter(v)) for k,v in columns.items() if len(v)==1}
    changed = {k:sorted(v) for k,v in columns.items() if len(v)>1}
    return dict(范围内单值=same,范围内多值=changed,需核对的边界=sorted(guards),
                说明='只概括有效样本。各列不可拼盘，单值仍须核对保护带。')


def joint(start,end,zone,longitude_east,**options):
    if set(options)-{'fold'}:
        raise ValueError()
    lo,hi = limits(longitude_east)
    result = window(start,end,zone,bazi=True,**options)
    for segment in result['区间']:
        if 'fold' not in segment:
            continue
        first = datetime.fromisoformat(segment['起'])
        stop = datetime.fromisoformat(segment['止不含'])
        offset = timedelta(seconds=segment['UTC偏移秒'])
        records = {}
        wall = first
        while wall < stop:
            utc = (wall-offset).replace(tzinfo=UTC)
            for pair,near,witness in split_pairs(utc,lo,hi):
                if pair not in records:
                    records[pair] = dict(平太阳时=describe(pair[0]),真太阳时=describe(pair[1]),
                                         例证当地时间=wall.isoformat(),例证东经度=witness,
                                         平太阳时触及边界保护带=False,真太阳时触及边界保护带=False)
                row = records[pair]
                row['平太阳时触及边界保护带'] |= near[0]
                row['真太阳时触及边界保护带'] |= near[1]
            wall += SECOND
        segment['同一时刻同一经度候选'] = list(records.values())
    result['摘要'] = summarize(result['区间'])
    result['说明'] = ('逐秒枚举当地时间，起含止不含。每段沿用民用时的年、月条件，日时按各钟面比较。'
                    '每对只表示段内至少存在一组输入，不代表全段成立。触及一分钟保护带时保留待核，'
                    '不添加范围外组合。连续子时仅作示例，候选数不代表概率。')
    if options:
        result['选定fold']=options['fold']
    return result


if __name__=='__main__':
    try:
        print(json.dumps(joint(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对 start、end、zone、longitude_east。当地时间跨度须大于零且不超过一天。')
