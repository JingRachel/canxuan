"""Locate visible/hidden correspondences without assigning strength or root weights."""


def locate(rows,day_stem):
    exact,related=[],[]
    for owner,source in rows.items():
        visible=source['明干']
        for house,record in rows.items():
            for hidden in record['藏干']:
                if hidden['五行']!=visible['五行']:
                    continue
                match=dict(明干位置=owner,明干=visible['天干'],藏干位置=house,地支=record['地支'],
                           藏干=hidden['天干'],五行=hidden['五行'])
                if visible['天干']==hidden['天干']:
                    exact.append(match)
                else:
                    related.append(match)
    month=None
    if '月柱' in rows:
        r=rows['月柱']
        month=dict(月支=r['地支'],月支表层五行=r['地支五行'],月支所藏=[],分日司令=None,司令说明="未选分日规则，不能从藏干顺序推定。")
        for h in r['藏干']:
            found=[m['明干位置'] for m in exact if m['藏干位置']=='月柱' and m['藏干']==h['天干']]
            month['月支所藏'].append(dict(藏干=h['天干'],相对日主=h['十神'],
                                       年月时同字位置=[k for k in found if k!='日柱'],
                                       与日干同字=h['天干']==day_stem))
    return dict(月令资料=month,明藏同字=exact,同五行异字=related,
                说明='仅列已知柱位。日干本位单列。异字不作透干，不据此决定通根强弱、司令、格局或用神。')
