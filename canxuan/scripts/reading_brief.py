"""Short local reading, preserving candidate identities and conditional evidence."""
import wealth_blade
import month_origins, killer_balance
import compatibility
import pattern_premises, source_premises, officer_review
import json
import brief_cycles
import brief_clocks
import flow_review
import earth_timing
import timed_strength
import hour_review
import lunar_input
import dst
import brief_evidence
import brief_short
import strength_review
import month_division
import sys
from input_guard import unique_pairs
from conditional_chart import compare_charts
from chart_window import calculate
from ten_gods import run,POSITIONS
from usage_window import hour_options
from calendar_core import TimeInputError


def overlaps(data):
    """Join on exact positions, never on element alone or across charts."""
    review=data['推演核对']
    usage=review['取用对读']
    climate=usage['季节对读']
    other=data['四时对读']
    if other is None:
        return []
    ledger=usage['证据索引']
    marks={}
    def tag(k,source):
        if k not in ledger:
            raise ValueError()
        marks.setdefault(k,[]).append(source)
    for k in climate['明干']+climate['藏干']:
        tag(k,'子平')
    for ids in other['逐项位置'].values():
        for k in ids:
            tag(k,'四时')
    results=[]
    for path in review['取格条件']:
        for label in ('相配线索','反查线索'):
            for point in path[label]:
                k=point['柱位']+'明'+point['干']
                if k not in marks:
                    continue
                d=next(g for g,ids in usage['日干扶抑'].items() if k in ids)
                results.append(dict(月藏=path['月藏'],假设十神=path['十神'],位置=k,
                    另核=path['另核'],相反线索=[y['柱位']+'明'+y['干']+'（'+y['十神']+'）'
                        for y in path['相配线索' if label=='反查线索' else '反查线索']],
                    明干十神=point['十神'],格局作用=label,相对日干=d,季节出处=marks[k]))
    return results


def extract(data):
    season=data['时令对照']
    usage=data['推演核对']['取用对读']
    climate=usage['季节对读']
    other=data['四时对读']
    refs={}
    if other:
        key=other['主题']
        refs['四时']=dict(定位='《命理探原》转引《穷通宝鉴》·论四时之'+key[1]+'宜忌（'+key+'）',
                        限制=other['限制'])
        if '依据层次' in climate:
            refs['子平']=dict(定位='《子平真诠·论用神配气候得失》'+key+'（'+climate['依据层次']+'）',
                            限制=climate['限制'])
    return dict(**brief_evidence.extract(data),季节依据=refs,四柱={p:x['干支'] for p,x in data['逐柱'].items()},
                日主=data['日主']['天干']+data['日主']['五行'],缺柱=data['未提供'],
                月藏=[x['月藏']+x['十神'] for x in usage['月令起点'] or []],
                季节=season['季节'],同位对读=overlaps(data),待核=data['待核']+season['待核'])


def analyze(payload):
    if type(payload)!=dict:
        raise ValueError()
    lunar=None
    if "lunar" in payload:
        payload,lunar=lunar_input.normalize(payload)
    flow={k:payload[k] for k in ('annual_month','flow_at') if k in payload}
    if flow:
        if len(flow)!=1 or 'annual_year' not in payload or not {'local','start'}.intersection(payload):
            raise ValueError()
        payload={k:v for k,v in payload.items() if k not in flow}
    earth='earth_timing' in payload
    if earth:
        if payload['earth_timing']!=earth_timing.MODE or 'pillars' in payload:
            raise ValueError()
        payload={k:v for k,v in payload.items() if k!='earth_timing'}
    division='division' in payload
    if division:
        if payload['division']!=month_division.SOURCE or 'pillars' in payload:
            raise ValueError()
        payload={k:v for k,v in payload.items() if k!='division'}
    options={k:payload[k] for k in ('annual_year','direction','count') if k in payload}
    if options:
        if ('annual_year' not in options or type(options['annual_year'])!=int
                or not 1901<=options['annual_year']<=2099 or 'pillars' in payload
                or options.get('direction','并列') not in ('顺','逆','并列')
                or type(options.get('count',8))!=int or not 1<=options.get('count',8)<=12):
            raise ValueError()
        payload={k:v for k,v in payload.items() if k not in options}
    hour_set=None
    hour_table=None
    if 'hour_branches' in payload:
        if type(payload.get('pillars'))!=dict or set(payload['pillars'])!={'年柱','月柱','日柱'}:
            raise TimeInputError('只有已知年月日三柱且缺时柱时才可按时支筛选。')
        hour_set=payload['hour_branches']
        hour_review.validate(hour_set)
        payload={k:v for k,v in payload.items() if k!='hour_branches'}
    keys=set(payload)
    notes=[]
    if lunar:
        notes.append('按中国农历日期换为当地公历 '+lunar['公历日期']+'，保留当地钟面与时区。年柱按立春、月柱按节另算。')
    extra=None
    hours=None
    sources={}
    clock_rows=[]
    if keys in ({'pillars'},{'pillars','day_stem'}):
        kind='已知柱位'
        data=run(payload)
        charts=[data]
        if data['未提供']==['时柱']:
            h=hour_options(data,strength=True,branches=hour_set)
            hour_table=h["补时交集"]
            hours=h['补时旺衰']
            extra=h['时柱增量']['月藏时透']
            notes.append('年月日固定，'+('只查'+'、'.join(hour_set)+'时，' if hour_set else '')+
                         ('另核两种子时推法。' if not hour_set or '子' in hour_set else '')+'未反查历日。')
        if data['未提供']:
            notes.append('缺'+'、'.join(data['未提供'])+'，仅列已知位置。')
        if data['时令对照']['季节']=='秋':
            notes.append('仅凭柱位不能核实寒露或霜降的具体边界。')
    elif {'local','zone'}<=keys<={'local','zone','fold','longitude_east'}:
        kind='当地时刻'
        if 'fold' in payload and type(payload['fold'])!=int:
            raise ValueError()
        result=compare_charts(**{k:v for k,v in payload.items() if k!="longitude_east"})
        sources={i:'、'.join(r['日界条件']) for i,r in enumerate(result['候选'],1)}
        if 'longitude_east' in payload:
            sources=brief_clocks.point(payload,result)
            clock_rows=result['时制联表']
            notes.append('三种钟面按同一瞬间、经度与日界联查。例证经度不代表出生地。')
            if any(x['太阳时待核'] for x in clock_rows):
                notes.append('太阳时接近换日或时辰边界，须复核。')
        saving=dst.inspect(payload['local'],payload['zone'],payload.get('fold'))
        if saving:
            notes.append(dst.note(saving))
        charts=[x['分类'] for x in result['候选']]
        edge=result['节段复核']
        if edge['临界节气']:
            notes.append(edge['临界节气']+'附近，'+edge['临界类别']+'的前后节段均待核。')
        if len({c['日主']['天干'] for c in charts})>1:
            notes.append('钟面或日界导致日主不同，十神须分别核对。' if clock_rows else '23 点和零点换日得出不同日主，十神须分别核对。')
    elif {'start','end','zone'}<=keys<={'start','end','zone','fold','longitude_east'}:
        kind='出生时段'
        result=calculate(**payload)
        charts=[x['分类'] for x in result['候选']]
        warning=dst.interval_note(payload['start'],payload['end'],payload['zone'])
        if warning:
            notes.append(warning)
        notes+=['边界待核　'+'、'.join(result['待核边界'])] if result['待核边界'] else []
        for row in result['取用时段']:
            for idx in row['盘号']:
                note=row['钟面']+'／'+row['日界']+('／fold='+str(row['fold']) if result['重复秒数'] else '')
                sources.setdefault(idx,[])
                if note not in sources[idx]:
                    sources[idx].append(note)
        sources={i:'、'.join(v) for i,v in sources.items()}
        if result['不存在秒数']:
            notes.append('时区跳变造成的不存在时刻已排除。')
        if result['重复秒数']:
            notes.append('时区存在回拨，'+('已按指定分支处理。' if 'fold' in payload else '两个分支分别保留。'))
        if 'longitude_east' in payload:
            notes.append('包括民用时、平太阳时与真太阳时。')
            clock_rows=[dict(起=seg['起'],止不含=seg['止不含'],fold=seg['fold'],**row)
                        for seg in result['区间'] if 'fold' in seg for row in seg['条件行']]
    else:
        raise ValueError()
    rows=[extract(c) for c in charts]
    views=[strength_review.inspect(c) for c in charts]
    comparison=strength_review.contrast(views,list(range(1,len(rows)+1))) if len(rows)>1 else None
    for i,r in enumerate(rows,1):
        r['三项核查']=views[i-1]
        r['条件']=sources.get(i,'已知柱位')
    stable={}
    changed=[]
    for p in POSITIONS:
        vals={r['四柱'].get(p) for r in rows}
        if len(vals)==1 and None not in vals:
            stable[p]=next(iter(vals))
        if len(vals)>1:
            changed.append(p)
    for r in rows:
        notes.extend(r['待核'])
    if "local" in payload:
        payload={k:v for k,v in payload.items() if k!="longitude_east"}
    cycles=brief_cycles.attach(payload,result,options) if options else None
    timing=month_division.compare(payload,result) if division else None
    window=(payload,result,options) if 'start' in payload else None
    flow_result=flow_review.review(options['annual_year'],cycles,rows,flow,window) if flow else None
    earth_info=earth_timing.compare(payload,result) if earth else None
    if earth_info:
        timed_strength.attach(earth_info,views,timing)
        if earth_info['按法汇总']:
            notes=['土旺分界按时段列出。下文逐盘保留原始时令假设，未替你选定取法。'
                   if t=='须另核四立时刻及计日口径，未选定土旺时段。' else t for t in notes]
    return dict(补时交集=hour_table,土旺分界=earth_info,农历换算=lunar,流月流日=flow_result,时制联表=clock_rows,旺衰候选对照=comparison,补时旺衰=hours,分日对照=timing,运年对读=cycles,输入类型=kind,共同柱位=stable,变化柱位=changed,候选=rows,缺时对照=extra,
                待核=list(dict.fromkeys(notes)),取用结论=None)


def render(out):
    rows=out['候选']
    if not rows:
        return '# 四柱简报\n\n整个时段在指定时区不存在，无法排盘。'
    fixed='、'.join(k+v for k,v in out['共同柱位'].items())
    varies='、'.join(out['变化柱位'])
    head=f"按{out['输入类型']}得到 {len(rows)} 种组合。"
    if fixed:
        head+='所列组合中相同的有'+fixed+'。'
    if varies:
        head+=varies+'随条件改变。'
    lines=['# 四柱简报','',head,'']
    lines+=['- '+t for t in out['待核']]
    lines+=['','|盘号|年 月 日 时|日主|月藏与十神|条件|','|---|---|---|---|---|']
    for i,r in enumerate(rows,1):
        cols=' '.join(r['四柱'].get(k,'—') for k in POSITIONS)
        lines.append(f"|{i}|{cols}|{r['日主']}|"+('、'.join(r['月藏']) or '缺月柱')+'|'+r['条件']+'|')
    if out['缺时对照'] is not None:
        first=[x['月藏'] for x in out['缺时对照'] if x['首次明透盘号']]
        lines+=['',('补入时柱后，月藏'+'、'.join(first)+'有可能首次明透。' if first else '所列补时没有新增月藏明透，其他依据仍可变化。')]
    lines+=hour_review.describe(out['补时交集'])
    if out['补时交集']:
        lines+=wealth_blade.hour_lines(out['补时交集']['财刃分组'])
        lines+=killer_balance.hour_lines(out['补时交集']['杀食分组'])
        lines+=officer_review.hour_lines(out['补时交集']['官杀分组'])
        lines+=source_premises.hour_lines(out['补时交集']['印杀分组'])
        lines+=pattern_premises.hour_lines(out['补时交集']['格局根位'])
        lines+=compatibility.hour_lines(out['补时交集']['相容分组'])
        lines+=month_origins.hour_lines(out['补时交集']['月藏交集'])
    if out['时制联表']:
        lines+=['','## 同一时刻的钟面对照','','仅同一行可联合使用。经度为例证，时段按段首取样。','']
        for row in out['时制联表']:
            when=(row['起']+' 至 '+row['止不含']+' 前 fold='+str(row['fold'])+' ') if '起' in row else ''
            nums='、'.join(c+'盘'+str(i) for c,i in row['盘号'].items())
            hold='，待核'+'、'.join(row['太阳时待核']) if row['太阳时待核'] else ''
            witness=row.get('例证东经度',row.get('段首例证东经度'))
            lines.append('- '+when+row['日界']+'，'+nums+hold+'。例证经度（东正西负）'+str(witness)+'°。')
        lines.append('')
    lines+=earth_timing.describe(out['土旺分界'])
    lines+=timed_strength.describe(out['土旺分界'])
    lines+=month_division.describe(out['分日对照'])
    lines+=['','## 格局与季节怎样一起看','']
    for i,r in enumerate(rows,1):
        points=r['同位对读']
        if not points:
            parts=brief_evidence.independent(r)
            lines.append(f"- 盘 {i}　"+parts[0])
            lines+=['  - '+v for v in parts[1:]]
            continue
        x=next((x for x in points if x['格局作用']=='反查线索'),points[0])
        label='需要反查' if x['格局作用']=='反查线索' else '可作为配合线索'
        lines.append(f"- 盘 {i}　若从月藏{x['月藏']}（{x['假设十神']}）取格，{x['位置']}（{x['明干十神']}）{label}。该干相对日主为{x['相对日干']}，也在{r['季节']}季的"+'、'.join(x['季节出处'])+'条目中出现。')
        if x['相反线索']:
            other='相配' if x['格局作用']=='反查线索' else '反查'
            lines.append('  - 同一月藏还见'+other+'线索 '+ '、'.join(x['相反线索'])+'。')
        lines.append('  - 另核'+x['另核']+'。')
        for key in x['季节出处']:
            ref=r['季节依据'][key]
            lines.append('  - '+ref['定位']+'。'+ref['限制']+'。')
    if any(r['季节'] for r in rows):
        lines+=['','取格条件参照《子平真诠·论用神成败救应》。每盘优先列一处反查，同位不重复计证，季节条目不能直接定喜用。',
                '篇目依据为转录或评注，未校原刻。来源链接见 references 下的 pattern_review.md、usage_review.md 和 usage_window.md。']
    lines+=['','## 旺衰依据与未决项','','“旺、相、休、囚、死”是季节分类。按仅旺与旺相两种筛法，分别比较同字、同五行及暂不计冲位或刑冲位的结果，未裁定全局强弱、定格或喜用。','根气例据《子平真诠·论十干有得时不旺失时不弱》，徐注另列。刑冲会合只核位置，不自动删根、解冲或开库。','']
    for key in ('旺衰候选对照','补时旺衰'):
        if out[key]:
            lines+=strength_review.differences(out[key],key=='补时旺衰')+['']
    for i,r in enumerate(rows,1):
        lines.append(f'- 盘 {i}　'+r['日主'])
        lines+=['  - '+v for v in brief_evidence.support(r)]
    return '\n'.join(lines+brief_cycles.describe(out['运年对读'])+flow_review.describe(out['流月流日']))
    

if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--json'],['--short']):
            raise ValueError()
        out=analyze(json.load(sys.stdin,object_pairs_hook=unique_pairs))
        if sys.argv[1:]==['--json']:
            print(json.dumps(out,ensure_ascii=False))
        elif sys.argv[1:]==['--short']:
            print(brief_short.render(out))
        else:
            print(render(out))
    except ImportError:
        sys.exit('分日、土旺分界或运年对读需要项目固定的 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as exc:
        sys.exit(str(exc))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):
        sys.exit('请核对输入，只选已知柱位、农历钟面、公历当地时刻或出生时段中的一种。')
