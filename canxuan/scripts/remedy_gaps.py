"""Explain why a previously identified witness is absent, without inferring a veto."""


def catalogue(ctx):
    premises,groups,_,stems,month,raw,_,_=ctx
    return dict(日干=raw['日柱']['明干'],月支=month,明干={p:x['位置'][-1] for p,x in stems.items()},
                配合=[dict(月藏=p['月藏'],配合=p['配合'],配合位=p['配合位']) for p in premises],
                原组=[{k:g[k] for k in ('月藏','配合','配合位','救应','待查位','救应位','食神位')} for g in groups])


def diagnose(item,key):
    filt,mode,side,aligned,day,month,hidden,pattern,slots,rule,issue,rescue,food,letters,need,root=key
    cat=item.get('原盘索引')
    row=next((r for r in item['逐行'] if (r['筛法'],r['根法'])==(filt,mode)),None)
    if cat is None or row is None:
        return dict(差异=['缺少原行资料'],原行=None)
    diff=[]
    def add(condition,reason):
        if condition:
            diff.append(reason)
    add(day!=cat['日干'],'日干改变')
    add(month!=cat['月支'],'月支改变')
    changed={p:[a,cat['明干'].get(p)] for p,a in letters if a!=cat['明干'].get(p)}
    add(changed,'涉及明干换字')
    def paired(p):
        return p['月藏']==hidden and p['配合']==pattern and tuple(p['配合位'])==slots
    prem=any(paired(p) for p in cat['配合'])
    group=any(paired(p) and (p['救应'],p['待查位'],p['救应位'],p['食神位'])==(rule,issue,rescue,food)
              for p in cat['原组'])
    add(not prem,'原配合字位未齐')
    add(prem and not group,'原救应角色未齐')
    support=side=='扶助'
    positions=row['明干根位']
    own=positions[side]
    other=positions['抑泄耗' if support else '扶助']
    related=[p for p in slots if p in own]
    add(row['入选']!=support,'时令条件不同')
    add(bool(row['日主根位'])!=support,'日主根条件不同')
    add(not own,'原方向明干无根')
    add(other,'对方明干见根')
    add(tuple(related)!=aligned,'配合位同向集合改变')
    return dict(原行=row['原行'],差异=diff,换字=changed,时态=item['时态'],
                入选=row['入选'],现同向=row['同向'],日主根位=row['日主根位'],原方向明干根位=own,
                对方明干根位=other,现配合同向位=related,原配合仍见=prem,原组仍见=group)


def alternatives(key,available):
    """Compare the method separately from the witness. Never transfer admission."""
    modes=[]
    others=[]
    for k,g in available:
        if k[0]!=key[0] or k==key:
            continue
        ref=dict(根法=k[1],组号=g['组号'],条件号=g['条件号'],分路=g['分路'])
        if k[1]==key[1]:
            others.append(dict(ref,识别依据=g['识别依据'],同向位=list(k[3]),需身=k[-2]))
        elif k[2:-1]==key[2:-1]:
            expected='不限根位' if key[-1]=='不限根位' else ('同五行' if '同五行' in k[1] else '同字')
            if k[-1]==expected:
                modes.append(ref)
    return dict(换根法同路径=modes,同法其他组=others)


def gaps(records):
    if len(records)<2:
        return []
    from timed_remedy import signature,witnesses
    index={}
    available={}
    for seg,item in records:
        for x,t,g in witnesses(item):
            key=signature(x,t,g)
            index.setdefault(key,{})[seg,item['盘号']]=g
            available.setdefault((seg,item['盘号']),[]).append((key,g))
    result=[]
    for key,seen in index.items():
        if len(seen)==len(records):
            continue
        missing=[]
        for seg,item in records:
            if (seg,item['盘号']) not in seen:
                entry=diagnose(item,key)
                entry.update(alternatives(key,available.get((seg,item['盘号']),[])))
                if not entry['差异']:
                    entry['差异']=['条件分路不同']
                missing.append(dict(段号=seg,盘号=item['盘号'],**entry))
        first=next(iter(seen.values()))
        result.append(dict(筛法=key[0],根法=key[1],同向=key[2],同向位=list(key[3]),识别依据=first['识别依据'],
            需身=key[-2],原根法=key[-1],已联入=[dict(段号=n,盘号=i,组号=g['组号'],条件号=g['条件号'],
            分路=g['分路']) for (n,i),g in seen.items()],未联入=missing))
    return result


def describe(policy,rows):
    if not rows:
        return []
    def priority(row):
        segs=[r['段号'] for r in row['已联入']]
        return (any(min(segs)<r['段号']<max(segs) for r in row['未联入']),len(segs))
    row=max(rows,key=priority)
    a=row['识别依据']
    starts=row['已联入']
    lo,hi=min(r['段号'] for r in starts),max(r['段号'] for r in starts)
    miss=next((r for r in row['未联入'] if lo<r['段号']<hi),row['未联入'][0])
    note=''
    if miss['换根法同路径']:
        note='换用'+'、'.join(r['根法'] for r in miss['换根法同路径'])+'可找到同一路径，仍须另查阻因。'
    if miss['同法其他组']:
        note+='原根法另有其他组，不能补入此路径。'
    return [f"- {policy}，按{row['筛法']}／{row['根法']}，{a['配合']}与{a['救应']}在第{miss['段号']}段盘{miss['盘号']}未联入。"
            +'、'.join(miss['差异'])+'。这条路径在该盘没有对应行，不能据此判为受阻。'+note]
