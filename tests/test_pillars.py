import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'canxuan/scripts'))
from pillars import month_pillar, hour_pillar


class TableChecks(unittest.TestCase):
    def check_rows(self, function, branches, rows):
        for pair, row in zip(['甲己','乙庚','丙辛','丁壬','戊癸'],rows):
            for stem in pair:
                actual = [function(stem,branch) for branch in branches]
                self.assertEqual(actual,[s+b for s,b in zip(row,branches)])

    def test_month(self):
        self.check_rows(month_pillar,'寅卯辰巳午未申酉戌亥子丑',[
            '丙丁戊己庚辛壬癸甲乙丙丁','戊己庚辛壬癸甲乙丙丁戊己',
            '庚辛壬癸甲乙丙丁戊己庚辛','壬癸甲乙丙丁戊己庚辛壬癸','甲乙丙丁戊己庚辛壬癸甲乙'])

    def test_hour(self):
        self.check_rows(hour_pillar,'子丑寅卯辰巳午未申酉戌亥',[
            '甲乙丙丁戊己庚辛壬癸甲乙','丙丁戊己庚辛壬癸甲乙丙丁',
            '戊己庚辛壬癸甲乙丙丁戊己','庚辛壬癸甲乙丙丁戊己庚辛','壬癸甲乙丙丁戊己庚辛壬癸'])

    def test_unresolved(self):
        for f in (month_pillar,hour_pillar):
            for s,b in [('','子'),('甲乙','午'),('甲',''),('甲',None),('子','甲'),('甲',2)]:
                self.assertRaises(ValueError,f,s,b)

    def test_partial_lookup(self):
        from pillars import lookup
        self.assertEqual(lookup({'日干':'甲','时支':'子','月支':'寅'}),
                         {'时柱':'甲子','月柱':'待核，缺少年干'})
        self.assertEqual(lookup({'年干':'癸','月支':'丑'}),{'月柱':'乙丑'})

    def test_cli_rejects_ambiguous_data(self):
        import subprocess
        import pillars
        for payload in ['{"年干":"甲","年干":"乙","月支":"寅"}','{"日干":"PRIVATE_CANARY"}',
                        '{"姓名":"PRIVATE_CANARY","日干":"甲","时支":"子"}','{}','[]']:
            result = subprocess.run([sys.executable,'-B',pillars.__file__],
                                    input=payload,text=True,capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(result.stdout)
            self.assertNotIn('PRIVATE_CANARY',result.stderr)
            self.assertNotIn('Traceback',result.stderr)
