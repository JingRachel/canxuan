"""Daylight-saving check. Clock time and standard time are listed side by side."""
from datetime import timedelta

from bazi_compare import compare, day_hour
from calendar_core import UTC, instant, resolve_zone


def saving(wall):
    # Negative DST (e.g. Europe/Dublin winter in some tz builds) is not flagged.
    shift = wall.dst()
    return shift if shift and shift > timedelta(0) else None


def inspect(local, zone, fold=None):
    """None outside daylight saving. Year and month depend on the instant only."""
    wall = instant(local, zone, fold).astimezone(resolve_zone(zone))
    shift = saving(wall)
    if not shift:
        return None
    base = compare(local, zone, fold)
    standard = wall.replace(tzinfo=None) - shift
    other = day_hour(standard)
    charts = []
    for ym in base['立春交节换年并按十二节换月']:
        for day in other['日柱对照'].values():
            chart = dict(年柱=ym['年柱'], 月柱=ym['月柱'], 日柱=day,
                         时柱=other['连续子时时柱示例']['时柱'])
            if chart not in charts:
                charts.append(chart)
    return dict(偏移分钟=int(shift.total_seconds() // 60),
                标准时间=standard.isoformat(timespec='minutes'),
                钟表时柱=base['连续子时时柱示例']['时柱'],
                标准时柱=other['连续子时时柱示例']['时柱'],
                标准候选=charts)


def note(info):
    """Exactly two readings of one record. Keep the wording unambiguous."""
    clock = info['标准时间'].replace('T', ' ')
    head = f"出生日期处于夏令时（钟表快 {info['偏移分钟']} 分钟）。"
    if info['钟表时柱'] == info['标准时柱']:
        return (head + f"记录的时间无论是当时钟表读数还是标准时间，时柱都是{info['标准时柱']}；"
                "日柱仍须核对。")
    return (head + f"若记录的是当时钟表读数，换成标准时间为 {clock}，时柱{info['标准时柱']}；"
            f"若记录时已经换算成标准时间，时柱{info['钟表时柱']}。只有这两种情况。")


def interval_note(start, end, zone):
    """Warn when any sampled minute of a civil interval is on daylight saving."""
    from datetime import datetime
    tz = resolve_zone(zone)
    if tz is UTC:
        return None
    wall, stop = datetime.fromisoformat(start), datetime.fromisoformat(end)
    while wall < stop:
        if any(saving(wall.replace(tzinfo=tz, fold=side)) for side in (0, 1)):
            return ('出生时段涉及夏令时。下列柱位按钟表时间排，未扣除夏令时；'
                    '若要按标准时间看，请把时段减去夏令时偏移后另排。')
        wall += timedelta(minutes=1)
    return None
