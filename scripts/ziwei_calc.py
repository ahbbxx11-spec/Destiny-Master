# -*- coding: utf-8 -*-
"""紫微斗数排盘引擎（基于 py-iztro）。

用法:
    python3 scripts/ziwei_calc.py "YYYY-MM-DD HH:MM" "男|女"

说明:
    iztro 的 timeIndex 取值为 0-12，其中 0 为早子时（00:00-00:59），
    12 为晚子时（23:00-23:59）。二者排出的命盘不同，故 23 点整之后
    必须取 12 而非回绕为 0。
"""

import json
import sys

VALID_GENDER = {"男", "女"}


def hour_to_time_index(hour):
    """公历小时 -> iztro timeIndex（0-12，12 为晚子时）。"""
    if not 0 <= hour <= 23:
        raise ValueError(f"小时超出范围：{hour}")
    return (hour + 1) // 2


def calculate_ziwei(date_str, gender):
    if gender not in VALID_GENDER:
        raise ValueError(f"无法识别的性别：{gender}（应为 男 或 女）")

    try:
        ymd, hm = date_str.split(" ")
        hour = int(hm.split(":")[0])
    except (ValueError, IndexError) as exc:
        raise ValueError(f"时间格式应为 'YYYY-MM-DD HH:MM'，收到：{date_str!r}") from exc

    # 延迟导入，使 hour_to_time_index 在未安装 py-iztro 时依然可用（便于测试）
    from py_iztro import Astro

    time_index = hour_to_time_index(hour)
    astro = Astro()
    result = astro.by_solar(ymd, time_index, gender)

    return {
        "status": "success",
        "input": {"solar": date_str, "gender": gender, "time_index": time_index},
        "chart": json.loads(result.model_dump_json(by_alias=True)),
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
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
