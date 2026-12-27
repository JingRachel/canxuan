"""Unsigned geocentric ecliptic longitude separation. No default orbs."""
from decimal import Decimal
from itertools import combinations
import json
import sys
from input_guard import unique_pairs
from calendar_core import TimeInputError, instant
from planets import BODIES,at_utc

ANGLES={0:'合相',60:'六合相',90:'刑相',120:'拱相',180:'对冲相'}
NAMES=['太阳',*BODIES.values()]
MODEL_MARGIN=Decimal('0.04')


def number(x,limit,closed=True):
    if type(x) not in (float,int,Decimal):
        raise ValueError()
    value=Decimal(str(x))
    if not value.is_finite() or not 0<=value<=limit or (not closed and value==limit):
        raise ValueError()
    if value.as_tuple().exponent < -9:
        raise ValueError()
    return value


def orb_state(deviation,orb,margin):
    if orb is None:
        return '未设容许度'
    if abs(deviation-orb)<=margin:
        return '临界待核'
    return '范围内' if deviation<orb else '范围外'


def geometry(x,y,orbs,margin=Decimal(0)):
    diff=abs(number(x,360,False)-number(y,360,False))
    arc=min(diff,360-diff)
    checks=[]
    for angle,label in ANGLES.items():
        deviation=abs(arc-angle)
        orb=orbs.get(str(angle))
        state=orb_state(deviation,orb,margin)
        checks.append(dict(相位=label,目标度=angle,偏差度=float(deviation),
                           容许度=None if orb is None else float(orb),状态=state))
    return dict(短弧度=float(arc),核对=checks)


def calculate(data):
    if not isinstance(data,dict) or not set(data)<={'longitudes','time','orbs','include_sun'}:
        raise ValueError()
    if ('longitudes' in data)==('time' in data):
        raise ValueError()
    raw=data.get('orbs',{})
    if not isinstance(raw,dict) or not set(raw)<={str(a) for a in ANGLES}:
        raise ValueError()
    orbs={k:number(v,180) for k,v in raw.items()}
    if 'time' in data:
        args=data['time']
        if not isinstance(args,dict) or not {'local','zone'}<=set(args)<={'local','zone','fold'}:
            raise ValueError()
        sun=data.get('include_sun',False)
        values={k:v['黄经'] for k,v in at_utc(instant(**args),sun)['天体'].items()}
        margin=MODEL_MARGIN
        source='十天体试算，含太阳' if sun else '九天体试算，不含太阳'
    else:
        if 'include_sun' in data:
            raise ValueError()
        values=data['longitudes']
        if not isinstance(values,dict) or len(values)<2 or not set(values)<=set(NAMES):
            raise ValueError()
        margin=Decimal(0)
        source='给定黄经，未估计输入误差'
    rows=[]
    for a,b in combinations([k for k in NAMES if k in values],2):
        rows.append(dict(天体=[a,b],**geometry(values[a],values[b],orbs,margin)))
    return dict(来源=source,容许度保护带度=float(margin),配对=rows,
                说明='仅计算黄经短弧，容许度边界待核。多项符合则并列。未判入相、出相或现实影响。')


def report(result):
    lines=['# 合成相位对照','',result['来源']+'。'+result['说明'],'',
           '|天体对|短弧|最近目标与偏差|范围内|临界待核|','|---|---|---|---|---|']
    for row in result['配对']:
        checks=row['核对']
        minimum=min(c['偏差度'] for c in checks)
        closest='、'.join(f"{c['相位']}（差 {minimum}°）" for c in checks if c['偏差度']==minimum)
        def labels(state):
            return '、'.join(c['相位'] for c in checks if c['状态']==state) or '—'
        lines.append(f"|{'与'.join(row['天体'])}|{row['短弧度']}°|{closest}|{labels('范围内')}|{labels('临界待核')}|")
    orbs='、'.join(f"{c['相位']} {c['容许度']}°" for c in result['配对'][0]['核对'] if c['容许度'] is not None)
    lines.extend(['','已给容许度　'+(orbs or '无')+'。未设置的项目不判定，最近目标不代表成立。',
                  f"容许度边界保护带为 {result['容许度保护带度']}°。"])
    return '\n'.join(lines)


if __name__=='__main__':
    try:
        if sys.argv[1:] not in ([],['--report']):
            raise ValueError()
        result=calculate(json.load(sys.stdin,object_pairs_hook=unique_pairs,parse_float=Decimal))
        print(report(result) if sys.argv[1:] else json.dumps(result,ensure_ascii=False))
    except ImportError:
        sys.exit('时刻试算需已有 astronomy-engine 2.1.19。仍可复核已知黄经。安装：在技能目录运行 python3 -m pip install -r requirements.txt')
    except TimeInputError as error:
        sys.exit(str(error))
    except (TypeError,ValueError,KeyError,RecursionError,OSError,OverflowError):
        sys.exit('请提供同一时刻的一组黄经或单个时间对象，核对天体名、角度范围及容许度。')
