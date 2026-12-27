"""Quotes from a public-domain text, plain restatements, and labelled present-day readings."""
import json
from pathlib import Path

import ziwei_why
from reasons import why

SOURCE = ('《紫微斗数全书》卷一“诸星问答论”，部分辅煞短引出自卷二（明代，公版；维基文库录本；与明刊七卷本的卷次、篇名有出入，引文未与刻本逐字校对）：'
          'https://zh.wikisource.org/zh-hant/紫微斗數全書/全覽')

# name: (quote as printed, plain restatement drafted by this project)
STARS = {
    '紫微': ('紫微屬土，乃中天之尊星為帝座，主掌造化樞機，人生主宰', '书中把紫微比作居中的帝座，主掌全局。'),
    '天机': ('天機屬木，南斗第三益算之善星也。後化氣曰善', '书中把天机列为南斗第三星，属木，称它为“益算”之善星，化气为“善”。'),
    '太阳': ('太陽星屬火，日之精也。乃造化之表儀，在數主人有貴氣', '书中说太阳属火，是日之精，并在命理说法中把它与贵气相连。'),
    '武曲': ('武曲北斗第六星，屬金，乃財帛宮主', '书中把武曲列为北斗第六星，属金，称它主管财帛。'),
    '天同': ('天同星屬水，乃南方第四星也，為福德宮之主宰', '书中说天同属水，是南方第四星，主管福德宫。'),
    '廉贞': ('廉貞屬火，北斗第五星也。在斗司品秩，在數司權令', '书中说廉贞属火，在星斗中管品级，在命理中管权令。'),
    '天府': ('天府屬土，南斗主令第一星也。為財帛之主宰', '书中说天府属土，是南斗中居首掌令的星，主管钱财。'),
    '太阴': ('太陰乃水之精，為田宅主，化富，與日為配', '书中称太阴是水之精，主管田宅，与富足有关，和太阳相配。'),
    '贪狼': ('貪狼北斗解厄之神，第一星也。屬水，化氣為桃花', '书中称贪狼为北斗第一星，属水，有解厄之名，化气为“桃花”。'),
    '巨门': ('巨門屬水、金。北斗第二星也，為陰精之星，化氣為暗', '书中把巨门列为北斗第二星，属水、金，称其化气为“暗”。'),
    '天相': ('天相屬水，南斗第五星也。為司爵之宿，為福善，化氣曰印', '书中称天相主管爵位，与福善有关，化气为“印”。'),
    '天梁': ('天梁屬土，南斗第二星也。司壽化氣為蔭為福壽', '书中说天梁和庇护、长寿相连，属土。'),
    '七杀': ('七殺南斗第六星也，屬火、金。乃斗中之上將，實成敗之孤辰', '书中把七杀比作上将，关系到事情的成败。'),
    '破军': ('破軍屬水，北斗第七星也，司夫妻、子息、奴僕之神', '书中说破军属水，所管涉及配偶、子女和旧称的奴仆。'),
}

# Short quotes about what each helper or harm star is. 地空 has none under that name.
MINOR = {
    '左辅': ('左輔帝極主宰之星', '书中把左辅称为帝极主宰之星。'),
    '右弼': ('右弼帝極主宰之星', '书中对右弼也用帝极主宰之星这一称呼。'),
    '文昌': ('文昌主科甲', '书中说文昌主管科举。'),
    '文曲': ('文曲屬水北斗主科甲星', '书中说文曲属水、属北斗，主管科举。'),
    '天魁': ('魁鉞斗中司科之星', '书中合称天魁、天钺为斗中主管科举的星。'),
    '天钺': ('魁鉞斗中司科之星', '书中合称天魁、天钺为斗中主管科举的星。'),
    '禄存': ('祿存北斗第三星，真人之宿', '书中说禄存是北斗第三星，称真人之宿。'),
    '天马': ('如身命臨之謂之驛馬', '书中说天马临身宫或命宫时称为驿马。'),
    '擎羊': ('擎羊屬金北斗浮星化刑', '书中说擎羊属金，是北斗浮星，归为“刑”一类。'),
    '陀罗': ('陀羅屬金北斗助星化忌', '书中说陀罗属金，是北斗助星，归为“忌”一类。'),
    '火星': ('火星乃南斗浮星也。', '书中称火星为南斗浮星。'),
    '铃星': ('鈴星乃南斗助星也。', '书中称铃星为南斗助星。'),
    '地劫': ('地劫火，乃劫殺之神', '书中说地劫属火，归在波折一类。'),
}

CHANGES = {
    '禄': ('祿為福德之神', '书中把化禄与福分相连。'),
    '权': ('權星掌判生殺之神', '书中用掌管决断来形容化权。'),
    '科': ('科星上界應試，主掌文墨之星', '书中把化科与应试和文章书写相连。'),
    '忌': ('忌為多管之神', '书中用“多管”形容化忌，这句话没有说具体会遇到什么事。'),
}


LAYERS = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_layers.json').read_text(encoding='utf-8'))
RESEARCH = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_research.json').read_text(encoding='utf-8'))
COMBOS = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_combos.json').read_text(encoding='utf-8'))
BRIGHTNESS = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_brightness.json').read_text(encoding='utf-8'))


TRAITS = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_traits.json').read_text(encoding='utf-8'))


PALACE_VERSES = json.loads((Path(__file__).resolve().parents[1] / 'references' / 'ziwei_palaces.json').read_text(encoding='utf-8'))


def brightness(star, branch):
    """庙旺 level of a star at a branch, or None where the table says nothing."""
    return BRIGHTNESS['表'].get(star, {}).get(branch)


def graded(star, branch):
    level = brightness(star, branch)
    shown = '不得地' if level == '不' else level
    return f'{star}（{shown}）' if level else star


HELP = ('左辅', '右弼', '文昌', '文曲', '天魁', '天钺', '禄存')
PRESSURE = ('擎羊', '陀罗', '火星', '铃星', '地空', '地劫')
VIEW_NOTE = '读法和提问是本项目的解读，不是古籍内容，未经验证。原文可按需展开。'
ORIGINAL_NOTE = '“原文”照录古籍，含当时对性别、婚姻的偏见和吉凶断语，不是对本人的判断。原文多按庙陷和同宫星分好坏。'
ORDER = '命 兄弟 夫妻 子女 财帛 疾厄 迁移 交友 官禄 田宅 福德 父母'.split()
# 三方四正: the palace itself, the one opposite and the two that form a triangle with it.
AROUND = (('本宫', 0), ('对宫', 6), ('三合', 4), ('三合', 8))


def around(chart, name):
    marks = {}
    for table in ('生年四化',):
        for k, v in chart['生年四化'][table].items():
            marks.setdefault(v['宫'], []).append(v['星'] + '化' + k)
    rows = []
    for relation, step in AROUND:
        other = ORDER[(ORDER.index(name) + step) % 12]
        palace = chart['十二宫'][other]
        rows.append(dict(关系=relation, 宫=other, 主星=palace['主星'], 辅星=palace['辅星'],
                         煞星=palace['煞星'], 四化=marks.get(other, [])))
    return rows


def every_palace(chart):
    """All twelve palaces read with their 三方四正 and each star's 庙旺, so none is left out."""
    def shown(row):
        branch = chart['十二宫'][row['宫']]['干支'][1]
        stars = [graded(s, branch) for s in row['主星'] + row['辅星'] + row['煞星']] + row['四化']
        return f"{row['宫']}（{'、'.join(stars) or '无星'}）"
    out = []
    for name in ORDER:
        own, opposite_row, *trine = around(chart, name)
        out.append(dict(宫=name, 本宫=shown(own), 对宫=shown(opposite_row), 三合=[shown(r) for r in trine]))
    return out


def main_stars(palaces, name):
    """An empty palace is read through the stars opposite, as is common practice."""
    if palaces[name]['主星']:
        return palaces[name]['主星'], None
    other = ORDER[(ORDER.index(name) + 6) % 12]
    return palaces[other]['主星'], other


def helpers(wide, marks):
    """A helper that also carries 化忌 says so, instead of looking like plain help."""
    listed = [s + '（同时化忌）' if s + '化忌' in marks else s for s in HELP if s in wide]
    return listed + [m for m in marks if m[-2:] in ('化禄', '化权', '化科')]


def combined(chart, name, views):
    """Read the palace as a whole: company of stars, conditional verses, helpers and pressures."""
    palace = chart['十二宫'][name]
    table = around(chart, name)
    here = palace['辅星'] + palace['煞星']
    wide = [s for r in table for s in r['辅星'] + r['煞星']]
    marks = [m for r in table for m in r['四化']]
    hits = []
    # A borrowed star does not share this palace, so no conditional verse fires for an empty one.
    for star in palace['主星']:
        for rule in COMBOS['命宫' if name == '命' else '夫妻宫'].get(star, []):
            if rule.get('视角') and rule['视角'] not in views:
                continue
            # A rule may ask for a companion, for certain stars, or for both at once.
            labels = []
            branch = palace['干支'][1]
            if '亮度' in rule:
                level = brightness(star, branch)
                if level not in rule['亮度']:
                    continue
                labels.append(f'在{branch}为{level}')
            if '支' in rule:
                if branch not in rule['支']:
                    continue
            if '化' in rule:
                if f"{star}化{rule['化']}" not in table[0]['四化']:
                    continue
                labels.append('化' + rule['化'])
            if '同宫' in rule:
                if rule['同宫'] not in palace['主星']:
                    continue
                labels.append('与' + rule['同宫'])
            if '见' in rule:
                pool = here if rule['范围'] == '本宫' else wide
                found = [s for s in rule['见'] if s in pool]
                if not found:
                    continue
                labels.append(('本宫见' if rule['范围'] == '本宫' else '三方四正见') + '、'.join(found))
            if labels:
                label = '且'.join(labels)
                hits.append(dict(星=star, 视角=rule.get('视角'), 命中=label, 原文=rule['原文'], 白话=rule['白话'],
                                 只随原文=rule.get('只随原文', False)))
    return dict(主星=palace['主星'], 亮度=[graded(s, palace['干支'][1]) for s in palace['主星']], 命中=hits,
                助力=helpers(wide, marks),
                压力=[s for s in PRESSURE if s in wide] + [m for m in marks if m.endswith('化忌')])


def combined_lines(table, originals=False):
    out = ['### 合起来看', '', COMBOS['说明'], '夫妻宫的条件句原是站在丈夫角度写妻子的。']
    for name, part in table.items():
        out += ['', f'#### {name}']
        out.append('- 本宫主星：' + ('、'.join(part['亮度']) or '无（不按借来的星套组合条件）'))
        shown = [h for h in part['命中'] if originals or not h.get('只随原文')]
        for h in shown:
            who = f"（{h['视角']}）" if h['视角'] else ''
            out.append(f"- {h['星']}{who}{h['命中']}：" + quoted(h['原文'], h['白话'], originals))
        if part['主星'] and not shown:
            out.append('- 没有可直接转述的条件句。')
        out.append('- 三方四正的助力：' + ('、'.join(part['助力']) or '无'))
        out.append('- 三方四正的压力：' + ('、'.join(part['压力']) or '无'))
        if part['助力'] and part['压力']:
            out.append('- 助力和压力都有，两面并存；怎么粗分见“为什么这样看”。')
    return out


def layers(palaces, gender):
    def rows(name, views):
        stars, borrowed = main_stars(palaces, name)
        return [dict(星=s, 视角=v, 借自=borrowed, 原文=LAYERS['星'][s]['原文'][v], **LAYERS['星'][s]['解读'][v])
                for s in stars for v in views]
    # Without a stated gender both verses are shown side by side.
    # Research is chosen by the topics the verses raise and is listed apart from any star.
    wanted = [t for s in main_stars(palaces, '夫妻')[0] for t in LAYERS['星'][s]['研究话题']]
    return dict(说明=VIEW_NOTE, 命宫=rows('命', [gender + '命'] if gender else ['男命', '女命']),
                夫妻宫=rows('夫妻', ['夫妻宫']),
                现实研究=dict(说明=RESEARCH['说明'], 条目=[RESEARCH['话题'][t] for t in dict.fromkeys(wanted)]))


def traits(chart, name):
    """What the source says about temperament, for the stars that speak for a palace."""
    stars, borrowed = main_stars(chart['十二宫'], name)
    branch = chart['十二宫'][borrowed or name]['干支'][1]
    rows = []
    for s in stars:
        entry = TRAITS['星'][s]
        weak = brightness(s, branch) in ('陷', '不')
        source = entry['弱时'] if weak and '弱时' in entry else entry
        rows.append(dict(星=s, 借自=borrowed, 说你=source['说你'], 原文=source['原文'], 出处=source['出处'],
                         问问自己=entry['问问自己']))
    return rows


def trait_lines(rows, originals=False):
    out = []
    if not rows:
        return ['- 本宫和对宫都没有十四主星，这一项不下性格判断。']
    if rows[0]['借自']:
        out.append(f"- 本宫没有主星，以下借对面{rows[0]['借自']}宫的星来看，把握更小。")
    for r in rows:
        quote = f"（原话见{r['出处']}：“{r['原文']}”）" if originals else ''
        out.append(f"- {r['说你']}（{r['星']}）{quote}" + why(r['原文']))
    return out


OTHER_PALACES = ('兄弟', '子女', '疾厄', '交友', '田宅', '父母')


def person_lines(reading, originals=False):
    out = ['### 你这个人（问“我是什么样的人”时先用这一节）', '', TRAITS['说明'], '']
    out += trait_lines(reading['性情'], originals)
    out += [f"- 问问自己：{r['问问自己']}" for r in reading['性情']]
    nature = reading['原书']['命']
    if nature:
        out += [''] + verse_lines(nature, originals)
    out += ['', '### 工作（问到工作时看）', '', PALACE_VERSES['说明'],
            '几条说法方向不同时照列。做事风格借这一宫里星的一般性情来看，是本项目的解读。', '']
    work = reading['工作']
    if reading['身宫在官禄']:
        out.append('- 身宫正落在工作这一宫：传统上看作你后天比较下力气的地方。')
    out += ['- 做事风格：' + line[2:] if not line.startswith('- 本宫') else line
            for line in trait_lines(work['性情'], originals)]
    out.append(f"- 三方四正：助力 {'、'.join(work['助力']) or '无'}；压力 {'、'.join(work['压力']) or '无'}")
    # The style lines above may already say these stars are borrowed.
    out += [line for line in verse_lines(reading['原书']['官禄'], originals) if line not in out]
    out.append(f"- 问问自己：{work['提问']}")
    for title, name in (('钱（问到钱时看）', '财帛'), ('外出和换环境（问到时看）', '迁移')):
        out += ['', '### ' + title, ''] + verse_lines(reading['原书'][name], originals)
        if name == '财帛':
            out.append('- 这些条文讲宽裕与否，不回答能不能存下钱。')
        out.append(f'- 问问自己：{DOMAIN[name][1]}')
    for name in OTHER_PALACES:
        out += ['', f'### {name}（{DOMAIN[name][0]}，问到时看）', ''] + verse_lines(reading['原书'][name], originals)
        if name == '交友':
            out.append('- 原书这一宫说的是旧时的主仆，不能直接套到朋友或合作者身上。')
    return out


def palace_verses(chart, name):
    """Verses for one palace whose condition this chart meets.

    An empty palace borrows the stars opposite, at their own brightness, and says so."""
    palace = chart['十二宫'][name]
    stars, borrowed = main_stars(chart['十二宫'], name)
    branch = chart['十二宫'][borrowed or name]['干支'][1]
    here = stars + palace['辅星'] + palace['煞星']
    wide = [s for r in around(chart, name) for s in r['主星'] + r['辅星'] + r['煞星']]
    hits = []
    for star in stars:
        for rule in PALACE_VERSES['宫'][name].get(star, []):
            need = rule['匹配']
            if ('同宫' in need and not all(s in here for s in need['同宫'])
                    or '本宫见' in need and not any(s in here for s in need['本宫见'])
                    or '会' in need and not any(s in wide for s in need['会'])
                    or '不见' in need and any(s in wide for s in need['不见'])
                    or '亮度' in need and brightness(star, branch) not in need['亮度']
                    or '支' in need and branch not in need['支']
                    or need.get('独守') and len(stars) != 1):
                continue
            hits.append(dict(星=star, 借自=borrowed, 位置=f'{name}/{star}', **{k: v for k, v in rule.items() if k != '匹配'}))
    return hits


def verse_lines(rows, originals=False):
    shown = rows
    if not shown:
        return ['- 原书这一宫没有和本盘对得上、可直接转述的条文。']
    out = []
    if shown[0]['借自']:
        out.append(f"- 本宫没有主星，以下借对面{shown[0]['借自']}宫的星来看，把握更小。")
    for r in shown:
        quote = f"（{r['出处']}：“{r['原文']}”）" if originals else ''
        if r.get('只随原文'):
            # The draft carries the wording so the answer can draw its theme; no translation of it.
            out.append(f"- 重话，提一句风险和可做的事，不当预言（{r['星']}，{r['条件']}）：“{r['原文']}”{r['出处']}" + why(r['原文'], r.get('位置')))
            continue
        say = r['白话']
        lead = '' if say.startswith(('书里', '书中', '原书', '旧文', '这句')) else '书里说：'
        out.append(f"- {lead}{say}（{r['星']}，{r['条件']}）{quote}" + why(r['原文'], r.get('位置')))
    return out


def layer_lines(part, originals=False):
    out = ['### 解读与提问', '', part['说明']]
    if originals:
        out += ['', ORIGINAL_NOTE]
    for palace in ('命宫', '夫妻宫') if originals else ('夫妻宫',):
        out += ['', '#### ' + palace]
        if not part[palace]:
            out += ['', '本宫和对宫都没有十四主星，本版不给解读。']
            continue
        borrowed = part[palace][0]['借自']
        if borrowed:
            out += ['', f'{palace}没有十四主星，以下借对面{borrowed}宫的星来看（通行做法，不是《全书》原句）。']
        if palace == '夫妻宫' and originals:
            out += ['', '原文是站在丈夫角度写的。']
        for r in part[palace]:
            title = r['星'] + ('（' + r['视角'] + '）' if palace == '命宫' else '')
            out += ['', '**' + title + '**', '- 今天的读法：' + r['今天的读法'], '- 问问自己：' + r['问问自己']]
            if originals:
                out += ['- 原文：' + ''.join(r['原文']), '- 古人的假设：' + r['古人的假设']]
    study = part['现实研究']
    if study['条目']:
        out += ['', '#### 现实问题的研究（和星盘无关）', '', study['说明']]
        for t in study['条目']:
            links = '；'.join(f"[{x['名称']}]({x['链接']})" for x in t['出处'])
            out += ['', f"**{t['题目']}**：{t['结论']}限制：{t['限制']}出处：{links}"]
    return out


def read(chart, gender=None):
    palaces = chart['十二宫']
    stars = palaces['命']['主星']
    out = dict(来源=SOURCE, 性质='传统文本的说法，未经验证，不据此推断性格或经历。',
               命宫=[dict(星=s, 原文=STARS[s][0], 白话=STARS[s][1]) for s in stars])
    if len(stars) > 1:
        out['并列说明'] = '两颗主星分别列出，本书相关条目之外不合成新结论。'
    if not stars:
        out['命宫无主星'] = dict(对宫主星=palaces['迁移']['主星'], 说明='命宫没有十四主星，按通行做法借对面迁移宫的星来看。')
    minor = palaces['命']['辅星'] + palaces['命']['煞星']
    out['命宫辅曜'] = [dict(星=s, 原文=MINOR[s][0], 白话=MINOR[s][1]) if s in MINOR
                       else dict(星=s, 原文=None, 白话='所据古籍没有这个星名的说明。') for s in minor]
    out['身宫'] = '身宫落在' + chart['身宫所在'] + '宫。本版只给位置，未收录原文解释。'
    master = chart.get('身主')
    if master:
        note = '子午年生原文作“火玲”，这里取火星，另有取铃星的做法。' if master['生年支'] in '子午' else ''
        out['身主'] = (f"身主是{master['星']}（按生年支{master['生年支']}），在本盘{master['宫']}宫。{note}"
                      '本版只给位置，不解释。')
    out['福德宫'] = focus(chart, '福德')
    out['性情'] = traits(chart, '命')
    out['工作'] = dict(focus(chart, '官禄'), 性情=traits(chart, '官禄'))
    out['身宫在官禄'] = chart['身宫所在'] == '官禄'
    out['原书'] = {name: palace_verses(chart, name) for name in PALACE_VERSES['宫']}
    out['四化'] = {name: [dict(化=k, 星=v['星'], 宫=v['宫'], 原文=CHANGES[k][0], 白话=CHANGES[k][1])
                        for k, v in table.items()] for name, table in chart['生年四化'].items()}
    out['三方四正'] = {'命宫': around(chart, '命'), '夫妻宫': around(chart, '夫妻')}
    out['十二宫合看'] = every_palace(chart)
    views = [gender + '命'] if gender else ['男命', '女命']
    out['合参'] = {'命宫': combined(chart, '命', views), '夫妻宫': combined(chart, '夫妻', views)}
    out['三层'] = layers(palaces, gender)
    out['推理'] = [ziwei_why.explain(chart, name, around(chart, name), brightness) for name in ORDER]
    return out


def quoted(quote, plain, originals):
    return (f'“{quote}”　' if originals and quote else '') + plain + (why(quote) if quote else '')


def around_lines(table):
    out = ['### 三方四正', '', '传统看一宫要合看本宫、对宫和两个三合宫。这里只列出这四宫的星，不合成断语。']
    for name, rows in table.items():
        out += ['', f'|{name}|宫|主星|辅星 / 煞星|生年四化|', '|---|---|---|---|---|']
        for r in rows:
            out.append(f"|{r['关系']}|{r['宫']}|{'、'.join(r['主星']) or '无主星'}|"
                       f"{'、'.join(r['辅星'] + r['煞星']) or '—'}|{'、'.join(r['四化']) or '—'}|")
    return out


def lines(reading, originals=False):
    out = person_lines(reading, originals) + ['']
    out += ziwei_why.lines(reading['推理']) + ['']
    out += ['### 解读', '', reading['性质'], '出处：' + reading['来源'], '']
    for r in reading['命宫']:
        out.append(f"- 命宫 **{r['星']}**：" + quoted(r['原文'], r['白话'], originals))
    if '并列说明' in reading:
        out.append('- ' + reading['并列说明'])
    if '命宫无主星' in reading:
        blank = reading['命宫无主星']
        out.append('- ' + blank['说明'] + '对宫：' + ('、'.join(blank['对宫主星']) or '也无主星') + '。')
    for r in [r for r in reading['命宫辅曜'] if originals or r['原文']]:
        out.append(f"- 命宫辅曜 {r['星']}：" + quoted(r['原文'], r['白话'], originals))
    out.append('- ' + reading['身宫'])
    if '身主' in reading:
        out.append('- ' + reading['身主'])
    for name, rows in reading['四化'].items():
        out += ['', name + '：'] + [f"- {r['星']}化{r['化']}，落{r['宫']}宫。" + quoted(r['原文'], r['白话'], originals)
                                   for r in rows]
    out += [''] + around_lines(reading['三方四正'])
    out += ['', '### 十二宫逐宫合看', '',
            '每一宫都连同对宫和两个三合宫一起看；括号里是星和庙旺（庙最强，陷最弱），化字是生年四化。']
    out += [f"- **{r['宫']}**：本宫 {r['本宫']}；对宫 {r['对宫']}；三合 {'、'.join(r['三合'])}" for r in reading['十二宫合看']]
    out += [''] + combined_lines(reading['合参'], originals)
    out += [''] + layer_lines(reading['三层'], originals)
    out += ['', '### 福德宫（问到整个人时看）', '', '宫位主题按通行理解，是本项目的解读。']
    out += focus_lines(reading['福德宫'])
    out += verse_lines(reading['原书']['福德'], originals)
    return out


# Themes follow the palace names as commonly understood; they are not predictions.
DOMAIN = {
    '命': ('自己的状态和方向', '这段时间，你最想把自己往哪个方向带？'),
    '兄弟': ('手足和同辈伙伴', '哪些同伴关系值得多花时间，哪些需要说清界限？'),
    '夫妻': ('亲密关系', '关系里有哪件事一直没摊开谈？'),
    '子女': ('子女、晚辈和自己做出来的东西', '你想养大、做成的是什么？它需要你给多少时间？'),
    '财帛': ('收入和花用', '钱的进出你心里有数吗？哪一笔最需要先定规矩？'),
    '疾厄': ('身体和作息', '作息和体检有没有被一拖再拖？'),
    '迁移': ('外出、换环境和在外的处境', '如果换个地方或圈子，你图的是什么，舍得下什么？'),
    '交友': ('朋友、下属和合作者', '哪些合作靠得住，约定有没有写清楚？'),
    '官禄': ('工作和事业', '现在的工作里，哪部分是你想继续积累的？'),
    '田宅': ('住处和家里的事', '住和家里的安排，有哪件需要提前打算？'),
    '福德': ('心情、兴趣和精神生活', '什么事情做完让你觉得踏实？这类时间够吗？'),
    '父母': ('父母长辈，以及文书手续', '和长辈之间，有什么该问、该交代的？'),
}
MEANING = {'禄': '比较顺、有收获', '权': '要拿主意、担起来', '科': '容易被看见，适合学习和整理', '忌': '容易卡住，需要多留心思'}
# 流年禄存 by year stem; 流羊 sits one branch after it and 流陀 one before.
LU = dict(zip('甲乙丙丁戊己庚辛壬癸', '寅卯巳午巳午申酉亥子'))
BRANCH_ORDER = '子丑寅卯辰巳午未申酉戌亥'
PERIOD_NOTE = ('宫位主题按宫名的通行理解，四化的白话是通行说法，都是本项目的解读，不是古籍原文，也不预测会发生什么事。'
               '按三合派通行排法，大限从命宫起。大限四化按大限宫干起，是后世通行排法，所查《全书》部分没有这一条。')
TAISUI_QUOTE = '太歲在命宮行者禍福尤緊'


def opposite(name):
    return ORDER[(ORDER.index(name) + 6) % 12]


def focus(chart, name):
    """One palace for one stretch of time: stars, then helpers and pressures around it."""
    stars, borrowed = main_stars(chart['十二宫'], name)
    table = around(chart, name)
    wide = [s for r in table for s in r['辅星'] + r['煞星']]
    marks = [m for r in table for m in r['四化']]
    branch = chart['十二宫'][borrowed or name]['干支'][1]
    return dict(宫=name, 主题=DOMAIN[name][0], 主星=stars, 亮度=[graded(s, branch) for s in stars], 借自=borrowed,
                助力=helpers(wide, marks),
                压力=[s for s in PRESSURE if s in wide] + [m for m in marks if m.endswith('化忌')],
                提问=DOMAIN[name][1])


def period_reading(chart, periods):
    decades = periods.get('大限', [])
    years = periods.get('流年', [])
    if years:
        wanted = [y.get('所在大限') for y in years]
        decades = [d for d in decades if d['宫'] in wanted]
    else:
        decades = decades[:8]
    changes = lambda table: [dict(化=k, 星=v['星'], 宫=v['宫'], 主题=DOMAIN[v['宫']][0], 白话=MEANING[k])
                             for k, v in table.items()]
    out = dict(说明=PERIOD_NOTE, 流年=[],
               大限=[dict(虚岁=d['虚岁'], 农历年=d.get('农历年'),
                        同生年四化=d.get('大限四化') == chart['生年四化']['生年四化'], 四化=changes(d.get('大限四化', {})), **focus(chart, d['宫'])) for d in decades])
    for y in years:
        item = dict(农历年=y['农历年'], 干支=y['干支'], 流年=focus(chart, y['流年命宫']))
        item['四化'] = changes(y['流年四化'])
        relations = []
        if y['流年命宫'] == '命':
            relations.append(f'太岁走到本命宫。书里说“{TAISUI_QUOTE}”：这一年的好坏感受会比较明显，不等于坏事。')
        for label, key in (('大限', '所在大限'), ('小限', '小限宫')):
            other = y.get(key)
            if other in ORDER and other == y['流年命宫']:
                relations.append(f'太岁和{label}同在{other}宫，{DOMAIN[other][0]}这条线会叠加。')
            elif other in ORDER and other == opposite(y['流年命宫']):
                relations.append(f'太岁和{label}相对（{y["流年命宫"]}宫对{other}宫），两头的事容易互相牵动。')
        lu = BRANCH_ORDER.index(LU[y['干支'][0]])
        for star, step in (('流羊', 1), ('流陀', -1)):
            branch = BRANCH_ORDER[(lu + step) % 12]
            name = next(n for n, v in chart['十二宫'].items() if v['干支'][1] == branch)
            met = [s for s in ('擎羊', '陀罗') if s in chart['十二宫'][name]['煞星']]
            if met:
                relations.append(f'{star}落{name}宫，和本命{"、".join(met)}叠在一起，{DOMAIN[name][0]}上宜放慢、多核对。')
        item['叠盘'] = relations
        if y.get('小限宫'):
            item['小限'] = dict(宫=y['小限宫'], 主题=DOMAIN[y['小限宫']][0])
        item['所在大限'] = y.get('所在大限')
        out['流年'].append(item)
    return out


def focus_lines(part, describe=True):
    # A period keeps to star names: the natal one-line descriptions do not fit other palaces' themes.
    named = [f'{g}（{STARS[s][1].rstrip("。")}）' if describe else s for s, g in zip(part['主星'], part['亮度'])]
    stars = '、'.join(named) or '本宫和对宫都没有十四主星'
    borrowed = f'（本宫无主星，借对面{part["借自"]}宫）' if part['借自'] else ''
    lines = [f"- 主题：{part['主题']}", f'- 星：{stars}{borrowed}',
             f"- 三方四正：助力 {'、'.join(part['助力']) or '无'}；压力 {'、'.join(part['压力']) or '无'}"]
    return lines + [f"- 问问自己：{part['提问']}"]


def change_lines(rows, prefix=''):
    return [f"- {prefix}{r['星']}化{r['化']}落{r['宫']}宫（{r['主题']}）：{ziwei_why.change(r)}" for r in rows]


def period_reading_lines(reading):
    out = ['### 运限解读', '', reading['说明']]
    for d in reading['大限']:
        span = f"（农历{d['农历年'][0]}–{d['农历年'][1]}年）" if d.get('农历年') else ''
        out += ['', f"#### 大限 虚岁{d['虚岁'][0]}–{d['虚岁'][1]}{span} · {d['宫']}宫"] + focus_lines(d, False) + change_lines(d['四化'], '大限')
        if d.get('同生年四化'):
            out.append('- 这步大限的宫干和生年天干取到同一组四化，落点和本命盘相同。')
    for y in reading['流年']:
        out += ['', f"#### {y['农历年']}{y['干支']}年 · 流年走{y['流年']['宫']}宫"] + focus_lines(y['流年'], False)
        out += change_lines(y['四化'])
        if '小限' in y:
            out.append(f"- 小限在{y['小限']['宫']}宫，顺带看{y['小限']['主题']}。")
        out += ['- ' + x for x in y['叠盘']]
    return out
