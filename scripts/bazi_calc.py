# -*- coding: utf-8 -*-
"""八字排盘引擎。

输出四柱干支、地支藏干、十神、纳音、地势（长生十二宫）、旬空、
命宫/身宫/胎元，以及推演大运流年所必需的大运序列与流年干支。

用法:
    python3 scripts/bazi_calc.py "YYYY-MM-DD HH:MM" "男|女" [流年起始年份]

说明:
    - 时间一律为标准阳历（公历），精确到分钟。
    - 若出生于 23:00-23:59（晚子时），日柱取法两派并存，
      本脚本默认从「日柱不换日」一派，同时在 late_zi_note 中
      给出另一派的日柱，供解盘时自行取舍。
"""

import json
import sys
from datetime import datetime

from lunar_python import Solar

PILLARS = ("year", "month", "day", "time")
LIUNIAN_WINDOW = 10  # 默认输出的流年年数


def _gender_code(gender):
    """lunar-python 约定：1 为男，0 为女。"""
    if gender in ("男", "male", "M", "m", "1"):
        return 1
    if gender in ("女", "female", "F", "f", "0"):
        return 0
    raise ValueError(f"无法识别的性别：{gender}（应为 男 或 女）")


def _pillar_block(ec):
    """按柱汇总干支、藏干、十神、纳音、地势。"""
    block = {}
    for p in PILLARS:
        cap = p.capitalize()
        ganzhi = getattr(ec, f"get{cap}")()
        item = {
            "ganzhi": ganzhi,
            "gan": ganzhi[0],
            "zhi": ganzhi[1],
            "wuxing": getattr(ec, f"get{cap}WuXing")(),
            "nayin": getattr(ec, f"get{cap}NaYin")(),
            "hide_gan": getattr(ec, f"get{cap}HideGan")(),
            "shishen_zhi": getattr(ec, f"get{cap}ShiShenZhi")(),
            "dishi": getattr(ec, f"get{cap}DiShi")(),
            "xun_kong": getattr(ec, f"get{cap}XunKong")(),
        }
        # 日干即日主本身，不自成十神
        if p != "day":
            item["shishen_gan"] = getattr(ec, f"get{cap}ShiShenGan")()
        else:
            item["shishen_gan"] = "日主"
        block[p] = item
    return block


def _da_yun_block(ec, gender_code, liunian_from):
    """大运序列，并为覆盖 liunian_from 的那一步大运展开流年。"""
    yun = ec.getYun(gender_code)
    start_solar = yun.getStartSolar()

    da_yun_list = []
    current = None
    for dy in yun.getDaYun():
        ganzhi = dy.getGanZhi()
        if not ganzhi:
            # 首项为起运前的童限，无干支，跳过
            continue
        entry = {
            "ganzhi": ganzhi,
            "gan": ganzhi[0],
            "zhi": ganzhi[1],
            "start_age": dy.getStartAge(),
            "end_age": dy.getEndAge(),
            "start_year": dy.getStartYear(),
            "end_year": dy.getEndYear(),
            "xun_kong": dy.getXunKong(),
        }
        da_yun_list.append(entry)
        if current is None and dy.getStartYear() <= liunian_from <= dy.getEndYear():
            current = dy

    liu_nian = []
    if current is not None:
        for ln in current.getLiuNian():
            if liunian_from <= ln.getYear() < liunian_from + LIUNIAN_WINDOW:
                liu_nian.append({
                    "year": ln.getYear(),
                    "age": ln.getAge(),
                    "ganzhi": ln.getGanZhi(),
                    "xun_kong": ln.getXunKong(),
                })

    return {
        "qi_yun_date": start_solar.toYmd(),
        "qi_yun_desc": f"出生后 {yun.getStartYear()} 年 {yun.getStartMonth()} 个月 {yun.getStartDay()} 天起运",
        "da_yun": da_yun_list,
        "liu_nian_from": liunian_from,
        "liu_nian": liu_nian,
        "current_da_yun": current.getGanZhi() if current is not None else None,
    }


def calculate_bazi(date_str, gender, liunian_from=None):
    gender_code = _gender_code(gender)
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
    if liunian_from is None:
        liunian_from = datetime.now().year

    solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    lunar = solar.getLunar()
    ec = lunar.getEightChar()

    result = {
        "status": "success",
        "solar_date": solar.toYmdHms(),
        "lunar_date": lunar.toString(),
        "gender": gender,
        "day_master": ec.getDayGan(),
        "day_master_wuxing": ec.getDayWuXing()[0],
        "pillars": _pillar_block(ec),
        "ming_gong": ec.getMingGong(),
        "shen_gong": ec.getShenGong(),
        "tai_yuan": ec.getTaiYuan(),
        "yun": _da_yun_block(ec, gender_code, liunian_from),
    }

    # 晚子时：日柱取法两派并存，显式给出另一派结果，避免解盘时臆断
    if dt.hour == 23:
        alt = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0) \
            .getLunar().getEightChar()
        alt.setSect(1)
        result["late_zi_note"] = {
            "说明": "出生于晚子时（23:00-23:59），日柱取法分两派。",
            "本盘所用（日柱不换日）": ec.getDay(),
            "另一派（日柱进为次日）": alt.getDay(),
            "提示": "本盘日柱与时柱按不换日一派并列时，可能不合五鼠遁，属流派差异而非排盘错误；"
                    "若采信换日一派，请以 alt 日柱重排十神。",
        }

    # 为向后兼容保留的扁平字段
    result["bazi"] = {p: result["pillars"][p]["ganzhi"] for p in PILLARS}
    result["wuxing"] = {p: result["pillars"][p]["wuxing"] for p in PILLARS}

    return result


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps({
            "status": "error",
            "message": "Usage: python3 scripts/bazi_calc.py 'YYYY-MM-DD HH:MM' '男|女' [流年起始年份]",
        }, ensure_ascii=False))
        sys.exit(1)

    try:
        start_year = int(sys.argv[3]) if len(sys.argv) > 3 else None
        out = calculate_bazi(sys.argv[1], sys.argv[2], start_year)
    except Exception as exc:  # noqa: BLE001 - 统一以 JSON 形式回传错误
        out = {"status": "error", "message": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(1)

    print(json.dumps(out, ensure_ascii=False, indent=2))
