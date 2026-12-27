"""Offline conditional scenarios. Keep time, zone and longitude bound together."""
import json
import sys
from datetime import datetime,timedelta
from calendar_core import TimeInputError
from input_guard import unique_pairs
from joint_window import joint
from solar_pillars import limits
from time_window import window

FIELDS = {'id','start','end','zone'}


def split_longitudes(value,wrap):
    if type(wrap) is not bool:
        raise TimeInputError('cross_180 必须为布尔值。')
    if not wrap:
        return [limits(value)]
    if not isinstance(value,list) or len(value)!=2:
        raise TimeInputError('跨 180° 需明确输入两个端点。')
    a,b = value
    limits(a)
    limits(b)
    if not 0 < a <= 180 or not -180 <= b < 0:
        raise TimeInputError('跨 180° 时按东经正值、西经负值的顺序输入。')
    return [(a,180),(-180,b)]


def coverage(rows):
    spans = []
    for row in rows:
        if 'fold' in row:
            offset = timedelta(seconds=row['UTC偏移秒'])
            spans.append(tuple(datetime.fromisoformat(row[k])-offset for k in ('起','止不含')))
    merged = []
    for start,end in sorted(spans):
        if merged and start<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],end))
        else:
            merged.append((start,end))
    return merged


def intersect(left,right):
    return [(max(a,c),min(b,d)) for a,b in left for c,d in right if max(a,c)<min(b,d)]


def serialize(spans):
    return [dict(起=a.isoformat()+'Z',止不含=b.isoformat()+'Z') for a,b in spans]


def analyze(scenarios,mode):
    if mode not in ('alternatives','check_utc','charts') or not isinstance(scenarios,list) or not scenarios:
        raise TimeInputError('需非空 scenarios 列表，mode 选 alternatives、charts 或 check_utc。')
    seen=set()
    items=[]
    required=FIELDS|{'longitude_east'} if mode=='alternatives' else FIELDS
    allowed=FIELDS|{'fold'}
    if mode!='check_utc':
        allowed |= {'longitude_east','cross_180'}
    for s in scenarios:
        if not isinstance(s,dict) or not required<=set(s)<=allowed:
            raise ValueError()
        idx=s['id']
        if type(idx) is not int or idx<=0 or idx in seen:
            raise TimeInputError('每条情境应有唯一正整数编号。')
        seen.add(idx)
        if 'cross_180' in s and 'longitude_east' not in s:
            raise ValueError()
        parts=split_longitudes(s['longitude_east'],s.get('cross_180',False)) if 'longitude_east' in s else []
        options={'fold':s['fold']} if 'fold' in s else {}
        items.append((idx,(s['start'],s['end'],s['zone']),parts,options))
    if mode=='charts':
        from chart_groups import compare_groups
        return compare_groups(items)
    if mode=='check_utc' and len(items)<2:
        raise TimeInputError('核对共同 UTC 瞬间至少需要两条记录。')
    results=[]
    common=None
    invalid=[]
    for idx,args,parts,options in items:
        if mode=='check_utc':
            data=window(*args,**options)
            spans=coverage(data['区间'])
            common=spans if common is None else intersect(common,spans)
            entry=dict(编号=idx,有效UTC=serialize(spans))
        else:
            branches=[]
            for i,part in enumerate(parts,1):
                data=joint(*args,list(part),**options)
                branches.append(dict(分段=i,经度范围=list(part),结果=data))
            spans=coverage(data['区间'])
            entry=dict(编号=idx,经度分段=branches)
        if options:
            entry['选定fold']=options['fold']
        if not spans:
            invalid.append(idx)
        entry.update({k:data[k] for k in ('不存在秒数','单一秒数','重复秒数')})
        results.append(entry)
    result=dict(模式=mode,情境=results,无有效时刻编号=invalid)
    if mode=='check_utc':
        status='含无效时段，不能确认' if invalid else ('存在共同瞬间' if common else '无共同瞬间')
        result.update(状态=status,共同UTC=serialize(common),
                      说明='只检查时间是否相容，不证明地点或记录相同，不输出合并命盘。')
    else:
        result.update(说明='各情境为备选，不能互相拼接、投票或依据数量估算概率。分段共用同一时区。')
    return result


def report(result):
    if result['模式']=='charts':
        from chart_groups import render
        return render(result)
    lines=['# 合成情境复核','',result['说明'],'']
    if result['模式']=='check_utc':
        lines.extend(['**'+result['状态']+'**',''])
        for span in result['共同UTC']:
            lines.append(f"- {span['起']} 至 {span['止不含']}（不含终点）")
    for entry in result['情境']:
        lines.extend(['',f"## 情境 {entry['编号']}",'',
                      f"当地钟表时间中，{entry['单一秒数']} 秒只出现一次，{entry['重复秒数']} 秒重复，{entry['不存在秒数']} 秒不存在。"])
        if '选定fold' in entry:
            lines.append(f"重复钟点仅取 fold={entry['选定fold']}。")
        if entry['编号'] in result['无有效时刻编号']:
            lines.append('没有有效时刻，请核对原始记录。')
            continue
        if '有效UTC' in entry:
            lines.append('')
            for span in entry['有效UTC']:
                lines.append(f"- UTC {span['起']} 至 {span['止不含']}（不含终点）")
        for part in entry.get('经度分段',[]):
            summary=part['结果']['摘要']
            lines.extend(['',f"### 经度分段 {part['分段']}",''])
            for field in ('范围内单值','范围内多值'):
                entries=summary[field]
                if entries:
                    lines.extend([f'**{field}**',''])
                    for k,v in entries.items():
                        lines.append('- '+k+'　'+('、'.join(v) if isinstance(v,list) else v))
                    lines.append('')
            if summary['需核对的边界']:
                lines.append('需要复核的边界包括'+'、'.join(summary['需核对的边界'])+'。')
            pairs=set()
            for segment in part['结果']['区间']:
                for row in segment.get('同一时刻同一经度候选',[]):
                    pairs.add(tuple(row[k]['钟面日期'] for k in ('平太阳时','真太阳时')))
            if len(pairs)>1 or any(a!=b for a,b in pairs):
                lines.extend(['','|平太阳时日期|真太阳时日期|','|---|---|'])
                lines.extend(f'|{a}|{b}|' for a,b in sorted(pairs))
            lines.extend(['','单值不排除临界误差。各列仅作概括，具体配对以本段 JSON 记录为准。'])
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=analyze(**json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,OverflowError,RecursionError,OSError):
        sys.exit('请核对情境编号、时区、起止时刻、经度和字段。每段不超过一天。')
