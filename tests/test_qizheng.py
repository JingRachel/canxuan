import sys
import json
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import qizheng


def gap(a, b):
    return abs((a - b + 180) % 360 - 180)


class QiZheng(unittest.TestCase):
    def test_mansion_table_closes_the_circle(self):
        self.assertEqual(len(qizheng.WIDTHS), 28)
        self.assertAlmostEqual(sum(w for _, w in qizheng.WIDTHS), qizheng.CIRCLE, places=4)

    def test_twelve_palace_cusps_are_symmetric(self):
        # Equal on the equator, so unequal on the ecliptic but matching across the circle.
        starts = sorted(qizheng.mansion_start(m) + d for m, d in qizheng.CUSPS.values())
        gaps = [b - a for a, b in zip(starts, starts[1:] + [starts[0] + qizheng.CIRCLE])]
        for near, far in zip(gaps[:6], gaps[6:]):
            self.assertAlmostEqual(near, far, delta=0.02)
        self.assertTrue(all(28 < gap < 33 for gap in gaps))

    def test_ziqi_epoch_agrees_with_the_ming_history(self):
        # 《明史》 gives 8194.9623 for the 1384 epoch, 103 授时 years later.
        later = (qizheng.QI_OFFSET + 103 * 365.2425) % qizheng.QI_PERIOD
        self.assertAlmostEqual(later, 8194.9623, places=3)

    def test_mean_node_and_apogee_against_the_ephemeris(self):
        import astronomy
        start = astronomy.Time.Make(2001, 1, 1, 0, 0, 0)
        event = astronomy.SearchMoonNode(start)
        if event.kind != astronomy.NodeEventKind.Ascending:
            event = astronomy.NextMoonNode(event)
        jd = event.time.ut + 2451545.0
        moon = astronomy.EclipticGeoMoon(event.time).lon
        self.assertLess(gap(qizheng.nodes(jd)[0], moon), 3)
        apsis = astronomy.SearchLunarApsis(start)
        if apsis.kind != astronomy.ApsisKind.Apocenter:
            apsis = astronomy.NextLunarApsis(apsis)
        jd = apsis.time.ut + 2451545.0
        self.assertLess(gap(qizheng.nodes(jd)[1], astronomy.EclipticGeoMoon(apsis.time).lon), 31)

    def test_life_palace_and_frames(self):
        utc = datetime(2001, 1, 20, 0, 30, tzinfo=timezone.utc)
        for frame in qizheng.FRAMES:
            out = qizheng.chart(utc, '卯', frame)
            # Born in the 卯 hour, the life palace is where the Sun is.
            self.assertEqual(out['命宫'], out['星']['太阳']['宫'])
            self.assertEqual(len(set(out['十二宫'].values())), 12)
            self.assertAlmostEqual(gap(out['星']['罗睺']['黄经'], out['星']['计都']['黄经']), 180, places=2)
        self.assertEqual(qizheng.chart(utc, '卯', '回归')['星']['太阳']['宫'], '子')

    def test_life_degree_examples_from_the_book(self):
        # 《张果星宗》一: Sun at 虚 6 gives 星 5; Sun at 女 3 gives 柳 4 (子 to 午).
        jd = qizheng.EPOCH_JD
        for mansion, degree, expected in (('虚', 6, ('星', 5)), ('女', 3, ('柳', 4))):
            found = qizheng.life_degree(qizheng.mansion_start(mansion) + degree, '子', '午', jd, '授时')
            self.assertEqual((found[0]['宿'], int(found[0]['入宿'])), expected)

    def test_mansions_sit_near_their_stars(self):
        # Approximate polar longitudes at 1281 of 角, 房, 斗, 奎, 井 determinative stars.
        jd = qizheng.EPOCH_JD
        for name, star in (('角', 193.3), ('房', 232.4), ('斗', 269.9), ('奎', 2.4), ('井', 84.8)):
            self.assertLess(gap(qizheng.to_longitude(qizheng.mansion_start(name), jd), star), 1.5, name)

    def test_changes_limits_and_yearly_palace(self):
        first = {c['名']: c['星'] for c in qizheng.changes('甲')}
        self.assertEqual((first['天禄'], first['天贵']), ('火星', '月球'))
        self.assertEqual(qizheng.changes('乙')[0]['星'], '月孛')
        self.assertEqual(qizheng.changes('癸')[0]['星'], '罗睺')
        # 《星学大成》三: 子宫女二至女四起十一，女五至女七起十二.
        self.assertEqual([qizheng.limits(x)[0]['到'] for x in (0, 2.9, 3, 5.9, 6, 29)], [11, 11, 12, 12, 13, 20])
        periods = qizheng.limits(0)
        self.assertEqual([p['宫'] for p in periods[:3]], ['命', '相貌', '福德'])
        self.assertEqual(periods[-1]['到'], 11 + 85.5)
        # 《张果星宗》一: 寅宫坐命, 子年生, 壬辰太岁 gives 戌.
        self.assertEqual(qizheng.yearly('寅', '子', 2012)['支'], '戌')

    def test_verses_follow_the_chart(self):
        rows = json.loads(qizheng.VERSE_FILE.read_text(encoding='utf-8'))
        known = set(qizheng.ORDER) | {'太阴'}
        for row in rows:
            self.assertIn(row['宫'].removesuffix('宫'), qizheng.PALACES)
            self.assertTrue(row['原文'] and row['链接'].startswith('https://zh.wikisource.org/'))
            self.assertIn(re.split('守照|照|在', row['条件'])[0], known)
        fire = dict(宫='寅', 事宫='命')
        chart = dict(时支='午', 十二宫=dict(命='寅', 妻妾='申'), 星={'火星': fire, '月球': dict(宫='寅', 事宫='命')})
        for condition, want in (('火星在命宫', True), ('火星守照命宫', True), ('火星照命宫', False), ('火星照妻妾宫', True), ('火星在寅宫', True), ('火星在官禄宫', False),
                                ('火星与太阴同宫', True), ('昼生', True), ('夜生', False), ('无法判断', False)):
            self.assertEqual(qizheng.holds(condition, chart), want, condition)

    def test_measuring_ruler(self):
        self.assertAlmostEqual(sum(qizheng.RULER_WIDTHS.values()), qizheng.CIRCLE, places=3)
        self.assertEqual(sorted(qizheng.RULER_WIDTHS), sorted(name for name, _ in qizheng.WIDTHS))
        # 《张果星宗》一: 太阳子宫虚六度, 午宫星五度.
        found = qizheng.ruler_degree(qizheng.mansion_start('虚') + 6, '子', '午')
        self.assertEqual((found['宿'], int(found['入宿'])), ('星', 5))

    def test_dignity_and_aspects(self):
        self.assertEqual(qizheng.dignity('木星', '亥', '室'), ['庙'])
        self.assertEqual(qizheng.dignity('月球', '戌', '奎'), ['庙'])
        self.assertIn('怒', qizheng.dignity('太阳', '酉', '胃'))
        self.assertIn('旺（另说）', qizheng.dignity('木星', '未', '井'))
        chart = dict(星={name: dict(宫='丑', 事宫='') for name in qizheng.ORDER})
        for name, branch in (('太阳', '午'), ('月球', '辰'), ('水星', '卯'), ('金星', '丑')):
            chart['星'][name] = dict(宫=branch, 事宫='')
        seen = qizheng.around('子', chart)
        self.assertEqual((seen['对照'], seen['三合照'], seen['四正照']), (['太阳'], ['月球'], ['水星']))
        self.assertIn('金星', seen['夹'])

    def test_report_covers_every_palace(self):
        text = qizheng.render(qizheng.compute('2001-01-20T08:30', 'Asia/Shanghai', longitude_east=104.07))
        for part in ['试验版', '紫气', '太阳时', '主线', '量天尺', '本位無星'] + [f'### {name}宫' for name in qizheng.PALACES]:
            self.assertIn(part, text)


if __name__ == '__main__':
    unittest.main()
