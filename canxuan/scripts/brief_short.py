"""Reader-facing projection of already computed candidates, without raw input history."""
import timed_strength
import month_origins
import compatibility
import pattern_premises
import source_premises
from pattern_conditions import render as case_lines
from peer_month import render as peer_lines
from rescue_review import render as remedy_lines
from ten_gods import POSITIONS
import remedy_conditions, sequence_review, strength_findings, root_interactions, control_paths


def render(out):
    rows=out['候选']
    if not rows:
        return '# 四柱速读\n\n指定时段不存在，无法排盘。'
    fixed='、'.join(k+v for k,v in out['共同柱位'].items())
    lines=['# 四柱速读','',f"有 {len(rows)} 种组合。"+('共同柱位为'+fixed+'。' if fixed else '没有共同柱位。')]
    if out['变化柱位']:
        lines.append('、'.join(out['变化柱位'])+'随条件改变，不能跨盘拼接。')
    lines+=['']+['- '+s for s in out['待核']]
    lines+=timed_strength.describe(out.get('土旺分界'),short=True)
    if out['时制联表']:
        lines.append('- 仅同一钟面对照行内的条件能配套使用，边界和经度范围见完整报告。')
    for i,row in enumerate(rows,1):
        s=row['三项核查']
        cols=' '.join(row['四柱'].get(p,'—') for p in POSITIONS)
        lines+=['',f"## 盘 {i}　{cols}",'',row['条件']+'。日主'+row['日主']+'。']
        lines+=strength_findings.describe(s['旺衰对读']['判据核验'],short=True)
        lines+=root_interactions.describe(s['根位刑冲'],True)
        lines+=source_premises.describe(s["印杀分章"],True)
        lines+=pattern_premises.describe(s["格局前提"],True)
        lines+=compatibility.describe(s["相容复核"],True)
        lines+=month_origins.describe(s["月令起点复核"],True)
        lines+=remedy_conditions.describe(s["救应前提"],True)
        lines+=sequence_review.describe(s['先后复核'],True)
        lines+=control_paths.describe(s['明干制化'],True)
        if not row['月藏']:
            lines.append('缺月柱，不能核对月令。')
            continue
        lines.append('月藏为'+'、'.join(row['月藏'])+'。')
        peer=peer_lines(s['禄劫刃'])
        if peer:
            lines.append(peer[0])
        paths=case_lines(s['格局条件'])
        if paths:
            lines.append(paths[0])
        remedy=remedy_lines(s['救应对读'])
        if remedy:
            lines.append(remedy[0])
        if not (peer or paths or remedy):
            lines.append('同字根位'+s['核查项']['同字根']+'，印比透出'+s['核查项']['印比透出']+'。')
    if out['土旺分界']:
        status='、'.join(dict.fromkeys(x['状态'] for x in out['土旺分界']['分段']))
        lines.append('土旺分界'+status+'，逐盘时态见详细报告。')
    if out['补时旺衰']:
        varied=out['补时旺衰']['变化']
        focus=[k for k in ('月藏透出字集','救应明干位置','伤官见官分支','日干参与五合','根位遇六冲','同字根') if k in varied]
        table=out['补时交集']
        lines+=['','所查补时为'+'、'.join(x['时柱'] for x in table['补时表'])+'。不据此反推出生时间。']
        if focus:
            lines.append('补时可能改变'+'、'.join(focus)+'。')
        if table['所列补时均未透']:
            lines.append('所列补时均未透出月藏'+'、'.join(table['所列补时均未透'])+'。')
    if out['运年对读']:
        cycles=out['运年对读']
        states=list(dict.fromkeys(m['状态'] for t in cycles['试算'] for m in t['算法对照']))
        lines+=['','## 运年范围','',cycles['流年']+'流年。'+('首末示例' if cycles['时段采样'] else '试算')+'状态为'+'、'.join(states)+'。']
        if any(t['归属差异'] for t in cycles['试算']):
            lines.append('公历加法出现归属分歧，分别核查。')
        if cycles['时段采样']:
            lines.append('各出生秒所对应的步次和交运范围见完整报告。')
    if out['流月流日']:
        v=out['流月流日']
        lines.append('流月流日'+v['状态']+'。')
        if v.get('节月'):
            lines.append(v['节月']['起节']+'起为'+v['节月']['流月']+'月。')
        if '出生分段' in v:
            lines.append('有 '+str(len(v['出生分段']))+' 段出生条件，顺逆、算法和回拨分别保留。详见完整对照。')
            for x in v['分段']:
                label=x['目标日界']+x['日']['干支']+'日' if x['日'] else '仅查流月'
                lines.append(f"- 盘 {x['盘号']} 第{x['步次']}步{x['大运']}，{label}。")
        seen=set()
        for r in ([] if '出生分段' in v else v['分段']):
            key=(r['方向'],r['算法'],r['步次'],r['目标日界'])
            if key not in seen:
                seen.add(key)
                label=r['目标日界']+r['日']['干支']+'日' if r['日'] else '仅查流月'
                lines.append(f"- {r['方向']}排，{r['算法']}，第{r['步次']}步{r['大运']}，{label}。")
    lines+=['','仅选取部分核查条件，未裁定旺衰、格局成败或喜用。']
    return '\n'.join(lines)
