# -*- coding: utf-8 -*-
"""时家奇门遁甲排盘引擎（转盘法 / 拆补法定局）。

输出完整的九宫盘面：地盘三奇六仪、天盘九星与天盘干、八门、八神，
以及门迫、六仪击刑、入墓、空亡等断语所需的结构化标记。

用法:
    python3 scripts/qimen_calc.py "YYYY-MM-DD HH:MM"
    python3 scripts/qimen_calc.py            # 默认取当前时间
"""

import json
import sys
from datetime import datetime

from lunar_python import Solar

# --------------------------------------------------------------------------
# 基础常量
# --------------------------------------------------------------------------

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
JIAZI = [GAN[i % 10] + ZHI[i % 12] for i in range(60)]

# 九宫的方位、五行与后天八卦名
GONG_INFO = {
    1: {"gua": "坎", "direction": "北", "wuxing": "水"},
    2: {"gua": "坤", "direction": "西南", "wuxing": "土"},
    3: {"gua": "震", "direction": "东", "wuxing": "木"},
    4: {"gua": "巽", "direction": "东南", "wuxing": "木"},
    5: {"gua": "中", "direction": "中央", "wuxing": "土"},
    6: {"gua": "乾", "direction": "西北", "wuxing": "金"},
    7: {"gua": "兑", "direction": "西", "wuxing": "金"},
    8: {"gua": "艮", "direction": "东北", "wuxing": "土"},
    9: {"gua": "离", "direction": "南", "wuxing": "火"},
}

# 转盘时天盘绕行的圆周次序（后天八卦顺时针：坎-艮-震-巽-离-坤-兑-乾）
# 中五宫无天盘，其地盘之干与天禽星一并寄于坤二宫，随坤宫同步转动。
CIRCLE = [1, 8, 3, 4, 9, 2, 7, 6]
CIRCLE_INDEX = {g: i for i, g in enumerate(CIRCLE)}

# 九星、八门的本位（地盘原始落宫）
GONG_STAR = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽",
             6: "天心", 7: "天柱", 8: "天任", 9: "天英"}
GONG_MEN = {1: "休门", 2: "死门", 3: "伤门", 4: "杜门",
            6: "开门", 7: "惊门", 8: "生门", 9: "景门"}

# 八神次序（阳遁顺布，阴遁逆布）
BA_SHEN = ["值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]

STAR_WUXING = {"天蓬": "水", "天芮": "土", "天冲": "木", "天辅": "木", "天禽": "土",
               "天心": "金", "天柱": "金", "天任": "土", "天英": "火"}
MEN_WUXING = {"休门": "水", "死门": "土", "伤门": "木", "杜门": "木",
              "开门": "金", "惊门": "金", "生门": "土", "景门": "火"}
JI_MEN = {"开门", "休门", "生门"}          # 三吉门
XIONG_MEN = {"死门", "惊门", "伤门"}       # 三凶门

WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}

# 三奇六仪的布局次序（阳遁自局数宫顺行，阴遁自局数宫逆行）
SANQI_LIUYI = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]

# 六甲旬首所遁之仪
XUN_SHOU_DUN = {"甲子": "戊", "甲戌": "己", "甲申": "庚",
                "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}

# 节气对应的阴阳遁与上中下三元局数
QIMEN_JU_MAP = {
    "冬至": ("阳遁", [1, 7, 4]), "小寒": ("阳遁", [2, 8, 5]), "大寒": ("阳遁", [3, 9, 6]),
    "立春": ("阳遁", [8, 5, 2]), "雨水": ("阳遁", [9, 6, 3]), "惊蛰": ("阳遁", [1, 7, 4]),
    "春分": ("阳遁", [3, 9, 6]), "清明": ("阳遁", [4, 1, 7]), "谷雨": ("阳遁", [5, 2, 8]),
    "立夏": ("阳遁", [4, 1, 7]), "小满": ("阳遁", [5, 2, 8]), "芒种": ("阳遁", [6, 3, 9]),
    "夏至": ("阴遁", [9, 3, 6]), "小暑": ("阴遁", [8, 2, 5]), "大暑": ("阴遁", [7, 1, 4]),
    "立秋": ("阴遁", [2, 5, 8]), "处暑": ("阴遁", [1, 4, 7]), "白露": ("阴遁", [9, 3, 6]),
    "秋分": ("阴遁", [7, 1, 4]), "寒露": ("阴遁", [6, 9, 3]), "霜降": ("阴遁", [5, 8, 2]),
    "立冬": ("阴遁", [6, 9, 3]), "小雪": ("阴遁", [5, 8, 2]), "大雪": ("阴遁", [4, 7, 1])
}

# 符头地支所属之元：子午卯酉上元，寅申巳亥中元，辰戌丑未下元
FUTOU_ZHI_YUAN = {
    "子": 0, "午": 0, "卯": 0, "酉": 0,
    "寅": 1, "申": 1, "巳": 1, "亥": 1,
    "辰": 2, "戌": 2, "丑": 2, "未": 2,
}
YUAN_NAME = ["上元", "中元", "下元"]

# 地支所寄之宫（用于空亡落宫）
ZHI_GONG = {"子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
            "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6}

# 六仪击刑：仪落此宫则受刑
LIUYI_JIXING = {"戊": 3, "己": 2, "庚": 8, "辛": 9, "壬": 4, "癸": 4}

# 天干入墓之宫（木墓未→坤二，火土墓戌→乾六，金墓丑→艮八，水墓辰→巽四）
# 注：土随火墓于戌为奇门通行取法，与八字「水土同墓于辰」不同，此处从奇门。
GAN_MU_GONG = {"甲": 2, "乙": 2, "丙": 6, "丁": 6, "戊": 6,
               "己": 6, "庚": 8, "辛": 8, "壬": 4, "癸": 4}


# --------------------------------------------------------------------------
# 定局：拆补法
# --------------------------------------------------------------------------

def find_futou(day_ganzhi):
    """求符头：当日或之前最近的甲/己日干支。

    六十甲子每五日一符头（甲子、己巳、甲戌、己卯……），
    三元由「符头」的地支决定，而非当日地支本身。
    """
    idx = JIAZI.index(day_ganzhi)
    return JIAZI[(idx // 5) * 5]


def determine_ju(jieqi_name, day_ganzhi):
    """按拆补法确定阴阳遁与局数。"""
    if jieqi_name not in QIMEN_JU_MAP:
        return None, None, None, None
    dun_type, ju_list = QIMEN_JU_MAP[jieqi_name]
    futou = find_futou(day_ganzhi)
    yuan_index = FUTOU_ZHI_YUAN[futou[1]]
    return dun_type, ju_list[yuan_index], YUAN_NAME[yuan_index], futou


# --------------------------------------------------------------------------
# 排盘：转盘法
# --------------------------------------------------------------------------

def build_dipan(dun_type, ju_num):
    """布地盘三奇六仪。阳遁自局数宫顺行，阴遁自局数宫逆行。"""
    step = 1 if dun_type == "阳遁" else -1
    dipan = {}
    gong = ju_num
    for gan in SANQI_LIUYI:
        dipan[gong] = gan
        gong = (gong - 1 + step) % 9 + 1
    return dipan


def _rotate(gong, steps):
    """在八宫圆周上移动 steps 步（可为负）。"""
    return CIRCLE[(CIRCLE_INDEX[gong] + steps) % 8]


def _to_outer(gong):
    """中五宫寄坤二宫。"""
    return 2 if gong == 5 else gong


def paipan(dun_type, ju_num, time_ganzhi):
    """排出完整盘面。返回 (盘面 dict, 值符值使 dict)。"""
    dipan = build_dipan(dun_type, ju_num)
    gan_gong = {gan: gong for gong, gan in dipan.items()}

    # 1. 定旬首、遁干、值符宫
    time_idx = JIAZI.index(time_ganzhi)
    xun_shou = JIAZI[(time_idx // 10) * 10]
    dun_gan = XUN_SHOU_DUN[xun_shou]
    xun_order = time_idx % 10                     # 该时辰在本旬中的序数（0 起）

    fu_gong_raw = gan_gong[dun_gan]
    fu_gong = _to_outer(fu_gong_raw)
    zhi_fu_star = GONG_STAR[fu_gong_raw]
    zhi_shi_men = GONG_MEN[fu_gong]               # 中宫无门，寄坤二宫用死门

    # 2. 值符随时干：时干为甲则以其遁干代之
    time_gan = time_ganzhi[0]
    lead_gan = dun_gan if time_gan == "甲" else time_gan
    target_gong = _to_outer(gan_gong[lead_gan])

    # 3. 天盘九星与天盘干整体转动（天禽随天芮，中宫之干寄坤二宫同行）
    payload = {}
    for g in CIRCLE:
        if g == 2:
            payload[g] = [{"star": "天芮", "gan": dipan[2]},
                          {"star": "天禽", "gan": dipan[5]}]
        else:
            payload[g] = [{"star": GONG_STAR[g], "gan": dipan[g]}]

    shift_star = CIRCLE_INDEX[target_gong] - CIRCLE_INDEX[fu_gong]
    tianpan = {_rotate(g, shift_star): payload[g] for g in CIRCLE}

    # 4. 八门转动：值使门自值符宫起，依时辰在旬中的序数，阳遁顺行、阴遁逆行
    shift_men = xun_order if dun_type == "阳遁" else -xun_order
    zhi_shi_gong = _rotate(fu_gong, shift_men)
    menpan = {_rotate(g, shift_men): GONG_MEN[g] for g in CIRCLE}

    # 5. 八神：值符神落于天盘值符星之宫，阳遁顺布、阴遁逆布
    shen_step = 1 if dun_type == "阳遁" else -1
    shenpan = {}
    for i, shen in enumerate(BA_SHEN):
        shenpan[_rotate(target_gong, i * shen_step)] = shen

    # 6. 空亡：时柱旬空所落之宫
    xun_start = (time_idx // 10) * 10
    kong_zhi = [ZHI[(xun_start + 10) % 12], ZHI[(xun_start + 11) % 12]]
    kong_gong = {ZHI_GONG[z] for z in kong_zhi}

    # 7. 逐宫组装并标注断语所需信号
    palaces = {}
    for gong in range(1, 10):
        info = GONG_INFO[gong]
        gong_wx = info["wuxing"]
        cell = {
            "宫位": f"{gong}宫",
            "八卦": info["gua"],
            "方位": info["direction"],
            "宫五行": gong_wx,
            "地盘干": dipan[gong],
            "天盘": [],
            "八门": None,
            "八神": None,
            "标记": [],
        }

        if gong != 5:
            cell["天盘"] = [dict(item) for item in tianpan.get(gong, [])]
            cell["八门"] = menpan.get(gong)
            cell["八神"] = shenpan.get(gong)

        marks = cell["标记"]

        # 门迫 / 门宫关系
        men = cell["八门"]
        if men:
            men_wx = MEN_WUXING[men]
            if WUXING_KE[men_wx] == gong_wx:
                if men in JI_MEN:
                    marks.append(f"门迫（{men}克宫，吉门受迫，吉不就）")
                elif men in XIONG_MEN:
                    marks.append(f"门迫（{men}克宫，凶门迫宫，事更凶）")
                else:
                    marks.append(f"门迫（{men}克宫）")
            elif WUXING_KE[gong_wx] == men_wx:
                marks.append(f"门制（宫克{men}）")
            elif WUXING_SHENG[men_wx] == gong_wx:
                marks.append(f"门义（{men}生宫）")
            elif WUXING_SHENG[gong_wx] == men_wx:
                marks.append(f"门和（宫生{men}）")
            else:
                marks.append(f"门旺（{men}与宫比和）")

        # 六仪击刑：以天盘之仪加临论（地盘之仪固定不动，不构成击刑）
        for item in cell["天盘"]:
            if LIUYI_JIXING.get(item["gan"]) == gong:
                marks.append(f"六仪击刑（天盘{item['gan']}加{info['gua']}{gong}宫）")

        # 入墓（天盘之干落于其墓库之宫）
        for item in cell["天盘"]:
            if GAN_MU_GONG.get(item["gan"]) == gong:
                marks.append(f"入墓（天盘{item['gan']}落{info['gua']}{gong}宫）")

        # 空亡
        if gong in kong_gong:
            marks.append("空亡")

        palaces[str(gong)] = cell

    # 8. 全局盘态：伏吟 / 反吟（天盘与门盘分别判定）
    pan_state = []
    if shift_star % 8 == 0:
        pan_state.append("天盘伏吟（值符归本宫，主停滞、宜静不宜动）")
    elif shift_star % 8 == 4:
        pan_state.append("天盘反吟（值符走对宫，主反复、变化快、后悔）")
    if shift_men % 8 == 0:
        pan_state.append("门盘伏吟（值使归本宫，人事上原地踏步）")
    elif shift_men % 8 == 4:
        pan_state.append("门盘反吟（值使走对宫，人事上翻覆多变）")
    if not pan_state:
        pan_state.append("常局")

    summary = {
        "旬首": xun_shou,
        "旬首遁干": dun_gan,
        "时辰旬内序数": xun_order + 1,
        "值符星": zhi_fu_star,
        "值符原落宫": f"{fu_gong_raw}宫" + ("（寄坤二宫）" if fu_gong_raw == 5 else ""),
        "值符所临宫": f"{target_gong}宫（{GONG_INFO[target_gong]['gua']}）",
        "值使门": zhi_shi_men,
        "值使所落宫": f"{zhi_shi_gong}宫（{GONG_INFO[zhi_shi_gong]['gua']}）",
        "旬空": "".join(kong_zhi),
        "空亡落宫": sorted(f"{g}宫" for g in kong_gong),
        "盘态": pan_state,
    }
    return palaces, summary


# --------------------------------------------------------------------------
# 用神定位
# --------------------------------------------------------------------------

def locate_yongshen(palaces, day_gan, time_gan):
    """定位日干、时干等核心用神的落宫，供断事直接取用。"""

    def find_gan(gan):
        hits = []
        for key, cell in palaces.items():
            if cell["地盘干"] == gan:
                hits.append(f"{key}宫地盘")
            for item in cell["天盘"]:
                if item["gan"] == gan:
                    hits.append(f"{key}宫天盘")
        return hits or ["未上盘（日干为甲时以其遁干论）"]

    def find_named(field, name):
        for key, cell in palaces.items():
            if cell.get(field) == name:
                return f"{key}宫（{cell['八卦']}·{cell['方位']}）"
        return None

    return {
        "日干（求测人）": {"干": day_gan, "落宫": find_gan(day_gan)},
        "时干（所测之事）": {"干": time_gan, "落宫": find_gan(time_gan)},
        "开门（事业/工作）": find_named("八门", "开门"),
        "生门（财富/资产）": find_named("八门", "生门"),
        "景门（合同/文书）": find_named("八门", "景门"),
        "伤门（车辆/出行）": find_named("八门", "伤门"),
        "值符（领导/贵人）": find_named("八神", "值符"),
        "六合（婚姻/中介）": find_named("八神", "六合"),
        "乙（女方/柔顺）": find_gan("乙"),
        "庚（男方/阻隔）": find_gan("庚"),
        "戊（资本/本金）": find_gan("戊"),
        "丁（文书/信息）": find_gan("丁"),
    }


# --------------------------------------------------------------------------
# 主入口
# --------------------------------------------------------------------------

def calculate_qimen(dt_str=None):
    if dt_str:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    else:
        dt = datetime.now()

    solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
    lunar = solar.getLunar()
    bazi = lunar.getEightChar()

    day_ganzhi = bazi.getDay()
    time_ganzhi = bazi.getTime()

    jieqi_name = lunar.getPrevJieQi(True).getName()
    dun_type, ju_num, yuan_name, futou = determine_ju(jieqi_name, day_ganzhi)
    if dun_type is None:
        raise ValueError(f"无法识别的节气：{jieqi_name}")

    palaces, summary = paipan(dun_type, ju_num, time_ganzhi)

    return {
        "status": "success",
        "time_info": {
            "solar_time": dt.strftime("%Y-%m-%d %H:%M"),
            "lunar_date": f"农历 {lunar.getYearInChinese()}年 {lunar.getMonthInChinese()}月 {lunar.getDayInChinese()}",
        },
        "bazi_info": {
            "year": bazi.getYear(),
            "month": bazi.getMonth(),
            "day": day_ganzhi,
            "time": time_ganzhi,
        },
        "qimen_info": {
            "solar_term": jieqi_name,
            "futou": futou,
            "yuan_period": yuan_name,
            "dun_type": dun_type,
            "ju_number": f"{dun_type}{ju_num}局",
            "ju_method": "拆补法（以符头地支定三元）",
            "pan_method": "转盘法",
        },
        "zhi_fu_zhi_shi": summary,
        "palaces": palaces,
        "yong_shen": locate_yongshen(palaces, day_ganzhi[0], time_ganzhi[0]),
        "note": "盘面已由算法排定，请勿自行推算星门神落宫；"
                "解盘时直接引用本 JSON 的 palaces 与 yong_shen，"
                "并依据 knowledge/05_qimen.md 的理法作吉凶研判。",
    }


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        result = calculate_qimen(arg)
    except Exception as exc:  # noqa: BLE001 - 统一以 JSON 形式回传错误
        result = {"status": "error", "message": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
