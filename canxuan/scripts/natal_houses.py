"""Tropical cusps and ecliptic-longitude house membership, offline."""
from math import sin,cos,tan,atan2,acos,radians,degrees,pi,isfinite
from importlib.metadata import version
import json,sys
from input_guard import unique_pairs
from calendar_core import instant,TimeInputError,SIGNS
from planets import at_utc

SYSTEMS=('整宫','等宫','Porphyry','Placidus')
CLASSIC='火星 金星 水星 月球 太阳 水星 金星 火星 木星 土星 土星 木星'.split()
OUTER={7:'冥王星',10:'天王星',11:'海王星'}
MARGIN=0.02


def geometry(utc,lon,lat):
    if version('astronomy-engine')!='2.1.19':
        raise ImportError()
    import astronomy as astro
    t=astro.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,utc.second)
    r=astro.Rotation_ECT_EQD(t).rot
    eps=atan2(r[1][2],r[1][1])
    theta=radians((15*astro.SiderealTime(t)+lon)%360)
    phi=radians(lat)
    if abs(phi)+eps>=pi/2:
        raise TimeInputError('极圈及以内未验收，暂停本模块宫位计算，不切换宫制。')
    asc=degrees(atan2(cos(theta),-sin(theta)*cos(eps)-tan(phi)*sin(eps)))%360
    mc=degrees(atan2(sin(theta),cos(theta)*cos(eps)))%360
    return asc,mc,theta,eps,phi


def placidus(theta,eps,phi,k):
    # Solve for an eastward right-ascension offset from upper culmination.
    def residual(u):
        semi=acos(-tan(phi)*tan(eps)*sin(theta+u))
        target=k*semi/3 if k<3 else semi+(k-3)*(pi-semi)/3
        return u-target
    lo,hi=0,pi
    for _ in range(54):
        mid=(lo+hi)/2
        if residual(mid)<0:
            lo=mid
        else:
            hi=mid
    if abs(residual(mid))>1e-10:
        raise TimeInputError('半弧求解未收敛，停止宫位计算。')
    return degrees(atan2(sin(theta+mid),cos(theta+mid)*cos(eps)))%360


def cusps(angles,system):
    asc,mc,theta,eps,phi=angles
    if system in ('整宫','等宫'):
        start=asc//30*30 if system=='整宫' else asc
        return [(start+i*30)%360 for i in range(12)]
    if system not in SYSTEMS:
        raise ValueError()
    arc=(asc-mc)%360
    if not 0<arc<180:
        raise TimeInputError('轴线次序异常。')
    half=[mc]
    for k in range(1,6):
        if k==3:
            x=asc
        elif system=='Placidus':
            x=placidus(theta,eps,phi,k)
        else:
            x=mc+k*arc/3 if k<3 else asc+(k-3)*(180-arc)/3
        half.append(x%360)
    full=half+[(v+180)%360 for v in half]
    values=full[3:]+full[:3]
    widths=[(b-a)%360 for a,b in zip(values,values[1:]+values[:1])]
    if min(widths)<1e-8 or abs(sum(widths)-360)>1e-7:
        raise TimeInputError('宫头顺序异常，停止计算。')
    return values


def place(x,c):
    # Sorted distance from cusp 1 works across the 0-degree seam.
    return 1+sum((v-c[0])%360<=(x-c[0])%360 for v in c[1:])


def near(x):
    return min(x%30,30-x%30)<=MARGIN


def describe(c,positions,system,asc):
    held=system=='整宫' and near(asc)
    bodies={}
    for name,pos in positions.items():
        lon=pos['黄经']
        dist=min(abs((lon-v+180)%360-180) for v in c)
        bodies[name]=dict(黄经=lon,宫=place(lon,c),宫界待核=held or dist<=MARGIN)
    rows=[]
    for i,v in enumerate(c,1):
        sign=int(v//30)%12
        rulers=[CLASSIC[sign]]+([OUTER[sign]] if sign in OUTER else [])
        rows.append(dict(宫=i,宫头度=round(v,7)%360,星座=SIGNS[sign],
                         星座待核=held or (system!='整宫' and near(v)),
                         宫主对照=[dict(星=k,落宫=bodies[k]['宫'],落宫待核=bodies[k]['宫界待核']) for k in rulers]))
    return dict(宫制=system,整宫全盘待核=held,宫头=rows,天体=bodies)


def compute(local,zone,longitude_east,latitude,systems=None,fold=None):
    for n,limit in ((longitude_east,180),(latitude,90)):
        if type(n) not in (int,float) or not isfinite(n) or abs(n)>limit:
            raise ValueError()
    if systems is None:
        systems=list(SYSTEMS)
    if type(systems)!=list or not systems or any(s not in SYSTEMS for s in systems) or len(set(systems))!=len(systems):
        raise ValueError()
    utc=instant(local,zone,fold)
    angles=geometry(utc,longitude_east,latitude)
    asc,mc=angles[:2]
    bodies=at_utc(utc,include_sun=True)['天体']
    def point(v):
        return dict(黄经=round(v,7)%360,星座=SIGNS[int(v//30)%12],临界待核=near(v))
    return dict(上升=point(asc),天顶=point(mc),下降=point((asc+180)%360),天底=point((mc+180)%360),
                宫制对照=[describe(cusps(angles,s),bodies,s,asc) for s in systems],
                说明='回归黄道。按地心黄经分宫，未计行星黄纬。宫主先列传统，再列外行星异说。约 0.02° 内标待核，边界值仅供复查。')


def render(out):
    lines=['# 西方本命宫位对照','',out['说明'],'']
    lines.append('、'.join(k+out[k]['星座']+' '+str(out[k]['黄经'])+'°'+('（待核）' if out[k]['临界待核'] else '')
                          for k in ('上升','天顶','下降','天底'))+'（黄经）')
    for r in out['宫制对照']:
        lines+=['','## '+r['宫制'],'']
        if r['整宫全盘待核']:
            lines+=['上升近换座，整宫全盘待核。','']
        lines+=['|宫|宫头黄经|星座|宫主及落宫|宫内天体|','|---|---|---|---|---|']
        for h in r['宫头']:
            names=[name+('（待核）' if b['宫界待核'] else '') for name,b in r['天体'].items() if b['宫']==h['宫']]
            rulers=[v['星']+str(v['落宫'])+'宫'+('（待核）' if v['落宫待核'] or h['星座待核'] else '') for v in h['宫主对照']]
            lines.append('|'+str(h['宫'])+'|'+str(h['宫头度'])+'°|'+h['星座']+('（待核）' if h['星座待核'] else '')+
                         '|'+' / '.join(rulers)+'|'+('、'.join(names) or '—')+'|')
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        payload=json.load(sys.stdin,object_pairs_hook=unique_pairs)
        if any(k in payload and payload[k] is None for k in ('fold','systems')):
            raise ValueError()
        out=compute(**payload)
        print(render(out) if sys.argv[1:] else json.dumps(out,ensure_ascii=False))
    except TimeInputError as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit('需要 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError):
        sys.exit('请核对当地时刻、时区、经纬度和宫制。')
