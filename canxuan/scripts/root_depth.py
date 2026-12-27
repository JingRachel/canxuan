"""Separate textual examples, branch membership and conditional interference."""
# Four element correspondences from the commentary. No extrapolation to earth.
STORE=dict(zip('木火金水','未戌丑辰'))
RESIDUE=dict(zip('木火金水','辰未戌丑'))
EXAMPLES={
    '甲亥':'长生重根例','甲寅':'禄位重根例','甲卯':'刃位重根例',
    '甲未':'本库轻根例','丙戌':'本库轻根例','壬辰':'阳干通库例',
    '乙辰':'余气轻根例','丁未':'余气轻根例',
    '乙戌':'墓位无木例','丁丑':'墓位无火例',
    '乙午':'阴长生异说','丁酉':'阴长生异说',
}
PENALTIES={'刑向','自刑','子卯互刑','三刑齐字'}
UNIONS={'六合','三合齐字','三方齐字'}
FIELDS=('本库同五行','余气同五行','长生不见同五行','墓位不见同五行',
        '阴长生异说','根位刑冲与会合同位','已知未涉刑冲根','论刑取法改变根位标记')


def inspect(d):
    stem=d['日主']['天干']
    element=d['日主']['五行']
    missing=d['未提供']
    records=d['地支复核']['关系']
    unions=[r for r in records if r['类别'] in UNIONS]
    stages=d['十二长生']['条件']
    rows=[]
    for index,(pos,p) in enumerate(d['逐柱'].items()):
        branch=p['地支']
        hidden=[v['天干'] for v in p['藏干'] if v['五行']==element]
        stage={profile['取法']:profile['逐柱'][index]['阶段'] for profile in stages}
        example=EXAMPLES.get(stem+branch)
        if element not in STORE:
            category='土日主未套四行表'
        elif STORE[element]==branch:
            category='本库'
        elif RESIDUE[element]==branch:
            category='余气'
        else:
            category='未列本库或余气'
        related=[r for r in records if pos in r['位置']]
        challenges=[]
        for r in related:
            if r['类别'] not in PENALTIES|{'六冲'}:
                continue
            at,other,apart=[],[],[]
            for u in unions:
                if pos in u['位置']:
                    at.append(u['编号'])
                elif set(r['位置']).intersection(u['位置']):
                    other.append(u['编号'])
                else:
                    apart.append(u['编号'])
            challenges.append(dict(关系编号=r['编号'],类别=r['类别'],原位会合=at,
                                   刑冲另一位会合=other,不共位会合=apart))
        rows.append(dict(柱位=pos,地支=branch,同五行藏干=hidden,同字=stem in hidden,
                         阶段=stage,四墓支=branch in '辰戌丑未',徐注四行=category,
                         正文例=example,异说=(
                             dict(正文='阴长生可比余气',徐注='不凭阴长生认根')
                             if example=='阴长生异说' else None),
                         关联编号=[r['编号'] for r in related],刑冲对照=challenges))
    roots=[r for r in rows if r['同五行藏干']]
    # Sensitivity to setting aside a position is not a traditional deletion rule.
    sensitivity={}
    differing=[]
    for name,targets in [('同字',[r for r in roots if r['同字']]),('同五行',roots)]:
        touched=[r['柱位'] for r in targets if r['刑冲对照']]
        rest=[r['柱位'] for r in targets if not r['刑冲对照']]
        strict=[r['柱位'] for r in targets if any(x['类别']!='刑向' for x in r['刑冲对照'])]
        changed=[p for p in touched if p not in strict]
        if name=='同五行':
            differing=changed
        sensitivity[name]=dict(涉及刑冲=touched,未涉刑冲=rest,
            三刑须齐时涉及刑冲=strict,仅逐对论刑才涉及=changed,
            暂不计涉刑冲位置后=('仍见' if rest else '缺柱待核' if missing else '未见'),
            已知根全涉刑冲=bool(touched) and not rest if not missing else None)
    def status(value):
        return '已见' if value else '缺柱待核' if missing else '未见'
    flags={}
    for name in ('本库','余气'):
        flags[name+'同五行']=status(any(r['徐注四行']==name for r in roots)) if element in STORE else '未套四行表'
    for label,key in [('长生','长生不见同五行'),('墓','墓位不见同五行')]:
        flags[key]=status(any(label in r['阶段'].values() and not r['同五行藏干'] for r in rows))
    flags['阴长生异说']=status(any(r['异说'] for r in rows)) if stem in '乙丁' else '未列例'
    flags['根位刑冲与会合同位']=status(any(x['原位会合'] for r in roots for x in r['刑冲对照']))
    flags['已知未涉刑冲根']=status(sensitivity['同五行']['未涉刑冲'])
    flags['论刑取法改变根位标记']=status(differing)
    return dict(逐位=rows,关系索引=records,位置敏感性=sensitivity,核查项=flags,
                缺柱=missing,根气权重=None,合化=None,刑冲解除=None)


def render(info):
    lines=[]
    refs={r['编号']:r for r in info['关系索引']}
    def label(i):
        r=refs[i]
        return r['类别']+'（'+'、'.join(p+b for p,b in r['位置'].items())+'）'
    for r in info['逐位']:
        location=r['柱位']+r['地支']
        phases=r['阶段']
        notes=[]
        if r['正文例']:
            notes.append('正文'+r['正文例'])
        if r['徐注四行'] in ('本库','余气'):
            notes.append('徐注列为'+r['徐注四行'])
        if len(set(phases.values()))>1:
            notes.append('、'.join(k+'为'+v for k,v in phases.items()))
        elif set(phases.values()) & {'长生','临官','帝旺','墓'}:
            notes.append('十二长生表列'+next(iter(phases.values())))
        if r['异说']:
            notes.append('正文可比余气，徐注不凭此认根')
        if notes:
            notes.append('同五行藏干为'+''.join(r['同五行藏干']) if r['同五行藏干'] else '无同五行藏干')
            lines.append(location+'　'+'。'.join(notes)+'。')
        if not r['同五行藏干']:
            continue
        checks=r['刑冲对照']
        if len(checks)>1:
            lines.append(location+'涉及'+str(len(checks))+'条刑冲记录，仅示一例，不按条数加权。')
        for x in sorted(checks,key=lambda x:(x['类别']!='六冲',not x['原位会合'],not x['刑冲另一位会合']))[:1]:
            summary=location+'涉'+label(x['关系编号'])
            for key in ('原位会合','刑冲另一位会合'):
                if x[key]:
                    summary+='，'+('该根位另见' if key=='原位会合' else '另一位另见')+'、'.join(map(label,x[key]))
            lines.append(summary+'。')
    changed=info['位置敏感性']['同五行']['仅逐对论刑才涉及']
    if changed:
        lines.append('、'.join(changed)+'仅在逐对论刑时标记。若三刑须齐，按已知柱位不标记该处。')
    for rule,s in info['位置敏感性'].items():
        if not s['涉及刑冲']:
            continue
        kept='、'.join(s['未涉刑冲'])
        result='仍见于'+kept if kept else s['暂不计涉刑冲位置后']
        lines.append('按逐对论刑反查，暂不计涉刑冲的'+'、'.join(s['涉及刑冲'])+'，'+rule+'根'+result+'。')
    return lines
