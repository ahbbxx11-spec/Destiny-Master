"""在系统分配的本机端口测试 UI 接口。运行 ./venv/bin/python3 -B scripts/test_ui_api.py。"""
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "webapp"))
import server

BIRTH = {"birth": "1990-05-04 14:30", "gender": "男"}
PAIR = json.loads((ROOT / "western-astrology-skill/assets/example-pair.json").read_text(encoding="utf-8"))


class LocalUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.thread = Thread(target=cls.service.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = "http://127.0.0.1:" + str(cls.service.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.service.shutdown()
        cls.service.server_close()
        cls.thread.join(timeout=1)

    def request(self, path, payload=None, *, status=200, headers=None, method=None):
        client = HTTPConnection(*self.service.server_address, timeout=15)
        try:
            settings = {"Content-Type": "application/json", "Origin": self.origin, **(headers or {})}
            if payload is not None and not isinstance(payload, bytes):
                payload = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            verb = method or ("GET" if payload is None else "POST")
            client.request(verb, path, payload, settings)
            response = client.getresponse()
            raw = response.read().decode("utf-8")
            self.assertEqual(response.status, status, raw[:240])
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
            if verb == "HEAD" or not response.getheader("Content-Type").startswith("application/json"):
                return raw
            data = json.loads(raw)
            self.assertEqual(data["status"], "error" if status >= 400 else "success")
            return data
        finally:
            client.close()

    def calc(self, mode, **kwargs):
        return self.request("/api/calculate", {"mode": mode, **kwargs})

    def test_chinese_charts(self):
        self.assertEqual(self.calc("bazi", **BIRTH, year="2026")["bazi"]["day"], "己巳")
        qimen = self.calc("qimen", birth="2026-07-27T14:30")
        self.assertEqual(len(qimen["palaces"]), 9)
        ziwei = self.calc("ziwei", **BIRTH)["chart"]
        self.assertEqual(len(ziwei["palaces"]), 12)
        self.assertEqual(ziwei["earthlyBranchOfSoulPalace"], "戌")
        self.assertEqual(ziwei["earthlyBranchOfBodyPalace"], "子")

    def test_name_filters_and_no_local_corpus(self):
        data = self.calc("name", **BIRTH, surname="张", count="3", elements=["水", "木"],
                         style="清雅", corpus_path="README.md", avoid_chars="远")
        self.assertEqual(len(data["candidates"]), 3)
        self.assertEqual(data["bazi_basis"]["target_elements"], ["水", "木"])
        self.assertTrue(all("远" not in x["name"] for x in data["candidates"]))
        self.assertIsNone(data["corpus"]["path"])

    def test_calendar_and_home(self):
        self.assertEqual(self.calc("huangli", date="2026-03-20")["日期"]["公历"], "2026-03-20")
        info = self.calc("fengshui", birth_year="1990", gender="女", orientation="朝135°", year=2026)
        self.assertEqual(info["house_info"]["sitting_degree"], 315)
        self.assertEqual(info["yearly_flying_stars"]["year"], 2026)

    def test_western_charts(self):
        self.assertEqual(len(self.calc("zodiac", query="火象")["signs"]), 3)
        self.assertEqual(self.calc("sun", date="2026-03-20", tz="+08:00")["resolution"], "uncertain")
        natal = self.calc("natal", person=PAIR["a"], houses="whole")
        self.assertEqual(natal["settings"]["house_system"], "whole")
        self.assertEqual(len(natal["houses"]), 12)
        synastry = self.calc("synastry", **PAIR, orbs={"60": 3})
        self.assertEqual(synastry["settings"]["orbs"]["60"], 3)
        self.assertIn("a_in_b", synastry["overlays"])
        self.assertIn("b_in_a", synastry["overlays"])

    def test_html_and_escaping(self):
        page = self.request("/api/report", {"mode": "natal", "person": dict(PAIR["b"], label="<b>案</b>")})
        self.assertIn("&lt;b&gt;案&lt;/b&gt;", page)
        self.assertEqual(page.count("<svg "), 1)
        self.assertEqual(self.request("/api/report", {"mode": "synastry", **PAIR}).count("<svg "), 3)
        self.request("/api/report", {"mode": "bazi", **BIRTH}, status=400)

    def test_bad_parameters(self):
        for payload in ({"mode": "未定义"}, {"mode": "bazi", "gender": "男", "birth": "2026-02-30 12:30"},
                        {"mode": "huangli", "date": ""}, {"mode": "qimen", "birth": "2024-10-20"},
                        {"mode": "name", **BIRTH, "surname": "张", "count": 99},
                        {"mode": "ziwei", **BIRTH, "gender": "x"},
                        {"mode": "synastry", "a": PAIR["a"]},
                        {"mode": "natal", "person": dict(PAIR["b"], tz="")},
                        {"mode": "fengshui", "gender": "男", "birth_year": "1990", "orientation": "大门朝东"}):
            with self.subTest(payload=payload):
                self.assertTrue(self.request("/api/calculate", payload, status=422)["message"])

    def test_http_boundaries(self):
        self.assertEqual(self.request("/api/health")["service"], "destiny-master")
        self.request("/api/health", headers={"Host": "different.invalid"}, status=403)
        self.request("/api/calculate", {}, headers={"Origin": "https://other.invalid"}, status=403)
        self.request("/api/calculate", {}, headers={"Content-Type": "text/plain"}, status=415)
        self.request("/api/calculate", b"[" * 1200, status=400)
        self.request("/api/calculate", [], status=400)
        self.request("/api/calculate", {"long": "a" * server.MAX_BODY}, status=413)

    def test_static_files(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(server, "STATIC", Path(folder).resolve() / "static"):
            server.STATIC.mkdir()
            (server.STATIC / "index.html").write_text("星盘", encoding="utf-8")
            (Path(folder) / "other.html").write_text("outside static", encoding="utf-8")
            (server.STATIC / "link.html").symlink_to(Path(folder) / "other.html")
            self.assertEqual(self.request("/"), "星盘")
            self.assertEqual(self.request("/index.html?v=2"), "星盘")
            self.assertEqual(self.request("/index.html", method="HEAD"), "")
            for path in ("/link.html", "/%2e%2e/other.html", "/../other.html", "/api/", "/server.py"):
                self.request(path, status=404)

    def test_card_archive(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(server, "SOCIAL", Path(folder).resolve()):
            archive = server.SOCIAL
            for day in ["2026-09/2026-09-13", "2026-12-18", "2026-12-19"]:
                directory = archive / day
                directory.mkdir(parents=True)
                for n in (1, 2):
                    (directory / f"{day[-5:]}-card-0{n}.png").write_bytes(b"archive")
            link = archive / "2026-12-19/12-19-card-01.png"
            link.unlink()
            link.symlink_to(archive / "2026-12-18/12-18-card-01.png")
            self.assertEqual(self.request("/api/cards")["dates"], ["2026-09-13", "2026-12-18"])
            self.assertEqual(self.request("/api/cards/2026-09-13/1.png"), "archive")
            self.request("/api/cards/2026-12-19/1.png", status=404)
            self.request("/api/cards/2026-12-18/captions.md", status=404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
