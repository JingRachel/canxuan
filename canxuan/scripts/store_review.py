"""Month-anchored storehouse evidence. No stem replacement or event inference."""
from root_depth import PENALTIES
from pillars import STEMS
import mixed_month

STORES='辰戌丑未'
FIELDS=('四墓月支','四墓月支遇冲','四墓月支涉刑','三刑须齐时月支涉刑','四墓月支三合齐字',
        '四墓月藏同字透出','四墓月土干同字透出','辰月明见壬')+mixed_month.FIELDS
WATER={'甲':'偏印','己':'正财','丁':'正官'}


def query(d):
    rows=d['逐柱']
    day=d['日主']['天干']
    month=rows.get('月柱',{}).get('地支')
    missing=d['未提供']
    unshown=[p for p in missing if p!='日柱']
    outside={p:r['地支'] for p,r in rows.items() if p!='月柱' and r['地支'] in STORES}
    result=dict(月支=month,另位墓支=outside,缺柱=missing,论例=[],开库=None,合化=None,成格=None)
    if month not in tuple(STORES):
        label='缺月柱' if month is None else '非四墓月'
        result['核查项']=dict.fromkeys(FIELDS,label)
        return result

    def state(values,gaps):
        return '已见' if values else ('缺柱待核' if gaps else '未见')

    def shown(stem):
        return [p for p,r in rows.items() if p!='日柱' and r['干支'][0]==stem]

    links=d['地支复核']['关系']
    direct=[x for x in links if '月柱' in x['位置']]
    hits=[x for x in direct if x['类别']=='六冲']
    penalties=[x for x in direct if x['类别'] in PENALTIES]
    strict=[x for x in penalties if x['类别']!='刑向']
    triples=[x for x in d['推演核对']['三合假设'] if x['含月柱']]
    other=[x for x in links if '月柱' not in x['位置'] and x['类别']=='六冲']
    hidden=[]
    for h in rows['月柱']['藏干']:
        s=h['天干']
        same=shown(s)
        alt=STEMS[STEMS.index(s)^1]
        hidden.append(dict(月藏=s,十神=h['十神'],与日干同字=s==day,同字透出=same,
                           透出状态=state(same,unshown),同五行异字=alt,异字明见=shown(alt)))
    earth,=[x for x in hidden if x['月藏'] in '戊己']
    any_shown=[x for x in hidden if x['同字透出']]
    flags=dict(四墓月支=month,四墓月支遇冲=state(hits,missing),
               四墓月支涉刑=state(penalties,missing),三刑须齐时月支涉刑=state(strict,missing),
               四墓月支三合齐字=state(triples,missing),
               四墓月藏同字透出=state(any_shown,unshown),四墓月土干同字透出=earth['透出状态'],
               辰月明见壬=state(shown('壬'),unshown) if month=='辰' else '非辰月')
    result.update(核查项=flags,逐藏=hidden,月支六冲=hits,月支刑=penalties,另位六冲=other,
                  月支三合=triples,土干=earth['月藏'],土干十神=earth['十神'])
    examples=result['论例']
    if day=='甲' and month=='辰':
        if shown('戊'):
            examples.append('戊偏财已透，按正文可先查财星，不以见戌为必要条件。')
        elif hits:
            examples.append('辰戌冲不能替代戊偏财透出。'+('缺明干，是否透戊待核。' if unshown else '已知明干齐，未见戊。'))
        if triples:
            examples.append('申子辰齐字，可另查印星假设，未定化水。')
    if day=='壬' and month in '丑未' and shown('己'):
        examples.append('己正官已透，先核明干，不以丑未冲为必要条件。')
    if hits and ((day=='甲' and month=='辰') or (day=='壬' and month in '丑未')):
        examples.append('土财官逢冲　正文提出库启说，徐注质疑这一说法，暂不裁决。')
    if month=='辰' and day in WATER and shown('壬'):
        role=WATER[day]
        result['壬水论例']=dict(明干位置=shown('壬'),十神=role,同字月藏=False,
                            戊土明干=shown('戊'),戊土十神=earth['十神'],
                            另支同字藏壬=[p for p,r in rows.items() if p!='月柱'
                                     and any(h['天干']=='壬' for h in r['藏干'])])
        examples.append('壬为'+role+'，辰中是癸，壬明见不作癸同字透出。')
        if hits:
            examples.append({'甲':'正文提出印受牵累，徐注另论辰根受冲，不能直接删根。',
                             '己':'正文提示劫财问题，另查戊土，不能按冲开财库论。',
                             '丁':'正文提示伤官问题，另查戊土，不能按冲开官库论。'}[day])
    result["杂气对读"]=mixed_month.inspect(day,rows,result)
    flags.update(result["杂气对读"]["核查项"])
    return result


def render(info):
    m=info['月支']
    if m not in tuple(STORES):
        return []
    marks=info['核查项']
    def positions(records):
        return '、'.join(dict.fromkeys(p+b for x in records for p,b in x['位置'].items() if p!='月柱'))
    lines=[]
    direct=[x['月藏']+'（'+x['十神']+'）见于'+'、'.join(x['同字透出'])
            for x in info['逐藏'] if x['同字透出']]
    item='、'.join(direct) if direct else marks['四墓月藏同字透出']
    lines.append(m+'月藏干同字透出　'+item+'。日干本位不计。')
    notes=[]
    for k,label in [('月支六冲','冲'),('月支刑','刑')]:
        if info[k]:
            notes.append(label+'涉及'+positions(info[k]))
    if info['月支刑'] and marks['三刑须齐时月支涉刑']!='已见':
        notes.append('此处按逐对论刑，若三刑须齐则'+marks['三刑须齐时月支涉刑'])
    for group in info['月支三合']:
        notes.append(group['组合']+'三合齐字，若按'+group['假设局五行']+'看为'+group['假设相对日主'])
    if info['另位六冲']:
        notes.append('另有不涉月柱的六冲，分开核查')
    if notes:
        lines.append('月支核对　'+'。'.join(notes)+'。')
    else:
        lines.append('已知柱未见月支刑冲或三合齐字。'+('缺柱，仍待补。' if info['缺柱'] else ''))
    if info['论例']:
        lines.append('《子平真诠·论墓库刑冲之说》　'+info['论例'][0])
        lines.extend(info['论例'][1:])
    if '壬水论例' in info:
        x=info['壬水论例']
        loc='、'.join(x['戊土明干']) or ('缺柱待核' if any(p!='日柱' for p in info['缺柱']) else '未见')
        if info['月支六冲'] and x['十神'] in ('正财','正官'):
            lines.append('戊为'+x['戊土十神']+'，年月时明干核对　'+loc+'。')
        if x['另支同字藏壬']:
            lines.append('另在'+'、'.join(x['另支同字藏壬'])+'藏壬，应与辰中癸分开核对。')
    lines.extend(mixed_month.render(info["杂气对读"]))
    return lines
