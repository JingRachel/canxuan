"""Readings for decade luck and annual pillars: themes and questions, never events."""
from branch_relations import collect
from practical_topics import FAMILY
from ten_gods import relation, BRANCHES

# 本气 of each branch; ten_gods.HIDDEN lists stored stems in another order.
MAIN = dict(zip(BRANCHES, '癸己甲乙戊丙丁己庚辛戊壬'))
SOURCE = 'https://zh.wikisource.org/zh-hant/淵海子平'
RULE = ('《渊海子平》说“大運看支，歲君看干”：大运先看地支，流年先看天干；又说“大運不宜與太歲相剋、相衝者凶”“歲運相生者吉”。下面的主题、方面和提问是本项目按十神与柱位的通行理解写的，'
        '不是古籍原文。好坏要看喜忌，只在强弱初判明确时给扶抑倾向，不据此预测事件。')
# family: theme, what it can look like in ordinary life, a question to ask oneself
THEMES = {
    '比劫': ('同伴与自主', '容易遇到合作、分账、竞争和自己拿主意的事', '哪些事你要自己定，哪些合作需要先把分工和钱说清？'),
    '食伤': ('表达与产出', '注意力容易放在做东西、说想法和尝试新做法上', '你想拿出什么作品或结果？哪些话值得说，换个方式说会不会更好？'),
    '财': ('资源与实际事务', '收支、交易和具体要办成的事会占较多心思', '钱和时间投在哪里？亏得起多少？'),
    '官杀': ('责任与规则', '职责、考核、约束和位置变化这类话题更突出', '哪些责任是你愿意接的，哪些压力需要找人分担或拒绝？'),
    '印': ('学习与支持', '进修、证书文书、长辈或导师的帮助，以及休整', '这段时间适合补哪一块？你在依靠什么支持？'),
}
AREAS = {'年柱': '长辈和成长环境', '月柱': '工作与日常环境', '日柱': '自己和亲密关系', '时柱': '子女晚辈和长远打算'}


def family(day, stem):
    return FAMILY[relation(day, stem)['十神']]


def kind(name):
    if '冲' in name:
        return '有拉扯和变动'
    if '合' in name or '会' in name or '齐' in name:
        return '有牵连和聚合'
    return '有摩擦，需要多核对'


def contacts(pillars, label, branch):
    """Which areas of the natal chart an incoming branch touches, one line per effect."""
    marks = {k: v[1] for k, v in pillars.items()}
    marks['岁支'] = branch
    found = {}
    for record in collect(marks, tuple(marks))[0]:
        if '岁支' not in record['位置']:
            continue
        for position in record['位置']:
            if position in AREAS:
                found.setdefault(position, {})[kind(record['类别'])] = None
    return [f"- {label}{branch}碰到{p}（{AREAS[p]}）：{'，也'.join(found[p])}。" for p in AREAS if p in found]


def decade(day, pillars, pillar):
    main = family(day, MAIN[pillar[1]])
    theme, scene, question = THEMES[main]
    lines = [f'- 运支主气属{main}，主题是{theme}：{scene}。']
    top = family(day, pillar[0])
    if top != main:
        lines.append(f'- 运干属{top}，同时带着{THEMES[top][0]}这一层。')
    lines += contacts(pillars, '运支', pillar[1])
    return lines + [f'- 问问自己：{question}']


def year(day, pillars, annual, decades):
    """annual is the year's pillar; decades are the decade pillars it may fall in."""
    _, scene, question = THEMES[family(day, annual[0])]
    lines = [f'- 看岁干，{scene}。']
    lines += contacts(pillars, '岁支', annual[1])
    for pillar, direction in decades:
        effect = relation(pillar[0], annual[0])['十神']
        link = FAMILY[effect]
        if link in ('财', '官杀'):
            text = f'运干{pillar[0]}和岁干{annual[0]}相克，大环境和当年的事容易不合拍，原书认为这种情况不宜'
        elif link in ('印', '食伤'):
            text = f'运干{pillar[0]}和岁干{annual[0]}相生，原书认为较顺'
        else:
            text = f'运干{pillar[0]}和岁干{annual[0]}同属一行，同一主题加重'
        clash = [r for r in collect({'运支': pillar[1], '岁支': annual[1]}, ('运支', '岁支'))[0] if '冲' in r['类别']]
        if clash:
            text += f'；运支{pillar[1]}和岁支{annual[1]}相冲，安排上多留余地'
        if any('六合' in r['类别'] for r in collect({'运支': pillar[1], '岁支': annual[1]}, ('运支', '岁支'))[0]):
            text += f'；运支{pillar[1]}和岁支{annual[1]}相合'
        lines.append(f'- {direction}排{pillar}运内：{text}。')
    return lines + [f'- 问问自己：{question}']


def overview(day, periods):
    """One line per decade step, read by the branch first."""
    return [f"- {p['序号']}. {p['干支']}：{THEMES[family(day, MAIN[p['干支'][1]])][0]}" for p in periods]


# Short lines from 《渊海子平》, verbatim, shown beside the themes.
QUOTES = {
    '比劫': '身弱財豐，喜陽刃兄弟為助。',
    '食伤': '傷官者，我生彼之謂也',
    '财': '正財者，喜身旺、印綬，忌官星、忌倒食、忌身弱、比肩劫財。',
    '官杀': '正官乃貴氣之物，大忌刑衝破害',
    '印': '夫印綬者，生我之謂也，亦名生氣。',
}
FAVOUR_NOTE = ('“扶抑倾向”只用扶抑一法：身弱时印、比劫算助力，身强时食伤、财、官杀算出路。这是本项目按本盘强弱初判做的工作假设，'
               '调候、格局两法可能给出不同结论，也不代表这几年一定好或不好。')


def favoured(judgment):
    """Families that help under 扶抑, only when the strength reading is definite enough."""
    if judgment in ('偏弱', '先查生扶'):
        return ('印', '比劫'), judgment == '偏弱'
    if judgment in ('偏强', '有承载，宜看泄耗'):
        return ('食伤', '财', '官杀'), judgment == '偏强'
    return None


def lean(day, pillar, judgment):
    """Stem and branch are read separately; a split stays a split."""
    found = favoured(judgment)
    if not found:
        return None
    helpful, firm = found
    good = [family(day, pillar[0]) in helpful, family(day, MAIN[pillar[1]]) in helpful]
    text = '偏顺' if all(good) else '偏吃力' if not any(good) else ('干顺支紧' if good[0] else '支顺干紧')
    return text if firm else text + '（这个强弱判断本身把握小）'


def schedule(cycles, pillars):
    """Calendar span of every decade step for this chart, one entry per direction."""
    out = []
    for row in cycles['条件']:
        if (row['年柱'], row['月柱']) != (pillars['年柱'], pillars['月柱']) or row['交节待核']:
            continue
        first, second = (t['边界'] for t in row['公历对照'])
        steps = []
        for i, period in enumerate(row['大运']):
            ends = [(b[i]['当地'], b[i + 1]['当地']) for b in (first, second)]
            span = '待核'
            if all(a and b for a, b in ends):
                span = f'约{ends[0][0][:7]}至{ends[0][1][:7]}'
                if ends[0][0][:7] != ends[1][0][:7]:
                    span += f'（另一算法{ends[1][0][:7]}起）'
            steps.append(dict(序号=period['序号'], 干支=period['干支'], 起止=span))
        out.append(dict(方向=row['方向'], 起运=row['起运折龄'], 步=steps))
    return out


def timetable(day, entry, judgment):
    age = entry['起运']
    head = f"**{entry['方向']}排大运**" + (f"，约{age['年']}岁{age['月']}个月起运" if age else '')
    judged = favoured(judgment) is not None
    lines = [head, '', '|步|大运|公历起止|主题（按运支）|' + ('扶抑倾向|' if judged else ''),
             '|---|---|---|---|' + ('---|' if judged else '')]
    for step in entry['步']:
        theme = THEMES[family(day, MAIN[step['干支'][1]])][0]
        lines.append(f"|{step['序号']}|{step['干支']}|{step['起止']}|{theme}|" +
                     (lean(day, step['干支'], judgment) + '|' if judged else ''))
    return lines


def quotes(day, pillars):
    used = dict.fromkeys(f for p in pillars for f in (family(day, p[0]), family(day, MAIN[p[1]])))
    return ['原文参照（《渊海子平》）：' + '；'.join(f'{f}“{QUOTES[f]}”' for f in used)]
