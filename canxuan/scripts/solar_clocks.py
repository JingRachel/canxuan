"""Compare readings of the same instant. Never reinterpret solar readings as UTC."""
from datetime import datetime, timedelta
from math import atan2, cos, degrees, isfinite, radians, sin
import json
import sys
from calendar_core import UTC, instant, resolve_zone, longitude, TimeInputError
from input_guard import unique_pairs
from pillars import BRANCHES


def equation_seconds(utc):
    """USNO approximation, apparent minus mean, normalized across the RA wrap."""
    days = (utc-datetime(2000,1,1,12,tzinfo=UTC)).total_seconds()/86400
    q = (280.459 + .98564736*days) % 360
    e = radians(23.439 - .00000036*days)
    lon = radians(longitude(utc))
    ra = degrees(atan2(cos(e)*sin(lon),cos(lon)))
    return ((q-ra+180)%360-180)*240


def reading(t, approximate):
    # Flag either side of midnight and odd-hour branch boundaries.
    seconds = (t-t.replace(hour=0,minute=0,second=0,microsecond=0)).total_seconds()
    dist = min(seconds,86400-seconds,abs(seconds%7200-3600))
    held = approximate and dist <= 60
    return dict(读数=t.isoformat(timespec='seconds'),时支=None if held else BRANCHES[((t.hour+1)//2)%12],
                边界待核=held)


def validate_longitude(longitude_east):
    if type(longitude_east) not in (int,float) or not -180 <= longitude_east <= 180 or not isfinite(longitude_east):
        raise TimeInputError('需给出东正西负的经度数值，范围为 −180 至 180 度。')


def clocks(local, zone, longitude_east, fold=None):
    validate_longitude(longitude_east)
    utc = instant(local,zone,fold)
    wall = utc.astimezone(resolve_zone(zone))
    mean = utc.replace(tzinfo=None) + timedelta(seconds=240*longitude_east)
    eq = equation_seconds(utc)
    apparent = mean + timedelta(seconds=eq)
    return dict(民用时=reading(wall,False),地方平太阳时=reading(mean,True),
                地方真太阳时=reading(apparent,True),均时差秒=round(eq,2),
                说明='同一瞬间的不同读数。太阳时以 UTC 近似 UT1，距午夜或时辰边界一分钟内时支待核。未选择排盘口径。')


if __name__ == '__main__':
    try:
        print(json.dumps(clocks(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,OSError,OverflowError,RecursionError):
        sys.exit('请核对 local、zone、longitude_east 及可选 fold，不可重复字段。')
