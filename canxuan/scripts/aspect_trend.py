"""Conditional trend of one specified aspect. No automatic orb or exact-event prediction."""
from datetime import timedelta
from decimal import Decimal
import json
import sys
from aspects import ANGLES,NAMES,MODEL_MARGIN,geometry,number
from calendar_core import TimeInputError,instant
from input_guard import unique_pairs
from planets import at_utc

OFFSETS=(-3,-1,0,1,3)


def evaluate(samples, target, orb=None):
    if len(samples)!=len(OFFSETS) or type(target) is not int or target not in ANGLES:
        raise ValueError()
    orbs={} if orb is None else {str(target):number(orb,180)}
    records=[]
    errors=[]
    for h,(a,b) in zip(OFFSETS,samples):
        result=geometry(a,b,orbs,MODEL_MARGIN)
        test=next(item for item in result['核对'] if item['目标度']==target)
        residual=Decimal(str(result['短弧度']))-target
        errors.append(residual)
        records.append(dict(相对小时=h,短弧度=result['短弧度'],偏差度=test['偏差度']))
    diffs=[abs(b)-abs(a) for a,b in zip(errors,errors[1:])]
    reason=[]
    if min(map(abs,errors))<=MODEL_MARGIN:
        reason.append('采样点接近精确相位')
    if min(errors)<0<max(errors):
        reason.append('短弧跨过目标角')
    # The unsigned arc folds at 0 and 180, so also track orientation.
    oriented=[(Decimal(str(b))-Decimal(str(a))+360)%360 for a,b in samples]
    if any(min(x,abs(180-x),360-x)<=MODEL_MARGIN for x in oriented):
        reason.append('采样点接近短弧折返点')
    if any(abs(x-y)>180 or min(x,y)<180<max(x,y) for x,y in zip(oriented,oriented[1:])):
        reason.append('相对黄经跨过合相或对冲分界')
    if any(abs(d)<=2*MODEL_MARGIN for d in diffs):
        reason.append('相邻偏差变化未超出试验保护带')
    if min(diffs)<0<max(diffs):
        reason.append('偏差方向发生变化')
    direction='待核' if reason else ('靠近目标角' if max(diffs)<0 else '远离目标角')
    center=geometry(*samples[2],orbs,MODEL_MARGIN)
    state=next(x['状态'] for x in center['核对'] if x['目标度']==target)
    label=None
    if state=='范围内' and not reason:
        label='入相趋势' if direction=='靠近目标角' else '出相趋势'
    return dict(目标度=target,相位=ANGLES[target],容许度=None if orb is None else float(orb),
                中心时刻状态=state,几何方向=direction,条件判定=label,待核原因=reason,采样=records,
                说明='固定目标，UTC 前后各三小时的离散样本。空值不判入相出相，不能保证随后成相或给出精确时刻。')


def trend(time,bodies,target,orb=None):
    if (not isinstance(time,dict) or not {'local','zone'}<=set(time)<={'local','zone','fold'}
        or not isinstance(bodies,list) or len(bodies)!=2 or bodies[0]==bodies[1]
        or any(b not in NAMES for b in bodies) or type(target) is not int or target not in ANGLES):
        raise ValueError()
    center=instant(**time)
    samples=[]
    for offset in OFFSETS:
        values=at_utc(center+timedelta(hours=offset),True)['天体']
        samples.append([values[k]['黄经'] for k in bodies])
    return dict(天体=bodies,中心UTC=center.isoformat(),**evaluate(samples,target,orb))


if __name__=='__main__':
    try:
        print(json.dumps(trend(**json.load(sys.stdin,object_pairs_hook=unique_pairs,parse_float=Decimal)),ensure_ascii=False))
    except ImportError:
        sys.exit('时序试算需已有 astronomy-engine 2.1.19。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,OverflowError,RecursionError,OSError):
        sys.exit('请核对 time、两个不同天体 bodies、整数目标角 target 和可选容许度 orb。')
