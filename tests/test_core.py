import pathlib
import sys
import unittest
from datetime import timedelta
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'canxuan/scripts'))
import calendar_core as c

class Calendar(unittest.TestCase):
    def test_hko_days(self):
        for day,gz in [(4,'戊戌'),(5,'己亥'),(6,'庚子'),(8,'壬寅'),(29,'癸亥')]:
            self.assertEqual(c.day_cycle(c.date(2024,2,day)),gz)

    def test_hko_lichun(self):
        for time,term in [('10:27','大寒'),('16:27',None),('22:27','立春')]:
            self.assertEqual(c.preview('2024-02-04T'+time,'Asia/Hong_Kong')['节气区间起点'],term)

    def test_usno(self):
        for i,t in enumerate(['03-20T03:06','06-20T20:51','09-22T12:44','12-21T09:20']):
            u=c.instant('2024-'+t,'UTC')
            a=c.longitude(u)
            self.assertLess(abs((a-i*90+180)%360-180),0.02)
            self.assertIsNone(c.sector(a,30,c.SIGNS))
            for side in [-1,1]:
                self.assertEqual(c.sector(c.longitude(u+timedelta(hours=6*side)),30,c.SIGNS),
                                 c.SIGNS[i*3-(side<0)])

    def test_fold(self):
        args=('2024-11-03T01:30','America/New_York')
        self.assertRaises(ValueError,c.instant,*args)
        self.assertEqual(c.instant(*args,1)-c.instant(*args,0),timedelta(hours=1))

    def test_gap(self):
        self.assertRaises(ValueError,c.instant,'2024-03-10T02:30','America/New_York')

    def test_bad_input(self):
        for t in ['2023-02-29T12:30','2024-01-01','2024-01-01T00:00+08:00','2100-01-01T00:00']:
            self.assertRaises(ValueError,c.instant,t,'UTC')

    def test_midnight(self):
        a=c.preview('2024-02-29T23:59','Asia/Shanghai')
        b=c.preview('2024-03-01T00:00','Asia/Shanghai')
        self.assertTrue(a['子时换日可能有分歧'])
        self.assertEqual(b['当地公历日干支'],'甲子')

    def test_invariance(self):
        self.assertEqual(c.instant('2024-03-01T00:00','Asia/Shanghai'),c.instant('2024-02-29T16:00','UTC'))

    def test_60(self):
        days=[c.day_cycle(c.date(2000,1,1)+timedelta(days=i)) for i in range(120)]
        self.assertEqual(len(set(days)),60)
        self.assertEqual(days[:60],days[60:])

    def test_precision(self):
        self.assertRaises(ValueError,c.instant,'2024-02-04T16','UTC')
        self.assertEqual(c.instant('2024-02-04T16:00:01','UTC').second,1)

    def test_historical_skip(self):
        self.assertRaises(ValueError,c.instant,'2011-12-30T12:00','Pacific/Apia')

    def test_half_hour_fold(self):
        args=('2024-04-07T01:45','Australia/Lord_Howe')
        self.assertEqual(c.instant(*args,1)-c.instant(*args,0),timedelta(minutes=30))

    def test_invalid_fold(self):
        for f in [1,2,False,'0']:
            self.assertRaises(ValueError,c.instant,'2024-03-01T10:00','UTC',f)

    def test_23h_policy(self):
        r=c.preview('2024-02-04T23:30','Asia/Hong_Kong')
        self.assertEqual(r['当地公历日干支'],'戊戌')
        self.assertTrue(r['子时换日可能有分歧'])

    def test_cli_privacy(self):
        import subprocess
        for payload in ['{"local":"PRIVATE_CANARY","zone":"UTC"}',
                        '{"local":"2024-01-01T03:25","zone":"PRIVATE_CANARY"}',
                        '{"local":"2024-11-03T01:30","zone":"America/New_York","note":"PRIVATE_CANARY"}']:
            res=subprocess.run([sys.executable,'-B',c.__file__],input=payload,text=True,capture_output=True)
            self.assertNotEqual(res.returncode,0)
            self.assertFalse(res.stdout)
            self.assertNotIn('PRIVATE_CANARY',res.stderr)
            self.assertNotIn('Traceback',res.stderr)

    def test_inclusive_guard(self):
        for width, labels in [(15,c.TERMS),(30,c.SIGNS)]:
            for edge in range(0,361,width):
                for side in (-1,1):
                    for distance in (0,0.049999,0.05):
                        self.assertIsNone(c.sector(edge+side*distance,width,labels))
                    outside = edge+side*0.050001
                    self.assertEqual(c.sector(outside,width,labels),
                                     labels[(edge//width-int(side<0))%len(labels)])

    def test_tropical_reference(self):
        for angle, expected in [(72,'双子'),(242,'射手'),(-118,'射手'),(432,'双子')]:
            self.assertEqual(c.sector(angle,30,c.SIGNS),expected)
