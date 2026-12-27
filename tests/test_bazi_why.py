import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import bazi_why


class Why(unittest.TestCase):
    def test_each_god_is_derived_from_the_day_stem(self):
        steps = bazi_why.explain({'年柱': '辛巳', '月柱': '癸巳', '日柱': '乙亥', '时柱': '辛巳'})['步骤']
        line = next(s for s in steps if s.startswith('年柱天干辛'))
        for part in ('克我', '同性', '七杀'):
            self.assertIn(part, line)
        self.assertTrue(any('叫冲' in s for s in steps))

    def test_missing_hour_and_gender_neutral(self):
        part = bazi_why.explain({'年柱': '甲子', '月柱': '丙寅', '日柱': '甲子'})
        text = ''.join(part['步骤'])
        self.assertNotIn('时柱', text)
        for word in ('男', '女', '妻', '夫'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
