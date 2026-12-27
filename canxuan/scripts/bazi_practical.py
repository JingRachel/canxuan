"""Local practical reading, v0.9.0. Explicit lenses, no hidden user history."""
import argparse
import json
import sys
from datetime import date
from input_guard import unique_pairs
from calendar_core import TimeInputError
from reading_brief import analyze
from ten_gods import analyze as classify,relation,POSITIONS,ELEMENTS
from branch_relations import collect
from practical_topics import FAMILY,YEAR,prompts
from usage_review import TOPICS
from practical_judgment import evaluate,timing_for,compare
from earth_timing import MODE
from lunar_input import normalize
import dst
import period_notes
from luck_cycle import compute as luck_compute
from bazi_compare import compare as boundary_compare
from calendar_core import day_cycle

SCHOOLS=('并读','格局','扶抑','调候')
STYLES=('白话','古典','核验')


def join(values):
    return '、'.join(values) or '未见'


def balance(row):
    review=row['三项核查']['旺衰对读']['判据核验']['三项合看']
    checks=[]
    for source in review['逐项']:
        mode=source['根法']
        v=review['根位对照'][mode]
        pos,neg=v['明干根位']['扶助'],v['明干根位']['抑泄耗']
        # Only directional evidence. No weighted majority across correlated methods.
        if source['入选'] and v['日主'] and pos and not neg:
            status='偏强线索'
        elif not source['入选'] and not v['日主'] and neg and not pos:
            status='偏弱线索'
        else:
            status='证据混合'
        checks.append(dict(前提=source['时令'],时态=source['时态'],筛法=source['筛法'],根法=mode,
                           日主根=v['日主'],扶助=pos,克泄耗=neg,方向=status))
    views=list(dict.fromkeys(r['方向'] for r in checks))
    label=views[0] if len(views)==1 else '随口径变化'
    if row['缺柱']:
        label='缺柱待核'
        for check in checks:
            check['方向']=label
    elem=row['日主'][1]
    cycle=ELEMENTS[ELEMENTS.index(elem):]+ELEMENTS[:ELEMENTS.index(elem)]
    support=cycle[4]+'印、'+cycle[0]+'比劫'
    drain=cycle[1]+'食伤、'+cycle[2]+'财、'+cycle[3]+'官杀'
    plans={'偏强线索':f'先查{drain}能否泄、耗、制，复核{support}是否加重偏向。',
           '偏弱线索':f'先查{support}能否生扶，再看{drain}是否增加负担。'}
    base=checks[0]
    phase=base['时态']
    season={'旺':'四时当旺','相':'四时为相，仅旺与旺相两法在此分开'}.get(phase,'四时未入旺相')
    roots=base['日主根']
    root='同字有根' if roots else ('只见同五行异字根' if checks[1]['日主根'] else '同五行根也未见')
    if base['扶助'] and base['克泄耗']:
        tension='两方明干都有同字根，不能只看月令'
    elif base['扶助']:
        tension='有同字根的明干集中在扶助一侧'
    elif base['克泄耗']:
        tension='有同字根的明干集中在克泄耗一侧'
    else:
        tension='两方明干都没有同字根，需查异字根与藏干'
    return dict(结构=season+'，'+root+'。'+tension+'。',倾向=label,分路=checks,取用=plans.get(label,
        f'若偏强，考察{drain}。若偏弱，考察{support}。两者所需前提不同，暂不定喜忌。'))


def pattern(row,raw):
    entries=raw['推演核对']['取用对读']['月令起点'] or []
    candidates=[]
    for z in entries:
        links=[p for p in row['三项核查']['格局前提']['逐项'] if p['月藏']==z['月藏']]
        traces=[]
        for p in links:
            traces.append(dict(配合=p['配合'],柱位=p['配合位'],反查=p['反查'],
                需身=list(dict.fromkeys(x['需身'] for x in p['条件分路'] if x['需身']!='未限定')),
                前提=list(dict.fromkeys(('若身'+x['需身']+'，' if x['需身']!='未限定' else '')+x['待核'] for x in p['条件分路'])),
                扩展冲突=p['冲突组号'],限制=p['原配合限制']))
        candidates.append(dict(月藏=z['月藏'],十神=z['十神'],明透=z['明透'],路径=traces))
    explicit=[c for c in candidates if c['明透']]
    focus=explicit or candidates
    return dict(筛选='月藏同字透干' if explicit else '未见同字透干，保留月藏各路',
                候选=[c['月藏']+c['十神'] for c in focus],逐项=candidates)


def synthesis(raw,p,b,season):
    roles={x['月藏']+x['十神']:x for x in p['逐项']}
    routes={t['配合'] for k in p['候选'] for t in roles[k]['路径']}
    if {'伤官生财','伤官见官'}<=routes:
        text='同一处伤官既能生财，也会克官。放到实际项目里，可以问自己，改进方案能否既交出成果，又满足验收要求？'
    elif {'印遇杀','印多用财'}<=routes:
        text='印能承接杀，也可能受财所制。判断前要先查印的根与财的位置，不能同时假定印不足和印过多。'
    elif {'食神生财','食带杀查无财'}<=routes:
        text='食神生财与食带杀查无财对财的要求相反。若财确已透出，后一条的无财条件就不满足。'
    elif len(p['候选'])>1:
        text='同一月支有多个取格起点。先分别检查各自的配合与限制，不能拿一条的有利条件抵消另一条的冲突。'
    elif not routes:
        text='目前只能定位月令起点。缺少可直接匹配的配合，不能据此排除其他取格方式。'
    else:
        text='当前可追查'+join(sorted(routes))+'。还要把所需的强弱前提与本盘证据对照，不能单凭配合名称断成败。'
    if b['倾向'] in ('证据混合','随口径变化','缺柱待核'):
        text+='日主偏强还是偏弱现在定不下来，依赖这一点的说法都只算假设。'
    monthly={z['月藏']:z for z in p['逐项']}
    for pos in ('时柱','月柱','年柱'):
        if pos not in raw['逐柱']:continue
        t=raw['逐柱'][pos]['明干']
        e=t['五行']
        if not season or e not in season['逐项位置']:continue
        a=t['天干']
        tag='它同时藏在出生月的地支里，' if a in monthly else ''
        function={'同我':'是日主的同类','生我':'在扶助日主','我生':'在释放日主的力量','我克':'需要日主花力气去管','克我':'在约束日主'}[t['相对日干']]
        text+=f"{pos}天干的{a}{e}是{t['十神']}，{tag}{function}。看季节时还会提到这个{e}，仍是同一个字，不能算成两份证据。"
        break
    return text


def one(row,timing=None):
    raw=classify(row['四柱'],row['日主'][0])
    rows=raw['逐柱']
    b=balance(row)
    p=pattern(row,raw)
    season=raw['四时对读']
    climate=raw['推演核对']['取用对读']['季节对读']
    listed={pos:dict(干支=r['干支'],明干='日主' if pos=='日柱' else r['明干']['十神'],
                   藏干=[x['天干']+x['十神'] for x in r['藏干']]) for pos,r in rows.items()}
    roles={a['月藏']+a['十神']:a for a in p['逐项']}
    terms=list(dict.fromkeys(t['配合'] for k in p['候选'] for t in roles[k]['路径']))
    note='、'.join(terms) or '月藏起点尚不足以确定配合'
    if season:
        topic=season['主题']
        hint=season['限制']
        if topic in TOPICS:
            hint+=f"。另查{climate['核查五行']}，{climate['限制']}"
    else:
        topic='缺月支'
        hint='补齐月柱后再查'
    judgment=evaluate(raw,b,p,season,timing)
    if not judgment['土段参与']:
        b['分路']=[x for x in b['分路'] if x['前提']=='按四时']
        labels=set(x['方向'] for x in b['分路'])
        b['倾向']=next(iter(labels)) if len(labels)==1 else '随口径变化'
    return dict(实用判断=judgment,四柱=listed,日主=row['日主'],条件=row['条件'],缺柱=row['缺柱'],
                合看=synthesis(raw,p,b,season),表层五行=raw['表层五行计数'],格局=p,配合摘要=note,扶抑=b,
                调候=dict(主题=topic,提示=hint,四时=season,子平=climate),
                观察=prompts(rows),待核=row['待核'])


def annual_view(cycle,num,row):
    top=cycle['流年']
    role=relation(row['日主'][0],top[0])['十神']
    marks={k:r['干支'][1] for k,r in row['四柱'].items()}
    marks['岁支']=top[1]
    links=[r['组合']+r['类别']+'（'+'、'.join(r['位置'])+'）' for r in collect(marks,tuple(marks))[0] if '岁支' in r['位置']]
    options=[]
    for ex in cycle['试算']:
        if num not in ex['盘号']:
            continue
        for method in ex['算法对照']:
            spans=[]
            for s in method['分段']:
                if any(v['盘号']==num for v in s['逐盘']):
                    stem=relation(row['日主'][0],s['大运'][0])['十神']
                    spans.append(dict(大运=s['大运'],运干=stem,起UTC=s['起'],止前UTC=s['止不含']))
            opt=dict(方向=ex['方向'],算法=method['算法'],状态=method['状态'],分段=spans)
            if opt not in options:
                options.append(opt)
    repeat=[k for k,t in row['四柱'].items() if k!='日柱' and t['干支'][0]==top[0]]
    return dict(流年=top,岁干=role,原局同干=repeat,提示=YEAR[FAMILY[role]],岁支关系=links,大运=options,
                起UTC=cycle['起'],止前UTC=cycle['止不含'],时段采样=cycle['时段采样'])


def date_only(payload):
    """Birth date without any time: three pillars, no hour is filled in."""
    if set(payload)!={'date','zone'} or not isinstance(payload['date'],str) or len(payload['date'])!=10:
        raise ValueError('实用版仅接收排盘参数')
    day=date.fromisoformat(payload['date'])
    charts=[]
    # Both ends of the civil day, so a month or year change inside it keeps both sides.
    for clock in ('00:00','23:59'):
        found=boundary_compare(payload['date']+'T'+clock,payload['zone'],0)
        for ym in found['立春交节换年并按十二节换月']:
            chart=dict(年柱=ym['年柱'],月柱=ym['月柱'],日柱=day_cycle(day))
            if chart not in charts:
                charts.append(chart)
    parts=[prepare({'pillars':chart}) for chart in charts]
    out=parts[0]
    out['候选']=rows=[part['候选'][0] for part in parts]
    for row in rows:
        row['条件']='只有出生日期，时柱未定'
    seen={p:list(dict.fromkeys(r['四柱'].get(p,{}).get('干支') for r in rows)) for p in POSITIONS}
    out['共同柱位']={p:v[0] for p,v in seen.items() if len(v)==1 and v[0]}
    out['变化柱位']=[p for p,v in seen.items() if len(v)>1]
    out['候选比较']=compare(rows)
    notes=['出生时间未知，未补任何时辰。日柱按当天零点换日；若出生在 23 点之后，另一种日界算法会换到次日。']
    if len(charts)>1:
        notes.append('出生当天正逢交节，年柱或月柱要看具体时间，下面两种分别列出。')
    # Pillar-mode caveats about an unchecked date do not apply: the date was used.
    out['待核']=notes
    return out


def prepare(payload,year=None):
    if type(payload)!=dict:
        raise ValueError('请输入单个对象')
    if 'date' in payload:
        return date_only(payload)
    obj=dict(payload)
    lunar=None
    if 'lunar' in obj:
        obj,lunar=normalize(obj)
    if 'annual_year' in obj and obj['annual_year'] is None:raise ValueError()
    if 'annual_year' in obj:
        if year is not None and year!=obj['annual_year']:
            raise ValueError('年份不一致')
        year=obj.pop('annual_year')
    if year is not None and (type(year)!=int or not 1901<=year<=2099):
        raise ValueError('年份范围是 1901 至 2099')
    if set(obj)-{'local','zone','start','end','fold','longitude_east','direction','count','pillars','day_stem'}:
        raise ValueError('实用版仅接收排盘参数')
    timed='local' in obj or 'start' in obj
    if not timed and (year is not None or 'direction' in obj or 'count' in obj):
        raise ValueError('交运需要公历或农历时间')
    anchor=(year if year is not None else date.today().year) if timed else None
    if timed:
        birth_year=int(str(obj.get('local',obj.get('start')))[:4])
        if anchor<birth_year:
            if year is not None:raise ValueError('年份早于出生年')
            anchor=birth_year
        obj['annual_year']=anchor
    base=analyze(dict(obj,earth_timing=MODE) if timed else obj)
    if not base['候选']:
        raise ValueError('时段无有效候选')
    if any('不符' in t for t in base['待核']):
        raise ValueError('柱位推算不符，请核对年月或日时')
    if any('月柱' not in r['四柱'] or '日柱' not in r['四柱'] for r in base['候选']):
        raise ValueError('至少需要月柱与日柱')
    rows=[one(r,timing_for(base['土旺分界'],i)) for i,r in enumerate(base['候选'],1)]
    charts=[{k:v['干支'] for k,v in row['四柱'].items()} for row in rows]
    # (row, civil candidate number whose instant-based cycle data applies)
    pairs=[(row,i) for i,row in enumerate(rows,1)]
    saving=dst.inspect(obj['local'],obj['zone'],obj.get('fold')) if 'local' in obj else None
    if saving and saving['钟表时柱']!=saving['标准时柱']:
        for out in rows:
            out['条件']+='（记录时间按标准时间看，不扣夏令时）'
        for chart in saving['标准候选']:
            if chart in charts:
                rows[charts.index(chart)]['条件']+='、两种时间同盘'
                continue
            civil=next(i for i,c in enumerate(charts,1) if (c['年柱'],c['月柱'])==(chart['年柱'],chart['月柱']))
            extra=analyze({'pillars':chart})['候选'][0]
            extra['条件']='记录时间按夏令时钟表读数看（换成标准时间 '+saving['标准时间'].replace('T',' ')+'）'
            out=one(extra,timing_for(base['土旺分界'],civil))
            rows.append(out)
            pairs.append((out,civil))
    for row in rows:
        row['时间轴']={}
    if timed and 'local' in obj:
        cycles=luck_compute({k:obj[k] for k in ('local','zone','fold') if k in obj})
        for row in rows:
            row['大运年表']=period_notes.schedule(cycles,{k:v['干支'] for k,v in row['四柱'].items()})
    if timed:
        years=[anchor] if 'start' in obj else range(max(birth_year,anchor-1),min(2099,anchor+1)+1)
        for y in years:
            data=base if y==anchor else analyze(dict(obj,annual_year=y))
            assert [v['四柱'] for v in data['候选']]==[v['四柱'] for v in base['候选']]
            for row,civil in pairs:
                row['时间轴'][str(y)]=annual_view(data['运年对读'],civil,row)
    notes=[x for x in base['待核'] if not x.startswith('土旺分界按时段')]
    if timed and anchor-int('local' in obj)<=birth_year:
        notes.append('出生年仅供历法核对，出生前的时段不作个人解读。')
    seen={p:list(dict.fromkeys(r['四柱'].get(p,{}).get('干支') for r in rows)) for p in POSITIONS}
    return dict(版本='0.9.0',候选比较=compare(rows),参照年=anchor,农历换算=lunar,
                共同柱位={p:v[0] for p,v in seen.items() if len(v)==1 and v[0]},
                变化柱位=[p for p,v in seen.items() if len(v)>1],待核=notes,候选=rows,
                全局裁决=None,事件预测=None)


def main():
    from practical_report import render
    parser=argparse.ArgumentParser(description='八字实用版 · 从标准输入读取排盘 JSON')
    parser.add_argument('--school',choices=SCHOOLS,default='并读')
    parser.add_argument('--style',choices=STYLES,default='白话')
    parser.add_argument('--year',type=int)
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args()
    try:
        result=prepare(json.load(sys.stdin,object_pairs_hook=unique_pairs),args.year)
        if args.json:
            print(json.dumps(result,ensure_ascii=False))
        else:
            sys.stdout.write(render(result,args.school,args.style))
    except ImportError:
        sys.exit('请使用项目锁定依赖的 Python 环境。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as e:
        sys.exit(str(e))
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as e:
        sys.exit('无法生成报告，请核对日期、时区、柱位和字段。'+(str(e) if isinstance(e,ValueError) and str(e).startswith(('交运需要','柱位推算','至少需要','年份','实用版','时段无')) else ''))


if __name__=='__main__':
    main()
