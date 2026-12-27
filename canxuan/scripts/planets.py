"""Optional geocentric true ecliptic of date preview. No network calls."""
import json
import sys
from importlib.metadata import version
from calendar_core import TimeInputError, instant
from input_guard import unique_pairs

BODIES = dict(Moon='月球',Mercury='水星',Venus='金星',Mars='火星',Jupiter='木星',
              Saturn='土星',Uranus='天王星',Neptune='海王星',Pluto='冥王星')


def positions(local, zone, fold=None):
    utc = instant(local,zone,fold)
    return at_utc(utc)


def at_utc(utc, include_sun=False, *, selected=None):
    if type(include_sun) is not bool:
        raise ValueError()
    if not 1901 <= utc.year <= 2099 and include_sun:
        raise TimeInputError('含太阳的所有采样时刻需在 UTC 1901–2099 年内。')
    if version('astronomy-engine') != '2.1.19':
        raise ImportError()
    import astronomy as astro
    t = astro.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,utc.second)
    values = {}
    if include_sun and (selected is None or "太阳" in selected):
        sun=astro.SunPosition(t)
        values['太阳']=dict(黄经=round(sun.elon,6)%360,黄纬=round(sun.elat,6))
    for name,label in BODIES.items():
        if selected is not None and label not in selected:
            continue
        vec = astro.GeoVector(getattr(astro.Body,name),t,True)
        ecl = astro.Ecliptic(vec)
        values[label] = dict(黄经=round(ecl.elon,6)%360,黄纬=round(ecl.elat,6))
    return dict(坐标='地心，当日真黄道，度，含光行时和光行差修正。试验值，小数位不代表精度。',天体=values)


if __name__ == '__main__':
    try:
        print(json.dumps(positions(**json.load(sys.stdin,object_pairs_hook=unique_pairs)),ensure_ascii=False))
    except ImportError:
        sys.exit('需已有 astronomy-engine 2.1.19 环境。未执行坐标计算。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对当地时刻、重复时段、时区与字段。')
