"""Local synthetic exercises. Fixed event definitions, no identities or free text."""
from datetime import datetime, timedelta
import json
import sys
from input_guard import unique_pairs
from outcome_audit import audit, render
from review import registered, Mismatch, FIELDS

METRICS = {'面试邀请':'不同岗位的正式面试邀请数',
           '约定沟通':'双方自愿如约完成的沟通次数',
           '闭卷练习':'首次闭卷练习答对的题数'}
PLAN = {'序号','指标','登记UTC','开始UTC','截止UTC','阈值','上期计数','甲组','乙组'}
OBS = {'序号','核对UTC','实测计数','提前看过','据此改变行为'}
NOTE = '仅供合成练习。基准沿用上期是否达标。无法验证登记时间、记录真实性或两组独立性。'


def stamp(value):
    if type(value) is not str:
        raise ValueError()
    dt=datetime.strptime(value,'%Y-%m-%dT%H:%MZ')
    if dt.isoformat(timespec='minutes')+'Z'!=value:
        raise ValueError()
    return dt


def keyed(rows,fields):
    if not isinstance(rows,list) or not rows:
        raise ValueError()
    out={}
    for row in rows:
        if type(row) is not dict or set(row)!=fields:
            raise ValueError()
        idx=row['序号']
        if type(idx) is not int or idx<1 or idx in out:
            raise ValueError()
        out[idx]=row
    return out


def count(x,minimum=0):
    if type(x) is not int or x<minimum:
        raise ValueError()
    return x


def binary(x):
    if x is not None and type(x) is not bool:
        raise ValueError()
    return x


def prepare(plan):
    items=keyed(plan,PLAN)
    frozen=[]
    for i,p in items.items():
        if p['指标'] not in METRICS or not stamp(p['登记UTC'])<stamp(p['开始UTC'])<stamp(p['截止UTC']):
            raise ValueError()
        baseline=count(p['上期计数'])>=count(p['阈值'],1)
        if p['指标']=='闭卷练习' and max(p['阈值'],p['上期计数'])>10:
            raise ValueError()
        frozen.append(dict(序号=i,甲组=binary(p['甲组']),乙组=binary(p['乙组']),基准=baseline))
    return items,frozen


def run(data):
    if type(data) is not dict or set(data) not in ({'登记'},{'登记','复盘'}):
        raise ValueError()
    plan,frozen=prepare(data['登记'])
    if '复盘' not in data:
        return dict(阶段='登记检查',登记=data['登记'],比较清单=frozen,说明=NOTE)
    obs=keyed(data['复盘'],OBS)
    if plan.keys()!=obs.keys():
        raise Mismatch('停止计分。登记和复盘编号不一致，缺失结果需原行保留。')
    rows=[]
    detail=[]
    for prediction in frozen:
        i=prediction['序号']
        p,o=plan[i],obs[i]
        if stamp(o['核对UTC'])<stamp(p['截止UTC']):
            raise Mismatch('停止计分。核对时间早于观察截止。')
        seen,changed=binary(o['提前看过']),binary(o['据此改变行为'])
        if changed and seen is not True:
            raise ValueError()
        value=o['实测计数']
        result=None if value is None else count(value)>=p['阈值']
        if p['指标']=='闭卷练习' and value is not None and value>10:
            raise ValueError()
        rows.append(dict(prediction,结果=result))
        def label(x):
            if result is None:
                return '结果缺失'
            if x is None:
                return '未判断'
            return '命中' if x==result else '未中'
        minutes=(stamp(p['截止UTC'])-stamp(p['开始UTC']))//timedelta(minutes=1)
        detail.append(dict(序号=i,观察分钟=minutes,指标=p['指标'],阈值=p['阈值'],实测计数=value,结果=result,
                           判定={k:label(prediction[k]) for k in FIELDS},
                           提前看过=seen,据此改变行为=changed))
    strata={}
    for item,pred,actual in zip(detail,frozen,rows):
        key=(item['指标'],item['阈值'],item['观察分钟'])
        subset,observed=strata.setdefault(key,([],[]))
        subset.append(pred)
        observed.append(actual)
    groups={}
    for (metric,target,minutes),(subset,observed) in strata.items():
        label=metric
        if sum(key[0]==metric for key in strata)>1:
            label+=f'（至少 {target}，{minutes} 分钟）'
        groups[label]=registered(dict(登记=subset,复盘=observed))
    result=dict(阶段='复盘',逐项=detail,按指标=groups,说明=NOTE)
    result['分层核对']=audit(result,plan)
    return result


def report(data):
    if data['阶段']!='复盘':
        raise ValueError()
    lines=['# 现实问题复盘练习','',NOTE,'',
           '|序号|指标|目标下限|实测|甲组|乙组|基准|提前看过|据此改变行为|',
           '|---|---|---|---|---|---|---|---|---|']
    flag={None:'未知',True:'是',False:'否'}
    for row in data['逐项']:
        value=row['实测计数']
        fields=[row['序号'],METRICS[row['指标']],row['阈值'],'缺失' if value is None else value,
                *(row['判定'][k] for k in FIELDS),flag[row['提前看过']],flag[row['据此改变行为']]]
        lines.append('|'+'|'.join(map(str,fields))+'|')
    lines+=['','## 分项核对','']
    for metric,group in data['按指标'].items():
        total=group['共同样本']
        line=f"- {metric}　共 {group['总数']} 条，缺失 {group['缺失结果']} 条，可共同比较 {total} 条。"
        if total:
            line+='共同样本中，'+'、'.join(f"{k}命中 {group['分组统计'][k]['共同样本命中']} 条" for k in FIELDS)+'。'
        else:
            line+='无法比较。'
        lines.append(line)
    return '\n'.join(lines+['',render(data['分层核对'])])


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        data=run(json.load(sys.stdin,object_pairs_hook=unique_pairs))
        print(report(data) if sys.argv[1:] else json.dumps(data,ensure_ascii=False))
    except Mismatch as error:
        sys.exit(str(error))
    except (ValueError,TypeError,OverflowError,RecursionError):
        sys.exit('请核对合成登记、观察时间、计数和复盘字段。报告模式需要复盘记录。')
