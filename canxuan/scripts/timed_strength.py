"""Restrict the original evidence rows to one clock policy at a time."""
from strength_synthesis import SIDES
from depth_alignment import aligned
import timed_remedy
import remedy_gaps

BASE='四时'
BEFORE='四立前法'
SPRING='辰月十二日参照'


def project(view,earth):
    syn=view['旺衰对读']['判据核验']['三项合看']
    rows=syn['逐项']
    links=view['旺衰与格局取用']['逐条']
    ctx=timed_remedy.context(view)
    chosen=[]
    for n,x in enumerate(rows,1):
        if (x['时令']!='按四时')!=earth:
            continue
        m=x['根法']
        roots=syn['根位对照'][m]
        side=aligned(roots,x['入选'])
        matches=[]
        omitted=[]
        if side:
            for path in links:
                sites=path['根位复核'][m]
                related=[q for q in path['配合位'] if q in roots['明干根位'][side]]
                if not related:
                    premise=ctx[0][path['前提号']-1]
                    if premise['同组编号'] or premise['所需根']:
                        omitted.append(dict(前提号=path['前提号'],月藏=path['月藏'],配合位=path['配合位'],
                            原组号=premise['同组编号'],所需根=premise['所需根'],缺根位=sites['缺根位'],
                            阻因='本行筛根后未见所需根' if premise['所需根'] and sites['缺根位'] else '配合位未入本行同向'))
                    continue
                matches.append(dict(救应复核=timed_remedy.trace(ctx,path,m,sites),前提号=path['前提号'],月藏=path['月藏'],同向位=related,
                    改向位=[q for q in related if q in path['改向位']],
                    调候位=[q for q in related if q in path['调候同位']],
                    缺根位=sites['缺根位'],可分支=bool(sites['异支配对']),
                    月支外可分支=bool(sites['避开月支'])))
        chosen.append(dict(日主根位=roots['日主'],明干根位=roots['明干根位'],原行=n,筛法=x['筛法'],根法=m,入选=x['入选'],同向=side,
                         对读=x['对读'],配合追溯=matches,未联入=omitted))
    return dict(原盘索引=remedy_gaps.catalogue(ctx),采用土段=earth,时态=rows[chosen[0]['原行']-1]['时态'],逐行=chosen)


def compare(base,other):
    diff=[]
    for a,b in zip(base['逐行'],other['逐行']):
        assert (a['筛法'],a['根法'])==(b['筛法'],b['根法'])
        if a['入选']!=b['入选']:
            diff.append(dict(四时行=a['原行'],本法行=b['原行'],对读改变=a['对读']!=b['对读'],
                             原同向=a['同向'],新同向=b['同向']))
    return diff


def intersection(records):
    out={}
    for side in SIDES:
        groups={}
        covered=[]
        for seg,entry in records:
            key=[seg,entry['盘号']]
            found=False
            for x in entry['逐行']:
                if x['同向']==side:
                    found=True
                    groups.setdefault((x['筛法'],x['根法']),[]).append(key)
            if found:
                covered.append(key)
        common=[dict(筛法=f,根法=m) for (f,m),items in groups.items() if len(items)==len(records)]
        out[side]=dict(已见段盘=covered,共同方法=common,
                       各自均见=bool(records) and len(covered)==len(records),
                       须换方法=bool(records) and len(covered)==len(records) and not common)
    return out


def overlap(r,timing):
    if not timing:
        return []
    parts=[]
    for i,t in enumerate(timing['区间'],1):
        if t['状态']=='交节待核':
            continue
        lo=max(r['起UTC'],t['起UTC'])
        hi=min(r['止不含UTC'],t['止不含UTC'])
        ids=sorted(set(r['盘号'])&set(t['盘号']))
        if lo<hi and ids:
            parts.append(dict(分日段号=i,盘号=ids,起UTC=lo,止不含UTC=hi,
                实足日=t['实足日']['标记'],节月等比=t['节月等比']['标记']))
    return parts


def clock_check(segment,entries):
    results=[]
    by_id={x['盘号']:x for x in entries}
    for i,clock in enumerate(segment['钟面条件'],1):
        mapping=clock['盘号']
        ids=sorted(set(mapping.values()))
        pending=clock.get('太阳时待核',[])
        records=[(segment['段号'],by_id[j]) for j in ids]
        results.append(dict(条件号=i,日界=clock['日界'],钟面盘号=mapping,待核=pending,
                            同向交集=None if pending else intersection(records),
                            救应交集=None if pending else timed_remedy.summarize(records)))
    return results


def attach(info,views,timing=None):
    cache={}
    pending=[]
    buckets={k:[] for k in (BASE,BEFORE,SPRING)}
    for n,r in enumerate(info['分段'],1):
        r['段号']=n
        r['时令复核']={}
        r['分日交集']=overlap(r,timing)
        if r['状态']=='交节待核':
            pending.append(n)
            continue
        choices={BASE:False,BEFORE:r.get('四立前法进入土段',False)}
        if r.get('辰月已满十二日') is not None:
            choices[SPRING]=r['辰月已满十二日']
        for policy,earth in choices.items():
            entries=[]
            for i in r['盘号']:
                if (i,earth) not in cache:
                    cache[i,earth]=project(views[i-1],earth)
                item=dict(盘号=i,**cache[i,earth])
                item['相对四时']=compare(cache[i,False],item)
                entries.append(item)
                buckets[policy].append((n,item))
            records=[(n,t) for t in entries]
            r['时令复核'][policy]=dict(逐盘=entries,逐钟面条件=clock_check(r,entries),
                同向交集=intersection(records),救应交集=timed_remedy.summarize(records))
    clock_pending=[r['段号'] for r in info['分段'] if any(x.get('太阳时待核') for x in r['钟面条件'])]
    summary={}
    for policy,records in buckets.items():
        if not records:
            continue
        covered={n for n,_ in records}
        complete=len(covered)==len(info['分段']) and not clock_pending
        check=intersection(records)
        reactions=timed_remedy.summarize(records)
        gaps=remedy_gaps.gaps(records)
        summary[policy]=dict(已核未联入组=gaps,全段未联入组=gaps if complete else None,各段救应=reactions,全段救应=reactions if complete else None,适用段号=sorted(covered),段盘数=len(records),已核段交集=check,
                             全段交集=check if complete else None)
    info.update(按法汇总=summary,钟面待核段号=clock_pending,待核段号=pending,全局强弱=None,定格=None,取用=None)


def describe(info,short=False):
    if not info:
        return []
    if not info.get('按法汇总'):
        return ['- 交节待核，暂不筛选时令方法。'] if info.get('待核段号') else []
    lines=[]
    for policy,t in info['按法汇总'].items():
        scope='全部有效时段' if t['全段交集'] is not None else '仅比较所列候选'
        labels=[]
        for side,x in t['已核段交集'].items():
            if x['共同方法']:
                first=x['共同方法'][0]
                labels.append(side+'共同方法示例为'+first['筛法']+'／'+first['根法'])
            elif x['须换方法']:
                labels.append(side+'需更换筛法或根法')
            elif x['已见段盘']:
                labels.append(side+'只在部分时段或候选中出现')
        lines.append('- '+policy+'（'+scope+'）　'+('，'.join(labels) or '未见三项同向')+'。')
    if info['待核段号']:
        lines.append('- 另有交节待核时段，不能把已核结果推广到全部时段。')
    if info['钟面待核段号']:
        lines.append('- 太阳时临界条件仍待核，汇总仅比较已列候选。')
    if not short:
        for policy,record in info['按法汇总'].items():
            lines+=remedy_gaps.describe(policy,record['全段未联入组'])
        lines+=timed_remedy.describe(info)
        lines.append('- 每个时段按当时可用的时令行复核。同向只指时令、日主根与明干的组合，未判强弱或取用。')
    return lines
