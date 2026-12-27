# -*- coding: utf-8 -*-
"""命令行和工作台共用的紫微斗数排盘引擎（py-iztro + Node.js）。

用法:
    python3 scripts/ziwei_calc.py "YYYY-MM-DD HH:MM" "男|女"

说明:
    iztro 的 timeIndex 取值为 0-12，其中 0 为早子时（00:00-00:59），
    12 为晚子时（23:00-23:59）。二者排出的命盘不同，故 23 点整之后
    必须取 12 而非回绕为 0。
"""

import json
import shutil
import subprocess
import sys
from datetime import datetime
from importlib.util import find_spec
from pathlib import Path

VALID_GENDER = {"男", "女"}


def hour_to_time_index(hour):
    """公历小时 -> iztro timeIndex（0-12，12 为晚子时）。"""
    if not 0 <= hour <= 23:
        raise ValueError(f"小时超出范围：{hour}")
    return (hour + 1) // 2


def _iztro_library():
    # 只定位顶层包。导入 py_iztro 或查找其子模块都会启动 PythonMonkey。
    package = find_spec("py_iztro")
    if not package or not package.origin:
        raise ValueError("紫微排盘需要 py-iztro，请使用已安装项目依赖的 Python 环境。")
    libraries = list((Path(package.origin).parent / "res").glob("iztro-*.min.js"))
    if len(libraries) != 1 or not libraries[0].is_file():
        raise ValueError("无法确定 py-iztro 的排盘资源，请检查安装版本。")
    return libraries[0].resolve()


def _chart(date, index, gender):
    library = _iztro_library()
    node = shutil.which("node") or shutil.which("node", path="/opt/homebrew/bin:/usr/local/bin")
    if not node:
        raise ValueError("紫微排盘需要 Node.js，请确认已安装并能运行 node。")

    # 延迟加载，单独计算时辰索引无需安装排盘依赖。
    try:
        if __package__:
            from .ziwei_schema import Chart
        else:
            from ziwei_schema import Chart
    except ImportError as exc:
        raise ValueError("无法载入紫微数据模型，请按 scripts/requirements.txt 安装依赖。") from exc

    args = [node, str(Path(__file__).resolve().with_name("ziwei.js")), str(library)]
    try:
        result = subprocess.run(args, input=json.dumps([date, index, gender]),
                                capture_output=True, encoding="utf-8", timeout=8, check=True)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("紫微排盘超时，请稍后重试。") from exc
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("紫微排盘进程未完成，请核对出生资料和本地 Node.js、py-iztro 环境。") from exc

    try:
        chart = Chart.model_validate_json(result.stdout)
    except ValueError as exc:
        raise ValueError("紫微排盘返回了不完整的数据，请核对引擎版本。") from exc
    if len(chart.palaces) != 12 or {p.index for p in chart.palaces} != set(range(12)):
        raise ValueError("紫微十二宫不完整，请核对出生时间。")
    return chart.model_dump(mode="json")


def calculate_ziwei(date_str, gender):
    if not isinstance(gender, str) or gender not in VALID_GENDER:
        raise ValueError("紫微排盘的性别应为男或女。")
    try:
        when = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
    except (TypeError, ValueError) as exc:
        raise ValueError("请提供有效的公历出生时间，格式为 YYYY-MM-DD HH:MM。") from exc

    time_index = hour_to_time_index(when.hour)
    return {
        "status": "success",
        "input": {"solar": date_str, "gender": gender, "time_index": time_index},
        "chart": _chart(when.date().isoformat(), time_index, gender),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(json.dumps({
            "status": "error",
            "message": "Usage: python3 scripts/ziwei_calc.py 'YYYY-MM-DD HH:MM' '男|女'",
        }, ensure_ascii=False))
        sys.exit(1)

    try:
        out = calculate_ziwei(sys.argv[1], sys.argv[2])
    except Exception as exc:  # noqa: BLE001 - 统一以 JSON 形式回传错误
        print(json.dumps({"status": "error", "message": f"{type(exc).__name__}: {exc}"},
                         ensure_ascii=False, indent=2))
        sys.exit(1)

    print(json.dumps(out, ensure_ascii=False, indent=2))
