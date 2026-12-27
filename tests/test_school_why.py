import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import meihua
import qizheng
import school_why
import xingpan


class Why(unittest.TestCase):
    def test_qizheng_names_the_relation_to_the_life_ruler(self):
        text = qizheng.render(qizheng.compute(local='2001-05-12T09:20', zone='Asia/Shanghai', longitude_east=116.4))
        self.assertIn('## 为什么这样看', text)
        self.assertEqual(school_why.role('水', '土'), '难')
        self.assertEqual(school_why.role('水', '金'), '恩')
        self.assertNotIn('怒，有力', text)
        self.assertEqual(school_why.angle_text('拱', '金牛', '天秤'), '角度是拱，两端星座元素不同，顺势要打折')

    def test_western_and_meihua_explain_before_quoting(self):
        chart = xingpan.render(xingpan.compute('2001-05-12T09:20', 'Asia/Shanghai', 116.4, 39.9))
        self.assertIn('宫头', chart)
        cast = meihua.render(meihua.compute(method='gua', upper='巽', lower='坎', moving=5))
        self.assertLess(cast.index('## 为什么这样断'), cast.index('## 《周易》原文'))


if __name__ == '__main__':
    unittest.main()
