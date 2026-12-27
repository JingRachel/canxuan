from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import xingpan


class Xingpan(unittest.TestCase):
    def test_dignities(self):
        self.assertEqual(xingpan.dignity('太阳', '狮子'), '入庙')
        self.assertEqual(xingpan.dignity('水星', '处女'), '入庙、耀升')
        self.assertEqual(xingpan.dignity('土星', '白羊'), '失势')
        self.assertEqual(xingpan.dignity('火星', '天秤'), '落陷')
        self.assertEqual(xingpan.dignity('冥王星', '天蝎'), '')

    def test_aspects_cross_zero_and_skip_outer_pairs(self):
        rows = xingpan.aspects(dict(太阳=358.0, 月球=3.0, 天王星=10.0, 海王星=10.0))
        self.assertIn(('太阳', '月球', '合'), [(r['甲'], r['乙'], r['相位']) for r in rows])
        self.assertNotIn(('天王星', '海王星'), [(r['甲'], r['乙']) for r in rows])

    def test_whole_chart(self):
        out = xingpan.compute('2001-09-03T13:20', 'Asia/Shanghai', 116.4, 39.9)
        self.assertEqual(len(out['十二宫']), 12)
        self.assertEqual(out['星']['太阳']['星座'], '处女')
        self.assertTrue(out['昼生'])
        self.assertEqual(out['命主'], out['十二宫'][0]['宫主'])
        report = xingpan.render(out)
        for title in ('## 主线', '## 星座', '## 各星落宫', '## 十二宫', '## 相位'):
            self.assertIn(title, report)
        self.assertIn('太阳处女座：', report)
        self.assertIn('月球', report.split('## 星座')[1].split('## 命主')[0])
        self.assertEqual(report.split('## 各星落宫')[1].split('## 十二宫')[0].count('宫：'), 7)


if __name__ == '__main__':
    unittest.main()
