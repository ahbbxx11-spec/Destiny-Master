"""只核对本地排盘与解读输入，不调用任何生成服务。"""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "webapp"))
from reading_data import chart_facts
from server import calculate


class ReadingDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pair = json.loads((ROOT / "western-astrology-skill/assets/example-pair.json").read_text(encoding="utf-8"))
        born = {"birth": "1990-05-04 23:30", "gender": "男"}
        cls.raw = {k: calculate({"mode": k, **v}) for k, v in {
            "bazi": {**born, "year": 2029},
            "ziwei": born,
            "name": {**born, "surname": "欧阳", "count": 50, "preferred_chars": "不要透传用户原话",
                     "avoid_chars": "不要透传这段文字", "elements": "木火"},
            "natal": {"person": pair["a"]},
            "synastry": pair,
            "qimen": {"birth": "2026-07-29 00:30"},
            "fengshui": {"birth_year": 1990, "gender": "男", "orientation": "坐7.5°", "year": 2026},
            "huangli": {"date": "2026-10-18"},
        }.items()}

    def test_private_fields_and_unrecognized_metadata_excluded(self):
        def add_private_field(x):
            if isinstance(x, dict):
                for v in x.values():
                    add_private_field(v)
                x["extra_private"] = "不可转发"
            elif isinstance(x, list):
                for v in x:
                    add_private_field(v)

        for mode, raw in self.raw.items():
            with self.subTest(mode=mode):
                d = copy.deepcopy(raw)
                add_private_field(d)
                before = copy.deepcopy(d)
                facts = chart_facts(mode, d)
                self.assertEqual(before, d)
                self.assertEqual(facts, chart_facts(mode, raw))
                rendered = json.dumps(facts, ensure_ascii=False, allow_nan=False)
                for hidden in ("不可转发", "1990-05-04", "一九九〇年", "23:30", "23:00~00:00",
                               "1990-09-24", "2019-12-26", "2023-10-14", "华盛顿", "格林尼治",
                               "Europe/London", "America/New_York", "jd_ut1", "jd_tt", "不要透传"):
                    self.assertNotIn(hidden, rendered)

    def test_bazi_does_not_extend_window(self):
        d = self.raw["bazi"]
        f = chart_facts("bazi", d)
        self.assertEqual([row["year"] for row in f["yun"]["liu_nian"]],
                         [row["year"] for row in d["yun"]["liu_nian"]])
        self.assertEqual(f["pillars"]["month"]["hide_gan"], d["pillars"]["month"]["hide_gan"])
        self.assertEqual(f["late_zi_note"]["本盘所用（日柱不换日）"], d["bazi"]["day"])
        self.assertNotIn("qi_yun_date", f["yun"])

    def test_ziwei_palaces_and_mutagen(self):
        d = self.raw["ziwei"]
        f = chart_facts("ziwei", d)
        self.assertEqual(len(f["palaces"]), 12)
        for got, original in zip(f["palaces"], d["chart"]["palaces"]):
            self.assertEqual(got["name"], original["name"])
            self.assertEqual(got["decadal"]["range"], original["decadal"]["range"])
            for field in ("majorStars", "minorStars"):
                self.assertEqual([s["mutagen"] for s in got[field]], [s["mutagen"] for s in original[field]])

    def test_name_detail_limit_and_scores(self):
        d = self.raw["name"]
        f = chart_facts("name", d)
        self.assertEqual(f["input"]["surname"], "欧阳")
        self.assertEqual(f["bazi_basis"]["target_source"], "user_confirmed_xiyong")
        self.assertIn("12", f["范围"])
        self.assertEqual([c["name"] for c in f["candidates"] + f["其余候选"]], [c["name"] for c in d["candidates"]])
        for got, original in zip(f["candidates"], d["candidates"]):
            for key in ("name", "allusion", "score", "score_breakdown", "warnings"):
                self.assertEqual(got[key], original[key])
        d = calculate({"mode": "name", "birth": "2000-03-20 11:10", "surname": "张", "gender": "女"})
        self.assertEqual(chart_facts("name", d)["bazi_basis"]["target_source"], "visible_element_balance")
        self.assertNotIn("范围", chart_facts("name", d))

    def test_astro_no_mixed_charts(self):
        d = self.raw["synastry"]
        f = chart_facts("synastry", d)
        self.assertEqual(f["A"], {k: v for k, v in chart_facts("natal", self.raw["natal"]).items()
                                 if k != "settings"})
        self.assertEqual(f["overlays"], d["overlays"])
        for key in ("a", "b"):
            person = f[key.upper()]
            self.assertNotIn("input", person)
            self.assertEqual(len(person["houses"]), 12)
            self.assertEqual(person["distribution"], d[key]["distribution"])
            self.assertEqual(person["angles"]["ASC"]["degree"], d[key]["angles"]["ASC"]["degree"])
            self.assertEqual(len(person["aspects"]["行"]), len(d[key]["aspects"]))
        self.assertEqual(f["aspects"]["列"][:2], ["A盘点位", "B盘点位"])
        self.assertEqual(len(f["aspects"]["行"]), len(d["aspects"]))
        for row, aspect in zip(f["aspects"]["行"], d["aspects"]):
            self.assertEqual(row[:3], [aspect["a"], aspect["b"], aspect["name"]])
            self.assertAlmostEqual(row[3], aspect["separation"], delta=0.00005)
            self.assertAlmostEqual(row[4], aspect["orb"], delta=0.00005)

    def test_event_fields_and_compass(self):
        q = chart_facts("qimen", self.raw["qimen"])
        self.assertEqual(q["起局时间"], "2026-07-29 00:30")
        self.assertEqual(q["yong_shen"], self.raw["qimen"]["yong_shen"])
        self.assertEqual(len(q["palaces"]), 9)
        h = chart_facts("huangli", self.raw["huangli"])
        self.assertEqual(h["日期"]["公历"], "2026-10-18")
        self.assertEqual(h["宜忌"], self.raw["huangli"]["宜忌"])
        self.assertNotIn("五行穿衣", h)
        f = chart_facts("fengshui", self.raw["fengshui"])
        self.assertNotIn("birth_year", f["user_info"])
        self.assertNotIn("input", f["house_info"])
        self.assertEqual(len(f["house_info"]["sitting_mountain_candidates"]), 2)
        self.assertEqual(f["yearly_flying_stars"]["stars_position"],
                         self.raw["fengshui"]["yearly_flying_stars"]["stars_position"])

    def test_fail_closed(self):
        broken = copy.deepcopy(self.raw["bazi"])
        broken["pillars"]["day"]["ganzhi"] = {"raw_birth": "禁止传递"}
        for mode, data in [("natal", self.raw["synastry"]), ("bad", self.raw["ziwei"]),
                           ("name", {}), ("bazi", {"status": "error"}), ("bazi", broken),
                           ("bazi", self.raw["qimen"])]:
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                chart_facts(mode, data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
