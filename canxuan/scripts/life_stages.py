"""Conditional twelve-stage positions. Never edit hidden stems or assign weights."""
from pillars import STEMS, BRANCHES, _index

NAMES=('长生','沐浴','冠带','临官','帝旺','衰','病','死','墓','绝','胎','养')
START=dict(zip(STEMS,'亥午寅酉寅酉巳子申卯'))


def compare(rows,day):
    stem=day['天干']
    direction=1 if _index(stem,STEMS)%2==0 else -1
    starts=[(START[stem],'土随火' if stem in '戊己' else '十干表')]
    if stem=='戊':
        starts.append(('申','戊土附水起申，按阳顺推演'))
    profiles=[]
    for start,rule in starts:
        offset=_index(start,BRANCHES)
        items=[]
        for pos,row in rows.items():
            b=row['地支']
            label=NAMES[direction*(_index(b,BRANCHES)-offset)%12]
            same=[x['天干'] for x in row['藏干'] if x['五行']==day['五行']]
            items.append(dict(柱位=pos,地支=b,阶段=label,同五行藏干=same,
                              四墓支=b in '辰戌丑未',日干逢墓=label=='墓'))
        profiles.append(dict(取法=rule,长生起支=start,逐柱=items))
    return dict(日干=stem,方向='阳顺' if direction==1 else '阴逆',条件=profiles,
                说明='十二长生以日干对各支查表。临官为禄位。四墓支与日干入墓分列。阶段名不改藏干，不能据此判断根气分量、寿命或健康。')


def render(result):
    lines=['### 十二长生与藏干','',result['说明'],'']
    for item in result['条件']:
        lines.extend([f"日干{result['日干']}，{result['方向']}，{item['取法']}，长生起{item['长生起支']}。",'',
                      '|柱位|地支|日干阶段|四墓支|同五行藏干|','|---|---|---|---|---|'])
        for row in item['逐柱']:
            names='、'.join(row['同五行藏干']) or '未见'
            lines.append(f"|{row['柱位']}|{row['地支']}|{row['阶段']}|{'是' if row['四墓支'] else '否'}|{names}|")
        lines.append('')
    return lines
