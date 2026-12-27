#!/usr/bin/env python3
"""西方热带黄道本命盘、双人比较盘。默认输出 JSON，可同时生成离线 HTML。"""
import argparse
import itertools
import json
import math
from datetime import datetime
from pathlib import Path
import re
import sys

import zodiac

HOUSE_CODES = {"placidus": b"P", "whole": b"W", "equal": b"E"}
HOUSE_NAMES = {"placidus": "Placidus", "whole": "整宫制", "equal": "等宫制"}
ASPECTS = {0: "合相", 60: "六合", 90: "刑相", 120: "拱相", 180: "对冲"}
DEFAULT_ORBS = {0: 8, 60: 4, 90: 6, 120: 6, 180: 8}
AXES = ("ASC", "MC")  # 下降、天底为反向轴，不再重复计算相位。
INPUT_FIELDS = ("birth", "tz", "lat", "lon", "label")


def ephemeris():
    try:
        import swisseph as swe
    except ImportError as exc:
        raise ValueError("当前 Python 缺少 pyswisseph。请使用项目 venv 或安装本技能的 requirements.txt。") from exc
    swe.set_ephe_path(None)
    return swe


def number(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name}必须为有限数值")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name}必须为数值") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name}必须为有限数值")
    return result


def birth_input(birth, tz, lat, lon, label):
    if not isinstance(birth, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?", birth):
        raise ValueError("排盘需要当地公历出生日期和时间，格式 YYYY-MM-DD HH:MM，可带秒。仅有日期请用 zodiac.py sun。")
    if not isinstance(tz, str) or not tz.strip():
        raise ValueError("请提供出生地时区名或当时的 UTC 偏移量")
    if not isinstance(label, str) or not label.strip() or not label.isprintable():
        raise ValueError("盘名须为非空单行文字")
    lat, lon = number(lat, "纬度"), number(lon, "经度")
    if not -90 < lat < 90 or not -180 <= lon <= 180:
        raise ValueError("纬度须在南北极之间，经度须为 -180 至 180 度，南纬和西经用负值")
    zone = zodiac.parse_zone(tz)
    try:
        local = datetime.fromisoformat(birth)
    except ValueError as exc:
        raise ValueError("公历日期或时刻无效") from exc
    candidates = zodiac.local_times(local, zone)
    if not candidates:
        raise ValueError("该地区的当地时刻不存在，请核对夏令时跳时和出生记录")
    if len(candidates) != 1:
        raise ValueError("该时刻因时钟回拨对应两个瞬间，请改用出生时实际的 UTC 偏移")
    utc = candidates[0]
    return {"label": label.strip(), "birth": birth, "tz": tz, "lat": lat, "lon": lon,
            "local": utc.astimezone(zone).isoformat(), "utc": utc.isoformat()}, utc


def point(longitude):
    lon = longitude % 360
    sign = zodiac.profile(int(lon // 30))
    return {"longitude": lon, "degree": lon % 30, **sign}


def house_of(longitude, cusps):
    """以黄经投影划分宫位，宫头归新宫；处理跨零和对轴浮点尾差。"""
    for i, start in enumerate(cusps):
        if abs((longitude - start + 180) % 360 - 180) < 1e-9:
            return i + 1
    for i, start in enumerate(cusps):
        if (longitude - start) % 360 < (cusps[(i+1) % 12] - start) % 360:
            return i + 1
    raise ValueError("宫头数据异常，无法确定落宫")


def orb_settings(overrides=None):
    result = DEFAULT_ORBS.copy()
    for angle, orb in (overrides or {}).items():
        if isinstance(angle, str) and angle.isdigit():
            angle = int(angle)
        if angle not in ASPECTS:
            raise ValueError(f"未知相位角度 {angle}")
        value = number(orb, "容许度")
        if not 0 <= value < 15:
            raise ValueError("相位容许度须在 0° 至 15° 之间，不含 15°，以避免相邻相位区间重叠")
        result[angle] = value
    return result


def aspect_points(chart):
    return {**chart["bodies"], **{k: chart["angles"][k] for k in AXES}}


def aspects(left, right=None, orbs=None):
    """本命盘只取无序对。比较盘的两个端点各有归属，同名点也要检查。"""
    limits = orb_settings(orbs)
    pairs = (itertools.combinations(left.items(), 2) if right is None else
             itertools.product(left.items(), right.items()))
    result = []
    for (a, p), (b, q) in pairs:
        diff = (q["longitude"] - p["longitude"] + 180) % 360 - 180
        sep = abs(diff)
        angle = min(ASPECTS, key=lambda deg: abs(deg - sep))
        orb = abs(sep - angle)
        if orb > limits[angle] + 1e-10:
            continue
        row = {"a": a, "b": b, "name": ASPECTS[angle], "angle": angle,
               "separation": sep, "orb": orb, "limit": limits[angle]}
        if right is None and "speed" in p and "speed" in q:
            change = (q["speed"] - p["speed"]) * (1 if diff >= 0 else -1)
            row["phase"] = ("正相" if orb < 1e-8 else "近乎静止" if abs(change) < 1e-8
                            else "入相" if (sep - angle) * change < 0 else "出相")
        result.append(row)
    return sorted(result, key=lambda r: (r["orb"], r["a"], r["b"]))


def natal(birth, tz, lat, lon, label="本命盘", *, houses="placidus", orbs=None):
    data, utc = birth_input(birth, tz, lat, lon, label)
    if houses not in HOUSE_CODES:
        raise ValueError("宫制请选择 placidus、whole 或 equal")
    limits = orb_settings(orbs)
    swe = ephemeris()
    flags = swe.FLG_MOSEPH | swe.FLG_SPEED
    try:
        tt, ut = swe.utc_to_jd(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second, swe.GREG_CAL)
        ids = (swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS, swe.JUPITER,
               swe.SATURN, swe.URANUS, swe.NEPTUNE, swe.PLUTO)
        bodies = {}
        for name, key in zip(zodiac.BODIES, ids):
            pos, actual = swe.calc_ut(ut, key, flags)
            if actual & flags != flags or not all(math.isfinite(x) for x in pos):
                raise ValueError(f"{name}星历返回标志或坐标异常，未生成排盘")
            bodies[name] = {**point(pos[0]), "latitude": pos[1], "distance_au": pos[2],
                            "speed": pos[3], "retrograde": pos[3] < 0}
    except swe.Error as exc:
        raise ValueError(f"星历计算失败，请核对出生日期和星历范围。{exc}") from exc
    try:
        cusps, axes = swe.houses_ex(ut, data["lat"], data["lon"], HOUSE_CODES[houses])
    except swe.Error as exc:
        hint = "高纬地区可明确改用 --houses whole 或 --houses equal。" if houses == "placidus" else ""
        raise ValueError(f"{HOUSE_NAMES[houses]} 无法计算该时地的宫头，未切换宫制。{hint}") from exc
    widths = [(cusps[(i+1) % 12] - cusp) % 360 for i, cusp in enumerate(cusps)]
    if len(cusps) != 12 or min(widths) <= 0 or not math.isclose(sum(widths), 360, abs_tol=1e-7):
        raise ValueError("宫头顺序异常，请核对纬度及宫制")
    angles = {"ASC": point(axes[0]), "MC": point(axes[1]),
              "DSC": point(axes[0] + 180), "IC": point(axes[1] + 180)}
    for p in (*bodies.values(), *angles.values()):
        p["house"] = house_of(p["longitude"], cusps)
    house_list = []
    for i, cusp in enumerate(cusps, 1):
        info = point(cusp)
        house_list.append({"number": i, **info, "span": widths[i-1],
                           "occupants": [k for k, p in bodies.items() if p["house"] == i],
                           "ruler_house": bodies[info["traditional_ruler"]]["house"],
                           "modern_ruler_house": bodies[info["modern_ruler"]]["house"]})
    settings = {"zodiac": "热带黄道", "ephemeris": "Swiss Ephemeris / Moshier",
                "version": swe.version, "frame": "地心视黄经", "house_system": houses,
                "house_assignment": "黄经投影，含本宫宫头，不含下宫宫头",
                "orbs": {str(a): val for a, val in limits.items()}}
    chart = {"status": "success", "kind": "natal", "input": data, "settings": settings,
             "jd_ut1": ut, "jd_tt": tt, "bodies": bodies, "angles": angles, "houses": house_list}
    points = aspect_points(chart)
    chart["aspects"] = aspects(points, orbs=limits)
    counts = zodiac.placements([k + "=" + p["sign"] for k, p in points.items()])
    chart["distribution"] = {key: counts[key] for key in ("bodies", "angles")}
    return chart


def checked_person(person, default):
    if not isinstance(person, dict) or set(person) - set(INPUT_FIELDS):
        raise ValueError(f"{default} 资料应包含 birth、tz、lat、lon，另可给 label")
    missing = [k for k in INPUT_FIELDS[:-1] if person.get(k) is None]
    if missing:
        raise ValueError(f"{default} 缺少 {', '.join(missing)}，无法可靠计算宫位")
    return {"label": default, **person}


def synastry(a, b, *, houses="placidus", orbs=None):
    charts = []
    for key, person in (("A", a), ("B", b)):
        try:
            charts.append(natal(**checked_person(person, key), houses=houses, orbs=orbs))
        except ValueError as exc:
            raise ValueError(f"{key} 盘 · {exc}") from exc
    first, second = charts

    def overlay(source, target):
        cusps = [h["longitude"] for h in target["houses"]]
        return {k: house_of(p["longitude"], cusps) for k, p in aspect_points(source).items()}

    return {"status": "success", "kind": "synastry", "settings": first["settings"],
            "a": first, "b": second,
            "aspects": aspects(aspect_points(first), aspect_points(second), orbs),
            "overlays": {"a_in_b": overlay(first, second), "b_in_a": overlay(second, first)}}


def parse_orbs(spec):
    result = {}
    if spec is not None:
        for pair in spec.split(","):
            angle, sep, value = pair.partition("=")
            if not sep or not angle.strip().isdigit() or int(angle) in result:
                raise ValueError("容许度示例：--orbs 0=6,60=3,90=5,120=5,180=6，角度不可重复")
            result[int(angle)] = value
    return orb_settings(result)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="kind", required=True)
    for name, prefixes, title in (("natal", [""], "本命盘"), ("synastry", ["a-", "b-"], "双人比较盘")):
        cmd = commands.add_parser(name, help=title)
        for prefix in prefixes:
            for key, detail in zip(INPUT_FIELDS, ("当地公历 YYYY-MM-DD HH:MM", "地区时区或 UTC 偏移",
                                                  "北纬为正", "东经为正", "显示名称，可省略")):
                cmd.add_argument("--" + prefix + key, help=detail)
        cmd.add_argument("--input", help="读取 JSON 文件，传 - 从标准输入读取")
        cmd.add_argument("--houses", default="placidus", choices=HOUSE_CODES, help="默认 Placidus，whole 整宫，equal 等宫")
        cmd.add_argument("--orbs", help="按角度设置容许度，例如 0=6,60=3")
        cmd.add_argument("--html", type=Path, help="生成离线盘面报告")
        cmd.add_argument("--json-out", type=Path, help="将数据保存到 JSON 文件")
    args = parser.parse_args()
    single = args.kind == "natal"
    def fields(prefix):
        return {k: getattr(args, prefix+k) for k in INPUT_FIELDS if getattr(args, prefix+k) is not None}

    obj = fields("") if single else {"a": fields("a_"), "b": fields("b_")}
    if args.input is not None:
        if (single and obj) or (not single and any(obj.values())):
            raise ValueError("--input 和命令行出生信息请任选一种")
        obj = json.loads(sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8"))
    opts = {"houses": args.houses, "orbs": parse_orbs(args.orbs)}
    if single:
        data = natal(**checked_person(obj, "本命盘"), **opts)
    else:
        if not isinstance(obj, dict) or set(obj) != {"a", "b"}:
            raise ValueError("双人比较盘 JSON 顶层需要 a、b 两份出生资料")
        data = synastry(obj["a"], obj["b"], **opts)
    encoded = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    outputs = {}
    if args.html:
        from chart_report import render_report
        outputs[args.html] = render_report(data)
    if args.json_out:
        outputs[args.json_out] = encoded
    if args.html and args.html.suffix.lower() not in (".htm", ".html"):
        raise ValueError("HTML 报告文件名请以 .html 或 .htm 结尾")
    if args.json_out and args.json_out.suffix.lower() != ".json":
        raise ValueError("数据文件名请以 .json 结尾")
    if args.input and args.input != "-" and any(t.resolve() == Path(args.input).resolve() for t in outputs):
        raise ValueError("输入与输出文件不能同名")
    for target, content in outputs.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    if args.json_out is None:
        sys.stdout.write(encoded)
    else:
        print(json.dumps({"status": "success", "files": list(map(str, outputs))}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        cli()
    except (ValueError, OverflowError, OSError, ImportError) as error:
        print(json.dumps({"status": "error", "message": str(error)}, ensure_ascii=False))
        sys.exit(1)
