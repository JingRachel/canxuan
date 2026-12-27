"""Public-preview CLI smoke tests. All inputs are synthetic."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "canxuan" / "scripts"
CASES = {
    "pillars": {"年干": "甲", "月支": "寅", "日干": "甲", "时支": "子"},
    "calendar_core": {"local": "2024-02-04T16:27", "zone": "Asia/Hong_Kong"},
    "bazi_compare": {"local": "2024-02-04T16:27", "zone": "Asia/Hong_Kong"},
    "solar_clocks": {
        "local": "2024-07-01T13:30", "zone": "America/New_York",
        "longitude_east": -75,
    },
    "time_window": {
        "start": "2024-02-05T22:59", "end": "2024-02-06T00:01",
        "zone": "Asia/Hong_Kong", "bazi": True,
    },
}


def invoke(name, data, env=None, no_site=False):
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    args = [sys.executable, "-B", "-X", "utf8"]
    if no_site:
        args.append("-S")
    return subprocess.run(
        [*args, str(SCRIPTS / (name + ".py"))],
        input=payload, encoding="utf-8", capture_output=True, env=env, timeout=20,
    )


class PublicPreviewCLI(unittest.TestCase):
    def test_valid_examples(self):
        outputs = {}
        for name, data in CASES.items():
            with self.subTest(name=name):
                result = invoke(name, data)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                outputs[name] = json.loads(result.stdout)
        self.assertEqual(outputs["pillars"], {"月柱": "丙寅", "时柱": "甲子"})
        self.assertIsNone(outputs["calendar_core"]["节气区间起点"])
        self.assertTrue(outputs["bazi_compare"]["交节待核"])
        self.assertEqual(outputs["solar_clocks"]["地方平太阳时"]["时支"], "午")
        self.assertEqual(outputs["time_window"]["单一秒数"], 3720)
        self.assertEqual(len(outputs["time_window"]["区间"]), 3)

    def test_unknown_fields_do_not_echo(self):
        for name, data in CASES.items():
            with self.subTest(name=name):
                result = invoke(name, dict(data, unknown="SYNTHETIC_CANARY"))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("SYNTHETIC_CANARY", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_duplicate_fields_do_not_echo(self):
        for name, data in CASES.items():
            with self.subTest(name=name):
                first_key = next(iter(data))
                payload = "{" + json.dumps(first_key) + ':"SYNTHETIC_CANARY",' + json.dumps(data, ensure_ascii=False)[1:]
                result = invoke(name, payload)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("SYNTHETIC_CANARY", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_missing_timezone_database(self):
        env = dict(os.environ, PYTHONTZPATH="")
        for name, data in CASES.items():
            if name == "pillars":
                continue
            with self.subTest(name=name):
                result = invoke(name, data, env, no_site=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("IANA", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                utc_result = invoke(name, dict(data, zone="UTC"), env, no_site=True)
                self.assertEqual(utc_result.returncode, 0, utc_result.stderr)
                self.assertIsInstance(json.loads(utc_result.stdout), dict)
