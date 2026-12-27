"""Offline paired binary review for synthetic exercises only. No persistence."""
import json
import sys
from input_guard import unique_pairs

FIELDS = ('甲组','乙组','基准')


def compare(rows):
    if not isinstance(rows,list) or not rows:
        raise ValueError()
    seen = set()
    stats = {k:dict(命中=0,未中=0,未判断=0,共同样本命中=0) for k in FIELDS}
    missing = paired = disagree = 0
    for row in rows:
        if not isinstance(row,dict) or set(row) != {'序号','结果',*FIELDS}:
            raise ValueError()
        key = row['序号']
        if type(key) is not int or key < 1 or key in seen:
            raise ValueError()
        seen.add(key)
        for k in (*FIELDS,'结果'):
            if row[k] is not None and type(row[k]) is not bool:
                raise ValueError()
        if row['基准'] is None:
            raise ValueError()
        if row['结果'] is None:
            missing += 1
            continue
        shared = all(row[k] is not None for k in FIELDS)
        if shared:
            paired += 1
            disagree += int(row['甲组'] != row['乙组'])
        for k in FIELDS:
            hit = row[k] == row['结果']
            category = '未判断' if row[k] is None else ('命中' if hit else '未中')
            stats[k][category] += 1
            if shared and hit:
                stats[k]['共同样本命中'] += 1
    return dict(清单状态='未核对登记表',总数=len(rows),缺失结果=missing,共同样本=paired,共同样本两组分歧=disagree,
                分组统计=stats,说明='只统计二元合成记录，不能证明效度。共同样本为零时不可比较。')


class Mismatch(ValueError):
    """Only fixed, non-identifying messages may be passed to the CLI."""


def registered(payload):
    if not isinstance(payload,dict) or set(payload) != {'登记','复盘'}:
        raise ValueError()
    plan, rows = payload['登记'], payload['复盘']
    if not isinstance(plan,list) or not plan:
        raise ValueError()
    expected = {}
    for item in plan:
        if not isinstance(item,dict) or set(item) != {'序号', *FIELDS}:
            raise ValueError()
        key = item['序号']
        if type(key) is not int or key < 1 or key in expected:
            raise ValueError()
        if type(item['基准']) is not bool or any(
                item[k] is not None and type(item[k]) is not bool for k in FIELDS):
            raise ValueError()
        expected[key] = tuple(item[k] for k in FIELDS)
    if rows == []:
        raise Mismatch('复盘为空，缺少全部登记记录。')
    stats = compare(rows)
    actual = {r['序号']:tuple(r[k] for k in FIELDS) for r in rows}
    missing = len(expected.keys()-actual.keys())
    extra = len(actual.keys()-expected.keys())
    changed = sum(actual[k] != expected[k] for k in actual.keys() & expected.keys())
    if missing or extra or changed:
        raise Mismatch(f'停止计分。缺行 {missing}，新增 {extra}，判断或基准变动 {changed}。')
    stats['清单状态'] = '与提供的登记表一致，未验证登记时间及结果真实性'
    return stats


if __name__ == '__main__':
    try:
        payload = json.load(sys.stdin,object_pairs_hook=unique_pairs)
        if sys.argv[1:] == ['--registered']:
            stats = registered(payload)
        elif len(sys.argv)==1:
            stats = compare(payload)
        else:
            raise ValueError()
        print(json.dumps(stats,ensure_ascii=False))
    except Mismatch as error:
        sys.exit(str(error))
    except (TypeError,ValueError,RecursionError):
        sys.exit('仅接收格式正确、序号唯一的合成二元记录。请核对登记模式及字段。')
