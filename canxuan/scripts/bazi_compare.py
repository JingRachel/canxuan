"""Compare conditional solar-year/month and civil-day conventions, not a natal chart."""
import json
import sys
from datetime import timedelta
from math import ulp
from calendar_core import (GUARD, TERMS, TimeInputError, day_cycle, instant,
                           longitude, resolve_zone)
from input_guard import unique_pairs
from pillars import STEMS, BRANCHES, month_pillar, hour_pillar


def year_name(year):
    return STEMS[(year-4)%10]+BRANCHES[(year-4)%12]


def solar_options(wall, angle):
    # Only the 12 jie, starting at 315 degrees, change this month convention.
    index,offset = divmod((angle-315)%360,30)
    index = int(index)
    # The cycle spans Gregorian New Year. Only Jan/Feb can precede Li Chun.
    year = wall.year - int(wall.month <= 2 and index >= 10)
    options = [(year,index)]
    margin = GUARD + 2*ulp(360.0)
    if offset <= margin:
        options.insert(0,(year-int(index==0),(index-1)%12))
    elif 30-offset <= margin:
        options.append((year+int(index==11),(index+1)%12))
    rows = []
    for y,i in options:
        stem_branch = year_name(y)
        rows.append(dict(年柱=stem_branch,月柱=month_pillar(stem_branch[0],BRANCHES[(i+2)%12]),
                         起节=TERMS[(21+2*i)%24]))
    return rows


def day_hour(wall):
    day = wall.date()
    civil = day_cycle(day)
    shifted = day_cycle(day+timedelta(days=int(wall.hour==23)))
    branch = BRANCHES[((wall.hour+1)//2)%12]
    return dict(日柱对照={'零点换日':civil,'23点换日':shifted},
                连续子时时柱示例=dict(推时所用日干=shifted[0],时柱=hour_pillar(shifted[0],branch)))


def boundaries(wall,angle):
    candidates = solar_options(wall,angle)
    return dict(立春交节换年并按十二节换月=candidates,
                交节待核=len(candidates)>1, **day_hour(wall))


def compare(local,zone,fold=None):
    utc = instant(local,zone,fold)
    wall = utc.astimezone(resolve_zone(zone))
    return dict(**boundaries(wall,longitude(utc)),
                说明='交界前后年与月成对排列。时柱仅演示子时连续推算，23点起用次日干，两种日柱口径分别保留。当地钟表，未校真太阳时。')


if __name__ == '__main__':
    try:
        print(json.dumps(compare(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对公历时刻、时区、重复键与输入字段。')
