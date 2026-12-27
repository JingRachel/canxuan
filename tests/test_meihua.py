import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import meihua  # noqa: E402


class MeiHua(unittest.TestCase):
    def test_all_sixty_four(self):
        seen = {meihua.hexagram(meihua.LINES[low] + meihua.LINES[up])['名']
                for up in meihua.TRIGRAMS for low in meihua.TRIGRAMS}
        self.assertEqual(len(seen), 64)

    def test_plum_blossom_example(self):
        # 《梅花易数》观梅占: 辰年十二月十七日申时 gives 泽火革, 初爻动, 互天风姤, 变泽山咸.
        upper = meihua.TRIGRAMS[(5 + 12 + 17 - 1) % 8]
        lower = meihua.TRIGRAMS[(5 + 12 + 17 + 9 - 1) % 8]
        moving = (5 + 12 + 17 + 9 - 1) % 6 + 1
        out = meihua.compute('gua', upper=upper, lower=lower, moving=moving)
        self.assertEqual((upper, lower, moving), ('兑', '离', 1))
        self.assertEqual([out[k]['名'] for k in ('本卦', '互卦', '变卦')], ['革', '姤', '咸'])
        self.assertEqual((out['体'], out['用'], out['生克'][0]['关系']), ('兑', '离', '用克体'))

    def test_book_examples(self):
        for upper, lower, moving, mutual, changed in (('乾', '巽', 5, '乾', '鼎'), ('艮', '离', 5, '解', '家人'),
                                                      ('坤', '坎', 3, '复', '升'), ('离', '兑', 4, '既济', '损')):
            out = meihua.compute('gua', upper=upper, lower=lower, moving=moving)
            self.assertEqual((out['互卦']['名'], out['变卦']['名']),
                             tuple({'复': '復', '损': '損', '既济': '既濟', '解': '解'}.get(n, n) for n in (mutual, changed)))
        # 乾坤無互，互其變卦.
        self.assertEqual(meihua.compute('gua', upper='乾', lower='乾', moving=1)['互卦']['名'], '乾')
        self.assertEqual(meihua.compute('gua', upper='坤', lower='坤', moving=2)['互卦']['名'], '復')

    def test_number_season_and_lines(self):
        out = meihua.compute('number', number=13, local='2026-02-17T12:00', zone='Asia/Shanghai', ask='求财')
        self.assertEqual((out['本卦']['上'], out['本卦']['下'], out['动爻']), ('巽', '艮', 6))
        self.assertEqual({row['类'] for row in out['断语']}, {'体用总诀', '求财'})
        self.assertEqual(len(out['断语']), 8)
        self.assertEqual(meihua.season('木', '寅'), '旺')
        self.assertEqual(meihua.season('木', '巳'), '不旺不衰')
        self.assertIn('## 断语', meihua.render(out))
        with self.assertRaises(meihua.TimeInputError):
            meihua.compute('gua', upper='乾', lower='坤', moving=1, ask='彩票')

    def test_relations(self):
        for other, want in (('乾', '比和'), ('坎', '体生用'), ('震', '体克用'), ('离', '用克体'), ('坤', '用生体')):
            self.assertEqual(meihua.relation('兑', other), want)

    def test_cast_by_time(self):
        # 2026-02-17 is the first day of the 丙午 lunar year.
        out = meihua.compute('time', local='2026-02-17T00:30', zone='Asia/Shanghai')
        self.assertIn('午年1月1日子时', out['起卦'])
        self.assertEqual((out['本卦']['上'], out['本卦']['下'], out['动爻']), ('乾', '兑', 4))
        self.assertIn('《周易》原文', meihua.render(out))

    def test_bad_input(self):
        for bad in (dict(method='gua', upper='天', lower='坤', moving=1),
                    dict(method='gua', upper='乾', lower='坤', moving=7), dict(method='coin')):
            with self.assertRaises(meihua.TimeInputError):
                meihua.compute(**bad)


if __name__ == '__main__':
    unittest.main()
