"""Traditional seasonal classifications, separate from whole-chart strength."""
SEASONS={b:(season,element) for branches,season,element in
         [('寅卯辰','春','木'),('巳午未','夏','火'),('申酉戌','秋','金'),('亥子丑','冬','水')]
         for b in branches}


def phases(active):
    cycle='木火土金水'
    start=cycle.index(active)
    # Self, generated, controlled, controller, generator.
    return dict(zip(cycle[start:]+cycle[:start],'旺相死囚休'))


def review(rows,day):
    evidence={k:[] for k in ('同我','生我','我生','我克','克我')}
    for pos,row in rows.items():
        def add(item,location):
            evidence[item['相对日干']].append(dict(柱位=pos,位置=location,天干=item['天干'],十神=item['十神']))
        if pos!='日柱':
            add(row['明干'],'明干')
        for item in row['藏干']:
            add(item,row['地支']+'藏')
    month=rows.get('月柱')
    result=dict(月支=None,季节=None,条件=[],相对日主=evidence,待核=[],全局强弱=None)
    if not month:
        result['待核'].append('缺月柱，不能确定节月。')
        return result
    branch=month['地支']
    season,active=SEASONS[branch]
    result.update(月支=branch,季节=season)
    choices=[('按四时',active)]
    if branch in '辰未戌丑':
        choices.append(('若另按土旺用事且处于该段','土'))
        result['待核'].append('须另核四立时刻及计日口径，未选定土旺时段。')
    for rule,element in choices:
        table=phases(element)
        result['条件'].append(dict(前提=rule,当令五行=element,五行状态=table,日主五行状态=table[day['五行']]))
    return result


def describe(data):
    d=data['时令对照']
    day=data['日主']['天干']+data['日主']['五行']
    lines=['### 时令与全盘对照','']
    for rule in d['条件']:
        lines.append(f"- {d['月支']}月（{d['季节']}），{rule['前提']}，{rule['当令五行']}当令，{day}列为「{rule['日主五行状态']}」。")
    lines+=['- '+note for note in d['待核']+data['待核']]
    lines+=['','以下只列已知柱位，日干本身不计作帮扶。','']
    for key,items in d['相对日主'].items():
        labels=[f"{x['柱位']}{x['位置']}{x['天干']}（{x['十神']}）" for x in items]
        lines.append('- '+key+'　'+('、'.join(labels) or '已知柱未见'))
    lines+=['','旺、相、休、囚、死是传统季节分类，不能单凭这些标签或字数判身强弱。「死」不指生命或健康。','']
    return lines
