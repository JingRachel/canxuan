"""Expose each evidence channel even when there is no same-position match."""
from pattern_review import REVIEW
import strength_review


def extract(data):
    review=data['推演核对']
    usage=review['取用对读']
    roots=data['根助对照']
    strength=review['旺衰反查']
    return dict(取格线索=review['取格条件'],
                规则未覆盖=[v['月藏']+v['十神'] for v in usage['月令起点'] or [] if v['十神'] not in REVIEW],
                子平条目=usage['季节对读']['状态'],
                时令条件=[(x['前提'],x['日主五行状态']) for x in data['时令对照']['条件']],
                根位=roots['逐支依据'],印比明干=strength['印比明干'],克泄耗明干=strength['克泄耗明干'],
                旺衰反查=list(dict.fromkeys(t for v in strength['条件检查'] for t in v['反查'])),
                全局强弱=strength['全局强弱'])


def independent(r):
    lines=[]
    if not r['季节']:
        return ['缺月柱，暂不讨论月令和调候。']
    if r['取格线索']:
        paths=r['取格线索']
        path=next((p for p in paths if p['反查线索']),paths[0])
        lines.append(f"月藏{path['月藏']}（{path['十神']}），与季节条目未共用明干，单独核查。")
        for label in ('反查线索','相配线索'):
            if path[label]:
                lines.append(label+'有'+'、'.join(v['柱位']+'明'+v['干']+'（'+v['十神']+'）' for v in path[label])+'。')
        lines.append('另核'+path['另核']+'。')
    elif len(r['规则未覆盖'])<len(r['月藏']):
        lines.append('已覆盖的取格假设在已知明干中未见相配或反查线索。')
    else:
        lines.append('月藏均不在通用取格表内，另查建禄、月劫与阳刃位置。')
    for ref in r['季节依据'].values():
        lines.append(ref['定位']+'。'+ref['限制']+'。')
    return lines


def support(r):
    def seen(items):
        return '、'.join(items) or '已知柱未见'
    def stems(key):
        return seen(x['柱位']+x['天干']+'（'+x['十神']+'）' for x in r[key])
    notes=[]
    if r['规则未覆盖']:
        notes.append('尚无专门立格结论的月藏为'+'、'.join(r['规则未覆盖'])+'。禄劫刃另按月支核查。')
    if r['子平条目']=='未收录':
        notes.append('子平季节条目未收录，四时转引单列。')
    notes.extend(strength_review.explain(r['三项核查']))
    exact=seen(x['柱位']+x['地支']+'藏'+x['藏干'] for x in r['根位'] if x['同字'])
    broad=seen(x['柱位']+x['地支']+'藏'+x['藏干'] for x in r['根位'] if not x['同字'])
    notes.extend(['同字根位　'+exact+'。同五行异字　'+broad+'。',
                  '印比明干　'+stems('印比明干')+'。克泄耗明干　'+stems('克泄耗明干')+'。'])
    return notes
