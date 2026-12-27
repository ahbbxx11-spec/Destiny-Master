"""本命和比较盘的边界、输入、离线输出与星图验证。"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "western-astrology-skill"
sys.path.insert(0, str(SKILL / "scripts"))
import astro
import chart_report

PAIR = json.loads((SKILL / "assets/example-pair.json").read_text(encoding="utf-8"))
A, B = PAIR["a"], PAIR["b"]


class CalculationTests(unittest.TestCase):
    def test_exact_cusp_and_wrap(self):
        cusps = [(359 + 30*i) % 360 for i in range(12)]
        for i, x in enumerate(cusps):
            self.assertEqual(astro.house_of(x, cusps), i+1)
            self.assertEqual(astro.house_of(x - 0.001, cusps), i or 12)
        self.assertEqual(astro.house_of(0, cusps), 1)
        self.assertEqual(astro.point(360)["sign"], "白羊座")
        self.assertEqual(astro.point(-0.1)["sign"], "双鱼座")

    def test_three_systems(self):
        p, w, e = [astro.natal(**A, houses=k) for k in ("placidus", "whole", "equal")]
        self.assertEqual(p["angles"]["MC"]["house"], 10)
        self.assertEqual(w["houses"][0]["longitude"], 180)
        self.assertEqual(e["houses"][0]["longitude"], p["angles"]["ASC"]["longitude"])
        self.assertNotAlmostEqual(e["houses"][9]["longitude"], e["angles"]["MC"]["longitude"])
        for chart in (p, w, e):
            self.assertAlmostEqual(sum(h["span"] for h in chart["houses"]), 360)
            self.assertCountEqual([name for h in chart["houses"] for name in h["occupants"]], astro.zodiac.BODIES)
            for key in chart["angles"]:
                self.assertEqual(chart["angles"][key]["longitude"], p["angles"][key]["longitude"])
            for house in chart["houses"]:
                self.assertEqual(house["ruler_house"], chart["bodies"][house["traditional_ruler"]]["house"])
            self.assertEqual(chart["distribution"]["bodies"]["total"], 10)
            self.assertEqual(chart["distribution"]["angles"]["total"], 2)
        for chart in (w, e):
            for house in chart["houses"]:
                self.assertAlmostEqual(house["span"], 30)

    def test_reject_bad_location_and_time(self):
        for field, value in (("lat", 90), ("lon", -181), ("lat", True), ("lat", float("nan")),
                             ("lon", "inf"), ("birth", "2026-03-20"), ("birth", "2024-11-03 01:30"),
                             ("birth", "2024-03-10 02:30"), ("birth", "2023-02-29 11:25"),
                             ("tz", "CST"), ("tz", ""), ("tz", "Foo/Missing")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                astro.natal(**{**A, field: value})
        with self.assertRaisesRegex(ValueError, "B.*lon"):
            astro.synastry(A, {k: v for k, v in B.items() if k != "lon"})

    def test_fold_offsets_select_distinct_instants(self):
        one, two = [astro.natal(**dict(A, birth="2024-11-03 01:30", tz=tz))
                    for tz in ("-04:00", "-05:00")]
        self.assertAlmostEqual((two["jd_ut1"] - one["jd_ut1"]) * 24, 1, places=5)
        self.assertNotAlmostEqual(one["angles"]["ASC"]["longitude"], two["angles"]["ASC"]["longitude"])

    def test_polar_error_and_explicit_choice(self):
        polar = dict(A, lat=78)
        with self.assertRaisesRegex(ValueError, "Placidus"):
            astro.natal(**polar)
        self.assertEqual(len(astro.natal(**polar, houses="whole")["houses"]), 12)
        with self.assertRaises(ValueError):
            astro.natal(**polar, houses="unverified")

    def test_aspect_wrap_phase_and_orbs(self):
        pair = {"a": {"longitude": 359, "speed": 1}, "b": {"longitude": 1, "speed": 0}}
        row, = astro.aspects(pair, orbs={0: 2})
        self.assertEqual((row["angle"], row["orb"], row["phase"]), (0, 2, "入相"))
        self.assertEqual(astro.aspects(pair, orbs={0: 1.99}), [])
        pair["a"]["speed"] = -1
        self.assertEqual(astro.aspects(pair)[0]["phase"], "出相")
        for angle in (0, 60, 90, 120, 180):
            pair["b"]["longitude"] = (359 + angle) % 360
            hit, = astro.aspects(pair)
            self.assertEqual((hit["phase"], hit["orb"], hit["angle"]), ("正相", 0, angle))
        for spec in ("60=nan", "0=-0.1", "90=15", "180=3,180=5", "120", "15=2"):
            with self.assertRaises(ValueError):
                astro.parse_orbs(spec)
        self.assertEqual(astro.parse_orbs("60=3")[60], 3)

    def test_swap_symmetry(self):
        ab, ba = astro.synastry(A, B), astro.synastry(B, A)
        self.assertEqual(ab["a"], ba["b"])
        self.assertEqual(ab["overlays"]["a_in_b"], ba["overlays"]["b_in_a"])
        self.assertEqual(ab["overlays"]["b_in_a"], ba["overlays"]["a_in_b"])
        def pairs(d, x, y):
            return {(r[x],r[y],r["angle"],round(r["orb"],8)) for r in d["aspects"]}
        self.assertEqual(pairs(ab,"a","b"), pairs(ba,"b","a"))
        self.assertTrue(all("phase" not in r for r in ab["aspects"]))
        self.assertTrue(any(r["a"] == r["b"] == "太阳" for r in astro.synastry(A,A)["aspects"]))

    def test_same_instant_different_locations(self):
        one = astro.natal(**A)
        two = astro.natal(**dict(A, lon=10))
        self.assertEqual(one["bodies"]["月亮"]["longitude"], two["bodies"]["月亮"]["longitude"])
        self.assertNotEqual(one["angles"]["ASC"]["longitude"], two["angles"]["ASC"]["longitude"])


class ReportTests(unittest.TestCase):
    def test_embedded_wheels_and_safe_labels(self):
        data = astro.synastry(dict(A, label="<x> & '测试'"), B)
        html = chart_report.render_report(data)
        self.assertIn("&lt;x&gt; &amp;", html)
        self.assertNotIn("<x>", html)
        self.assertNotIn('src="http', html)
        drawings = re.findall(r'<svg .*?</svg>', html, re.S)
        self.assertEqual(len(drawings), 3)
        for svg, d in zip(drawings, (data, data["a"], data["b"])):
            dom = ET.fromstring(svg)
            self.assertEqual(len(dom.findall('.//*[@data-angle]')), len(d["aspects"]))
            self.assertIsNone(re.search(r"\b(nan|inf)\b", svg, re.I))

    def test_json_stdin_and_html(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp)
            cmd = [sys.executable, "-B", str(SKILL/"scripts/astro.py"), "synastry", "--input", "-",
                   "--json-out", "pair.json", "--html", "pair.html", "--houses", "equal", "--orbs", "60=3"]
            run = subprocess.run(cmd, cwd=f, input=json.dumps(PAIR), text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            obj = json.loads((f/"pair.json").read_text(encoding="utf-8"))
            self.assertEqual(obj["settings"]["house_system"], "equal")
            self.assertEqual(obj["settings"]["orbs"]["60"], 3)
            self.assertIn("双人比较盘", (f/"pair.html").read_text(encoding="utf-8"))

    def test_bad_input_no_partial_report(self):
        with tempfile.TemporaryDirectory() as temp:
            cmd = [sys.executable, "-B", str(SKILL/"scripts/astro.py"), "natal", "--input", "-",
                   "--html", "invalid.html"]
            run = subprocess.run(cmd, cwd=temp, input=json.dumps(dict(A,tz="")), text=True, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(json.loads(run.stdout)["status"], "error")
            self.assertFalse(list(Path(temp).iterdir()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
