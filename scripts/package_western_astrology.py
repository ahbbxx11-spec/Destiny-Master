"""将西方占星技能打包，解压后试排公开样盘，成功才替换项目安装包。"""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "western-astrology-skill"
PACKAGE = ROOT / (SKILL.name + ".skill")


def main():
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "scripts",
                    "-p", "test_astro*.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-B", "scripts/test_zodiac.py"], cwd=ROOT, check=True)
    resources = ["SKILL.md", "requirements.txt", "agents/openai.yaml", "assets/report.css",
                 "assets/report.js", "assets/example-pair.json", "references/reading.md",
                 "references/natal-synastry.md", "scripts/zodiac.py", "scripts/astro.py",
                 "scripts/astro_wheel.py", "scripts/chart_report.py"]
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        archive = folder / PACKAGE.name
        with ZipFile(archive, "w") as z:
            for name in resources:
                entry = ZipInfo(f"{SKILL.name}/{name}")
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, (SKILL/name).read_bytes(), compress_type=ZIP_DEFLATED)
        with ZipFile(archive) as z:
            z.extractall(folder)
        copy = folder / SKILL.name
        for name in resources:
            if (copy/name).read_bytes() != (SKILL/name).read_bytes():
                raise RuntimeError(f"解压后文件不一致：{name}")
        subprocess.run([sys.executable, "-B", "scripts/astro.py", "synastry", "--input",
                        "assets/example-pair.json", "--html", "example.html", "--json-out", "example.json"],
                       cwd=copy, check=True)
        data = json.loads((copy/"example.json").read_text(encoding="utf-8"))
        if (not data["aspects"] or len(data["a"]["houses"]) != 12
                or (copy/"example.html").read_text(encoding="utf-8").count("<svg ") != 3):
            raise RuntimeError("独立安装包样盘不完整")
        archive.replace(PACKAGE)
    print(f"打包并复核通过，{len(resources)} 份源码及资源 → {PACKAGE}")


if __name__ == "__main__":
    main()
