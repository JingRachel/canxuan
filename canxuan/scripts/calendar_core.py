"""Offline research preview. No network, persistence or implicit timezone."""
from datetime import date, datetime, timezone
import re
from math import radians, sin, ulp
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC = timezone.utc
TERMS = "春分 清明 谷雨 立夏 小满 芒种 夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒 立春 雨水 惊蛰".split()
SIGNS = "白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()
GUARD = 0.05  # project margin in degrees, not a guaranteed error bound


class TimeInputError(ValueError):
    """Diagnostic safe to display. Never include user input."""


def resolve_zone(zone):
    if not isinstance(zone,str) or not zone or zone.strip()!=zone or chr(0) in zone:
        raise TimeInputError('时区格式无效，请使用 IANA 名称，例如 Asia/Shanghai。')
    if zone in ('UTC','Etc/UTC'):
        return UTC
    try:
        return ZoneInfo(zone)
    except ZoneInfoNotFoundError:
        # Probe common keys without using the host's current timezone as a substitute.
        for key in ('America/New_York','Asia/Shanghai','Europe/London'):
            try:
                ZoneInfo.no_cache(key)
            except (ZoneInfoNotFoundError,OSError,ValueError):
                continue
            raise TimeInputError('未找到该时区，请核对 IANA 名称、大小写及本地时区数据覆盖。') from None
        raise TimeInputError('常用时区也无法读取，请检查本地 IANA 时区数据库。不能将当地时间当作 UTC。') from None
    except (ValueError,OSError):
        raise TimeInputError('时区名称无效或时区文件不可读，请核对 IANA 名称与数据。') from None


def instant(local, zone, fold=None):
    if not isinstance(local, str) or not re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?', local):
        raise TimeInputError('当地时间至少精确到分钟，请使用 YYYY-MM-DDTHH:MM 或附加秒数')
    try:
        wall = datetime.fromisoformat(local)
    except ValueError:
        raise TimeInputError('日期或钟表时间无效，请检查公历日期与时分秒。') from None
    if not 1901 <= wall.year <= 2099:
        raise TimeInputError('需 1901–2099 年当地公历日期和时间，以 T 分隔，时区另填')
    tz = resolve_zone(zone)
    choices = wall_choices(wall, tz)
    if not choices:
        raise TimeInputError('当地时间不存在，请核对时钟跳变')
    if len(choices) > 1 and fold is None:
        raise TimeInputError('重复时段，需指明第一次 fold=0 或第二次 fold=1')
    if fold is not None and (type(fold) is not int or fold not in choices):
        raise TimeInputError('无效的重复时段选项')
    return choices[0 if fold is None else fold]


def wall_choices(wall, tz):
    if tz is UTC:
        return {0: wall.replace(tzinfo=UTC,fold=0)}
    choices = {}
    for side in (0, 1):
        utc = wall.replace(tzinfo=tz, fold=side).astimezone(UTC)
        back = utc.astimezone(tz)
        if back.replace(tzinfo=None) == wall and back.fold == side:
            choices[side] = utc
    return choices


def longitude(utc):
    # USNO approximate solar coordinates. UTC used as a time scale approximation.
    d = (utc - datetime(2000, 1, 1, 12, tzinfo=UTC)).total_seconds()/86400
    g = radians(357.529 + 0.98560028*d)
    return (280.459 + 0.98564736*d + 1.915*sin(g) + 0.020*sin(2*g)) % 360


def sector(angle, width, labels):
    index, offset = divmod(angle % 360, width)
    # Allow one full-circle ULP for modulo/subtraction near an inclusive edge.
    if min(offset, width-offset) <= GUARD + ulp(360.0):
        return None
    return labels[int(index)]


def day_cycle(day):
    # HKO 2024-02-10 = 甲辰, zero-based position 40.
    n = ((day - date(2024, 2, 10)).days + 40) % 60
    return '甲乙丙丁戊己庚辛壬癸'[n % 10] + '子丑寅卯辰巳午未申酉戌亥'[n % 12]


def preview(local, zone, fold=None):
    utc = instant(local, zone, fold)
    angle = longitude(utc)
    wall = utc.astimezone(resolve_zone(zone))
    return dict(近似太阳黄经度=round(angle, 4), 节气区间起点=sector(angle, 15, TERMS),
                回归黄道太阳星座=sector(angle, 30, SIGNS),
                当地公历日干支=day_cycle(wall.date()), 子时换日可能有分歧=wall.hour == 23,
                说明='预研值，空值代表临界待核。民用日期零点换日，未作真太阳时校正。')


if __name__ == '__main__':
    from input_guard import unique_pairs
    import json
    import sys
    try:
        print(json.dumps(preview(**json.load(sys.stdin, object_pairs_hook=unique_pairs)), ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,RecursionError,TypeError,KeyError,OverflowError,OSError):
        sys.exit('输入格式无效，请核对字段、重复键与时间格式。')
