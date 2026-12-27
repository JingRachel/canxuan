"""Reasoning chains for 七政, the western chart and 梅花: what each piece stands for, then the verdict."""

CYCLE = '木火土金水'
VIRTUE = dict(木='仁，生长与照顾', 火='礼，发扬与规矩', 土='信，承载与守成', 金='义，决断与取舍', 水='智，思虑与流动')
# 四余 and the two lights take the element the books give them.
QZ_ELEMENT = dict(太阳='火', 月球='水', 水星='水', 金星='金', 火星='火', 木星='木', 土星='土',
                  紫气='木', 月孛='水', 罗睺='火', 计都='土')
QZ_PALACE = dict(命='本人', 财帛='钱和供养', 兄弟='手足同辈', 田宅='住处和家底', 男女='晚辈和成果', 奴仆='帮手和下属',
                 妻妾='伴侣', 疾厄='身体和难处', 迁移='在外', 官禄='工作名分', 福德='享受和心境', 相貌='样子和给人的印象')
SHORT = dict(太阳='日', 月球='月')
ROLES = dict(同类='和“我”同一行，能搭把手，也会分走一份', 泄='“我”生它，要出力供着', 财='“我”克它，拿得来但费力',
             难='它克“我”，是压力', 恩='它生“我”，是支持')


def role(me, other):
    """恩、难 and the rest are only the five-phase relation seen from the life ruler."""
    return ('同类', '泄', '财', '难', '恩')[(CYCLE.index(other) - CYCLE.index(me)) % 5]


def outcome(kind, force):
    if kind == '难':
        return dict(强='有实在的压力；星有力时祸反而轻，扛得住', 弱='星失力又克我，按“不得地為禍亦重”，是优先留意的一处',
                    平='有压力，分量一般')[force]
    good = dict(恩='有支持', 同类='有同伴分担', 财='有可拿的东西', 泄='要持续投入')[kind]
    return good + dict(强='，而且这颗星有力，落得实', 弱='，但这颗星失力，给得不足', 平='，分量一般')[force]


def qizheng(out, lords, readings, dignity):
    day, found = lords
    wanted = '命度主' if day else '身度主'
    ruler = next(name for title, name in found if title == wanted)
    me = QZ_ELEMENT[ruler]
    mine = SHORT.get(ruler, ruler)
    lines = ['## 为什么这样看', '',
             '书里的底层想法：七政是五行之精（《星学大成》卷四「五星乃五行之精」），每一宫管一件事，再看管事的星对“我”是生是克、有没有力。推到现实的部分是本项目的推断，未经验证。', '',
             f'1. 书里说{"昼生看命度主" if day else "夜生看身度主"}，这张盘的“我”就是{mine}，属{me}（{VIRTUE[me]}）。',
             '2. 别的星和“我”的关系：' + '；'.join(f'{k}＝{v}' for k, v in ROLES.items()) + '。',
             '3. 庙旺喜乐算有力，陷算失力：书里说「得地為禍亦輕不得地為禍亦重」（卷三），所以压力星有力反而轻。', '']
    for item in readings:
        star = item['宫主']
        element = QZ_ELEMENT[star]
        state = dignity(star, out['星'][star]['宫'], out['星'][star]['宿'])
        good = [s for s in state if s[0] in '庙旺乐喜']
        if any(s.startswith('陷') for s in state):
            force, said = '弱', f"它{'、'.join(state)}，使不上力"
        elif good:
            force, said = '强', f"它{'、'.join(good)}，有力"
        elif state:
            force, said = '平', f"书里记它为{'、'.join(state)}，含义没查清，不加分"
        else:
            force, said = '平', '它没在庙旺位置'
        name, goes = item['宫'], item['宫主所在']
        where = '就在本宫，这件事自己说了算' if goes == name else f"在{goes}宫，这件事和“{QZ_PALACE[goes]}”连在一起"
        if star == ruler:
            relation_text, result = '就是“我”自己的星', '这件事和本人绑在一起' + dict(强='，使得上劲', 弱='，容易力不从心', 平='')[force]
        else:
            kind = role(me, element)
            relation_text, result = f'对“我”是{kind}', outcome(kind, force)
        line = f"- {name}宫（{QZ_PALACE[name]}）：宫主{SHORT.get(star, star)}属{element}，{relation_text}；{said}；{where}。→ {result}。"
        guests = [n for n in item['星'] if n not in (star, ruler)]
        if guests:
            line += '同坐本宫：' + '、'.join(f'{SHORT.get(n, n)}（{role(me, QZ_ELEMENT[n])}）' for n in guests) + '。'
        if ruler in item['星'] and ruler != star:
            line += '“我”的星也坐在这里，人直接参与其中。'
        lines.append(line)
    return lines + ['']


# Ptolemy, Tetrabiblos I.4–5: heat and moisture feed, cold and dryness wear down.
NATURE = dict(太阳=('热而略干', '让事情显出来', '我是谁、想成为什么'), 月球=('湿', '跟着环境起落', '情绪和需要'),
              水星=('忽干忽湿', '随对象变化', '怎么想、怎么说'), 金星=('温而湿', '把东西拉近、养起来', '喜欢什么、怎么靠近人'),
              火星=('燥热', '切开、点燃', '怎么争、怎么动手'), 木星=('温和湿润', '让东西长大', '信什么、往哪里扩'),
              土星=('冷而干', '收紧、放慢', '哪里要扛、要熬'))
# Modern usage; Ptolemy knew none of these three.
OUTER_TOPIC = dict(天王星='突变和求新', 海王星='想象和模糊', 冥王星='掌控和彻底改变')
TOPIC = {**{k: v[2] for k, v in NATURE.items()}, **OUTER_TOPIC, '上升': '自己给人的样子', '天顶': '事业方向'}
ELEMENT = ('火：先动起来', '土：讲实在', '风：靠想和说', '水：凭感受')
MODE = ('开创：喜欢起头', '固定：喜欢坚持', '变动：喜欢调整')
SIGNS = '白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼'.split()
DIGNITY = dict(入庙='在自己家，手里资源足', 耀升='受抬举，容易被看重', 落陷='在对面的地盘，做事绕', 失势='受冷落，要费力证明')


def angle_text(aspect, first, second):
    """The angle is what was measured; whether the two signs share an element is checked, not assumed."""
    a, b = SIGNS.index(first) % 4, SIGNS.index(second) % 4
    if aspect == '拱':
        return '同一元素，顺着走' if a == b else '角度是拱，两端星座元素不同，顺势要打折'
    if aspect == '六合':
        return '两端星座性质相合，主动一下就用得上' if a % 2 == b % 2 else '角度是六合，两端星座不同类，要多费点劲'
    return dict(合='两股力叠在一处，分不开', 刑='互相别着，要调整', 对冲='两头拉扯，要找平衡')[aspect]


def western(out, houses):
    signs = {name: s['星座'] for name, s in out['星'].items()}
    signs.update(上升=out['上升']['星座'], 天顶=out['天顶']['星座'])
    lines = ['## 为什么这样看', '',
             '这套体系的底层想法：行星是“做什么”（七颗古典星按托勒密的冷热干湿分，热湿生长、冷干耗损；外三星用现代通行说法），星座是“用什么方式”，宫位是“在哪件事上”，相位是“彼此顺不顺”。每宫的结论是本项目按这些概念合出来的，未经验证。', '',
             f"- 昼夜按本项目推断使用：{'昼生盘里土星较缓和、火星较冲' if out['昼生'] else '夜生盘里火星较缓和、土星较重'}（托勒密《四书》I.7 讲昼夜调和）。"]
    told = {}
    for number in (1, 7, 10, 2, 9, 4):
        house = out['十二宫'][number - 1]
        ruler = house['宫主']
        if ruler in told:
            extra = ''.join(f"宫内{name}把“{TOPIC[name]}”直接带进来。" for name in house['宫内'] if name in TOPIC and name != ruler)
            lines.append(f"- 第{number}宫（{houses[number - 1]}）：宫头{house['星座']}，和第{told[ruler]}宫同由{ruler}管，上面说的方式、去处和相位在这件事上同样成立，两件事容易一起动。{extra}")
            continue
        told[ruler] = number
        body = out['星'][ruler]
        index = SIGNS.index(body['星座'])
        temperature, action, _ = NATURE[ruler]
        line = (f"- 第{number}宫（{houses[number - 1]}）：宫头{house['星座']}，由{ruler}管；{ruler}{temperature}，引申为“{action}”。"
                f"它在{body['星座']}座（{ELEMENT[index % 4]}；{MODE[index % 3]}），落第{body['宫']}宫，"
                f"所以这件事要经过“{houses[body['宫'] - 1]}”。")
        if body['庙旺']:
            line += '；'.join(DIGNITY[d] for d in body['庙旺'].split('、')) + '。'
        soft, hard = [], []
        for r in [r for r in out['相位'] if ruler in (r['甲'], r['乙'])][:3]:
            other = r['乙'] if r['甲'] == ruler else r['甲']
            line += f"{ruler}{r['相位']}{other}（{TOPIC[other]}）：{angle_text(r['相位'], signs[ruler], signs[other])}。"
            (soft if r['相位'] in ('拱', '六合') else hard if r['相位'] in ('刑', '对冲') else []).append(TOPIC[other])
        for name in house['宫内']:
            if name in TOPIC and name != ruler:
                line += f"宫内{name}把“{TOPIC[name]}”直接带进来。"
        lead = action + '的方式'
        if soft and hard:
            line += f"→ 有顺有别：“{'、'.join(soft)}”帮得上，“{'、'.join(hard)}”要花力气协调。"
        elif soft:
            line += f"→ 偏顺：以“{lead}”处理，“{'、'.join(soft)}”帮得上。"
        elif hard:
            line += f"→ 偏费力：主要卡在和“{'、'.join(hard)}”的协调上。"
        else:
            line += f"→ 看宫主本身：以“{lead}”处理，没有明显的顺逆相位。"
        lines.append(line)
    return lines + ['']


FLOW = {'用生体': ('事情生我', '外面给力，可以顺势接住', '得助'), '体生用': ('我生事情', '要我一直往里投，留意付出和回报', '付出'),
        '用克体': ('事情克我', '压力从事情那头来，硬顶会吃亏', '受压'), '体克用': ('我克事情', '能拿下，但要自己花力气', '费力可成'),
        '比和': ('两边同气', '阻力小，容易合上拍', '顺')}


def meihua(out, elements, ask=None):
    body = out['体']
    lines = ['## 为什么这样断', '',
             f"梅花把卦分两半：不动的一半是“我”（体卦{body}，{elements[body]}），动的一半是“事”（用卦{out['用']}，{elements[out['用']]}）。"
             '吉凶就是问两者的五行流向：谁在给，谁在拿。推到现实的部分是本项目的推断，未经验证。', '']
    strength = out.get('旺衰', {}).get(body)
    if strength:
        lines.append(f"- 先看“我”有没有力：体卦{body}当下{strength}。"
                     + ('力量足，扛得住压、接得住事。' if strength in ('旺', '相') else
                        '力量弱，同样的压力会更吃力。' if strength in ('衰', '囚', '休', '死') else '不算强也不算弱。'))
    path = []
    for step in out['生克']:
        key = step['关系']
        what, so, short = FLOW[key]
        force = f"；{step['卦']}当下{out['旺衰'][step['卦']]}" if '旺衰' in out else ''
        lines.append(f"- {step['位']}：{step['卦']}（{elements[step['卦']]}）对体是“{key}”，也就是{what}，所以{so}{force}。")
        path.append(short)
    lines.append(f"→ 按先后读：眼下{path[0]}，过程{'、'.join(dict.fromkeys(path[1:-1]))}，往后{path[-1]}。")
    special = [r for r in out.get('断语', []) if r['类'] == ask]
    if ask and special:
        lines.append(f'问的是“{ask}”，原书另有分类断语（见下面“断语”），和上面通则不一致时以分类断语为先；书里没有解释为什么不同。')
    return lines + ['']
