#!/usr/bin/env python3
"""西方热带黄道十二宫查询、太阳换座核验、已知星盘落座统计。"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone

# 依黄经递增。分类与守护星按 Wiley《An Astrological Overview》表 1-2、1-4。
# 各宫起点的中气按香港天文台《二十四节气》表一、图二。
SIGNS = (
    # 星座、英文、起点、传统守护星、现代另用守护星
    ("白羊", "Aries", "春分", "火星", None),
    ("金牛", "Taurus", "谷雨", "金星", None),
    ("双子", "Gemini", "小满", "水星", None),
    ("巨蟹", "Cancer", "夏至", "月亮", None),
    ("狮子", "Leo", "大暑", "太阳", None),
    ("处女", "Virgo", "处暑", "水星", None),
    ("天秤", "Libra", "秋分", "金星", None),
    ("天蝎", "Scorpio", "霜降", "火星", "冥王星"),
    ("射手", "Sagittarius", "小雪", "木星", None),
    ("摩羯", "Capricorn", "冬至", "土星", None),
    ("水瓶", "Aquarius", "大寒", "土星", "天王星"),
    ("双鱼", "Pisces", "雨水", "木星", "海王星"),
)
ELEMENTS = ("火象", "土象", "风象", "水象")
MODES = ("基本", "固定", "变动")
ALIASES = {"牡羊": "白羊", "人马": "射手", "室女": "处女", "宝瓶": "水瓶",
           "山羊": "摩羯", "天平": "天秤", "魔羯": "摩羯"}
BODIES = ("太阳", "月亮", "水星", "金星", "火星", "木星", "土星", "天王星", "海王星", "冥王星")
ANGLES = ("上升", "天顶")
POINT_ALIASES = {"ASC": "上升", "MC": "天顶", "上升点": "上升", "上升星座": "上升"}
CST = timezone(timedelta(hours=8))
GUARD = timedelta(minutes=2)  # 项目复核窗口，非天文误差上界


def profile(index):
    name, en, term, ruler, modern = SIGNS[index]
    return {
        "sign": name + "座", "english": en, "element": ELEMENTS[index % 4],
        "modality": MODES[index % 3], "polarity": ("阳性", "阴性")[index % 2],
        "opposite": SIGNS[(index + 6) % 12][0] + "座",
        "traditional_ruler": ruler, "modern_ruler": modern or ruler,
        "start_longitude_deg": index * 30, "start_term": term,
    }


def sign_info(value):
    name = value.strip().lower()
    if name.endswith("座"):
        name = name[:-1]
    name = ALIASES.get(name, name)
    for i, (cn, en, *_) in enumerate(SIGNS):
        if name in (cn, en.lower()):
            return profile(i)
    raise ValueError(f"无法识别星座「{value}」，请使用十二星座的中文名或英文名")


def lookup(query=None):
    rows = [profile(i) for i in range(12)]
    if not query:
        return rows
    query = query.strip()
    if query in ("火", "土", "风", "水"):
        query += "象"
    if query in ELEMENTS + MODES:
        return [row for row in rows if query in (row["element"], row["modality"])]
    return [sign_info(query)]


def placements(items):
    """只按已提供的点位计数。角点与天体分别列示。"""
    points = {}
    for item in items:
        point, sep, value = item.partition("=")
        point = point.strip().upper()
        point = POINT_ALIASES.get(point, point)
        if not sep or point not in BODIES + ANGLES:
            raise ValueError(f"点位格式或名称有误「{item}」，示例：太阳=金牛 月亮=巨蟹 上升=水瓶")
        if point in points:
            raise ValueError(f"点位重复：{point}，请先核对同一张盘的资料")
        points[point] = sign_info(value)
    if not points:
        raise ValueError("至少提供一个已知点位")

    warnings = []
    if "太阳" in points:
        for body, limit in (("水星", 28), ("金星", 48)):
            if body not in points:
                continue
            # 黄经只知各自的 30° 区间，检查圆周上两个区间最小可能的间隔。
            delta = abs(points[body]["start_longitude_deg"] - points["太阳"]["start_longitude_deg"])
            gap = max(0, min(delta, 360 - delta) - 30)
            if gap > limit:
                warnings.append(f"待核验：{body}与太阳所在区间至少相隔 {gap}°，"
                                f"超过{body}约 {limit}° 的最大离日角。请核对是否来自同一张地心本命盘。")

    def count(names):
        selected = [v for k, v in points.items() if k in names]
        return {"total": len(selected),
                "elements": {e: sum(p["element"] == e for p in selected) for e in ELEMENTS},
                "modalities": {m: sum(p["modality"] == m for p in selected) for m in MODES}}

    return {"warnings": warnings, "points": points, "bodies": count(BODIES), "angles": count(ANGLES),
            "scope": "只统计输入的落座，每项计一次。上升、天顶另列。零表示所给点位中未见该类。原始落座未经星历复算。"}


def parse_zone(label):
    if label in ("UTC", "Z"):
        return timezone.utc
    match = re.fullmatch(r"([+-])(\d{2}):(\d{2})", label)
    if match:
        sign, hours, minutes = match.groups()
        total = int(hours) * 60 + int(minutes)
        if int(minutes) >= 60 or total > 14 * 60:
            raise ValueError("请核对出生时的 UTC 偏移")
        return timezone(timedelta(minutes=total if sign == "+" else -total))
    if "/" not in label:
        raise ValueError("时区可用 +08:00、UTC 或 Asia/Shanghai 等地区名，避免使用缩写")
    try:
        from zoneinfo import ZoneInfo
    except ImportError as exc:
        raise ValueError("地区时区需要 Python 3.9+，也可提供当时的明确偏移量") from exc
    try:
        return ZoneInfo(label)
    except (ValueError, KeyError) as exc:
        raise ValueError(f"找不到时区「{label}」，请核对名称或提供当时的 UTC 偏移") from exc


def local_times(dt, zone):
    """时钟回拨时保留两种时刻，跳时产生的无效输入不能自动归一化。"""
    valid = set()
    for fold in (0, 1):
        moment = dt.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        if moment.astimezone(zone).replace(tzinfo=None) == dt:
            valid.add(moment)
    return sorted(valid)


def time_window(birth, tz):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?", birth):
        raise ValueError("请提供公历 YYYY-MM-DD、YYYY-MM-DD HH:MM 或 YYYY-MM-DD HH:MM:SS")
    start = datetime.fromisoformat(birth)
    date_only = len(birth) == 10
    precision = {10: 86400, 16: 60, 19: 1}[len(birth)]
    end = start + timedelta(seconds=precision - 1)
    if tz is None:
        # 未知时区时扩大可能区间，不读取运行机器的当前时区。
        return (start.replace(tzinfo=timezone(timedelta(hours=14))).astimezone(CST),
                end.replace(tzinfo=timezone(timedelta(hours=-14))).astimezone(CST), None)
    zone = parse_zone(tz)
    starts = local_times(start, zone)
    ends = local_times(end, zone)
    if not starts or not ends:
        raise ValueError("所给当地时刻或日期端点因时区变更不存在，请核对当地时间或提供准确 UTC 偏移")
    if not date_only and (len(starts) != 1 or len(ends) != 1):
        raise ValueError("当地时钟回拨使这个时间出现两次，请提供当时的 UTC 偏移")
    return starts[0].astimezone(CST), ends[-1].astimezone(CST), zone


def solar_sector(instant):
    """查询给定瞬间之前最近的中气（含该瞬间），统一用固定 UTC+8。"""
    from lunar_python import Solar

    local = instant.astimezone(CST).replace(tzinfo=None)
    term = Solar.fromDate(local).getLunar().getPrevQi(whole_day=False)
    if term is None:
        raise ValueError("历法库未返回中气，换座时间待核验")
    for index, (_, _, name, *_) in enumerate(SIGNS):
        if name == term.getName():
            stamp = datetime.fromisoformat(term.getSolar().toYmdHms()).replace(tzinfo=CST)
            if not timedelta(0) <= local - stamp.replace(tzinfo=None) < timedelta(days=33):
                raise ValueError("中气时刻超出预期，换座时间待核验")
            return index, stamp
    raise ValueError(f"历法库中气名称待核验：{term.getName()}")


def sun_sign(birth, tz=None):
    first, last, zone = time_window(birth, tz)
    # 中气表精度到秒，getPrevQi 含查询瞬间。左右两个复核端点都应保留候选。
    left, entered = solar_sector(first - GUARD - timedelta(seconds=1))
    right, boundary = solar_sector(last + GUARD)
    result = {
        "birth": birth, "timezone": tz, "system": "热带黄道",
        "source": "lunar-python 中气时刻（固定 UTC+08:00）",
        "guard_minutes": int(GUARD.total_seconds() / 60),
        "window_utc8": [first.isoformat(), last.isoformat()],
    }
    if zone is None:
        result["zone_note"] = "时区未提供，以 UTC−14 至 UTC+14 保守包围可能时刻，分界用 UTC+08:00 展示。"
    if left == right:
        result.update({"resolution": "single", "sun": profile(left),
                       "entered_at": entered.astimezone(zone or CST).isoformat()})
    else:
        if (left + 1) % 12 != right:
            raise ValueError("历法库中气顺序待核验")
        result.update({"resolution": "uncertain", "sun": None,
                       "candidates": [profile(left), profile(right)],
                       "transition_term": SIGNS[right][2],
                       "transition_at": boundary.astimezone(zone or CST).isoformat(),
                       "note": "不确定。可能时段与换座或其前后两分钟复核窗口相交。请核对出生时刻、时区和星历。"})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    query = sub.add_parser("lookup", help="查询星座、元素或模式，不填列出十二星座")
    query.add_argument("query", nargs="?")
    sun = sub.add_parser("sun", help="由公历日期或当地出生时间判断太阳星座")
    sun.add_argument("birth")
    sun.add_argument("--tz", help="出生地时区名或当时的 UTC 偏移，例如 Asia/Shanghai、+08:00、--tz=-05:00")
    chart = sub.add_parser("chart", help="统计已知落座，例：太阳=白羊 月亮=巨蟹 上升=天秤")
    chart.add_argument("placements", nargs="+")
    args = parser.parse_args()
    try:
        if args.action == "lookup":
            result = {"signs": lookup(args.query)}
        elif args.action == "sun":
            result = sun_sign(args.birth, args.tz)
        else:
            result = placements(args.placements)
    except (ValueError, ImportError, OverflowError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"status": "success", **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
