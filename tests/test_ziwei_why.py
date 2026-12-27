import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import ziwei
import ziwei_why


class Why(unittest.TestCase):
    def test_every_palace_gives_reasons_before_a_verdict(self):
        chart = ziwei.compute(local='2001-05-12T09:20', zone='Asia/Shanghai')['候选'][0]
        parts = chart['解读']['推理']
        self.assertEqual(len(parts), 12)
        for part in parts:
            self.assertGreaterEqual(len(part['步骤']), 2)
            self.assertTrue(part['合起来'])

    def test_a_helper_carrying_ji_is_not_counted_as_help(self):
        chart = ziwei.compute(local='2001-05-12T09:20', zone='Asia/Shanghai')['候选'][0]
        for part in chart['解读']['推理']:
            for step in part['步骤']:
                if step.startswith('来帮忙的'):
                    self.assertNotIn('文昌', step)

    def test_all_fourteen_stars_have_a_basis(self):
        self.assertEqual(len(ziwei_why.WHY['星']), 14)
        self.assertTrue(all(v['依据'] and v['原文'] for v in ziwei_why.WHY['星'].values()))


if __name__ == '__main__':
    unittest.main()
