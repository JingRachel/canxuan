from pathlib import Path
import sys
import unittest
from importlib.util import find_spec

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canxuan' / 'scripts'))
import ziwei_reading
from pillars import STEMS, BRANCHES


class Reading(unittest.TestCase):
    def charts(self):
        from ziwei import chart
        for stem in STEMS:
            for month in range(1, 13):
                for day in (1, 7, 15, 30):
                    for hour in BRANCHES:
                        yield chart(stem, month, day, hour)

    def test_every_palace_is_read_with_its_surroundings(self):
        import ziwei
        chart = ziwei.compute('2001-09-03T13:20', 'Asia/Shanghai', gender='女')['候选'][0]
        rows = ziwei_reading.every_palace(chart)
        self.assertEqual([r['宫'] for r in rows], list(ziwei_reading.ORDER))
        self.assertTrue(rows[0]['对宫'].startswith('迁移') and len(rows[0]['三合']) == 2)

    def test_every_chart_reads(self):
        seen, blank, pair = set(), 0, 0
        for c in self.charts():
            r = ziwei_reading.read(c)
            stars = c['十二宫']['命']['主星']
            self.assertEqual([x['星'] for x in r['命宫']], stars)
            seen.update(stars)
            blank += '命宫无主星' in r
            pair += '并列说明' in r
            self.assertTrue(ziwei_reading.lines(r))
        self.assertEqual(seen, set(ziwei_reading.STARS))
        self.assertTrue(blank and pair)

    def test_no_fortune_verdicts(self):
        text = ''.join(a + b for table in (ziwei_reading.STARS, ziwei_reading.CHANGES, ziwei_reading.MINOR)
                       for a, b in table.values())
        for word in ('不順', '夭', '凶', '一定', '必'):
            self.assertNotIn(word, text)


@unittest.skipUnless(find_spec('lunar_python'), 'fixed dependency required')
class DaylightSaving(unittest.TestCase):
    def test_two_readings(self):
        from ziwei import compute, render
        out = compute('1990-06-15T15:30', 'Asia/Shanghai')
        self.assertEqual({r['时支'] for r in out['候选']}, {'申', '未'} & {r['时支'] for r in out['候选']})
        self.assertEqual(len(out['候选']), 2)
        self.assertIn('按夏令时钟表读数看', render(out))
        self.assertEqual(len(compute('2000-02-07T20:05', 'Asia/Shanghai')['候选']), 1)

    def test_range_lists_each_hour_once(self):
        from ziwei import compute_range, render
        out = compute_range('2001-09-03T12:00', '2001-09-03T19:00', 'Asia/Shanghai')
        self.assertEqual([r['时支'] for r in out['候选']], ['午', '未', '申', '酉'])
        text = render(out)
        self.assertIn('各盘相同的落宫', text)
        self.assertEqual(text.count('出处：'), 1)
        with self.assertRaises(ValueError):
            compute_range('2001-09-03T12:00', '2001-09-05T12:00', 'Asia/Shanghai')

    def test_range_clock_columns(self):
        from ziwei import compute_range, render
        out = compute_range('1990-06-15T19:00', '1990-06-16T00:00', 'Asia/Shanghai')
        first = out['候选'][0]['记录钟点']
        self.assertEqual(first['若是夏令时钟表时间'], '19:00–20:00')
        self.assertEqual(first['若是标准时间'], '不会出现')
        self.assertEqual(out['候选'][1]['记录钟点'], {'若是标准时间': '19:00–21:00', '若是夏令时钟表时间': '20:00–22:00'})
        self.assertIn('若是夏令时钟表时间', render(out))
        plain = compute_range('2001-09-03T12:30', '2001-09-03T14:00', 'Asia/Shanghai')
        self.assertEqual([r['记录钟点']['记录钟点'] for r in plain['候选']], ['12:30–13:00', '13:00–14:00'])

    def test_date_only_message(self):
        from ziwei import compute
        from calendar_core import TimeInputError
        with self.assertRaisesRegex(TimeInputError, '需要出生时辰'):
            compute(date='2001-09-03', zone='Asia/Shanghai')

    def test_minor_stars_and_periods(self):
        from ziwei import compute, render
        out = compute('2001-09-03T14:00', 'Asia/Shanghai', gender='女', years=[2026])
        row = out['候选'][0]
        stars = sorted(s for v in row['十二宫'].values() for s in v['辅星'] + v['煞星'])
        self.assertEqual(len(stars), 14)
        self.assertEqual(len(set(stars)), 14)
        period = row['运限']
        self.assertEqual(period['顺逆'], '顺行')  # 辛年阴干，女命顺行
        self.assertEqual(len(period['大限']), 12)
        self.assertEqual(period['大限'][0]['宫'], '命')
        self.assertEqual(period['大限'][1]['宫'], '父母')
        self.assertEqual([r['全书起诀宫'] for r in period['大限'][:2]], ['父母', '福德'])
        self.assertEqual({x['星'] for x in row['解读']['命宫辅曜']},
                         set(row['十二宫']['命']['辅星'] + row['十二宫']['命']['煞星']))
        self.assertEqual(period['流年'][0]['干支'], '丙午')
        self.assertEqual(period['流年'][0]['虚岁'], 26)
        self.assertIn('### 大限', render(out))
        self.assertNotIn('大限', compute('2001-09-03T14:00', 'Asia/Shanghai', years=[2026])['候选'][0]['运限'])
        self.assertNotIn('运限', compute('2001-09-03T14:00', 'Asia/Shanghai')['候选'][0])

    def test_bad_period_inputs(self):
        from ziwei import compute
        from calendar_core import TimeInputError
        for bad in (dict(gender='x'), dict(years=[]), dict(years=[1980]), dict(years='2026')):
            with self.assertRaises(TimeInputError):
                compute('2001-09-03T14:00', 'Asia/Shanghai', **bad)

    def test_leap_month_splits_at_the_fifteenth(self):
        from ziwei import chart, compute, compute_range, render
        out = compute('2001-05-30T14:00', 'Asia/Shanghai')  # 辛巳年闰四月初八
        only, = out['候选']
        self.assertEqual((only['闰月'], only['月'], only['日']), (True, 4, 8))
        self.assertEqual(only['十二宫'], chart('辛', 4, 8, '未', '巳')['十二宫'])
        self.assertIn('闰4月8日（按本月起宫）', render(out))
        late, = compute('2001-06-12T14:00', 'Asia/Shanghai')['候选']  # 闰四月廿一
        self.assertEqual(late['十二宫'], chart('辛', 5, 21, '未', '巳')['十二宫'])
        span = compute_range('2001-05-30T13:00', '2001-05-30T15:00', 'Asia/Shanghai')
        self.assertEqual(len(span['候选']), 1)

    def test_layers(self):
        data = ziwei_reading.LAYERS['星']
        self.assertEqual(set(data), set(ziwei_reading.STARS))
        for star, entry in data.items():
            for view in ('男命', '女命', '夫妻宫'):
                self.assertTrue(entry['原文'][view], (star, view))
                text = ''.join(entry['解读'][view].values())
                for word in ('寿', '夭', '凶亡', '淫', '娼', '注定', '必然'):
                    self.assertNotIn(word, text, (star, view))
        topics = ziwei_reading.RESEARCH['话题']
        for entry in data.values():
            self.assertTrue(set(entry['研究话题']) <= set(topics))
            for view in ('男命', '女命', '夫妻宫'):
                self.assertTrue(entry['解读'][view]['问问自己'].endswith('？'))
        for topic in topics.values():
            self.assertTrue(all(x['链接'].startswith('https://') for x in topic['出处']))
        c = next(c for c in Reading().charts() if c['十二宫']['命']['主星'] and c['十二宫']['夫妻']['主星'])
        both = ziwei_reading.read(c)['三层']
        one = ziwei_reading.read(c, '女')['三层']
        self.assertEqual(len(both['命宫']), 2 * len(one['命宫']))
        self.assertEqual({r['视角'] for r in one['命宫']}, {'女命'})
        reading = ziwei_reading.read(c, '女')
        short, full = ''.join(ziwei_reading.lines(reading)), ''.join(ziwei_reading.lines(reading, True))
        self.assertNotIn('原文：', short)
        self.assertIn('问问自己', short)
        self.assertIn('古人的假设', full)
        self.assertTrue(all(q not in short for q, _ in ziwei_reading.STARS.values()))

    def test_combined_rules_quote_the_source_and_match_the_chart(self):
        data = ziwei_reading.LAYERS['星']
        for star, rules in ziwei_reading.COMBOS['夫妻宫'].items():
            for rule in rules:
                self.assertIn(rule['原文'], ''.join(data[star]['原文']['夫妻宫']), (star, rule['原文']))
        for star, rules in ziwei_reading.COMBOS['命宫'].items():
            for rule in rules:
                self.assertIn(rule['原文'], ''.join(data[star]['原文'][rule['视角']]), (star, rule['原文']))
        fired = 0
        for c in Reading().charts():
            reading = ziwei_reading.read(c, '女')
            for name, key in (('命', '命宫'), ('夫妻', '夫妻宫')):
                part, palace = reading['合参'][key], c['十二宫'][name]
                if not palace['主星']:
                    self.assertEqual(part['命中'], [])
                for hit in part['命中']:
                    fired += 1
                    self.assertIn(hit['星'], palace['主星'])
                    self.assertNotEqual(hit['视角'], '男命')
                    rule = next(r for r in ziwei_reading.COMBOS[key][hit['星']] if r['原文'] == hit['原文'])
                    if '同宫' in rule:
                        self.assertIn(rule['同宫'], palace['主星'])
                    if rule.get('范围') == '本宫':
                        self.assertTrue(set(rule['见']) & set(palace['辅星'] + palace['煞星']), hit)
        for rules in ziwei_reading.COMBOS['夫妻宫'].values():
            for rule in rules:
                if '同加' in rule['原文']:
                    self.assertTrue('同宫' in rule and '见' in rule, rule['原文'])
        self.assertGreater(fired, 0)

    def test_late_zi_hour_belongs_to_the_next_day(self):
        from ziwei import chart, compute, render
        out = compute('2001-09-03T23:30', 'Asia/Shanghai')
        only, = out['候选']
        self.assertEqual(only['日界'], '晚子时按次日')
        later, = compute('2001-09-04T00:30', 'Asia/Shanghai')['候选']
        self.assertEqual(only['十二宫'], later['十二宫'])
        self.assertIn('按次日排盘', render(out))
        self.assertIn('那样命宫是' + only['当日排法命宫'], render(out))

    def test_decades_carry_calendar_years(self):
        from ziwei import compute, render
        out = compute('2001-09-03T14:00', 'Asia/Shanghai', gender='女')
        first = out['候选'][0]['运限']['大限'][0]
        self.assertEqual(first['农历年'], [2000 + first['虚岁'][0], 2000 + first['虚岁'][1]])
        self.assertIn('|农历年|', render(out))

    def test_life_body_master_and_fude_palace(self):
        from ziwei import chart
        c = chart('辛', 7, 16, '未', '巳')
        self.assertEqual(c['身主']['星'], '天机')
        self.assertIn('天机', c['十二宫'][c['身主']['宫']]['主星'])
        self.assertNotIn('身主', chart('辛', 7, 16, '未'))
        noon = ziwei_reading.read(chart('甲', 1, 1, '子', '午'))
        self.assertIn('身主是火星', noon['身主'])
        self.assertIn('另有取铃星的做法', noon['身主'])
        text = '\n'.join(ziwei_reading.lines(ziwei_reading.read(c)))
        self.assertIn('### 福德宫', text)
        self.assertIn(ziwei_reading.DOMAIN['福德'][1], text)
        fude = ziwei_reading.focus(c, '福德')
        source = c['十二宫'][fude['借自'] or '福德']['干支'][1]
        self.assertEqual(fude['亮度'], [ziwei_reading.graded(s, source) for s in fude['主星']])
        self.assertEqual(ziwei_reading.helpers(['文昌', '文曲'], ['文昌化忌']), ['文昌（同时化忌）', '文曲'])

    def test_two_clock_readings_stay_distinct(self):
        from ziwei import compute, render
        text = render(compute('1990-07-15T23:30', 'Asia/Shanghai'))
        self.assertIn('记录时间按标准时间看·子时', text)
        self.assertIn('记录时间按夏令时钟表读数看·亥时', text)
        self.assertIn('那样命宫是记录时间按标准时间看时', text)

    def test_solar_time_adds_a_chart_only_when_day_or_hour_differs(self):
        from ziwei import compute, render
        from calendar_core import TimeInputError
        west = compute('2001-09-03T11:30', 'Asia/Shanghai', longitude_east=104.07)
        clock, solar = west['候选']
        self.assertEqual([clock['时支'], solar['时支']], ['午', '巳'])
        self.assertEqual(solar['时间口径'], '按出生地太阳时看')
        text = render(west)
        self.assertIn('按钟表时间看·午时', text)
        self.assertIn('下面多给一张对照盘', text)
        near = compute('2001-09-03T12:00', 'Asia/Shanghai', longitude_east=120)
        self.assertEqual(len(near['候选']), 1)
        self.assertIn('不另排对照盘', near['太阳时提示'])
        # Just after midnight the solar reading falls in the previous evening's late 子, the same chart.
        night = compute('2001-09-03T00:30', 'Asia/Shanghai', longitude_east=104.07)
        self.assertEqual(len(night['候选']), 1)
        with self.assertRaises(TimeInputError):
            compute('2001-09-03T12:00', 'Asia/Shanghai', longitude_east=200)

    def test_person_and_work_sections_keep_harsh_verses_with_originals(self):
        from ziwei import chart
        self.assertEqual(set(ziwei_reading.TRAITS['星']), set(ziwei_reading.STARS))
        friend_like = chart('辛', 7, 16, '未', '巳')
        reading = ziwei_reading.read(friend_like, '女')
        plain = '\n'.join(ziwei_reading.lines(reading))
        full = '\n'.join(ziwei_reading.lines(reading, True))
        self.assertIn('### 你这个人', plain)
        self.assertIn('### 工作', plain)
        self.assertNotIn('#### 命宫\n\n**', plain)
        self.assertIn('原话见', full)
        hidden = [r for p in ('命宫', '夫妻宫') for rs in ziwei_reading.COMBOS[p].values()
                  for r in rs if r.get('只随原文')]
        self.assertTrue(hidden)
        for c in (chart(st, m, d, h) for st in STEMS for m in (1, 4, 7, 10) for d in (1, 15) for h in BRANCHES):
            text = '\n'.join(ziwei_reading.lines(ziwei_reading.read(c, '女')))
            for r in hidden:
                self.assertNotIn(r['白话'], text)
            weak = ziwei_reading.TRAITS['星']['巨门']['弱时']['说你']
            for name, key in (('命', '性情'),):
                for row in ziwei_reading.traits(c, name):
                    if row['星'] == '巨门':
                        stars, borrowed = ziwei_reading.main_stars(c['十二宫'], name)
                        branch = c['十二宫'][borrowed or name]['干支'][1]
                        self.assertEqual(row['说你'] == weak, ziwei_reading.brightness('巨门', branch) in ('陷', '不'))

    def test_palace_verses_follow_the_chart(self):
        from ziwei import chart
        c = chart('甲', 1, 6, '子', '子')
        work = ziwei_reading.palace_verses(c, '官禄')
        self.assertEqual({r['条件'] for r in work} & {'入庙', '紫微会三方', '贪狼同宫'}, {'入庙', '紫微会三方'})
        plain = '\n'.join(ziwei_reading.lines(ziwei_reading.read(c, '女')))
        for title in ('### 工作', '### 钱', '### 外出', '### 福德宫'):
            self.assertIn(title, plain)
        rules = [r for p in ziwei_reading.PALACE_VERSES['宫'].values() for rs in p.values() for r in rs]
        harsh = [r['白话'] for r in rules if r.get('只随原文')]
        self.assertTrue(harsh)
        for st in STEMS:
            for hour in BRANCHES:
                x = chart(st, 3, 9, hour)
                for name in ziwei_reading.PALACE_VERSES['宫']:
                    lines = ziwei_reading.verse_lines(ziwei_reading.palace_verses(x, name))
                    self.assertFalse(any(h == line.split('（')[0][len('- 书里说：'):] for h in harsh for line in lines
                                         if not any(r['白话'] == h and not r.get('只随原文') for r in rules)))

    def test_empty_palace_borrows_verses_and_says_so(self):
        from ziwei import chart
        c = chart('甲', 1, 2, '卯', '子')
        self.assertFalse(c['十二宫']['财帛']['主星'])
        rows = ziwei_reading.palace_verses(c, '财帛')
        self.assertTrue(rows)
        self.assertEqual({r['借自'] for r in rows}, {'福德'})
        self.assertLessEqual({r['星'] for r in rows}, set(c['十二宫']['福德']['主星']))
        self.assertIn('借对面福德宫', ziwei_reading.verse_lines(rows)[0])

    def test_report_says_which_parts_can_be_checked(self):
        from ziwei import compute, render
        text = render(compute('2001-09-03T14:00', 'Asia/Shanghai'))
        for label in ('可核对', '书上说法', '本项目解读', '现实研究'):
            self.assertIn('- ' + label, text)
        self.assertLess(text.index('这份结果分四层'), text.index('### 你这个人'))

    def test_nature_verses_only_when_the_chart_meets_them(self):
        from ziwei import chart
        met = missed = 0
        for stem in STEMS:
            for hour in BRANCHES:
                c = chart(stem, 4, 12, hour)
                rows = ziwei_reading.palace_verses(c, '命')
                text = '\n'.join(ziwei_reading.lines(ziwei_reading.read(c, '女')))
                for row in rows:
                    self.assertIn(row['白话'], text)
                met, missed = met + bool(rows), missed + (not rows)
        self.assertTrue(met and missed)

    def test_brightness_table_and_conditions(self):
        table = ziwei_reading.BRIGHTNESS['表']
        self.assertEqual(len(table), 20)
        self.assertTrue(all(set(v) == set('子丑寅卯辰巳午未申酉戌亥') for v in table.values()))
        self.assertEqual(ziwei_reading.brightness('太阳', '卯'), '庙')
        self.assertEqual(ziwei_reading.brightness('太阳', '子'), '陷')
        self.assertIsNone(ziwei_reading.brightness('左辅', '子'))
        self.assertIn('MIT License', ziwei_reading.BRIGHTNESS['许可声明'])
        seen = 0
        for c in Reading().charts():
            part = ziwei_reading.read(c, '女')['合参']['命宫']
            for hit in part['命中']:
                rule = next(r for r in ziwei_reading.COMBOS['命宫'][hit['星']] if r['原文'] == hit['原文'])
                if '亮度' in rule:
                    seen += 1
                    self.assertIn(ziwei_reading.brightness(hit['星'], c['十二宫']['命']['干支'][1]), rule['亮度'])
        self.assertGreater(seen, 0)

    def test_around_and_empty_spouse_palace(self):
        c = next(c for c in Reading().charts() if not c['十二宫']['夫妻']['主星'])
        reading = ziwei_reading.read(c)
        self.assertEqual([r['宫'] for r in reading['三方四正']['夫妻宫']], ['夫妻', '官禄', '迁移', '福德'])
        self.assertEqual([r['宫'] for r in reading['三方四正']['命宫']], ['命', '迁移', '财帛', '官禄'])
        borrowed = reading['三层']['夫妻宫']
        self.assertEqual([r['星'] for r in borrowed], c['十二宫']['官禄']['主星'])
        self.assertTrue(borrowed and all(r['借自'] == '官禄' for r in borrowed))
        self.assertIn('借对面官禄宫', ''.join(ziwei_reading.lines(reading)))

    def test_quoted_phrases_come_from_that_entry(self):
        import re
        # Quoted words that are not claims about what the entry's verses say.
        loose = {'受封', '压过', '超凡入圣', '性异常', '女人乐守绣房', '日月', '性格刚强多志气', '旺夫贵子',
                 '果断又聪明、气高志大', '偏出众', '操持过丈夫', '益子', '旺夫益子', '陷地', '刑夫', '不免刑夫',
                 '异常', '克己', '主', '暗', '贞洁'}
        for star, entry in ziwei_reading.LAYERS['星'].items():
            for view, reading in entry['解读'].items():
                source = ''.join(entry['原文'][view])
                for phrase in re.findall('“([^”]+)”', reading['今天的读法']):
                    self.assertTrue(phrase in source or phrase in loose, (star, view, phrase))

    def test_period_reading_covers_every_palace_without_events(self):
        c = next(iter(Reading().charts()))
        for gender in ('男', '女'):
            from ziwei import periods as build
            periods = build(dict(c, 农历年=('甲', '子'), 农历年数=1984), gender, [2026, 2027])
            reading = ziwei_reading.period_reading(c, periods)
            text = ''.join(ziwei_reading.period_reading_lines(reading))
            self.assertEqual([y['农历年'] for y in reading['流年']], [2026, 2027])
            self.assertTrue(reading['大限'])
            for word in ('寿', '凶亡', '注定', '必然', '一定会'):
                self.assertNotIn(word, text)
        self.assertEqual(set(ziwei_reading.DOMAIN), set(ziwei_reading.ORDER))

    def test_minor_quotes_cover_all_but_dikong(self):
        from ziwei import minor_stars
        aux, harm = minor_stars('辛', '巳', 7, '未')
        self.assertEqual(set(aux) | set(harm), set(ziwei_reading.MINOR) | {'地空'})

    def test_boundary_hint(self):
        from ziwei import compute
        self.assertIn('交界提示', compute('2001-09-03T14:50', 'Asia/Shanghai'))
        self.assertNotIn('交界提示', compute('2001-09-03T14:00', 'Asia/Shanghai'))


if __name__ == '__main__':
    unittest.main()
