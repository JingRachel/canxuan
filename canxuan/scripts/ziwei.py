"""Natal placements from a civil lunar date. No inference or network access."""
from datetime import datetime,timedelta
from importlib.metadata import version
import json,sys
import dst
import ziwei_reading
from calendar_core import instant,resolve_zone,TimeInputError
from pillars import STEMS,BRANCHES as B,month_pillar
from input_guard import unique_pairs
import solar_clocks

PALACES='命 兄弟 夫妻 子女 财帛 疾厄 迁移 交友 官禄 田宅 福德 父母'.split()
NAYIN='金火木土金火水土金木水土火木水金火木土金火水土金木水土火木水'
GROUPS=dict(zip('水木金土火',range(2,7)))
NORTH={'紫微':0,'天机':-1,'太阳':-3,'武曲':-4,'天同':-5,'廉贞':-8}
SOUTH={'天府':0,'太阴':1,'贪狼':2,'巨门':3,'天相':4,'天梁':5,'七杀':6,'破军':10}
TRANS=dict(zip(STEMS,(
 '廉贞 破军 武曲 太阳','天机 天梁 紫微 太阴','天同 天机 文昌 廉贞',
 '太阴 天同 天机 巨门','贪狼 太阴 右弼 天机','武曲 贪狼 天梁 文曲',
 '太阳 武曲 太阴 天同','巨门 太阳 文曲 文昌','天梁 紫微 天府 武曲','破军 巨门 太阴 贪狼')))
# 三合派 default: 壬 takes 左辅化科. The 卷二 transcription has 天府 and is kept for reference.
BOOK_REN=TRANS['壬']
TRANS['壬']=BOOK_REN.replace('天府','左辅')
CYCLE=[STEMS[i%10]+B[i%12] for i in range(60)]
# Placement rules below follow the common 安星 verses; cross-checked against iztro.
KUI_YUE=dict(zip(STEMS,('丑未','子申','亥酉','亥酉','丑未','子申','丑未','午寅','卯巳','卯巳')))
LU=dict(zip(STEMS,'寅卯巳午巳午申酉亥子'))
# Keyed by the birth-year branch group: 天马, 火星 start, 铃星 start, 小限 start.
GROUPED={'寅午戌':('申','丑','卯','辰'),'申子辰':('寅','寅','戌','戌'),
         '巳酉丑':('亥','卯','戌','未'),'亥卯未':('巳','酉','戌','丑')}


def by_year_branch(branch):
    return next(v for k,v in GROUPED.items() if branch in k)


def minor_stars(stem,branch,month,hour):
    h=B.index(hour)
    lu=B.index(LU[stem])
    aux=dict(文昌=B[(10-h)%12],文曲=B[(4+h)%12],左辅=B[(3+month)%12],右弼=B[(11-month)%12],
             天魁=KUI_YUE[stem][0],天钺=KUI_YUE[stem][1],禄存=B[lu])
    harm=dict(擎羊=B[(lu+1)%12],陀罗=B[(lu-1)%12],地空=B[(11-h)%12],地劫=B[(11+h)%12])
    if branch:
        horse,fire,bell,_=by_year_branch(branch)
        aux['天马']=horse
        harm.update(火星=B[(B.index(fire)+h)%12],铃星=B[(B.index(bell)+h)%12])
    return aux,harm


def periods(row,gender,years):
    """大限 and 小限 need gender; 流年 needs only the calendar years asked for."""
    out={}
    stem,branch=row['农历年']
    born=row['农历年数']
    palace={v['干支'][1]:(name,v['干支']) for name,v in row['十二宫'].items()}
    life=B.index(row['命宫'][1])
    step=None
    if gender:
        step=1 if (STEMS.index(stem)%2==0)==(gender=='男') else -1
        start='一二三四五六'.index(row['五行局'][1])+1
        rows=[]
        for i in range(12):
            name,pillar=palace[B[(life+step*i)%12]]
            # 《全书》安大限诀 starts one palace further on than current practice.
            rows.append(dict(农历年=[born+start+10*i-1,born+start+10*i+8],虚岁=[start+10*i,start+10*i+9],宫=name,干支=pillar,
                             全书起诀宫=palace[B[(life+step*(i+1))%12]][0]))
        spots={s:name for name,v in row['十二宫'].items() for s in v['主星']+v['辅星']}
        for r in rows:
            # Decade 四化 from the palace stem is later common practice, not found in 《全书》.
            r['大限四化']={label:dict(星=star,宫=spots[star]) for label,star in zip('禄权科忌',TRANS[r['干支'][0]].split())}
        out['大限']=rows
        out['顺逆']='顺行' if step==1 else '逆行'
    if years:
        out['流年']=[]
        for year in years:
            age=year-born+1
            if age<1:
                raise TimeInputError('流年早于出生年份。')
            pillar=CYCLE[(year-4)%60]
            item=dict(农历年=year,干支=pillar,虚岁=age,流年命宫=palace[pillar[1]][0])
            positions={s:v['干支'][1] for v in row['十二宫'].values() for s in v['主星']+v['辅星']}
            item['流年四化']={label:dict(星=star,宫=palace[positions[star]][0])
                           for label,star in zip('禄权科忌',TRANS[pillar[0]].split())}
            if step:
                first=B.index(by_year_branch(branch)[3])
                sign=1 if gender=='男' else -1
                item['小限宫']=palace[B[(first+sign*(age-1))%12]][0]
                hit=[r for r in out['大限'] if r['虚岁'][0]<=age<=r['虚岁'][1]]
                item['所在大限']=hit[0]['宫'] if hit else '未起大限'
            out['流年'].append(item)
    return out


def zi_position(day,group):
    pad=(-day)%group
    return (1+(day+pad)//group+(-pad if pad%2 else pad))%12


# 安身主 by birth-year branch, 子 to 亥. 《全书》卷二 prints “子午人火玲星”; iztro takes 火星.
BODY_STARS='火星 天相 天梁 天同 文昌 天机 火星 天相 天梁 天同 文昌 天机'.split()


def chart(stem,month,day,hour,year_branch=None):
    if year_branch is not None and year_branch not in tuple(B):
        raise ValueError()
    if stem not in tuple(STEMS) or hour not in tuple(B) or type(month)!=int or type(day)!=int or not (1<=month<=12 and 1<=day<=30):
        raise ValueError()
    h=B.index(hour)
    life=(month+1-h)%12
    body=(month+1+h)%12
    palaces={B[(life-i)%12]:p for i,p in enumerate(PALACES)}
    pillar=month_pillar(stem,B[life])
    element=NAYIN[CYCLE.index(pillar)//2]
    group=GROUPS[element]
    z=zi_position(day,group)
    stars={k:B[(z+i)%12] for k,i in NORTH.items()}
    stars.update({k:B[(4-z+i)%12] for k,i in SOUTH.items()})
    aux,harm=minor_stars(stem,year_branch,month,hour)
    positions={**stars,**aux}
    tables={'生年四化':TRANS[stem]}
    changes={key:{label:dict(星=star,地支=positions[star],宫=palaces[positions[star]])
                  for label,star in zip('禄权科忌',value.split())} for key,value in tables.items()}
    rows={name:dict(干支=month_pillar(stem,b),主星=[s for s,x in stars.items() if x==b],
                   辅星=[s for s,x in aux.items() if x==b],
                   煞星=[s for s,x in harm.items() if x==b]) for b,name in palaces.items()}
    out=dict(时支=hour,命宫=pillar,身宫=B[body],身宫所在=palaces[B[body]],
                五行局=element+'一二三四五六'[group-1]+'局',十二宫=rows,生年四化=changes)
    if year_branch is not None:
        star=BODY_STARS[B.index(year_branch)]
        out['身主']=dict(星=star,宫=palaces[{**positions,**harm}[star]],生年支=year_branch)
    return out


def compute(local=None,zone=None,fold=None,date=None,gender=None,years=None,longitude_east=None):
    if gender not in (None,'男','女'):
        raise TimeInputError('性别只接受“男”或“女”，只用于定大限小限的顺逆。')
    if years is not None and (type(years)!=list or not 1<=len(years)<=12 or
                              any(type(y)!=int or not 1900<=y<=2099 for y in years)):
        raise TimeInputError('years 要给 1 到 12 个农历年份（1900–2099）。')
    if date is not None:
        raise TimeInputError('紫微需要出生时辰。只知道大概时段请传 start 和 end；完全不知道时定不了命宫。')
    wall=instant(local,zone,fold).astimezone(resolve_zone(zone))
    if version('lunar_python')!='1.5.0':
        raise ImportError()
    from lunar_python import Solar
    shift=dst.saving(wall)
    clocks=[('记录时间按标准时间看' if shift else None,wall)]
    if shift:
        clocks.append(('记录时间按夏令时钟表读数看',wall-shift))
    solar_note=None
    if longitude_east is not None:
        # 三合派 has no single rule on solar time: the clock chart stays the main one,
        # and apparent solar time adds a chart only when the day or hour differs.
        solar_clocks.validate_longitude(longitude_east)
        utc=instant(local,zone,fold)
        solar=(utc.replace(tzinfo=None)+timedelta(seconds=240*longitude_east)
               +timedelta(seconds=solar_clocks.equation_seconds(utc)))
        key=lambda t:(t.date()+timedelta(days=int(t.hour==23)),(t.hour+1)//2%12)
        solar_note=f'按出生地经度换算，太阳时约 {solar:%m月%d日 %H:%M}，'
        if key(solar) in [key(clock) for _,clock in clocks]:
            solar_note+='排盘日和时辰与钟表时间能对上，不另排对照盘。'
        else:
            clocks=[(basis or '按钟表时间看',clock) for basis,clock in clocks]
            clocks.append(('按出生地太阳时看',solar))
            solar_note+=('排盘日或时辰与钟表时间不同，下面多给一张对照盘。用哪种时间三合派没有统一做法，'
                         '本版以钟表时间的盘为主。')
        offset=(solar.hour*60+solar.minute-60)%120
        if min(offset,120-offset)<=2:
            solar_note+='太阳时正好贴着时辰交界，经度或记录差一点就会换。'
    results=[]
    for basis,clock in clocks:
        hour=B[(clock.hour+1)//2%12]
        # 三合派 default: the late 子 hour (from 23:00) already belongs to the next day.
        for day_shift in (int(clock.hour==23),):
            d=clock.date()+timedelta(days=day_shift)
            lunar=Solar.fromYmd(d.year,d.month,d.day).getLunar()
            month=lunar.getMonth()
            leap=month<0
            month=abs(month)
            if d.year>2099:
                raise TimeInputError('换日后超出验证年份。')
            # 三合派 default for a leap month: up to the 15th counts as this month,
            # later days as the next. 《全书》 itself always takes the next month.
            if not leap:
                uses=[(month,None)]
            elif lunar.getDay()<=15:
                uses=[(month,'闰月按本月起宫（十五日及以前）')]
            else:
                uses=[(month%12+1,'闰月按下月起宫（十五日后）')]
            for used,rule in uses:
                row=dict(日界='晚子时按次日' if day_shift else '当日',
                         农历年=lunar.getYearInGanZhi(),月=month,闰月=leap,日=lunar.getDay(),
                         **chart(lunar.getYearGan(),used,lunar.getDay(),hour,lunar.getYearZhi()))
                if rule:
                    row['闰月取法']=rule
                if gender or years:
                    row['农历年数']=lunar.getYear()
                    row['运限']=periods(row,gender,years)
                if basis:
                    row['时间口径']=basis
                row['解读']=ziwei_reading.read(row,gender)
                if '运限' in row:
                    row['运限解读']=ziwei_reading.period_reading(row,row['运限'])
                if day_shift:
                    same=Solar.fromYmd(clock.year,clock.month,clock.day).getLunar()
                    m=abs(same.getMonth())
                    if same.getMonth()<0 and same.getDay()>15:
                        m=m%12+1
                    other=chart(same.getYearGan(),m,same.getDay(),hour,same.getYearZhi())['十二宫']['命']
                    row['当日排法命宫']=(basis+'时' if basis else '')+other['干支']+'，'+('、'.join(other['主星']) or '无主星')
                results.append(row)
    out=dict(候选=results,说明='当地民用日期按中国农历表换算，农历年干起局。十四主星、辅星煞星和生年四化；大限流年给宫位主题和提问，不预测事件。')
    if any(r['日界']=='晚子时按次日' for r in results):
        out['晚子提示']='23 点以后出生按次日排盘（晚子时归次日，三合资料多处采用）。也有按当日排的做法，那样命宫是'+'；'.join(r['当日排法命宫'] for r in results if '当日排法命宫' in r)+'。'
    if any(r['闰月'] for r in results):
        out['闰月提示']='出生在农历闰月。按三合派通行做法，十五日及以前算本月，之后算下月；《全书》条文是一律算下月。'
    if shift:
        out['夏令时提示']='出生日期处于夏令时，记录用的是哪种时间会影响结果，下面两种分别列出。'
    if solar_note:
        out['太阳时提示']=solar_note
    offset=(wall.hour*60+wall.minute-60)%120
    if min(offset,120-offset)<=20:
        out['交界提示']='出生时间离时辰交界不到 20 分钟。记录误差或改按太阳时，都可能换成相邻时辰的盘。'
    return out


def compute_range(start,end,zone):
    """Every distinct chart inside one civil time span; the end is excluded."""
    begin,stop=datetime.fromisoformat(start),datetime.fromisoformat(end)
    if begin.tzinfo or stop.tzinfo or not timedelta(0)<stop-begin<=timedelta(days=1):
        raise ValueError()
    # Charts change only on the hour, so each piece between full hours is uniform.
    edges=[begin]
    t=begin.replace(minute=0,second=0,microsecond=0)+timedelta(hours=1)
    while t<stop:
        edges.append(t)
        t+=timedelta(hours=1)
    edges.append(stop)
    found,spans,summer={},{},False
    for left,right in zip(edges,edges[1:]):
        try:
            out=compute(left.isoformat(timespec='minutes'),zone)
        except TimeInputError as e:
            # A clock time skipped or repeated by a daylight-saving change.
            if '年份' in str(e):
                raise
            continue
        summer=summer or '夏令时提示' in out
        for r in out['候选']:
            key=(r['农历年'],r['月'],r['闰月'],r.get('闰月取法'),r['日'],r['时支'],r['日界'])
            basis=r.pop('时间口径',None)
            names=[basis] if basis else ['记录时间按标准时间看','记录时间按夏令时钟表读数看']
            found.setdefault(key,r)
            for name in names:
                pieces=spans.setdefault(key,{}).setdefault(name,[])
                a,b=left.strftime('%H:%M'),right.strftime('%H:%M')
                if right.date()>left.date() and b=='00:00':
                    b='24:00'
                if pieces and pieces[-1][1]==a:
                    pieces[-1][1]=b
                else:
                    pieces.append([a,b])
    if not found:
        raise ValueError()
    rows=[]
    for key,r in found.items():
        text={name:'、'.join(a+'–'+b for a,b in pieces) for name,pieces in spans[key].items()}
        if summer:
            r['记录钟点']={'若是标准时间':text.get('记录时间按标准时间看','不会出现'),
                        '若是夏令时钟表时间':text.get('记录时间按夏令时钟表读数看','不会出现')}
        else:
            r['记录钟点']={'记录钟点':text['记录时间按标准时间看']}
        rows.append(r)
    # Order rows by the earliest recorded clock time that can produce them.
    rows.sort(key=lambda r:min(v for v in r['记录钟点'].values() if v!='不会出现'))
    out=dict(候选=rows,时段=[start,end],说明='出生时间只知道范围，下面各盘并列，不按经历挑选。十四主星、辅星煞星和生年四化；庙旺和解读按确定到一张盘后再看。')
    if any(r['闰月'] for r in rows):
        out['闰月提示']='时段内有农历闰月，按十五日分界取起宫月。'
    if summer:
        out['夏令时提示']='时段涉及夏令时。记录的时间是标准时间还是当时钟表读数，对应的盘不同，表中分两列。'
    return out


def lunar_day(r):
    text=('闰' if r['闰月'] else '')+f"{r['月']}月{r['日']}日"
    if r['闰月']:
        text+='（按'+('下' if '下月' in r['闰月取法'] else '本')+'月起宫）'
    return text


def render_range(out,originals=False):
    """One table for several hours; each quote and the source appear once."""
    rows=out['候选']
    lines=['# 紫微本命位置 · 时段','',out['说明']]
    for key in ('夏令时提示','闰月提示'):
        if key in out:
            lines+=['',out[key]]
    heads=list(rows[0]['记录钟点'])
    lines+=['','|盘|'+'|'.join(heads)+'|农历日|时辰|命宫主星|身宫落在|','|'+'---|'*(5+len(heads))]
    for n,r in enumerate(rows,1):
        stars='、'.join(r['十二宫']['命']['主星']) or '无主星'
        clocks='|'.join(r['记录钟点'][h] for h in heads)
        lines.append(f"|{n}|{clocks}|{lunar_day(r)}|{r['时支']}时|{stars}|{r['身宫所在']}宫|")
    for name in rows[0]['生年四化']:
        places=[[f"{v['星']}化{k}在{v['宫']}宫" for k,v in r['生年四化'].get(name,{}).items()] for r in rows]
        common=[x for x in places[0] if all(x in other for other in places)]
        lines+=['',name+'：各盘相同的落宫：'+('、'.join(common) or '没有')+'。']
        for n,items in enumerate(places,1):
            rest=[x for x in items if x not in common]
            if rest:
                lines.append(f"- 盘{n}："+'、'.join(rest))
    lines+=['','### 书中说法','',rows[0]['解读']['性质'],'出处：'+rows[0]['解读']['来源'],'']
    stars={s:None for r in rows for s in r['十二宫']['命']['主星']}
    lines+=[f"- {s}："+ziwei_reading.quoted(*ziwei_reading.STARS[s],originals) for s in stars]
    minor={s:None for r in rows for s in r['十二宫']['命']['辅星']+r['十二宫']['命']['煞星']}
    lines+=[f"- {s}："+ziwei_reading.quoted(*ziwei_reading.MINOR[s],originals) for s in minor if s in ziwei_reading.MINOR]
    lines+=[f"- 化{k}："+ziwei_reading.quoted(q,plain,originals) for k,(q,plain) in ziwei_reading.CHANGES.items()]
    return '\n'.join(lines)


def period_lines(p):
    lines=[]
    if '大限' in p:
        lines+=['### 大限（'+p['顺逆']+'，虚岁）','','大限按三合派通行排法从命宫起。','',
                '|虚岁|农历年|宫|干支|','|---|---|---|---|']
        lines+=[f"|{r['虚岁'][0]}–{r['虚岁'][1]}|{r['农历年'][0]}–{r['农历年'][1]}|{r['宫']}|{r['干支']}|" for r in p['大限'][:9]]
    if '流年' in p:
        small='小限宫' in p['流年'][0]
        lines+=['','### 流年','','|农历年|虚岁|流年命宫|'+('小限宫|所在大限|' if small else '')+'四化|',
                '|---|---|---|'+('---|---|' if small else '')+'---|']
        for y in p['流年']:
            four='、'.join(f"{v['星']}化{k}（{v['宫']}）" for k,v in y['流年四化'].items())
            lines.append(f"|{y['农历年']}{y['干支']}|{y['虚岁']}|{y['流年命宫']}|"+
                         (f"{y['小限宫']}|{y['所在大限']}|" if small else '')+four+'|')
    return lines


def render(out,originals=False):
    if '时段' in out:
        return render_range(out,originals)
    lines=['# 紫微本命位置','',out['说明']]
    lines+=['','## 这份结果分四层']
    lines+=['- 可核对：历法换算、时辰、太阳时和安星位置。同样的输入和取法得到同样的盘；取法本身是选择，各家有不同。',
            '- 书上说法：“书里说”和原文。能核对书里有没有这句话，不能核对说得对不对。',
            '- 本项目解读：大白话、性情句、宫位主题和提问。未经验证。',
            '- 现实研究：和星盘无关，不为任何星曜或命盘背书。']
    for key in ('夏令时提示','太阳时提示','闰月提示','晚子提示','交界提示'):
        if key in out:
            lines+=['',out[key]]
    if len(out['候选'])>1:
        lines+=['','|盘|时辰|命宫主星|身宫落在|','|---|---|---|---|']
        for n,r in enumerate(out['候选'],1):
            stars='、'.join(r['十二宫']['命']['主星']) or '无主星'
            label=(r['时间口径']+'·' if '时间口径' in r else '')+r['时支']+'时'+('·按'+('下' if '下月' in r['闰月取法'] else '本')+'月' if r['闰月'] else '')
            lines.append(f"|{n}|{label}|{stars}|{r['身宫所在']}宫|")
    for r in out['候选']:
        lines+=['',f"## {r['农历年']}年{lunar_day(r)} · {r['时支']}时 · {r['日界']}"+(' · '+r['时间口径'] if '时间口径' in r else ''),'',
                f"{r['五行局']}，身宫在{r['身宫']}，落{r['身宫所在']}宫。",'',
                '|宫|干支|主星|辅星|煞星|','|---|---|---|---|---|']
        for k,v in r['十二宫'].items():
            graded=lambda names:'、'.join(ziwei_reading.graded(s,v['干支'][1]) for s in names)
            lines.append('|'+k+'|'+v['干支']+'|'+(graded(v['主星']) or '无主星')+'|'+(graded(v['辅星']) or '—')+'|'+(graded(v['煞星']) or '—')+'|')
        for name,table in r['生年四化'].items():
            lines+=['',name+'　'+'、'.join(x['星']+'化'+k+'（'+x['宫']+'宫）' for k,x in table.items())]
        lines+=['','括号内是庙旺等级（庙、旺、得、利、平、不、陷，从强到弱），用 iztro 默认表，与《全书》卷二的总表一致，同书分星正文另有几处说法不同；三合派没有查到统一标准。']
        lines+=['']+ziwei_reading.lines(r['解读'],originals)
        if '运限' in r:
            lines+=['']+period_lines(r['运限'])
            lines+=['']+ziwei_reading.period_reading_lines(r['运限解读'])
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report'],['--report','--originals']):
            raise ValueError()
        payload=json.load(sys.stdin,object_pairs_hook=unique_pairs)
        if 'fold' in payload and type(payload['fold'])!=int:
            raise ValueError()
        out=compute_range(**payload) if 'start' in payload else compute(**payload)
        print(render(out,'--originals' in sys.argv) if sys.argv[1:] else json.dumps(out,ensure_ascii=False))
    except TimeInputError as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit('需要 lunar_python 1.5.0。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError):
        sys.exit('请核对当地时刻、时区及回拨分支。')
