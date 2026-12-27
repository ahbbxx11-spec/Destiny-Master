# -*- coding: utf-8 -*-
"""每日黄历数据提取脚本（基于 lunar-python）。

一次性输出 SKILL.md 排版模板所需的全部字段：农历、节气、十二建星、
值神黄黑道、宜忌、冲煞、三合六合生肖、吉方煞方、黄道吉时、
项目配色、配饰与数字灵感（保留旧字段兼容）。

用法:
    python3 huangli-daily-skill/scripts/get_huangli.py [YYYY-MM-DD]
    不带参数则取今日。
"""

import json
import sys
from datetime import datetime

from lunar_python import Solar

ZHI = "子丑寅卯辰巳午未申酉戌亥"
SHENGXIAO = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]

GAN_WUXING = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
              "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}

SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}   # 我生者
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}      # 我克者
SHENG_ME = {v: k for k, v in SHENG.items()}                            # 生我者
KE_ME = {v: k for k, v in KE.items()}                                  # 克我者

WUXING_COLOR = {
    "木": "绿色、青色",
    "火": "红色、紫色、橙色",
    "土": "黄色、咖啡色、棕色",
    "金": "白色、金色、银色",
    "水": "黑色、蓝色、灰色",
}

WUXING_NUMBER = {"水": [1, 6], "火": [2, 7], "木": [3, 8], "金": [4, 9], "土": [5, 0]}

WUXING_ACCESSORY = {
    "木": "绿幽灵、木质手串",
    "火": "红玛瑙、石榴石",
    "土": "黄水晶、蜜蜡",
    "金": "白水晶、银饰",
    "水": "海蓝宝、黑曜石",
}

# 十二建星释义
JIAN_XING_MEANING = {
    "建": "万物生发之始，宜谋事开端，忌动土出行",
    "除": "扫除旧秽之日，宜除旧布新、祛病，忌求财赴任",
    "满": "丰收圆满之象，宜祈福祭祀，忌服药诉讼",
    "平": "平常无奇之日，宜修饰垣墙、平治道涂，忌栽种开渠",
    "定": "安定守成之日，宜订盟安床，忌词讼出行",
    "执": "执掌操持之日，宜捕捉收敛，忌开市迁移",
    "破": "刚极则破之日，宜破屋坏垣、求医治病，忌婚嫁开市",
    "危": "危高戒惧之日，宜安床祭祀，忌登高涉险",
    "成": "成就落定之日，诸事可成，宜开市结婚，忌诉讼",
    "收": "收敛入库之日，宜纳财收获，忌放债出行",
    "开": "开通启达之日，宜开业上任，忌安葬动土",
    "闭": "闭藏坚固之日，宜筑堤埋穴，忌开市求医",
}

LIU_HE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
          "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}

SAN_HE = [("申", "子", "辰"), ("亥", "卯", "未"), ("寅", "午", "戌"), ("巳", "酉", "丑")]


def _sx(zhi):
    return SHENGXIAO[ZHI.index(zhi)]


def _he_shengxiao(day_zhi):
    """当日地支的六合与三合生肖。"""
    liuhe = [_sx(LIU_HE[day_zhi])]
    sanhe = []
    for group in SAN_HE:
        if day_zhi in group:
            sanhe = [_sx(z) for z in group if z != day_zhi]
            break
    return liuhe, sanhe


def _wuxing_dressing(day_gan):
    """项目日干五行配色映射，原字段名称保留兼容，不代表现实效果。"""
    today = GAN_WUXING[day_gan]
    best = SHENG_ME[today]          # 生我者为大吉
    good = today                    # 比和者次吉
    neutral = SHENG[today]          # 我生者为平（泄耗）
    minor_bad = KE[today]           # 我克者小凶
    worst = KE_ME[today]            # 克我者大凶
    return {
        "当日五行": today,
        "大吉色": WUXING_COLOR[best],
        "大吉五行": best,
        "次吉色": WUXING_COLOR[good],
        "平和色": WUXING_COLOR[neutral],
        "小忌色": WUXING_COLOR[minor_bad],
        "大忌色": WUXING_COLOR[worst],
        "开运配饰": WUXING_ACCESSORY[best],
        "幸运数字": WUXING_NUMBER[best] + WUXING_NUMBER[good],
    }


def _dressing_inspiration(dressing):
    """发布使用中性标签，避免将旧字段名写成效果承诺。"""
    return {
        "性质": "项目自定搭配映射，仅作生活灵感",
        "依据": "当日日干五行，非个人命局喜用",
        "日干五行": dressing["当日五行"],
        "主色": dressing["大吉色"],
        "搭配色": dressing["次吉色"],
        "配饰": dressing["开运配饰"],
        "数字": dressing["幸运数字"],
    }


def _lucky_hours(lunar):
    """黄道吉时。区分白天时段，便于排版直接取用。"""
    all_hours, daytime = [], []
    for t in lunar.getTimes():
        if t.getTianShenType() != "黄道":
            continue
        span = f"{t.getMinHm()}-{t.getMaxHm()}"
        item = {"时辰": f"{t.getGanZhi()}时", "时段": span,
                "值神": t.getTianShen(), "吉凶": t.getTianShenLuck()}
        all_hours.append(item)
        start_hour = int(t.getMinHm().split(":")[0])
        if 7 <= start_hour <= 17:
            daytime.append(item)
    return all_hours, daytime


def get_huangli_info(date_str=None):
    dt = datetime.strptime(date_str, "%Y-%m-%d") if date_str else datetime.now()
    solar = Solar.fromYmd(dt.year, dt.month, dt.day)
    lunar = solar.getLunar()

    day_ganzhi = lunar.getDayInGanZhi()
    day_gan, day_zhi = day_ganzhi[0], day_ganzhi[1]
    jian = lunar.getZhiXing()
    liuhe, sanhe = _he_shengxiao(day_zhi)
    lucky_all, lucky_day = _lucky_hours(lunar)
    dressing = _wuxing_dressing(day_gan)

    return {
        "status": "success",
        "日期": {
            "公历": solar.toYmd(),
            "星期": f"星期{'一二三四五六日'[dt.weekday()]}",
            "农历": f"{lunar.getYearInChinese()}年{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}",
            "干支": f"{lunar.getYearInGanZhi()}年 {lunar.getMonthInGanZhi()}月 {day_ganzhi}日",
            "生肖": lunar.getYearShengXiao(),
            "节气": lunar.getJieQi() or None,
        },
        "今日能量": {
            "十二建星": f"{jian}日",
            "建星释义": JIAN_XING_MEANING.get(jian, ""),
            "值神": lunar.getDayTianShen(),
            "黄黑道": lunar.getDayTianShenType(),
            "值神吉凶": lunar.getDayTianShenLuck(),
            "纳音": lunar.getDayNaYin(),
            "吉神宜趋": lunar.getDayJiShen(),
            "凶煞宜忌": lunar.getDayXiongSha(),
        },
        "宜忌": {
            "宜": lunar.getDayYi(),
            "忌": lunar.getDayJi(),
        },
        "生肖": {
            "冲": f"{lunar.getDayChongDesc()}",
            "相冲生肖": lunar.getDayChongShengXiao(),
            "六合生肖": liuhe,
            "三合生肖": sanhe,
        },
        "方位": {
            "煞方": lunar.getDaySha(),
            "喜神": lunar.getDayPositionXiDesc(),
            "财神": lunar.getDayPositionCaiDesc(),
            "福神": lunar.getDayPositionFuDesc(),
            "阳贵神": lunar.getDayPositionYangGuiDesc(),
            "阴贵神": lunar.getDayPositionYinGuiDesc(),
        },
        "吉时": {
            "全部黄道吉时": lucky_all,
            "白天黄道吉时": lucky_day,
        },
        "搭配灵感": _dressing_inspiration(dressing),
        "五行穿衣": dressing,
    }


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        info = get_huangli_info(arg)
    except Exception as exc:  # noqa: BLE001 - 统一以 JSON 形式回传错误
        print(json.dumps({"status": "error", "message": f"{type(exc).__name__}: {exc}"},
                         ensure_ascii=False, indent=2))
        sys.exit(1)
    print(json.dumps(info, ensure_ascii=False, indent=2))
