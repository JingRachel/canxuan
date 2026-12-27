import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'canxuan'
sys.path.insert(0, str(ROOT / 'scripts'))
import reasons


def quotes(value):
    if isinstance(value, dict):
        if isinstance(value.get('原文'), str) and value['原文']:
            yield value['原文']
        for item in value.values():
            yield from quotes(item)
    elif isinstance(value, list):
        for item in value:
            yield from quotes(item)


class Reasons(unittest.TestCase):
    def test_every_verse_shown_from_the_verse_files_has_a_reason_or_says_none(self):
        for name in ('qizheng_verses', 'ziwei_combos', 'xingpan'):
            data = json.loads((ROOT / 'references' / f'{name}.json').read_text(encoding='utf-8'))
            missing = [q for q in quotes(data) if not reasons.why(q)]
            self.assertEqual(missing, [], name)

    def test_unknown_line_adds_nothing(self):
        self.assertEqual(reasons.why('没有这一句'), '')


if __name__ == '__main__':
    unittest.main()
