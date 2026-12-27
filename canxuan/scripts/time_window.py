"""Enumerate a local wall-clock interval at one-second resolution, end excluded."""
import json
import re
import sys
from datetime import datetime, timedelta
from calendar_core import resolve_zone
from calendar_core import TimeInputError, day_cycle, longitude, sector, SIGNS, TERMS, wall_choices
from input_guard import unique_pairs
from bazi_compare import boundaries


def parse(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}', value):
        raise ValueError()
    return datetime.fromisoformat(value)


def window(start, end, zone, bazi=False, **options):
    if set(options)-{'fold'}:
        raise ValueError()
    selected=options.get('fold')
    if options and (type(selected) is not int or selected not in (0,1)):
        raise TimeInputError('fold 只接受整数 0 或 1。')
    if type(bazi) is not bool:
        raise TimeInputError('bazi 选项只接受布尔值 true 或 false。')
    first, stop = parse(start), parse(end)
    if not (timedelta() < stop-first <= timedelta(days=1)
            and first.year >= 1901 and stop <= datetime(2100,1,1)):
        raise ValueError()
    tz = resolve_zone(zone)
    rows = []
    last = {}
    counts = [0,0,0]
    second = timedelta(seconds=1)
    wall = first
    while wall < stop:
        choices = wall_choices(wall,tz)
        counts[len(choices)] += 1
        for fold, utc in (choices or {None:None}).items():
            if len(choices)==2 and selected is not None and fold!=selected:
                continue
            if utc is None:
                data = {'状态':'当地时间不存在'}
            else:
                angle = longitude(utc)
                data = dict(fold=fold, 重复时段=len(choices)==2, UTC偏移秒=int((wall-utc.replace(tzinfo=None)).total_seconds()),
                            当地公历日干支=day_cycle(wall.date()), 子时换日可能有分歧=wall.hour==23,
                            节气区间起点=sector(angle,15,TERMS), 回归黄道太阳星座=sector(angle,30,SIGNS))
                if bazi:
                    data['四柱分界对照'] = boundaries(wall,angle)
            row = last.get(fold)
            if row is None or row[1] != wall or row[2] != data:
                row = [wall,wall,data]
                rows.append(row)
                last[fold] = row
            row[1] = wall+second
        wall += second
    note = '当地钟表时间逐秒采样，分段点是近似算法的分类变化，不是精确交节时刻。空值待核。'
    if bazi:
        note += '时柱仅演示连续子时，23点起用次日干。未校真太阳时。'
    if selected is not None:
        if not counts[2]:
            raise TimeInputError('该时段没有重复钟点，请核对 fold 与原始记录。')
        note += f'仅重复钟点取 fold={selected}，其余有效钟点保留。'
    return dict(不存在秒数=counts[0],单一秒数=counts[1],重复秒数=counts[2],
                区间=[dict(起=a.isoformat(),止不含=b.isoformat(),**d) for a,b,d in rows],
                说明=note)


if __name__ == '__main__':
    try:
        print(json.dumps(window(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对时区和起止时间，范围应大于零且不超过一天。')
