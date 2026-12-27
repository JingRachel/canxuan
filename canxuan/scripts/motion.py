"""Experimental geocentric longitude changes over adjacent 12-hour samples."""
import json
import math
import sys
from datetime import timedelta
from calendar_core import TimeInputError, instant
from input_guard import unique_pairs
from planets import positions

# Twice the exploratory 0.02 degree comparison threshold, not an error bound.
MARGIN = 0.04


def delta(a, b):
    if not all(math.isfinite(v) and 0 <= v < 360 for v in (a,b)):
        raise ValueError('invalid longitude')
    return (b-a+180) % 360 - 180


def classify(before, center, after):
    shifts = [round(delta(a,b),6) for a,b in ((before,center),(center,after))]
    if any(abs(x) >= 90 for x in shifts):
        raise ValueError('unexpected 12-hour shift')
    label = '待核'
    if min(shifts) > MARGIN:
        label = '顺行趋势'
    elif max(shifts) < -MARGIN:
        label = '逆行趋势'
    reasons = []
    if shifts[0]*shifts[1] < 0:
        reasons.append('前后两段方向相反')
    if min(map(abs,shifts)) <= MARGIN:
        reasons.append('至少一段变化未超过试验门槛')
    return dict(前后两段黄经变化度=shifts,区间趋势=label,待核原因=reasons)


def motion(local, zone, fold=None):
    center = instant(local,zone,fold)
    samples = []
    for hours in (-12,0,12):
        utc = center + timedelta(hours=hours)
        if not 1901 <= utc.year <= 2099:
            raise TimeInputError('三个 UTC 采样时刻都须在 1901–2099 年内。')
        samples.append(positions(utc.replace(tzinfo=None).isoformat(),'UTC')['天体'])
    return dict(天体={name:classify(*(s[name]['黄经'] for s in samples)) for name in samples[1]},
                说明='前后各12小时地心黄经变化。低变化或方向不一致时待核，不能确定瞬时速度或留的时刻。')


if __name__ == '__main__':
    try:
        print(json.dumps(motion(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except ImportError:
        sys.exit('未计算，需已有 astronomy-engine 2.1.19 环境。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对输入字段、重复键及采样范围。')
