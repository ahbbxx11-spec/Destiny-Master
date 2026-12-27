"""用公开事件盘核对西方占星排盘。运行 ./venv/bin/python3 scripts/test_astro_references.py。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "western-astrology-skill" / "scripts"))
import astro


# Astrodienst 论坛归档中的两张日食事件盘，采用热带黄道、Placidus 宫制。
# A：Washington, DC，2019-12-26 00:14 当地时间，原图标注 05:14 UT。
# https://www.astro.com/forarch/pdf/1568038465.pdf#page=3
# B：Greenwich，2023-10-14 18:56 当地时间，原图标注 17:56 UT。
# https://www.astro.com/forarch/pdf/1669818082.pdf#page=18
A = dict(birth="2019-12-26 00:14", tz="America/New_York", lat=38 + 54 / 60,
         lon=-(77 + 2 / 60), label="A")
B = dict(birth="2023-10-14 18:56", tz="Europe/London", lat=51 + 28 / 60 + 37 / 3600,
         lon=0, label="B")
NAMES = ("太阳", "月亮", "水星", "金星", "火星", "木星", "土星", "天王星", "海王星", "冥王星")

# 把原表星座内的度数加上星座起始黄经，保留原表的分、秒。
LONGITUDES = {
    "A": [(274, 6, 54), (274, 7, 20), (265, 21, 17), (307, 18, 39), (234, 30, 7),
          (275, 20, 15), (290, 43, 23), (32, 45, 30), (346, 9, 42), (292, 11, 49)],
    "B": [(201, 7, 36), (201, 8, 0), (197, 10, 47), (155, 2, 37), (211, 44, 40),
          (43, 1, 59), (330, 52, 13), (52, 13, 42), (355, 36, 5), (297, 53, 43)],
}
RETROGRADE = {"A": {"天王星"}, "B": {"木星", "土星", "天王星", "海王星"}}

# 原盘标出 1、2、3、10、11、12 宫头。2、3、11、12 宫头只印至分。
CUSPS = {
    "A": {1: (184, 45, 5), 2: (211, 28), 3: (242, 6),
          10: (95, 24, 10), 11: (128, 34), 12: (158, 46)},
    "B": {1: (46, 53, 48), 2: (74, 16), 3: (92, 45),
          10: (290, 21, 31), 11: (311, 56), 12: (346, 26)},
}

# 以下落宫与相位为按上方原盘数据独立换算的预期值，非出版者另附的合盘。
HOUSES = {
    "A": (3, 3, 3, 4, 2, 3, 4, 8, 6, 4),
    "B": (6, 6, 6, 5, 6, 12, 11, 1, 12, 10),
    "a_in_b": (9, 9, 8, 10, 7, 9, 10, 12, 11, 10),
    "b_in_a": (1, 1, 1, 11, 2, 8, 5, 8, 6, 4),
}


def degrees(d, m, s=0):
    return d + m / 60 + s / 3600


class PublishedCharts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.charts = {"A": astro.natal(**A), "B": astro.natal(**B)}
        cls.pair = astro.synastry(A, B)

    def test_time_zones(self):
        self.assertEqual(self.charts["A"]["input"]["utc"], "2019-12-26T05:14:00+00:00")
        self.assertEqual(self.charts["B"]["input"]["utc"], "2023-10-14T17:56:00+00:00")

    def test_ten_bodies_and_direction(self):
        for label, chart in self.charts.items():
            for i, name in enumerate(NAMES):
                with self.subTest(chart=label, body=name):
                    body = chart["bodies"][name]
                    expected = degrees(*LONGITUDES[label][i])
                    self.assertAlmostEqual(body["longitude"], expected, delta=3 / 3600)
                    self.assertEqual(body["house"], HOUSES[label][i])
                    # 原表以 r 标明逆行，只能据此核对黄经速度的方向。
                    reverse = name in RETROGRADE[label]
                    self.assertIs(body["retrograde"], reverse)
                    self.assertGreater(body["speed"] * (-1 if reverse else 1), 0)

    def test_angles_and_all_cusps(self):
        for label, chart in self.charts.items():
            houses = {c["number"]: c["longitude"] for c in chart["houses"]}
            self.assertEqual(len(chart["houses"]), 12)
            self.assertEqual(set(houses), set(range(1, 13)))
            for number, dms in CUSPS[label].items():
                start = degrees(*dms)
                tolerance = 3 / 3600 if len(dms) == 3 else 1 / 60
                opposite = (number + 5) % 12 + 1
                with self.subTest(chart=label, cusp=number):
                    self.assertAlmostEqual(houses[number], start, delta=tolerance)
                    self.assertAlmostEqual(houses[opposite], (start + 180) % 360, delta=tolerance)
            for angle, source, offset in (("ASC", 1, 0), ("DSC", 1, 180),
                                          ("MC", 10, 0), ("IC", 10, 180)):
                with self.subTest(chart=label, angle=angle):
                    value = (degrees(*CUSPS[label][source]) + offset) % 360
                    self.assertAlmostEqual(chart["angles"][angle]["longitude"], value, delta=3 / 3600)

    def test_two_way_house_overlays(self):
        for direction in ("a_in_b", "b_in_a"):
            with self.subTest(direction=direction):
                positions = self.pair["overlays"][direction]
                self.assertEqual(tuple(positions[n] for n in NAMES), HOUSES[direction])

    def test_inter_chart_aspects(self):
        for left, right, angle, dms in (
            ("冥王星", "天王星", 120, (120, 1, 53)),
            ("木星", "金星", 120, (120, 17, 38)),
            ("水星", "海王星", 90, (90, 14, 48)),
            ("土星", "太阳", 90, (89, 35, 47)),
            ("天王星", "火星", 180, (178, 59, 10)),
            ("天王星", "土星", 60, (61, 53, 17)),
        ):
            with self.subTest(a=left, b=right):
                found = [x for x in self.pair["aspects"] if (x["a"], x["b"]) == (left, right)]
                self.assertEqual(len(found), 1)
                item = found[0]
                self.assertEqual(item["angle"], angle)
                sep = degrees(*dms)
                self.assertAlmostEqual(item["separation"], sep, delta=6 / 3600)
                self.assertAlmostEqual(item["orb"], abs(sep - angle), delta=6 / 3600)


if __name__ == "__main__":
    unittest.main(verbosity=2)
