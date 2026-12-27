from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'canxuan/scripts'))
from solar_clocks import clocks


class SolarTests(unittest.TestCase):
    def test_dst_once(self):
        for month,expected in [('01','13:30:00'),('07','12:30:00')]:
            r=clocks(f'2024-{month}-01T13:30','America/New_York',-75)
            self.assertEqual(r['地方平太阳时']['读数'][-8:],expected)
        self.assertEqual([r[k]['时支'] for k in ('民用时','地方平太阳时','地方真太阳时')],['未','午','午'])

    def test_clock_day(self):
        r=clocks('2024-02-11T00:05','Asia/Shanghai',120)
        self.assertTrue(r['地方真太阳时']['读数'].startswith('2024-02-10T23:50'))
        self.assertLess(r['均时差秒'],0)

    def test_branch_change(self):
        r=clocks('2024-11-03T22:50','Asia/Shanghai',120)
        self.assertEqual([r[k]['时支'] for k in ('民用时','地方真太阳时')],['亥','子'])
        self.assertGreater(r['均时差秒'],0)

    def test_signed_dateline(self):
        for lon,date in [(-180,'2023-12-31'),(180,'2024-01-01')]:
            r=clocks('2024-01-01T02:10','UTC',lon)
            self.assertEqual(r['地方平太阳时']['读数'],date+'T14:10:00')

    def test_longitude(self):
        for lon in (True,None,'120',181,-181,float('nan'),float('inf')):
            self.assertRaises(ValueError,clocks,'2024-01-01T00:00','UTC',lon)

    def test_guard(self):
        for t in ('00:00:00','00:59:00','01:01:00','23:59:45'):
            self.assertIsNone(clocks('2024-01-01T'+t,'UTC',0)['地方平太阳时']['时支'])
        self.assertEqual(clocks('2024-01-01T01:01:01','UTC',0)['地方平太阳时']['时支'],'丑')

    def test_folds_and_gap(self):
        for t in ('2024-11-03T01:30','2024-03-10T02:30'):
            self.assertRaises(ValueError,clocks,t,'America/New_York',-75)
        for fold,hh in enumerate(('05','06')):
            left=clocks('2024-11-03T01:30','America/New_York',-75,fold)
            right=clocks('2024-11-03T'+hh+':30','UTC',-75)
            self.assertEqual(left['地方真太阳时'],right['地方真太阳时'])
