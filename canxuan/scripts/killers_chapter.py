"""Rebuild the eight annotated sequences without assigning a birth date or outcome."""
import input_guard  # UTF-8 console streams
from branch_relations import collect
from luck_cycle import series
from officer_cycles import trace
from stem_context import SLOTS
from ten_gods import analyze

CASES=(
    ('乙亥例','乙亥 乙酉 乙卯 丁丑','逆','甲申 癸未 壬午 辛巳 庚辰 己卯','53–61',
     '时丁是明食神。壬午运壬与丁合，午也藏丁。庚辰运干合三乙，支合只及月酉。'),
    ('脱丞相','壬辰 甲辰 丙戌 戊戌','顺','乙巳 丙午 丁未 戊申 己酉 庚戌 辛亥 壬子 癸丑 甲寅','84–116',
     '徐注与林注对戊申以后诸运意见相反。戊申运见申辰，仍缺子。壬子运已换运，不能借前运申补齐。'),
    ('何参政','丙寅 戊戌 壬戌 辛丑','顺','己亥 庚子 辛丑 壬寅 癸卯 甲辰','124–131',
     '明丙能生戊，也与时辛合。徐注认为财未破印。字面相克与是否破印分查。'),
    ('周丞相','戊戌 甲子 丁未 庚戌','顺','乙丑 丙寅 丁卯 戊辰 己巳 庚午','155–187',
     '徐注重庚财，林注重甲印。丁日原局明戊是伤官。己巳才是所列运中己食神首透。'),
    ('刘运使','甲申 乙亥 丙戌 庚寅','顺','丙子 丁丑 戊寅 己卯 庚辰 辛巳','210–226',
     '徐注以寅戌拱午立论。原局无午，所列六步也没有午。这里不据拱字填入实支。辛巳运核巳亥冲、巳申合及寅巳申齐字。'),
    ('岳统制','癸卯 丁巳 庚寅 庚辰','逆','丙辰 乙卯 甲寅 癸丑 壬子 辛亥','242–257',
     '偏官章讲去官留杀，取运徐注不按混杂看。六步运干不见戊己，不能由此推断各流年也不见。'),
    ('沈郎中','丙子 甲午 辛亥 辛卯','顺','乙未 丙申 丁酉 戊戌 己亥 庚子','261–273',
     '取运徐注以午为丙根。丙申运丙与日时两辛合，庚子运又冲午，保留原年子与午的冲。'),
    ('赵员外','戊辰 甲寅 戊寅 戊午','顺','乙卯 丙辰 丁巳 戊午 己未 庚申','293–296',
     '时午是否落帝旺依戊土起法而异。庚申运食神明透，申同时冲月、日两寅。不能把无食制的原局条件沿用到此步。'))


def rebuild(entry):
    label,text,side,order,lines,note=entry
    chart=dict(zip(SLOTS,text.split()))
    d=analyze(chart)
    steps=series(chart['月柱'],side,len(order.split()))
    if steps!=order.split() or any('不符' in s for s in d['待核']):
        raise ValueError(label)
    blade=[]
    if d['日主']['阴阳']=='阳':
        for profile in d['十二长生']['条件']:
            blade.append(dict(口径=profile['取法'],帝旺位=[x['柱位'] for x in profile['逐柱'] if x['阶段']=='帝旺']))
    records=[]
    for step in steps:
        row,=trace(chart,step)['逐层']
        branches={p:z[1] for p,z in chart.items()}
        branches['大运']=step[1]
        facts,_=collect(branches,tuple(branches))
        links=[x for x in facts if '大运' in x['位置'] and x['类别'] in ('六合','六冲','三合齐字','三刑齐字','三方齐字')]
        records.append(dict(运柱=step,递查=row,支关系=links))
    return dict(例名=label,四柱=chart,顺逆=side,行号=lines,对照=note,阳日帝旺=blade,各步=records)


def render():
    out=['# 偏官取运八例逐步核对','',
         '依[取运章转录](https://getziwei.com/library/ziping-zhenquan/39)所列顺逆与步数，从月柱逐步重排。只核给出的运序，未推断人物生日。每步单独对照原局，不叠加上一运。','',
         '干合列出与运干相合的原局位置。支关系列六合、六冲及三合、三方、三刑齐字。同字根只看本步运支是否含该字，不表示力量增减。“无”只限这一列的检查范围。','']
    for entry in CASES:
        v=rebuild(entry)
        out.extend(['## '+v['例名']+' · '+' '.join(v['四柱'].values()),'',
            '转录第'+v['行号']+'行，'+v['顺逆']+'排。'+v['对照'],''])
        if len(v['阳日帝旺'])>1:
            out.extend(['。'.join('按「'+x['口径']+'」核查，'+('帝旺在'+'、'.join(x['帝旺位']) if x['帝旺位'] else '原局未见帝旺位') for x in v['阳日帝旺'])+'。',''])
        out.extend(['|大运|运干十神|与运干相合|运支关系|运支所含同字根|','|---|---|---|---|---|'])
        for rec in v['各步']:
            r=rec['递查']
            bond='、'.join(x['位置']+x['天干'] for x in r['新合'])
            links='、'.join('、'.join(p[0]+a for p,a in x['位置'].items() if p!='大运')+'与'+r['干支'][1]+x['类别'] for x in rec['支关系'])
            roots='、'.join(k+x['天干'] for k,x in r['杀食递查']['根位变化'].items() if x['新同字根'])
            out.append('|'+ '|'.join([rec['运柱'],r['十神'],bond or '无',links or '无',roots or '无'])+'|')
        out.append('')
    return '\n'.join(out)


if __name__=='__main__':
    print(render(),end='')
