"""Render one immutable interpretation in three registers."""
from bazi_practical import join,SCHOOLS,STYLES,POSITIONS
import period_notes

READINGS={
 '财生官':'资源能否支撑责任，取决于财与官是否都能发挥作用',
 '食神生财':'从产出看到回报，中间还要查成果能否被采用',
 '食带杀查无财':'用食神制杀，要查财是否又去生杀',
 '伤官带杀查无财':'伤官能否制杀，还要查财是否助杀',
 '伤官见官':'表达与规则同时出现，应区分改进规则和违反约定',
 '官见财印':'财可生官，印可承接官星，两条线对身强弱的要求不同',
 '财遇食比':'同伴与资源同时出现，食神能否把竞争转成产出值得核对',
 '财印并见':'财会克印，需核位置和中间有没有其他干介入',
 '印遇杀':'先看压力是否能转成学习或支持，再谈杀印相生',
 '印遇官':'规则与学习可以衔接，也要查印是否有根',
 '印见食伤':'学习与产出并见，要查准备是否挤占了实际表达',
 '印多用财':'财能制印，但须先证实印多、财根轻',
 '食杀见印':'须分清保留食神和转向杀印两种读法',
 '杀遇食制':'需看食神能否制杀，同时排查印夺食',
 '伤官生财':'看表达或技术能否转成可交付的成果',
 '伤官佩印':'要看印是否有根，能否约束伤官而不压住表达',
 '伤官见杀印':'要看印能否承接杀的压力并约束伤官'}
PLAIN={'偏强线索':'所查方法都指向扶助一侧，可以先按偏强假设往下看',
       '偏弱线索':'所查方法都指向克泄耗一侧，可以先按偏弱假设往下看',
       '证据混合':'时令、日主根与明干没有一致指向，不能仅凭其中一项定强弱',
       '随口径变化':'更换判断方法会改变强弱线索，喜忌也须分开讨论',
       '缺柱待核':'柱位不全，先保留强弱分歧'}

import bazi_why


def lead(r,school,style):
    b=r['扶抑']
    p=r['格局']
    z=r['调候']
    focus=join(p['候选'])
    if style=='古典':
        ways={'格局':f"月藏取{focus}参看。{r['配合摘要']}，须辨成败。",
              '扶抑':f"{r['日主']}为主，{b['倾向']}。当兼察得令、通根与透干。",
              '调候':f"{z['主题']}之气，{z['提示']}。"}
    elif style=='核验':
        ways={'格局':f"{p['筛选']}。取格起点为{focus}，可查{r['配合摘要']}。",
              '扶抑':f"逐项方向为{join(dict.fromkeys(x['方向'] for x in b['分路']))}，汇总为{b['倾向']}。",
              '调候':f"{z['主题']}条目。{z['提示']}。"}
    else:
        ways={'格局':f"先看{focus}。"+('已有的配合线索包括'+r['配合摘要']+'。' if not r['配合摘要'].startswith('月藏') else r['配合摘要']+'。'),
              '扶抑':PLAIN[b['倾向']]+'。',
              '调候':f"按{z['主题']}看，{z['提示']}。"}
    if school!='并读':
        return ways[school]
    if style=='白话':
        return r['合看']
    if style=='古典':
        return f"{r['日主']}生于{r['四柱']['月柱']['干支'][1]}月。"+ways['格局']+ways['扶抑']+ways['调候']
    return ways['格局']+ways['扶抑']+ways['调候']


def pattern(r,style):
    p=r['格局']
    lines=['### 月令格局','',p['筛选']+'。'+('取格先审月令，透藏并观，未可以序定轻重。' if style=='古典' else '这里只找取格起点，不按藏干排列定主次。'),'']
    for a in p['逐项']:
        label=a['月藏']+a['十神']
        if label not in p['候选'] and style!='核验':
            continue
        name='透于'+join(a['明透']) if a['明透'] else '未见同字透干'
        lines.append(f"- **{label}**，{name}。")
        if not a['路径']:
            lines.append('  - 当前条件表没有匹配的配合，不据此否定其他格法。')
        for t in a['路径']:
            pending=join(t['前提'])
            desc=READINGS.get(t['配合'],'另核前提')
            text=f"  - {t['配合']}（{join(t['柱位'])}）。"
            if style=='白话':text+=desc+'。'
            if style=='古典':text+=pending+'。'
            elif style=='核验':text+='待核'+pending+'。'
            elif t['前提'] and ('若身' in pending or '根' in pending):text+=pending+'。'
            found=t['反查']
            if style=='白话':
                plain={'非金水':'一项说明：“金水伤官见官”特例在本盘不适用','金水待核':'一项说明：本盘涉及“金水伤官见官”特例，需另核'}
                # Entries may carry trailing text after the branch tag.
                found=[next((v+x[len(k):] for k,v in plain.items() if x.startswith(k)),x) for x in found]
            if found:text+='另见'+join(found)+'。'
            if t['扩展冲突']:text+='有救应组合与扩展条件冲突，不能直接判成格。'
            for limit in t['限制']:
                text+=limit['条件']+'，基本与扩展检查分别为'+limit['基本']+'、'+limit['扩展']+'。'
            matches=[v for v in r['实用判断']['格局核对'] if v['月藏']==a['月藏'] and v['配合']==t['配合'] and v['柱位']==t['柱位']]
            if matches and matches[0]['状态']!='可继续核查':
                text+=' **'+matches[0]['状态']+'**。'
            lines.append(text)
    return lines


def strength(r,style):
    b=r['扶抑']
    rows=b['分路']
    a=rows[0]
    label=lambda x:join(p+r['四柱'][p]['干支'][0] for p in x)
    roots=join(a['日主根'])
    positive,negative=label(a['扶助']),label(a['克泄耗'])
    if style=='古典':
        detail=f"日主同字之根，{roots}。明干有根者，扶助一方为{positive}，克泄耗一方为{negative}。"
    elif style=='白话':
        detail=f"地支里和日主同一个字的撑腰位置（同类另一个字不算在内）：{roots}。日主以外的天干里，帮日主的"+('没有带根的' if not a['扶助'] else '有'+positive)+'，消耗日主的'+('没有带根的' if not a['克泄耗'] else '有'+negative)+'。'
    else:
        detail=f"按同字查根，日主根位为{roots}。扶助方"+('未见有根明干' if not a['扶助'] else '有'+positive)+ '，克泄耗方'+('未见有根明干' if not a['克泄耗'] else '有'+negative)+'。'
    lines=['### 扶抑与取用','',b['结构'],detail,'',PLAIN[b['倾向']]+'。']
    if len({x['方向'] for x in rows})>1:
        for d in dict.fromkeys(x['方向'] for x in rows):
            t=next(x for x in rows if x['方向']==d)
            lines+=['','以'+t['前提']+'、'+t['筛法']+'、'+t['根法']+'为例，出现'+d+'。']
    if style=='核验':
        lines+=['','|时令前提|筛法|根法|日主根|扶助|克泄耗|方向|','|---|---|---|---|---|---|---|']
        for q in rows:
            lines.append('|'+ '|'.join([q['前提'],q['筛法'],q['根法'],join(q['日主根']),label(q['扶助']),label(q['克泄耗']),q['方向']])+'|')
    j=r['实用判断']
    lines+=['','**取用初判 · '+j['判断']+'**　'+j['说明'],j['取用方向']]
    if j['分段'] and any(x['辰月参照'] is not None or x['倒推土段'] for x in j['分段']):
        lines+=['','土旺对照按四立前十八日倒推，辰月另查清明后十二日。'+('本盘有适用的土段行，与四时分列。' if j['土段参与'] else '本盘未进入所查土段。')]
    for change in j['方法变化']:
        a,z=change['原法'],change['另法']
        how=change['变量']
        lines+=['',f"只换{how}，从{a[how]}改为{z[how]}，结果由{a['判断']}变为{z['判断']}。其余条件同为"+
                '、'.join(a[k] for k in ('前提','根法','筛法') if k!=how)+'。']
    return lines


def climate(r,style):
    z=r['调候']
    lines=['### 季节与调候','',z['主题']+'。'+z['提示']+'。','']
    for e,sites in z['四时']['逐项位置'].items():
        lines.append('- '+e+'　'+join(sites)+'。')
    c=z['子平']
    if '核查五行' in c:
        lines+=['','《子平真诠》相关'+c['依据层次']+'单查'+c['核查五行']+'。明见位置为'+join(c['明干'])+'，藏见位置为'+join(c['藏干'])+'。']
    else:
        lines+=['','此处只用《命理探原》转引的四时条目，项目尚未收录对应的子平调候条目。']
    return lines+['季节条目列的是要检查的五行，不能见缺就补。']


def calendar_lines(r,style):
    if not r['时间轴'] and r['条件']=='只有出生日期，时柱未定':
        return ['### 时间轴','','缺出生时间，起运时间定不下来，这里不排大运和流年。']
    if not r['时间轴']:
        return ['### 时间轴','','仅有柱位，不能可靠定位起运日期。补充当地出生日期、钟面时间和时区后再排。']
    lines=['### 大运与流年','','年份按立春划分。顺逆并列时分别阅读。岁支关系仅作核对，不据此断事件。']
    if any(t['时段采样'] for t in r['时间轴'].values()):
        lines+=['出生时段采用各段首尾采样，内部交运分界需查详细运年报告。']
    day=r['日主'][0]
    pillars={k:v['干支'] for k,v in r['四柱'].items()}
    seen=list(dict.fromkeys((m['方向'],t['大运']) for z in r['时间轴'].values() for m in z['大运'] for t in m['分段']))
    judgment=r['实用判断']['判断']
    if seen:
        lines+=['',period_notes.RULE,'出处：'+period_notes.SOURCE]
        lines+=['',*period_notes.quotes(day,[p for _,p in seen])]
        lines+=['',period_notes.FAVOUR_NOTE if period_notes.favoured(judgment) else
                '本盘强弱没有一致结论（'+judgment+'），不给扶抑倾向，只讲主题。']
        for entry in r.get('大运年表',[]):
            lines+=['',*period_notes.timetable(day,entry,judgment)]
        for direction,pillar in seen:
            lines+=['',f'**{direction}排大运 {pillar}**','',*period_notes.decade(day,pillars,pillar)]
    for year,z in r['时间轴'].items():
        lines+=['',f"**{year}　{z['流年']} · {z['岁干']}**　{z['提示']}。",'']
        if z['原局同干']:lines+=['- 岁干'+z['流年'][0]+'也见于原局'+join(z['原局同干'])+'，可对照这些位置的同一十神。']
        if z['岁支关系'] and style=='核验':lines+=['- 岁支与原局见'+join(z['岁支关系'])+'。']
        options={}
        for m in z['大运']:
            parts=[]
            for t in m['分段']:
                desc=t['大运']+'运（'+t['运干']+'）'
                if len(m['分段'])>1 or m['状态']!='全年覆盖' or style=='核验':
                    desc+=' '+t['起UTC'][:19].replace('T',' ')+' 至 '+t['止前UTC'][:19].replace('T',' ')+' 前（UTC）'
                parts.append(desc)
            key=(m['方向'],m['状态'],join(parts))
            options.setdefault(key,set()).add(m['算法'])
        for (direction,status,desc),methods in options.items():
            tag='两种交运算法一致' if len(methods)>1 and not z['时段采样'] else join(sorted(methods))
            if desc=='未见':
                lines.append(f'- {direction}排，{status}。暂无可定位的大运。')
            else:
                lines.append(f'- {direction}排，{desc}。{status}，{tag}。')
        if not options:lines.append('- 当前候选没有可直接绑定的民用交运结果，暂不套用其他盘的大运。')
        inside=list(dict.fromkeys((t['大运'],m['方向']) for m in z['大运'] for t in m['分段']))
        lines+=period_notes.year(day,pillars,z['流年'],inside)
        if period_notes.lean(day,z['流年'],judgment):
            lines.append('- 按扶抑看这一年：'+period_notes.lean(day,z['流年'],judgment)+'。')
    return lines


def render(result,school='并读',style='白话'):
    if school not in SCHOOLS or style not in STYLES:raise ValueError()
    rows=result['候选']
    lines=[f'# 八字实用版 · {school} · {style}','','传统命理的条件解读，供自我核对。现实经历不参与排盘。','']
    if style=='白话':lines+=['几个词：日主指代表本人的那个天干；十神是其他干支和日主的关系名称；根指地支里藏着同类的干；透干指藏在地支的干也在天干露出；得令指生在日主最旺的季节，得时的范围更宽，次旺也算；刑向指两个地支间传统上的一种相刑关系；大运是约十年一段的划分。','']
    if result['农历换算']:lines+=['农历换算所得当地公历日为'+result['农历换算']['公历日期']+'。','']
    if len(rows)>1:
        lines+=[f"共 {len(rows)} 个候选。固定柱位为{join(k+v for k,v in result['共同柱位'].items())}，变化在{join(result['变化柱位'])}。各盘独立阅读，不按经历选盘。",'']
        if style=='白话':
            lines.append('几张盘的不同之处以下面各盘为准。')
        for k,vals in result['候选比较'].items() if style!='白话' else ():
            if school!='并读' and k!='日主' and k not in {'格局':('配合','格局起点'),'调候':('调候主题',),'扶抑':('扶抑初判',)}[school]:
                continue
            lines.append('- '+k+('一致，' if len(vals)==1 else '有分歧，分别见')+join(vals)+'。')
    lines+=['- '+s for s in result['待核']]
    for i,r in enumerate(rows,1):
        lines+=['',f"## 盘 {i}　{r['日主']}日主",'',r['条件']+'。','']
        lines+=bazi_why.lines({pos:v['干支'] for pos,v in r['四柱'].items()})
        if r['缺柱']:lines+=['缺'+join(r['缺柱'])+'。以下只看已知柱位，缺失信息不按零处理。','']
        lines+=[lead(r,school,style),'','|柱位|干支|天干十神|藏干与十神|','|---|---|---|---|']
        for pos in POSITIONS:
            if pos in r['四柱']:
                t=r['四柱'][pos]
                lines.append(f"|{pos}|{t['干支']}|{t['明干']}|{join(t['藏干'])}|")
        lines+=['','表层五行　'+join(k+str(n) for k,n in r['表层五行'].items())+'。只计明干与地支，不据次数定旺衰。']
        for lens,fn in [('格局',pattern),('扶抑',strength),('调候',climate)]:
            if school in ('并读',lens):lines+=['']+fn(r,style)
        if school=='并读':
            if style!='白话':lines+=['','**合看**　'+r['合看']]
            common=[x for x in r['实用判断']['调候对照'] if x['与扶抑关系']=='同查']
            if common:
                lines+=['','**两法交点**　'+join(x['五行']+'（'+x['十神组']+'）' for x in common)+'在取用初判与季节条目中都需要检查。扶抑看力量流向，调候看季节条件，两项不能合成双倍权重。']
            else:
                lines+=['','**读法差异**　格局从月藏看配合，扶抑从日主看承载，调候从'+r['调候']['主题']+'看季节条件。三者没有足够依据合定一个用神。']
        title={'白话':'现实核对','古典':'由象入事 · 白话自验','核验':'现实核对 · 可反驳假设'}[style]
        lines+=['','### '+title,'','按过去一年自己实际做过的事回答，不必选你认为更理想的做法。传统读法偏甲（按十神常见含义推定，未经验证）；明显是乙记作不中；两者差不多或没有相关经历，不计入。','']
        for k,v in r['观察'].items():
            lines.append(f"- **{k}**（{v['依据']}）　"+v['观察'])
        if style=='核验':
            lines+=['','记录一件支持的事、一件相反的事，再标注哪一项缺乏资料。不要用事后经历回选时辰。']
        lines+=['']+calendar_lines(r,style)
    if style=='核验':
        lines+=['','### 复核依据','','月藏透干与格局前提、四时与条件性土段、五种根法分别核查。调候参照《命理探原》转引四时条目及已收录的《子平真诠》相关例文。现实核对问题为本项目编写，未经独立盲评。']
    return '\n'.join(lines).replace('\n\n\n','\n\n').strip()+'\n'
