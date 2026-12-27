import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import bazi_relations
import ziwei
import ziwei_relations


class Relations(unittest.TestCase):
    def test_extra_star_verses(self):
        s = ziwei_relations.extra_stars('子', 1)
        self.assertEqual((s['红鸾'], s['天喜'], s['天姚'], s['咸池'], s['孤辰'], s['寡宿']),
                         ('卯', '酉', '丑', '酉', '寅', '戌'))
        self.assertEqual(ziwei_relations.extra_stars('丑', 4)['红鸾'], '寅')

    def test_months_start_at_dou_jun_and_cover_every_palace(self):
        row = dict(ziwei.chart('甲', 1, 6, '子', '子'), 月=1, 农历年='甲子')
        rows = ziwei_relations.months(row, 2024)
        self.assertEqual(len({m['走到'] for m in rows}), 12)
        self.assertEqual(rows[0]['走到'], ziwei_relations.palace_at(row, '辰'))

    def test_two_chart_report_scores_nothing(self):
        person = dict(local='2001-01-20T08:30', zone='Asia/Shanghai', gender='女')
        other = dict(local='2000-06-05T13:10', zone='Asia/Shanghai', gender='男')
        text = ziwei_relations.compute(dict(birth=person, partner=other, years=[2027, 2030], month_year=2027))
        for part in ('不是预测', '两张盘对照', '逐月', '飞星派', '12 年里有'):
            self.assertIn(part, text)
        self.assertNotIn('分数', text)

    def test_bazi_direction_and_signals(self):
        self.assertEqual(bazi_relations.direction('甲', '男'), '顺')
        self.assertEqual(bazi_relations.direction('甲', '女'), '逆')
        pillars = dict(年柱='甲子', 月柱='丙寅', 日柱='甲子', 时柱='甲子')
        found = bazi_relations.signals(pillars, '女', 1985)
        self.assertIn('丑与日支子六合', found['信号'])
        self.assertTrue(bazi_relations.signals(pillars, '女', 1990)['磕绊'])

    def test_bazi_report(self):
        text = bazi_relations.compute(dict(local='2001-01-20T08:30', zone='Asia/Shanghai', gender='女', years=[2027, 2030]))
        self.assertNotIn('配偶星', text)
        self.assertIn('配偶星', bazi_relations.compute(dict(local='2001-01-20T08:30', zone='Asia/Shanghai', gender='女',
                                                         years=[2027, 2030], 传统性别看法=True)))
        for part in ('配偶宫', '（财）', '（官杀）', '大运按', '不是预测'):
            self.assertIn(part, text)


if __name__ == '__main__':
    unittest.main()
