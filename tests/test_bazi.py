import sys
from pathlib import Path
from datetime import datetime
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'canxuan/scripts'))
from bazi_compare import compare, solar_options

KEY='立春交节换年并按十二节换月'


class BoundaryTests(unittest.TestCase):
    def test_lichun(self):
        def pairs(t):
            return [(r['年柱'],r['月柱']) for r in compare('2024-02-04T'+t,'Asia/Hong_Kong')[KEY]]
        self.assertEqual(pairs('10:30'),[('癸卯','乙丑')])
        self.assertEqual(pairs('16:27'),[('癸卯','乙丑'),('甲辰','丙寅')])
        self.assertEqual(pairs('22:30'),[('甲辰','丙寅')])

    def test_no_change_at_zhongqi(self):
        r = compare('2024-03-20T03:06','UTC')
        self.assertFalse(r['交节待核'])
        self.assertEqual(r[KEY],[dict(年柱='甲辰',月柱='丁卯',起节='惊蛰')])

    def test_january(self):
        self.assertEqual(compare('2025-01-01T00:00','UTC')[KEY][0]['年柱'],'甲辰')
        for angle in (284.95,285,285.05):
            values = solar_options(datetime(2025,1,5),angle)
            self.assertEqual([r['月柱'] for r in values],['丙子','丁丑'])

    def test_hours(self):
        for t,expected in [('2024-02-05T22:59',['己亥','己亥']),
                           ('2024-02-05T23:00',['己亥','庚子']),
                           ('2024-02-06T00:00',['庚子','庚子'])]:
            self.assertEqual(list(compare(t,'Asia/Hong_Kong')['日柱对照'].values()),expected)

    def test_local_date(self):
        left = compare('2024-02-05T16:30','UTC')
        right = compare('2024-02-06T00:30','Asia/Shanghai')
        self.assertEqual(left[KEY],right[KEY])
        self.assertNotEqual(left['日柱对照'],right['日柱对照'])

    def test_gap_and_fold(self):
        for t in ('2024-03-10T02:30','2024-11-03T01:30'):
            self.assertRaises(ValueError,compare,t,'America/New_York')

    def test_continuous_zi(self):
        for t,hour in [('05T00:30','甲子'),('05T22:59','乙亥'),('05T23:00','丙子'),
                       ('06T00:59','丙子'),('06T01:00','丁丑')]:
            got = compare('2024-02-'+t,'Asia/Hong_Kong')
            self.assertEqual(got['连续子时时柱示例']['时柱'],hour)

    def test_window_midnight(self):
        from time_window import window
        rows = window('2024-02-05T22:59','2024-02-06T01:01','Asia/Hong_Kong',True)['区间']
        self.assertEqual([r['起'][11:] for r in rows],['22:59:00','23:00:00','00:00:00','01:00:00'])
        values = [r['四柱分界对照'] for r in rows]
        self.assertEqual([r['连续子时时柱示例']['时柱'] for r in values],['乙亥','丙子','丙子','丁丑'])
        self.assertEqual(values[1]['日柱对照'],{'零点换日':'己亥','23点换日':'庚子'})

    def test_window_year_month(self):
        from time_window import window
        rows = window('2024-02-04T13:00','2024-02-04T20:00','Asia/Hong_Kong',True)['区间']
        expected = [('癸卯','乙丑'),('甲辰','丙寅')]
        groups = []
        for row in rows:
            pairs = [(p['年柱'],p['月柱']) for p in row['四柱分界对照'][KEY]]
            if not groups or groups[-1]!=pairs:
                groups.append(pairs)
        self.assertEqual(groups,[expected[:1],expected,expected[1:]])

    def test_window_gap_and_repeat(self):
        from time_window import window
        gap = window('2024-03-10T02:15','2024-03-10T02:16','America/New_York',True)
        self.assertNotIn('四柱分界对照',gap['区间'][0])
        repeated = window('2024-11-03T01:30','2024-11-03T01:31','America/New_York',True)
        self.assertEqual([r['fold'] for r in repeated['区间']],[0,1])
        self.assertRaises(ValueError,window,'2024-02-05T22:59','2024-02-05T23:01','UTC','false')

    def test_printed_zi_table(self):
        # Wu, printed page 63. Feb 10, 2024 = 甲辰.
        for i,stem in enumerate('甲乙丙丁戊己庚辛壬癸'):
            for clock,expected in [('00:30','甲丙戊庚壬'),('23:30','丙戊庚壬甲')]:
                r = compare(f'2024-02-{10+i}T{clock}','Asia/Hong_Kong')
                self.assertEqual(r['日柱对照']['零点换日'][0],stem)
                self.assertEqual(r['连续子时时柱示例']['时柱'],expected[i%5]+'子')
