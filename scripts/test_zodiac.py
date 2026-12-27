"""西方占星独立测试。运行 python3 scripts/test_zodiac.py，不加载紫微引擎。"""
import json
import subprocess
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "western-astrology-skill" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import zodiac as z

# 香港天文台 2026 年中气时间，UTC+8（公布到分钟）。
# https://www.hko.gov.hk/tc/gts/astron2026/files/2026SolarTerms24.pdf
TERMS = (
    ("大寒", "01-20 09:45", "水瓶"), ("雨水", "02-18 23:52", "双鱼"),
    ("春分", "03-20 22:46", "白羊"), ("谷雨", "04-20 09:39", "金牛"),
    ("小满", "05-21 08:37", "双子"), ("夏至", "06-21 16:25", "巨蟹"),
    ("大暑", "07-23 03:13", "狮子"), ("处暑", "08-23 10:19", "处女"),
    ("秋分", "09-23 08:05", "天秤"), ("霜降", "10-23 17:38", "天蝎"),
    ("小雪", "11-22 15:23", "射手"), ("冬至", "12-22 04:50", "摩羯"),
)


class Classifications(unittest.TestCase):
    def test_element_and_mode_matrix(self):
        groups = {"火象": ["白羊", "狮子", "射手"], "土象": ["摩羯", "金牛", "处女"],
                  "风象": ["天秤", "水瓶", "双子"], "水象": ["巨蟹", "天蝎", "双鱼"]}
        self.assertEqual(len(z.lookup()), 12)
        for element, group in groups.items():
            self.assertCountEqual([s["sign"] for s in z.lookup(element)], [n + "座" for n in group])
            for name, mode in zip(group, ("基本", "固定", "变动")):
                p = z.sign_info(name)
                self.assertEqual(p["modality"], mode)
                self.assertEqual(p["polarity"], "阳性" if element in ("火象", "风象") else "阴性")
                self.assertIn(p, z.lookup(mode))
                opp = z.sign_info(p["opposite"])
                self.assertEqual(abs(opp["start_longitude_deg"] - p["start_longitude_deg"]), 180)
                self.assertEqual(opp["opposite"], p["sign"])

    def test_aliases_and_rulers(self):
        self.assertEqual(z.sign_info("Aquarius"), z.sign_info("宝瓶座"))
        self.assertEqual(z.sign_info("人马")["sign"], "射手座")
        for name, old, new in (("天蝎", "火星", "冥王星"), ("水瓶", "土星", "天王星"),
                               ("双鱼", "木星", "海王星"), ("巨蟹", "月亮", "月亮")):
            row = z.sign_info(name)
            self.assertEqual((row["traditional_ruler"], row["modern_ruler"]), (old, new))

    def test_tally(self):
        chart = z.placements(["太阳=白羊", "月亮=狮子", "金星=双鱼", "ASC=双子", "天顶=双鱼"])
        self.assertEqual(chart["bodies"]["elements"], {"火象": 2, "土象": 0, "风象": 0, "水象": 1})
        self.assertEqual(chart["bodies"]["modalities"], {"基本": 1, "固定": 1, "变动": 1})
        self.assertEqual(chart["angles"]["total"], 2)
        self.assertEqual(chart["angles"]["elements"]["风象"], 1)
        self.assertEqual(chart["warnings"], [])

    def test_check_solar_elongation(self):
        self.assertEqual(len(z.placements(["太阳=白羊", "水星=双子", "金星=天秤"])["warnings"]), 2)
        self.assertFalse(z.placements(["太阳=白羊", "水星=双鱼", "金星=水瓶"])["warnings"])
        self.assertFalse(z.placements(["金星=天秤"])["warnings"])

    def test_bad_chart(self):
        for items in ([], ["上升=天秤", "ASC=双子"], ["太阳=蛇夫"], ["水星"], ["其他=射手"]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                z.placements(items)


class SunSigns(unittest.TestCase):
    def test_hko_all_12_boundaries(self):
        for i, (term, date, name) in enumerate(TERMS):
            with self.subTest(term=term):
                expected = datetime.fromisoformat("2026-" + date + ":00+08:00")
                info = z.sun_sign(expected.strftime("%Y-%m-%d"), "+08:00")
                self.assertEqual(info["resolution"], "uncertain")
                self.assertIsNone(info["sun"])
                self.assertEqual(info["transition_term"], term)
                self.assertEqual([x["sign"] for x in info["candidates"]],
                                 [TERMS[i - 1][2] + "座", name + "座"])
                actual = datetime.fromisoformat(info["transition_at"])
                self.assertLessEqual(abs((actual - expected).total_seconds()), 60)
                for delta, sign in [(-10, TERMS[i - 1][2]), (10, name)]:
                    stamp = (expected + timedelta(minutes=delta)).strftime("%Y-%m-%d %H:%M")
                    self.assertEqual(z.sun_sign(stamp, "+08:00")["sun"]["sign"], sign + "座")

    def test_guard_is_symmetric(self):
        boundary = datetime.fromisoformat(z.sun_sign("2026-03-20", "+08:00")["transition_at"])
        for delta in (-121, -120, -1, 0, 1, 120, 121):
            stamp = (boundary + timedelta(seconds=delta)).strftime("%Y-%m-%d %H:%M:%S")
            result = z.sun_sign(stamp, "+08:00")
            self.assertEqual(result["resolution"], "uncertain" if abs(delta) <= 120 else "single")

    def test_calendar_date_changes_by_year(self):
        # https://www.hko.gov.hk/tc/gts/astron2024/files/2024SolarTerms24.pdf
        # https://www.hko.gov.hk/tc/gts/astron2025/files/2025SolarTerms24.pdf
        self.assertEqual(z.sun_sign("2024-08-22 23:30", "+08:00")["sun"]["sign"], "处女座")
        self.assertEqual(z.sun_sign("2025-08-22 23:30", "+08:00")["sun"]["sign"], "狮子座")
        self.assertEqual(z.sun_sign("2026-01-01")["sun"]["sign"], "摩羯座")

    def test_local_date_and_utc(self):
        self.assertEqual(z.sun_sign("2025-12-21", "+09:00")["sun"]["sign"], "射手座")
        self.assertEqual(z.sun_sign("2025-12-22", "+09:00")["resolution"], "uncertain")
        self.assertEqual(z.sun_sign("2026-03-20 15:00", "UTC")["sun"],
                         z.sun_sign("2026-03-20 23:00", "+08:00")["sun"])
        self.assertEqual(z.sun_sign("2026-03-20 23:00")["resolution"], "uncertain")
        self.assertEqual(z.sun_sign("2024-02-29")["sun"]["sign"], "双鱼座")

    @unittest.skipIf(sys.version_info < (3, 9), "地区名需要 Python 3.9+")
    def test_dst_ambiguous_or_missing(self):
        for t in ["2024-03-10 02:30", "2024-11-03 01:30"]:
            with self.assertRaises(ValueError):
                z.sun_sign(t, "America/New_York")
        self.assertEqual(z.sun_sign("2026-03-20 23:30", "Asia/Shanghai")["sun"]["sign"], "白羊座")

    def test_bad_birth(self):
        for date, zone in [("2026-02-29", "UTC"), ("03-20", None), ("2026-05-20", "+09:68"),
                           ("2026-03-20", "CST"), ("2026-03-20 25:00", "+08:00")]:
            with self.subTest(date=date, zone=zone), self.assertRaises(ValueError):
                z.sun_sign(date, zone)

    def test_cli_invalid_input(self):
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "zodiac.py"), "lookup", "不存在"],
                             capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout)["status"], "error")


if __name__ == "__main__":
    unittest.main(verbosity=2)
