"""Reasoning chains for 七政, the western chart and 梅花: what each piece stands for, then the verdict."""

CYCLE = '木火土金水'
VIRTUE = dict(木='仁，生长与照顾', 火='礼，发扬与规矩', 土='信，承载与守成', 金='义，决断与取舍', 水='智，思虑与流动')
# 四余 and the two lights take the element the books give them.
QZ_ELEMENT = dict(太阳='火', 月球='水', 水星='水', 金星='金', 火星='火', 木星='木', 土星='土',
                  紫气='木', 月孛='水', 罗睺='火', 计都='土')
QZ_PALACE = dict(命='我本人', 财帛='钱和供养', 兄弟='手足同辈', 田宅='住处和家底', 男女='晚辈和成果', 奴仆='帮手和下属',
                 妻妾='伴侣', 疾厄='身体和难处', 迁移='在外', 官禄='工作名分', 福德='享受和心境', 相貌='样子和给人的印象')
SHORT = dict(太阳='日', 月球='月')
LETTER = dict(日='太阳', 月='月球', 木='木星', 火='火星', 土='土星', 金='金星', 水='水星')


def role(me, other):
    """恩、难 and the rest are only the five-phase relation seen from the life ruler."""
    gap = (CYCLE.index(other) - CYCLE.index(me)) % 5
    return (('同类', '和我同气，能搭把手，也会分走一份'),
            ('泄', '我去生它，要我出力供着'),
            ('财', '我克得住它，可以拿来用，但要花力气'),
            ('难', '它克我，这件事对我是压力'),
            ('恩', '它生我，这件事反过来养我'))[gap]


def qizheng(out, lords, readings, dignity):
    day, _ = lords
    ruler = LETTER[out['命主']]
    me = QZ_ELEMENT[ruler]
    lines = ['## 为什么这样看', '',
             '书里的底层想法：七政是五行之精（《星学大成》卷四「五星乃五行之精」），每一宫管一件事，再看管事的星对“我”是生是克、有没有力。推到现实的部分是本项目的推断，未经验证。', '',
             f'1. “我”取命宫主{out["命主"]}，五行属{me}（{VIRTUE[me]}）。',
             f'2. 庙旺决定这颗星能不能把事办出来：书里说「得地為禍亦輕不得地為禍亦重」（卷三），好事靠它有力才给得出，坏事在它失地时更重。',
             f'3. 这张盘按{"昼生" if day else "夜生"}看：书里以{"日" if day else "月"}当值，另有“昼忌火、夜忌土”的规矩（原书只给结论，没讲理由）。', '']
    for item in readings:
        star = item['宫主']
        element = QZ_ELEMENT[star]
        name, why = role(me, element)
        state = dignity(star, out['星'][star]['宫'], out['星'][star]['宿'])
        good = [s for s in state if s[0] in '庙旺乐喜']
        if '陷' in ''.join(state):
            force = f"它{'、'.join(state)}，使不上力"
        elif good:
            force = f"它{'、'.join(good)}，办得成"
        elif state:
            force = f"书里记它在这里为{'、'.join(state)}，含义这次没查清，不当加分"
        else:
            force = '它不在庙旺等位置，办事的力量一般'
        if star == ruler:
            name, why = '我自己', '管这件事的就是我的主星，事情和本人绑在一起'
        line = (f"- {item['宫']}宫（{QZ_PALACE[item['宫']]}）：由{SHORT.get(star, star)}管，属{element}，对我是“{name}”——{why}。"
                f"{force}；它落在{item['宫主所在']}宫，所以这件事要到“{QZ_PALACE[item['宫主所在']]}”那里去办。")
        guests = [f"{SHORT.get(n, n)}（{role(me, QZ_ELEMENT[n])[0]}）" for n in item['星']]
        if guests:
            line += f"坐在本宫的还有{'、'.join(guests)}。"
        lines.append(line)
    return lines + ['']


# Ptolemy, Tetrabiblos I.4–5: heat and moisture feed, cold and dryness wear down.
NATURE = dict(太阳=('热而略干', '让事情显出来', '我是谁、想成为什么'), 月球=('湿', '跟着环境起落', '情绪和需要'),
              水星=('忽干忽湿', '随对象变化', '怎么想、怎么说'), 金星=('温而湿', '把东西拉近、养起来', '喜欢什么、怎么靠近人'),
              火星=('燥热', '切开、点燃', '怎么争、怎么动手'), 木星=('温和湿润', '让东西长大', '信什么、往哪里扩'),
              土星=('冷而干', '收紧、放慢', '哪里要扛、要熬'))
ELEMENT = ('火：先动起来', '土：讲实在', '风：靠想和说', '水：凭感受')
MODE = ('开创：喜欢起头', '固定：喜欢坚持', '变动：喜欢调整')
SIGNS = '白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼'.split()
ANGLE = dict(合='两股力搅在一起，分不开', 六合='性质相合，稍一主动就能用上', 拱='同一元素，顺着走，不太费力',
             刑='性质不合又互相看着，要靠调整', 对冲='两头拉扯，需要在两边找平衡')
DIGNITY = dict(入庙='在自己家，手里资源足', 耀升='受抬举，容易被看重', 落陷='在对面的地盘，做事绕', 失势='受冷落，要费力证明')


def western(out, houses):
    sect = '昼生盘：土星的冷有白天调和，火星更燥' if out['昼生'] else '夜生盘：火星的燥有夜里调和，土星更冷'
    lines = ['## 为什么这样看', '',
             '这套体系的底层想法：行星是“做什么”（托勒密按冷热干湿分，热湿生长、冷干耗损），星座是“用什么方式”，宫位是“在哪件事上”，相位是“彼此顺不顺”。推到现实的部分未经验证。', '',
             f'- {sect}（《四书》I.7）。']
    for number in (1, 7, 10, 2, 9, 4):
        house = out['十二宫'][number - 1]
        ruler = house['宫主']
        body = out['星'][ruler]
        index = SIGNS.index(body['星座'])
        temperature, action, topic = NATURE[ruler]
        line = (f"- 第{number}宫（{houses[number - 1]}）：宫头{house['星座']}，由{ruler}管；{ruler}{temperature}，作用是{action}。"
                f"它在{body['星座']}座（{ELEMENT[index % 4]}；{MODE[index % 3]}），落第{body['宫']}宫，"
                f"所以这件事用这种方式、到“{houses[body['宫'] - 1]}”那里去办。")
        if body['庙旺']:
            line += '；'.join(DIGNITY[d] for d in body['庙旺'].split('、')) + '。'
        ties = [f"{r['乙'] if r['甲'] == ruler else r['甲']}{r['相位']}（{ANGLE[r['相位']]}）"
                for r in out['相位'] if ruler in (r['甲'], r['乙'])][:3]
        if ties:
            line += f"牵动它的：{'、'.join(ties)}。"
        for name in house['宫内']:
            if name in NATURE:
                line += f"宫内{name}把“{NATURE[name][2]}”直接带进这件事。"
        lines.append(line)
    return lines + ['']


FLOW = {'用生体': ('事情来生我', '外面给力，可以顺势接住'), '体生用': ('我去生事情', '要我一直往里投，留意付出和回报'),
        '用克体': ('事情来克我', '压力是从事情那头压过来的，硬顶会吃亏'), '体克用': ('我克得住事情', '能拿下，但要自己花力气'),
        '比和': ('两边同气', '阻力小，容易合上拍')}
STAGE = {'本卦用卦': '眼下', '用': '眼下', '互': '中间', '变': '往后'}


def meihua(out, elements):
    lines = ['## 为什么这样断', '',
             f"梅花把卦分两半：不动的一半是“我”（体卦{out['体']}，{elements[out['体']]}），动的一半是“事”（用卦{out['用']}，{elements[out['用']]}）。"
             '吉凶就是问两者的五行流向：谁在给，谁在拿。推到现实的部分是本项目的推断，未经验证。', '']
    for step in out['生克']:
        key = step['关系'].removeprefix('体用') if step['关系'] not in FLOW else step['关系']
        what, so = FLOW[key]
        force = ''
        if '旺衰' in out:
            force = f"；{step['卦']}当下{out['旺衰'][step['卦']]}，{'这股力量作数' if out['旺衰'][step['卦']] in ('旺', '相') else '这股力量不算强'}"
        lines.append(f"- {step['位']}：{step['卦']}（{elements[step['卦']]}）对体是“{key}”，也就是{what}，所以{so}{force}。")
    lines.append('- 合起来要按先后读：本卦是眼下，互卦是过程，变卦是结局倾向，不能只挑最凶或最吉的一句。')
    return lines + ['']
