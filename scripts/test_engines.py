# -*- coding: utf-8 -*-
"""排盘引擎回归测试。

用法:
    python3 scripts/test_engines.py

紫微端到端测试需要 py-iztro、Pydantic 和 Node.js，未安装 py-iztro 时跳过。
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASSED = []
FAILED = []
SKIPPED = []


def check(name, cond, detail=""):
    (PASSED if cond else FAILED).append(name)
    print(f"  {'PASS' if cond else 'FAIL'}  {name}{'  ' + detail if detail else ''}")


# --------------------------------------------------------------------------
# 奇门
# --------------------------------------------------------------------------
def test_qimen():
    print("\n[奇门遁甲]")
    from qimen_calc import (JIAZI, build_dipan, calculate_qimen, determine_ju,
                            find_futou, paipan)

    check("阳遁一局地盘",
          build_dipan("阳遁", 1) == {1: "戊", 2: "己", 3: "庚", 4: "辛", 5: "壬",
                                     6: "癸", 7: "丁", 8: "丙", 9: "乙"})
    check("阴遁九局地盘",
          build_dipan("阴遁", 9) == {9: "戊", 8: "己", 7: "庚", 6: "辛", 5: "壬",
                                     4: "癸", 3: "丁", 2: "丙", 1: "乙"})

    # 三元由符头地支决定，而非当日地支
    check("符头 乙未->甲午", find_futou("乙未") == "甲午")
    check("符头 壬寅->己亥", find_futou("壬寅") == "己亥")
    check("小暑乙未日为上元阴遁八局",
          determine_ju("小暑", "乙未")[:3] == ("阴遁", 8, "上元"),
          str(determine_ju("小暑", "乙未")))

    # 旬首时值符归本宫，为伏吟
    _, s = paipan("阳遁", 1, "甲子")
    check("阳遁一局甲子时为伏吟", any("伏吟" in x for x in s["盘态"]), str(s["盘态"]))
    check("甲子时值符天蓬居坎一宫",
          s["值符星"] == "天蓬" and s["值符所临宫"].startswith("1宫"))
    check("甲子时值使休门居坎一宫",
          s["值使门"] == "休门" and s["值使所落宫"].startswith("1宫"))

    # 值符随时干，值使按旬内序数行进
    p, s = paipan("阳遁", 1, "乙丑")
    check("乙丑时值符随乙至离九宫", s["值符所临宫"].startswith("9宫"), s["值符所临宫"])
    check("乙丑时值使休门行一步至艮八宫", s["值使所落宫"].startswith("8宫"), s["值使所落宫"])
    check("天禽随天芮同宫",
          any(i["star"] == "天禽" for i in p["8"]["天盘"])
          and any(i["star"] == "天芮" for i in p["8"]["天盘"]))
    check("中五宫无门无神", p["5"]["八门"] is None and p["5"]["八神"] is None)

    # 九宫盘面完整性
    outer = [str(g) for g in range(1, 10) if g != 5]
    check("八宫俱有门", all(p[g]["八门"] for g in outer))
    check("八宫俱有神", all(p[g]["八神"] for g in outer))
    check("八门不重复", len({p[g]["八门"] for g in outer}) == 8)
    check("八神不重复", len({p[g]["八神"] for g in outer}) == 8)
    check("九星俱全",
          {i["star"] for g in outer for i in p[g]["天盘"]} ==
          {"天蓬", "天芮", "天冲", "天辅", "天禽", "天心", "天柱", "天任", "天英"})
    check("天盘九干俱全",
          {i["gan"] for g in outer for i in p[g]["天盘"]} == set("戊己庚辛壬癸丁丙乙"))

    # 遍历全部局数与时辰，确保排盘不塌
    ok = True
    for dun in ("阳遁", "阴遁"):
        for ju in range(1, 10):
            for idx in range(60):
                pp, _ = paipan(dun, ju, JIAZI[idx])
                if len({pp[g]["八门"] for g in outer}) != 8:
                    ok = False
    check("1080 组局×时辰排盘自洽", ok)

    out = calculate_qimen("2026-07-27 14:30")
    check("端到端排盘返回 success", out["status"] == "success")
    check("端到端含九宫", len(out["palaces"]) == 9)
    check("端到端含用神定位", "日干（求测人）" in out["yong_shen"])


# --------------------------------------------------------------------------
# 八字
# --------------------------------------------------------------------------
def test_bazi():
    print("\n[八字]")
    from bazi_calc import calculate_bazi

    d = calculate_bazi("1990-05-04 14:30", "男", 2026)
    check("四柱正确",
          d["bazi"] == {"year": "庚午", "month": "庚辰", "day": "己巳", "time": "辛未"},
          str(d["bazi"]))
    check("日主为己", d["day_master"] == "己")
    check("输出地支藏干", d["pillars"]["month"]["hide_gan"] == ["戊", "乙", "癸"])
    check("日柱十神标为日主", d["pillars"]["day"]["shishen_gan"] == "日主")
    check("输出命宫身宫胎元",
          all(d[k] for k in ("ming_gong", "shen_gong", "tai_yuan")))
    check("输出大运序列", len(d["yun"]["da_yun"]) >= 8)
    check("大运无空干支", all(e["ganzhi"] for e in d["yun"]["da_yun"]))
    check("定位到当前大运", d["yun"]["current_da_yun"] == "甲申", str(d["yun"]["current_da_yun"]))
    check("输出流年", [x["year"] for x in d["yun"]["liu_nian"]][:2] == [2026, 2027])

    # 性别必须真实影响大运顺逆（阳年男顺女逆）
    male = [e["ganzhi"] for e in calculate_bazi("1990-05-04 14:30", "男", 2026)["yun"]["da_yun"][:3]]
    female = [e["ganzhi"] for e in calculate_bazi("1990-05-04 14:30", "女", 2026)["yun"]["da_yun"][:3]]
    check("阳年男顺行", male == ["辛巳", "壬午", "癸未"], str(male))
    check("阳年女逆行", female == ["己卯", "戊寅", "丁丑"], str(female))

    z = calculate_bazi("1990-05-04 23:30", "男", 2026)
    check("晚子时给出两派日柱",
          z["late_zi_note"]["本盘所用（日柱不换日）"] == "己巳"
          and z["late_zi_note"]["另一派（日柱进为次日）"] == "庚午")

    try:
        calculate_bazi("1990-05-04 14:30", "x")
        check("非法性别应报错", False)
    except ValueError:
        check("非法性别应报错", True)


# --------------------------------------------------------------------------
# 中文取名
# --------------------------------------------------------------------------
def test_name_generator():
    print("\n[中文取名]")
    from name_generator import generate_names

    d = generate_names("张", "2024-06-15 10:30", "男", count=8, elements="水,木")
    check("取名引擎返回 success", d["status"] == "success")
    check("按要求返回候选数量", len(d["candidates"]) == 8)
    check("四柱来自八字引擎", set(d["bazi_basis"]["pillars"]) == {"year", "month", "day", "time"})
    check("显式喜用五行被保留", d["bazi_basis"]["target_elements"] == ["水", "木"])
    check("候选名均以姓氏开头", all(x["name"].startswith("张") for x in d["candidates"]))
    check("候选含分项评分",
          all(sum(x["score_breakdown"].values()) == x["score_before_cap"]
              and min(x["score_before_cap"], 100) == x["score"] for x in d["candidates"]))
    check("候选含音律与风险说明",
          all(x["sound_notes"] and x["warnings"] for x in d["candidates"]))

    auto = generate_names("林", "2024-06-15 10:30", "女", count=3, style="清雅")
    check("未指定喜用时明确标注表层补偏",
          auto["bazi_basis"]["target_source"] == "visible_element_balance"
          and "不等同于喜用神" in auto["bazi_basis"]["important_note"])
    check("风格过滤生效", all("清雅" in x["styles"] for x in auto["candidates"]))

    avoided = generate_names("陈", "2024-06-15 10:30", "男", count=20, avoid_chars="远")
    check("避用字过滤生效", all("远" not in x["given_name"] for x in avoided["candidates"]))

    preferred = generate_names("陈", "2024-06-15 10:30", "女", count=10,
                               elements="水", preferred_chars="清")
    check("偏好字加分且总分封顶",
          any(x["score_breakdown"]["preference_bonus"] == 4 for x in preferred["candidates"])
          and all(x["score"] <= 100 for x in preferred["candidates"]))

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with_corpus = generate_names("林", "2024-06-15 10:30", "女", count=2,
                                 corpus_path=os.path.join(root, "knowledge", "07_chinese_naming.md"))
    check("可选外部语料可加载", with_corpus["corpus"]["loaded_names"] > 0)

    compound = generate_names("欧阳", "2024-06-15 10:30", "女", count=2, style="明朗")
    check("复姓按完整声调参与音律评分", len(compound["candidates"][0]["tones"]) == 4)


# --------------------------------------------------------------------------
# 黄历
# --------------------------------------------------------------------------
def test_huangli():
    print("\n[黄历]")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "huangli-daily-skill", "scripts"))
    from get_huangli import get_huangli_info

    d = get_huangli_info("2026-07-28")
    check("脚本可运行", d["status"] == "success")
    check("干支正确", d["日期"]["干支"].endswith("癸卯日"), d["日期"]["干支"])
    check("建星与值神为不同字段",
          d["今日能量"]["十二建星"] == "成日" and d["今日能量"]["值神"] == "天德",
          f'{d["今日能量"]["十二建星"]} / {d["今日能量"]["值神"]}')
    check("黄黑道判定", d["今日能量"]["黄黑道"] in ("黄道", "黑道"))
    check("模板所需字段齐备：吉时", len(d["吉时"]["白天黄道吉时"]) > 0)
    check("模板所需字段齐备：吉方", bool(d["方位"]["喜神"] and d["方位"]["财神"]))
    check("模板所需字段齐备：三合六合", bool(d["生肖"]["三合生肖"] and d["生肖"]["六合生肖"]))
    check("模板所需字段齐备：穿衣与吉数",
          bool(d["五行穿衣"]["大吉色"] and d["五行穿衣"]["幸运数字"]))
    # 癸为水，金生水 -> 大吉属金
    check("五行穿衣取生我者为大吉", d["五行穿衣"]["大吉五行"] == "金", d["五行穿衣"]["大吉五行"])
    check("输出中性搭配灵感字段",
          d["搭配灵感"]["主色"] == d["五行穿衣"]["大吉色"]
          and d["搭配灵感"]["搭配色"] == d["五行穿衣"]["次吉色"])

    from pathlib import Path
    from render_daily_cards import render_html
    from render_daily_text import (build_public_sections, render_caption,
                                   render_notes, validate_inputs)

    d_oct23 = get_huangli_info("2026-10-23")
    valid_content = {
        "date": "2026-10-23",
        "presentation": "sep16",
        "title": "霜降有暖，日子有盼",
        "selected_yi": ["交易", "栽种", "祈福"],
        "opening_paragraphs": ["今日霜降。把手头的小事认真办妥，也给往后的日子留一点期待。"],
        "actions": [
            {
                "title": "让一件闲置继续派上用场",
                "text": "若家里有正打算转让的闲置，不妨挑一件整理好。",
                "basis": ["宜·交易"],
                "nature": "生活提案",
                "scope": "家中确有闲置且本来打算转让的读者。",
                "rationale": "交易支持已有闲置转让场景。"
            }
        ],
        "wish": "心愿得偿",
        "blessing": "愿你手头的小事有好结果，日子安稳。",
        "tags": ["#10月23日生活指南", "#知宜"],
        "recent_review": [
            {"date": "2026-10-20", "decision": "不重复出行与床铺"},
            {"date": "2026-10-21", "decision": "不重复沐浴护理"},
            {"date": "2026-10-22", "decision": "不重复亲友家常"}
        ],
        "card_layout": "sep18",
        "card_typography": "clear",
        "export_scale": 2,
        "card_copy": {
            "eyebrow": "今日霜降 · 把小事办妥。",
            "guide_title": "霜降有暖，日子有盼",
            "rhythm_label": "从容办事",
            "rhythm_text": "把一件小事办妥，也留一份期待。",
            "building_star_tag": "成就落定",
            "energy_text": {
                "building_star": ["把接近完成的小事，", "耐心收个尾。"],
                "deity": ["事情按约定慢慢商量，", "给彼此留一点从容。"]
            },
            "zodiac_reminders": {
                "冲": "把物品情况说清楚，不急着催对方作决定。",
                "合": "借着“祈福”的好意头，把祝愿送给惦记的人。"
            },
            "almanac_labels": {"宜": "今日宜", "忌": "近日忌"}
        },
        "card_rationale": {
            "season": "霜降仅作日期节气信息，不推断气温。",
            "zodiac": "冲鼠、六合羊、三合虎狗由原始数据拼接。"
        }
    }
    sections = build_public_sections(d_oct23, valid_content)
    caption_md = render_caption(sections)
    notes_md = render_notes(d_oct23, valid_content)
    check("正文生成器输出标题与吉言",
          "10月23日｜霜降有暖，日子有盼" in caption_md and "今日吉言「心愿得偿」" in caption_md)
    check("底稿自动汇总卡片栏目依据", "## 卡片栏目与短句依据" in notes_md and "霜降仅作日期节气信息" in notes_md)

    sections["title"] = valid_content["title"]
    sections["selected_yi"] = valid_content["selected_yi"]
    sections["card_layout"] = "sep18"
    sections["card_copy"] = valid_content["card_copy"]
    css = (Path(root) / "huangli-daily-skill" / "assets" / "cards-sep18.css").read_text(encoding="utf-8")
    card_html = render_html(sections, d_oct23, css, has_artwork=False)
    check("卡片HTML生成器输出双卡与版面检查脚本",
          'id="card-01"' in card_html and 'id="card-02"' in card_html and 'data-action-count="1"' in card_html)

    # 校验拦截：情绪词作吉言
    bad_wish = dict(valid_content, wish="满心欢喜")
    try:
        validate_inputs(d_oct23, bad_wish)
        check("拦截单纯情绪状态词作吉言", False)
    except ValueError:
        check("拦截单纯情绪状态词作吉言", True)

    # 校验拦截：卡片建星标签不在当日释义中
    bad_tag_copy = dict(valid_content["card_copy"], building_star_tag="无中生有")
    try:
        validate_inputs(d_oct23, dict(valid_content, card_copy=bad_tag_copy))
        check("拦截非当日释义的卡片建星标签", False)
    except ValueError:
        check("拦截非当日释义的卡片建星标签", True)

    # 校验拦截：强限制词（馀事勿取）遗漏
    d_oct18 = get_huangli_info("2026-10-18")
    missing_limit = dict(valid_content, date="2026-10-18", selected_yi=["祭祀"],
                         recent_review=[{"date": "2026-10-17", "decision": "去重"}],
                         card_copy=dict(valid_content["card_copy"], building_star_tag="平常"))
    try:
        validate_inputs(d_oct18, missing_limit)
        check("拦截宜项节选遗漏强限制词", False)
    except ValueError:
        check("拦截宜项节选遗漏强限制词", True)

    # 自定义穿搭句校验与超长忌项自适应
    custom_cp = dict(valid_content, color_prose="衣着可选棕色或咖啡色作主调，搭配一件白色上衣，清爽自在。")
    check("支持自定义自然穿搭段落", "清爽自在" in build_public_sections(d_oct23, custom_cp)["color_prose"])
    try:
        validate_inputs(d_oct23, dict(valid_content, color_prose="穿黄色大吉开运招财"))
        check("拦截含运势承诺词的自定义穿搭句", False)
    except ValueError:
        check("拦截含运势承诺词的自定义穿搭句", True)

    import json
    from tempfile import TemporaryDirectory
    from render_daily_text import validate_cross_issue_uniqueness

    # 构造上一期，避免依赖本机的历史归档或碰巧因标题、吉言重复而通过。
    with TemporaryDirectory() as tmp:
        previous = Path(tmp) / "2026-10-24"
        previous.mkdir()
        (previous / "daily-content.json").write_text(json.dumps({
            "date": previous.name, "card_copy": {"rhythm_label": "从容有序"},
        }), encoding="utf-8")
        current = dict(valid_content, date="2026-10-25",
                       card_copy=dict(valid_content["card_copy"], rhythm_label="从容自在"))
        try:
            validate_cross_issue_uniqueness(Path(tmp) / current["date"], current)
        except ValueError as exc:
            check("拦截连续两期相同的节奏词前缀", "节奏词前缀「从容」" in str(exc), str(exc))
        else:
            check("拦截连续两期相同的节奏词前缀", False)

    d_nov14 = get_huangli_info("2026-11-14")
    nov14_sections = dict(
        sections,
        date="2026-11-14",
        selected_yi=d_nov14["宜忌"]["宜"][:2],
        card_copy=dict(sections["card_copy"], building_star_tag=None),
    )
    nov14_html = render_html(nov14_sections, d_nov14, css, has_artwork=False)
    check("12项以上忌项自动标注extreme紧凑样式", 'data-ji-density="extreme"' in nov14_html)


# --------------------------------------------------------------------------
# 紫微
# --------------------------------------------------------------------------
def test_ziwei():
    print("\n[紫微斗数]")
    from ziwei_calc import hour_to_time_index

    check("00:xx 为早子时 index 0", hour_to_time_index(0) == 0)
    check("13:xx 为未时 index 7", hour_to_time_index(13) == 7)
    check("22:xx 为亥时 index 11", hour_to_time_index(22) == 11)
    check("23:xx 为晚子时 index 12（不可回绕为 0）", hour_to_time_index(23) == 12)

    from importlib.util import find_spec
    from ziwei_calc import calculate_ziwei
    if find_spec("py_iztro") is None:
        SKIPPED.append("紫微端到端（未安装 py-iztro）")
        print("  SKIP  紫微端到端排盘（未安装 py-iztro）")
        return
    try:
        d = calculate_ziwei("1990-05-04 14:30", "男")
    except ValueError as exc:
        check("紫微端到端排盘", False, str(exc))
        return
    check("紫微端到端返回完整十二宫", d["status"] == "success" and len(d["chart"]["palaces"]) == 12)


# --------------------------------------------------------------------------
# 风水
# --------------------------------------------------------------------------
def test_fengshui():
    print("\n[风水]")
    import json

    from fengshui_calc import (analyze_fengshui, bearing_to_mountain,
                               distance_to_mountain_boundary,
                               get_yearly_flying_stars, mountain_candidates,
                               parse_orientation, resolve_sitting_direction)

    check("西北按完整方位识别为乾宅", resolve_sitting_direction("西北") == ("西北", 6))
    check("东南按完整方位识别为巽宅", resolve_sitting_direction("东南") == ("东南", 4))
    check("坐北朝南提取坐方北", resolve_sitting_direction("坐北朝南") == ("北", 1))
    check("二十四山乾向可识别", resolve_sitting_direction("坐乾向巽") == ("乾", 6))
    check("0°归子山", bearing_to_mountain(0) == "子")
    check("315°归乾山", bearing_to_mountain(315) == "乾")
    check("7.5°位于二十四山边界", distance_to_mountain_boundary(7.5) == 0)
    check("边界附近返回两侧候选山", mountain_candidates(7.5) == ["子", "癸"])
    check("远离边界返回唯一坐山", mountain_candidates(315) == ["乾"])

    measured = parse_orientation("朝135°")
    check("朝135°反算坐315°乾山",
          measured["sitting"] == "乾" and measured["sitting_degree"] == 315)
    check("输出距二十四山边界角度", measured["mountain_boundary_distance"] == 7.5)

    try:
        parse_orientation("315°")
        check("无坐向前缀的度数应拒绝", False)
    except ValueError:
        check("无坐向前缀的度数应拒绝", True)

    try:
        parse_orientation("坐315°朝120°")
        check("互相矛盾的坐向度数应拒绝", False)
    except ValueError:
        check("互相矛盾的坐向度数应拒绝", True)

    try:
        resolve_sitting_direction("大门朝东")
        check("仅有门向时应拒绝推断坐方", False)
    except ValueError:
        check("仅有门向时应拒绝推断坐方", True)

    invalid_gender = json.loads(analyze_fengshui("1990", "x", "北", 2026))
    check("非法性别应返回 error", invalid_gender["status"] == "error")

    result = json.loads(analyze_fengshui("1990", "男", "西北", 2026))
    check("风水端到端返回 success", result["status"] == "success")
    check("西北端到端排为乾宅", result["house_info"]["zai_gua"] == "乾金宅")
    check("流年年份可显式固定", result["yearly_flying_stars"]["year"] == 2026)

    stars = get_yearly_flying_stars(2026)
    check("2026 五黄在正南、九紫在东南", stars["正南"] == 5 and stars["东南"] == 9)


if __name__ == "__main__":
    for fn in (test_qimen, test_bazi, test_name_generator, test_huangli, test_ziwei, test_fengshui):
        try:
            fn()
        except ImportError as exc:
            SKIPPED.append(f"{fn.__name__}: {exc}")
            print(f"  SKIP  {fn.__name__}（缺少依赖：{exc}）")

    print(f"\n通过 {len(PASSED)}，失败 {len(FAILED)}，跳过 {len(SKIPPED)}")
    if FAILED:
        for name in FAILED:
            print(f"  失败：{name}")
        sys.exit(1)
