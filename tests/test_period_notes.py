import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import period_notes
from luck_cycle import CYCLE
from practical_topics import FAMILY


class Periods(unittest.TestCase):
    pillars = dict(年柱='辛巳', 月柱='丙申', 日柱='己巳', 时柱='辛未')

    def test_every_pillar_has_a_theme_and_a_question(self):
        self.assertEqual(set(period_notes.THEMES), set(FAMILY.values()))
        for day in '甲乙丙丁戊己庚辛壬癸':
            for pillar in CYCLE:
                decade = period_notes.decade(day, self.pillars, pillar)
                year = period_notes.year(day, self.pillars, pillar, [('甲子', '顺')])
                self.assertIn('问问自己', decade[-1])
                self.assertIn('问问自己', year[-1])
                text = ''.join(decade + year)
                for word in ('注定', '必然', '寿', '一定会'):
                    self.assertNotIn(word, text)

    def test_decade_theme_follows_the_main_qi(self):
        # 戌's main qi is 戊, so for a 己 day master this is 比劫 rather than 食伤.
        self.assertIn('属比劫', period_notes.decade('己', self.pillars, '戊戌')[0])
        self.assertIn('属印', period_notes.decade('己', self.pillars, '癸巳')[0])

    def test_full_frames_are_not_called_friction(self):
        self.assertNotIn('摩擦', period_notes.kind('三合齐字'))
        self.assertNotIn('摩擦', period_notes.kind('三方齐字'))

    def test_lean_only_with_a_definite_strength(self):
        self.assertIsNone(period_notes.lean('己', '丙午', '分法判断'))
        self.assertEqual(period_notes.lean('己', '丙午', '偏弱'), '偏顺')
        self.assertEqual(period_notes.lean('己', '丙午', '偏强'), '偏吃力')
        self.assertIn('把握小', period_notes.lean('己', '丙午', '先查生扶'))
        self.assertEqual(period_notes.lean('己', '丙子', '偏弱'), '干顺支紧')

    def test_schedule_lists_eight_dated_steps(self):
        from luck_cycle import compute
        found = period_notes.schedule(compute(dict(local='2001-09-03T14:00', zone='Asia/Shanghai')), self.pillars)
        self.assertEqual([e['方向'] for e in found], ['顺', '逆'])
        for entry in found:
            self.assertEqual(len(entry['步']), 8)
            self.assertTrue(all(s['起止'].startswith('约') for s in entry['步']))

    def test_stem_and_branch_relations(self):
        clash = period_notes.year('己', self.pillars, '乙巳', [('己亥', '顺')])
        self.assertIn('相克', ''.join(clash))
        self.assertIn('相冲', ''.join(clash))
        calm = period_notes.year('己', self.pillars, '丙午', [('己亥', '顺')])
        self.assertIn('相生', ''.join(calm))
        self.assertIn('时柱', ''.join(calm))


if __name__ == '__main__':
    unittest.main()
