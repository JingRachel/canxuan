"""Opt-in Chinese calendar label to a local Gregorian date. No zone shift."""
from datetime import date
from importlib.metadata import version,PackageNotFoundError
import re
from calendar_core import TimeInputError


def convert(year,month,day,leap=None):
    if (any(type(x)!=int for x in (year,month,day)) or not 1900<=year<=2099
            or not 1<=month<=12 or not 1<=day<=30 or (leap is not None and type(leap)!=bool)):
        raise TimeInputError('农历年、月、日须为整数，月取 1 至 12，闰月另标。')
    try:
        if version('lunar_python')!='1.5.0':
            raise ImportError()
        from lunar_python import Lunar,LunarYear
    except (ImportError,PackageNotFoundError):
        raise TimeInputError('农历输入需要项目固定的 lunar_python 1.5.0。') from None
    months={m.getMonth():m.getDayCount() for m in LunarYear.fromYear(year).getMonths() if m.getYear()==year}
    if leap is None and -month in months:
        raise TimeInputError('此农历年该月有正闰之分，须明确 leap 为 true 或 false。')
    signed=-month if leap else month
    if signed not in months:
        raise TimeInputError('该农历年没有指定闰月。')
    if day>months[signed]:
        raise TimeInputError('日期超过该农历月实际天数。')
    solar=Lunar.fromYmd(year,signed,day).getSolar()
    result=date(solar.getYear(),solar.getMonth(),solar.getDay())
    if not 1901<=result.year<=2099:
        raise TimeInputError('换算后公历日期须在 1901 至 2099 年。')
    check=solar.getLunar()
    if (check.getYear(),check.getMonth(),check.getDay())!=(year,signed,day):
        raise TimeInputError('农历与公历往返不一致，停止排盘。')
    return dict(农历年=year,农历月=month,闰月=bool(leap),农历日=day,月天数=months[signed],
                公历日期=result.isoformat(),依据='lunar_python 1.5.0')


def normalize(payload):
    obj=payload['lunar']
    if (not isinstance(obj,dict) or not {'year','month','day','clock'}<=obj.keys()<=
            {'year','month','day','clock','leap'} or {'local','pillars','start','end'}&payload.keys()
            or not isinstance(obj['clock'],str) or not re.fullmatch(r'[0-9]{2}:[0-9]{2}(:[0-9]{2})?',obj['clock'])
            or ('leap' in obj and type(obj['leap'])!=bool)):
        raise TimeInputError('农历输入需要 year、month、day、clock 和外层 zone。请勿混用其他出生时间。')
    info=convert(**{k:v for k,v in obj.items() if k!='clock'})
    data={k:v for k,v in payload.items() if k!='lunar'}
    data['local']=info['公历日期']+'T'+obj['clock']
    return data,info
