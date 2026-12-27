"""Reject duplicate JSON keys before constructing a request."""
import sys

# Every command-line entry imports this module. Windows consoles default to a
# legacy code page that cannot carry the Chinese input and output.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')


# Birth places the command line accepts. IANA names keep daylight saving rules.
CITY_ZONES = {
    'Asia/Shanghai': '北京时间（中国大陆）', 'Asia/Hong_Kong': '香港', 'Asia/Macau': '澳门',
    'Asia/Taipei': '台北', 'Asia/Tokyo': '东京', 'Asia/Seoul': '首尔',
    'Asia/Singapore': '新加坡', 'Asia/Kuala_Lumpur': '吉隆坡',
    'America/New_York': '纽约', 'America/Chicago': '芝加哥', 'America/Los_Angeles': '洛杉矶',
    'America/Toronto': '多伦多', 'America/Vancouver': '温哥华',
    'Europe/London': '伦敦', 'Europe/Paris': '巴黎', 'Australia/Sydney': '悉尼',
}


def unique_pairs(items):
    values = dict(items)
    if len(values) != len(items):
        raise ValueError('重复字段')
    zone = values.get('zone')
    if isinstance(zone, str) and zone not in CITY_ZONES and zone not in ('UTC', 'Etc/UTC'):
        sys.exit('暂只支持这些城市时区：' + '、'.join(f'{name}（{key}）' for key, name in CITY_ZONES.items())
                 + '。其他地点暂不能排盘。')
    return values


