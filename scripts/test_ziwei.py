"""紫微命令行回归测试。子进程从项目外启动，以验证路径、退出码和标准输出。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import ziwei_calc
else:
    import ziwei_calc


CLI = Path(__file__).resolve().with_name("ziwei_calc.py")
BIRTH = "1990-05-04 14:30"


class ZiweiCLI(unittest.TestCase):
    def run_cli(self, *args, code=0, isolated=False):
        command = [sys.executable, "-B"]
        if isolated:
            command.extend(["-E", "-S"])  # 不读取 PYTHONPATH 和 site-packages
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([*command, str(CLI), *args], cwd=folder,
                                    capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(result.returncode, code, (result.stderr + result.stdout)[:400])
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "error" if code else "success")
        if code:
            self.assertTrue(data["message"])
            self.assertNotIn("chart", data)
        return data

    def test_real_cli_chart(self):
        result = self.run_cli(BIRTH, "男")
        self.assertEqual(result["input"], {"solar": BIRTH, "gender": "男", "time_index": 7})
        chart = result["chart"]
        self.assertEqual(chart["earthlyBranchOfSoulPalace"], "戌")
        self.assertEqual(chart["earthlyBranchOfBodyPalace"], "子")
        self.assertEqual(sorted(p["index"] for p in chart["palaces"]), list(range(12)))
        self.assertNotIn("rawDates", chart)
        for palace in chart["palaces"]:
            self.assertEqual(len(palace["decadal"]["range"]), 2)
            for group in ("majorStars", "minorStars", "adjectiveStars"):
                for star in palace[group]:
                    self.assertIn("brightness", star)
                    self.assertIn("mutagen", star)

    def test_zi_hour_boundaries(self):
        for time, index, label in [("00:59", 0, "早子时"), ("22:59", 11, "亥时"), ("23:00", 12, "晚子时")]:
            with self.subTest(time=time):
                result = self.run_cli("1990-05-04 " + time, "女")
                self.assertEqual(result["input"]["time_index"], index)
                self.assertEqual(result["chart"]["time"], label)
                self.assertEqual(result["chart"]["gender"], "女")

    def test_invalid_arguments(self):
        for args in [(), (BIRTH, "男", "extra"), (BIRTH, "X"),
                     ("2026-02-29 12:00", "女"), ("1990-05-04 23:60", "男")]:
            with self.subTest(args=args):
                self.run_cli(*args, code=1)

    def test_missing_package(self):
        result = self.run_cli(BIRTH, "男", code=1, isolated=True)
        self.assertIn("py-iztro", result["message"])

    def test_no_pythonmonkey_import(self):
        with patch.dict(sys.modules, {"pythonmonkey": None}):
            result = ziwei_calc.calculate_ziwei(date_str=BIRTH, gender="男")
        self.assertEqual(result, self.run_cli(BIRTH, "男"))

    def test_missing_node(self):
        with patch.object(ziwei_calc.shutil, "which", return_value=None):
            with self.assertRaisesRegex(ValueError, "Node.js"):
                ziwei_calc.calculate_ziwei(BIRTH, "男")

    def test_node_failure(self):
        for failure, message in [(subprocess.TimeoutExpired("node", 8), "超时"),
                                 (subprocess.CalledProcessError(-9, "node"), "进程未完成")]:
            with self.subTest(failure=failure), patch.object(subprocess, "run", side_effect=failure):
                with self.assertRaisesRegex(ValueError, message):
                    ziwei_calc.calculate_ziwei(BIRTH, "男")

    def test_invalid_result(self):
        chart = self.run_cli(BIRTH, "男")["chart"]
        chart["palaces"][0]["index"] = chart["palaces"][1]["index"]
        for output, message in [("{}", "不完整的数据"), (json.dumps(chart), "十二宫不完整")]:
            response = subprocess.CompletedProcess("node", 0, stdout=output)
            with self.subTest(message=message), patch.object(subprocess, "run", return_value=response):
                with self.assertRaisesRegex(ValueError, message):
                    ziwei_calc.calculate_ziwei(BIRTH, "男")


if __name__ == "__main__":
    unittest.main(verbosity=2)
