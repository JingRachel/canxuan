"""Keep page evidence separate from reproducible stem relations."""
from itertools import product
from pattern_review import SEAL,WEALTH
from stem_context import relation,SLOTS

PAGES={
 '壬子 癸卯 丙子 己亥':(54,'壬子例','正文','原章官杀有制，续见第55页。己兼克壬癸，徐注质疑其力'),
 '辛亥 庚子 甲辰 乙亥':(54,'辛亥例','正文','原章合杀留官，乙庚隔日柱，徐注另有质疑'),
 '丙子 甲午 辛亥 辛卯':(58,'沈郎中','正文','原章去杀留官，续见第59页。子午冲外另核丙辛共合。取运徐注以午为丙根，不作混杂'),
 '癸卯 丁巳 庚寅 庚辰':(58,'岳统制','正文','原章去官留杀，核癸克丁与巳寅藏丙。取运徐注以巳为丁根，不作混杂'),
 '辛酉 丙申 壬申 辛亥':(54,'汪侍郎','正文','根深所指另见徐注，不能从正文补出印字'),
 '庚申 戊寅 丙申 乙未':(54,'浙西例','徐注','该页用于对照印轻财重条件，四柱取自徐注'),
 '壬辰 甲辰 丙戌 戊戌':(58,'脱丞相','正文','影印亦以辰中暗煞论壬，未改藏干表'),
 '壬午 癸卯 己巳 辛未':(58,'程潜','徐注与林注','该页对照制杀条件，不能据此裁定两注'),
 '丙寅 戊戌 壬戌 辛丑':(58,'何参政','正文','戊辛同通月令，另查年丙财'),
 '戊戌 甲子 丁未 庚戌':(58,'周丞相','正文','原章论去印存食，丁日戊为伤官，不作食神'),
 '乙亥 乙酉 乙卯 丁丑':(57,'极等例','正文','酉藏辛，丁透而辛未透，身健另核')}
SCAN='https://upload.wikimedia.org/wikipedia/commons/d/d5/NLC416-13jh002326-46443_淵海子平_子平真詮_第2卷.pdf'


def lookup(text):
    if text not in PAGES:
        return None
    page,name,layer,note=PAGES[text]
    return dict(例名=name,四柱出处=layer,正文同例=layer=='正文',对照页=page,版心=page-13,
                影印=SCAN+'#page='+str(page),说明=note,裁定=None)


def trace(rows,links):
    """Enumerate by slot. Hidden targets never become visible by inference."""
    stems={p:rows[p]['明干']['天干'] for p in SLOTS if p in rows and p!='日柱'}
    month=[h['天干'] for h in rows.get('月柱',{}).get('藏干',[])]
    def visible(names):
        return [p for p in stems if rows[p]['明干']['十神'] in names]
    def edge(p,q):
        return dict(起位=p,起干=stems[p],止位=q,止干=stems[q],关系=relation(stems[p],stems[q]),
                    五合号=[x['编号'] for x in links if set(x['两端'])=={p,q}])
    def roots(a):
        return [p for p in SLOTS if p in rows and any(x['天干']==a for x in rows[p]['藏干'])]
    killers=visible(('七杀',))
    seals=visible(SEAL)
    money=visible(WEALTH)
    outputs=visible(('食神','伤官'))
    both=[dict(杀生印=edge(k,s),财克印=[edge(m,s) for m in money],财生杀=[edge(m,k) for m in money],
               杀根=roots(stems[k]),印根=roots(stems[s]),杀印有情=None)
          for k,s in product(killers,seals) if stems[k] in month and stems[s] in month]
    targets=[h['天干'] for h in rows.get('月柱',{}).get('藏干',[]) if h['十神']=='七杀']
    targets.extend(stems[k] for k in killers if stems[k] not in targets)
    paths=[]
    for a,f in product(targets,outputs):
        paths.append(dict(杀干=a,月藏杀=a in month if '月柱' in rows else None,
            杀透位=[p for p in killers if stems[p]==a],杀根=roots(a),泄位=f,泄干=stems[f],十神=rows[f]['明干']['十神'],
            泄干根=roots(stems[f]),泄干对杀=relation(stems[f],a),
            印克泄干=[edge(s,f) for s in seals],
            财印泄干=[dict(财克印=edge(m,s),印克泄干=edge(s,f),财对杀=relation(stems[m],a),
                         泄干对财=relation(stems[f],stems[m]),去印存食=None) for m,s in product(money,seals)],
            制过=None))
    return dict(杀印同通月令=both,食伤与杀=paths)
