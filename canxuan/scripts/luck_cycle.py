"""Offline conditional decade sequences and annual pillars, never event predictions."""
from datetime import datetime,timedelta
from functools import lru_cache
from importlib.metadata import version
import json,sys
from calendar_core import TERMS,UTC,TimeInputError,instant,longitude,resolve_zone
from bazi_compare import solar_options
from luck_dates import METHODS,timeline,describe,differences
from pillars import STEMS,BRANCHES
from input_guard import unique_pairs
from ten_gods import relation,HIDDEN
import period_notes
from calendar_core import day_cycle

CYCLE=tuple(STEMS[i%10]+BRANCHES[i%12] for i in range(60))
JIE=TERMS[1::2]
DIRECTIONS=('顺','逆')


def series(month,direction,count=8):
    if month not in CYCLE or direction not in DIRECTIONS or type(count)!=int or not 1<=count<=12:
        raise ValueError()
    step=1 if direction=='顺' else -1
    return [CYCLE[(CYCLE.index(month)+step*i)%60] for i in range(1,count+1)]


def age(seconds):
    if type(seconds)!=int or seconds<0:
        raise ValueError()
    # Three elapsed days correspond to one schematic 360-day year.
    years,r=divmod(seconds,259200)
    months,r=divmod(r,21600)
    days,r=divmod(r,720)
    hours,minutes=divmod(2*r,60)
    return dict(年=years,月=months,日=days,时=hours,分=minutes)


@lru_cache(maxsize=128)
def jie(year,name):
    if name not in JIE:
        raise ValueError()
    if version('astronomy-engine')!='2.1.19':
        raise ImportError()
    import astronomy as astro
    month=(JIE.index(name)+3)%12+1
    begin=astro.Time.Make(year,month,1,0,0,0)
    found=astro.SearchSunLongitude(15*TERMS.index(name),begin,12)
    if found is None:
        raise TimeInputError('未找到对应节的时刻，停止推算。')
    return (found.Utc().replace(tzinfo=UTC)+timedelta(microseconds=500000)).replace(microsecond=0)


def around(utc,start):
    # Select this candidate month's own two endpoints even inside a guard.
    nearest=lambda name:min((jie(y,name) for y in range(utc.year-1,utc.year+2)),key=lambda t:abs(t-utc))
    end=JIE[(JIE.index(start)+1)%12]
    return {'逆':(start,nearest(start)),'顺':(end,nearest(end))}


def roles(pillar,days):
    return {d:dict(明干=relation(d,pillar[0])['十神'],
                   藏干={h:relation(d,h)['十神'] for h in HIDDEN[pillar[1]]}) for d in days}


def annual(year,days):
    t0=jie(year,'立春')
    t1=jie(year+1,'立春')
    p=CYCLE[(year-4)%60]
    return dict(流年=p,立春UTC=t0.isoformat(),止不含UTC=t1.isoformat(),按日干=roles(p,days))


def compute(payload):
    if type(payload)!=dict or not {'local','zone'}<=set(payload)<={'local','zone','fold','direction','count','annual_year'}:
        raise ValueError()
    if 'fold' in payload and type(payload['fold'])!=int:
        raise ValueError()
    direction=payload.get('direction','并列')
    count=payload.get('count',8)
    year=payload.get('annual_year')
    if direction not in (*DIRECTIONS,'并列') or type(count)!=int or not 1<=count<=12:
        raise ValueError()
    if 'annual_year' in payload and (type(year)!=int or not 1901<=year<=2099):
        raise ValueError()
    utc=instant(payload['local'],payload['zone'],payload.get('fold'))
    wall=utc.astimezone(resolve_zone(payload['zone']))
    base=solar_options(wall,longitude(utc))
    days=[day_cycle(wall.date())[0]]
    if wall.hour==23:
        days.append(day_cycle(wall.date()+timedelta(days=1))[0])
    outputs=[]
    for ym in base:
        bounds=around(utc,ym['起节'])
        for side in DIRECTIONS if direction=='并列' else (direction,):
            name,endpoint=bounds[side]
            seconds=int((endpoint-utc if side=='顺' else utc-endpoint).total_seconds())
            within=bounds['逆'][1]<=utc<bounds['顺'][1]
            held=len(base)>1 or not within
            # Withhold both distances when month membership is ambiguous.
            value=None if held else age(seconds)
            periods=[]
            for i,p in enumerate(series(ym['月柱'],side,count)):
                begin=dict(value,年=value['年']+10*i) if value is not None else None
                periods.append(dict(序号=i+1,干支=p,起始折龄=begin,按日干=roles(p,days)))
            outputs.append(dict(**ym,方向=side,所取节=name,参考交节UTC=endpoint.isoformat(),
                                交节待核=held,间隔秒=None if held else seconds,
                                起运折龄=value,大运=periods))
    target=annual(year,days) if year else None
    for row in outputs:
        row['公历对照']=[timeline(wall,row,target,m) for m in METHODS]
        row['流年归属差异']=differences(row['公历对照'],target)
    return dict(日干候选=days,条件=outputs,流年对照=target,时区=payload['zone'],
                说明='按民用时，顺逆为条件选项。三日折一年，每步十年。交节按天文近似值计算，折龄末位不代表实际精度。折龄按每月三十日，不是公历交运日期。临界时保留候选，不给唯一折龄。')


def render(result):
    lines=['# 大运与流年对照','',result['说明'],'',
           '公历试算时区 '+result['时区']+'。每步从出生时刻重算。跳时或回拨涉及的相邻步暂不归属。两法仅作敏感性对照。','',
           '日柱按两种日界复核，时柱用连续子时。仅查运年参与的干合、支合、冲、刑、害、破及三合三方齐字，不判合化或吉凶。','',
           '日干候选　'+'、'.join(result['日干候选']),'']
    if len(result['日干候选'])>1:
        lines+=['先列零点换日，再列 23 点换日。','']
    for row in result['条件']:
        lines+=[f"## {row['年柱']}年 · {row['月柱']}月 · {row['方向']}排",'',
                '所取节为'+row['所取节']+'，参考时刻 '+row['参考交节UTC']+'。','']
        if row['交节待核']:
            lines+=['交节附近，月柱待核，暂不列起运折龄。','']
        lines+=['|步次|干支|起始折龄|明干十神（按日干）|','|---|---|---|---|']
        for r in row['大运']:
            a=r['起始折龄']
            label=''.join(str(v)+k for k,v in a.items()) if a is not None else '待核'
            marks='、'.join(k+'日为'+x['明干'] for k,x in r['按日干'].items())
            lines.append(f"|{r['序号']}|{r['干支']}|{label}|{marks}|")
        lines.append('')
        for day in result['日干候选']:
            lines+=[f'按运支看各步主题（{day}日，本项目解读，不判喜忌、不预测事件）','',*period_notes.overview(day,row['大运']),'']
        for d in row['流年归属差异']:
            lines.extend([f"**归属有分歧**　从 {d['起UTC']} 至 {d['止不含UTC']} 前，先年后月为{d['先年后月']}，合计月数为{d['合计月数']}。",''])
        lines.extend(describe(row['公历对照']))
    y=result['流年对照']
    if y:
        lines+=[f"流年{y['流年']}从 {y['立春UTC']} 起，至 {y['止不含UTC']} 前。",
               '明干十神　'+'、'.join(k+'日为'+x['明干'] for k,x in y['按日干'].items()),'']
    return '\n'.join(lines+['未据此推断具体事件。'])


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        r=compute(json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(render(r) if sys.argv[1:] else json.dumps(r,ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except ImportError:
        sys.exit('需要项目已固定的 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError,TypeError,RecursionError,OverflowError,OSError):
        sys.exit('请核对当地时刻、时区、顺逆、步数与流年。')
