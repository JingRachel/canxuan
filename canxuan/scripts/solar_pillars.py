"""Same instant, different clocks. No inferred longitude or selected tradition."""
import json
import sys
from datetime import timedelta
from bazi_compare import day_hour, solar_options
from calendar_core import TimeInputError, instant, longitude, resolve_zone
from input_guard import unique_pairs
from solar_clocks import equation_seconds, validate_longitude

GUARD = timedelta(seconds=60)


def candidates(first,last):
    # Closed interval. Inspect each calendar boundary, even when endpoint branches agree.
    rows = []
    def include(t):
        item = dict(钟面日期=t.date().isoformat(),**day_hour(t))
        if not rows or item != rows[-1]:
            rows.append(item)
    include(first)
    t = first.replace(minute=0,second=0,microsecond=0)+timedelta(hours=1)
    while t <= last:
        if t.hour == 0 or t.hour % 2:
            include(t)
        t += timedelta(hours=1)
    return rows


def solar_range(first,last):
    rows = candidates(first,last)
    # At exactly 60 s after a transition, include its left limit.
    outer = candidates(first-GUARD-timedelta(microseconds=1),last+GUARD)
    extra = [item for item in outer if item not in rows]
    return dict(钟面起=first.isoformat(timespec='seconds'),钟面止=last.isoformat(timespec='seconds'),
                范围内候选=rows,仅保护带候选=extra,边界待核=bool(extra or len(rows)>1))


def limits(longitude_east):
    if isinstance(longitude_east,list):
        if len(longitude_east)!=2:
            raise TimeInputError('经度范围需要两个端点。')
        lo,hi = longitude_east
    else:
        lo = hi = longitude_east
    validate_longitude(lo)
    validate_longitude(hi)
    if lo>hi:
        raise TimeInputError('经度须从小到大。跨日期变更经线时拆成两段，分别计算。')
    return lo,hi


def compare_clocks(local,zone,longitude_east,fold=None):
    lo,hi = limits(longitude_east)
    utc = instant(local,zone,fold)
    wall = utc.astimezone(resolve_zone(zone))
    years = solar_options(wall,longitude(utc))
    base = utc.replace(tzinfo=None)
    start,end = [base+timedelta(seconds=240*x) for x in (lo,hi)]
    correction = timedelta(seconds=equation_seconds(utc))
    return dict(立春交节换年并按十二节换月=years,交节待核=len(years)>1,
                民用时=dict(读数=wall.isoformat(),**day_hour(wall)),
                地方平太阳时=solar_range(start,end),
                地方真太阳时=solar_range(start+correction,end+correction),
                说明='同一瞬间，太阳时闭区间按钟面先后列候选。仅保护带候选来自额外一分钟，不能定柱。时柱只演示连续子时。')


if __name__ == '__main__':
    try:
        print(json.dumps(compare_clocks(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,OSError,OverflowError,RecursionError):
        sys.exit('请核对 local、zone、longitude_east 及可选 fold，不可重复字段。')
