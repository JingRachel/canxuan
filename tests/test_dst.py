"""Daylight-saving births list both clock and standard-time pillars."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import dst

try:
    from bazi_practical import prepare
    from practical_report import render
    import astronomy
except ImportError:
    prepare = None


class DaylightSaving(unittest.TestCase):
    def test_china_1990(self):
        info = dst.inspect('1990-06-15T15:30', 'Asia/Shanghai')
        self.assertEqual(info['标准时间'], '1990-06-15T14:30')
        self.assertEqual((info['钟表时柱'], info['标准时柱']), ('丙申', '乙未'))

    def test_outside_dst(self):
        self.assertIsNone(dst.inspect('1995-06-15T15:30', 'Asia/Shanghai'))
        self.assertIsNone(dst.inspect('1990-06-15T15:30', 'UTC'))
        self.assertIsNone(dst.interval_note('1995-06-15T15:00', '1995-06-15T16:00', 'Asia/Shanghai'))

    def test_midnight_moves_day_back(self):
        info = dst.inspect('1990-06-15T00:30', 'Asia/Shanghai')
        self.assertEqual(info['标准时间'], '1990-06-14T23:30')
        self.assertEqual(len({c['日柱'] for c in info['标准候选']}), 2)

    def test_interval(self):
        self.assertIn('夏令时', dst.interval_note('1990-06-15T15:00', '1990-06-15T16:00', 'Asia/Shanghai'))

    @unittest.skipIf(prepare is None, 'fixed dependency required')
    def test_report_lists_both(self):
        result = prepare({'local': '1990-06-15T15:30', 'zone': 'Asia/Shanghai'}, 2026)
        hours = {row['四柱']['时柱']['干支'] for row in result['候选']}
        self.assertEqual(hours, {'丙申', '乙未'})
        self.assertIn('时柱', result['变化柱位'])
        self.assertTrue(all(row['时间轴']['2026']['大运'] for row in result['候选']))
        text = render(result)
        for part in ('夏令时', '丙申', '乙未'):
            self.assertIn(part, text)

    @unittest.skipIf(prepare is None, 'fixed dependency required')
    def test_longitude_does_not_duplicate(self):
        result = prepare({'local': '1990-06-15T15:30', 'zone': 'Asia/Shanghai', 'longitude_east': 121.5}, 2026)
        charts = [tuple(v['干支'] for v in row['四柱'].values()) for row in result['候选']]
        self.assertEqual(len(charts), len(set(charts)))


@unittest.skipIf(prepare is None, 'fixed dependency required')
class DateOnly(unittest.TestCase):
    def test_no_hour_is_invented(self):
        result = prepare({'date': '2001-09-03', 'zone': 'Asia/Shanghai'})
        self.assertEqual(len(result['候选']), 1)
        self.assertEqual(set(result['候选'][0]['四柱']), {'年柱', '月柱', '日柱'})
        out = render(result)
        self.assertIn('时柱未定', out)
        self.assertNotIn('补充当地出生日期', out)

    def test_solar_term_day_keeps_both(self):
        result = prepare({'date': '1998-02-04', 'zone': 'Asia/Shanghai'})
        self.assertEqual({r['四柱']['年柱']['干支'] for r in result['候选']}, {'丁丑', '戊寅'})


class ConsoleEncoding(unittest.TestCase):
    def test_legacy_code_pages(self):
        import os, subprocess
        script = Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts' / 'pillars.py'
        payload = '{"年干":"甲","月支":"寅","日干":"甲","时支":"子"}'.encode('utf-8')
        for encoding in ('cp1252', 'cp936', 'ascii'):
            env = dict(os.environ, PYTHONIOENCODING=encoding)
            done = subprocess.run([sys.executable, '-B', str(script)], input=payload,
                                  capture_output=True, env=env)
            self.assertEqual(done.returncode, 0, encoding)
            self.assertIn('丙寅', done.stdout.decode('utf-8'))


class CityZones(unittest.TestCase):
    def run_cli(self, zone):
        import subprocess
        script = Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts' / 'calendar_core.py'
        payload = '{"local":"2000-02-07T20:05","zone":"%s"}' % zone
        return subprocess.run([sys.executable, '-B', str(script)], input=payload.encode(),
                              capture_output=True)

    def test_listed_city_only(self):
        self.assertEqual(self.run_cli('Asia/Tokyo').returncode, 0)
        refused = self.run_cli('Asia/Kathmandu')
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn('暂只支持', refused.stderr.decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
