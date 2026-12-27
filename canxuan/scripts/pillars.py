"""HKO tables 4–5. Inputs must already be resolved by the caller."""
STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'


def _index(value, chars):
    if not isinstance(value, str) or len(value) != 1 or value not in chars:
        raise ValueError('请提供已确定的单个天干或地支')
    return chars.index(value)


def month_pillar(year_stem, month_branch):
    start = 2 * (_index(year_stem, STEMS) % 5 + 1)
    offset = (_index(month_branch, BRANCHES) - 2) % 12
    return STEMS[(start + offset) % 10] + month_branch


def hour_pillar(day_stem, hour_branch):
    start = 2 * (_index(day_stem, STEMS) % 5)
    return STEMS[(start + _index(hour_branch, BRANCHES)) % 10] + hour_branch


def lookup(data):
    """Resolve only requested, complete pairs. Never infer missing stems."""
    rules = [('月柱','年干','月支',month_pillar), ('时柱','日干','时支',hour_pillar)]
    if not isinstance(data,dict) or not data or set(data)-{'年干','月支','日干','时支'}:
        raise ValueError('仅接受年干、月支、日干、时支')
    result = {}
    for label,stem,branch,compute in rules:
        if stem in data or branch in data:
            if stem in data:
                _index(data[stem], STEMS)
            if branch in data:
                _index(data[branch], BRANCHES)
            if stem in data and branch in data:
                result[label] = compute(data[stem],data[branch])
            else:
                result[label] = '待核，缺少' + (branch if stem in data else stem)
    return result


if __name__ == '__main__':
    from input_guard import unique_pairs
    import json
    import sys
    try:
        data = json.load(sys.stdin, object_pairs_hook=unique_pairs)
        print(json.dumps(lookup(data),ensure_ascii=False))
    except (ValueError,TypeError,RecursionError):
        sys.exit('输入无效，请检查字段、重复键及干支。')
