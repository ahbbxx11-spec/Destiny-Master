#!/usr/bin/env python3
"""从同一份编辑内容与黄历数据生成正文、底稿；--check 只核对不写入。

卡片生成器可复用 build_public_sections，不独立填写日期与参考信息。
本脚本检查来源与文件一致性，内容依据和图片版面仍需人工审查。
"""

import argparse
import json
import re
from pathlib import Path

from get_huangli import get_huangli_info

# 2026-11-07 起：发布标题前置搜索词、标签由脚本按搜索习惯生成（旧稿保持原格式以便 --check）。
SEARCH_FORMAT_START = "2026-11-07"
TITLE_MAX_CHARS = 20
TAG_MAX_COUNT = 10
# 2026-11-08 起：提案按读者人群写（audience），正文给具体穿搭，第二张卡用穿搭插画（outfit）。
GUIDE_V2_START = "2026-11-08"
EFFECT_WORDS = ("开运", "招财", "旺运", "转运", "挡灾", "庇佑", "磁场")


def uses_guide_v2(content):
    return content["date"] >= GUIDE_V2_START


def validate_guide_v2(data, content):
    for action in content["actions"]:
        if not isinstance(action.get("audience"), str) or not action["audience"].strip():
            raise ValueError(f"提案缺少读者人群 audience：{action.get('title')}")
        if "card_text" in action and (not isinstance(action["card_text"], str) or not action["card_text"].strip()):
            raise ValueError(f"提案卡片短句 card_text 不能为空：{action['title']}")
    outfit = content.get("outfit")
    if not isinstance(outfit, dict):
        raise ValueError("缺少穿搭配置 outfit（formula、image、image_rationale）")
    for key in ("formula", "image", "image_rationale"):
        if not isinstance(outfit.get(key), str) or not outfit[key].strip():
            raise ValueError(f"穿搭配置缺少有效字段：{key}")
    if not re.fullmatch(r"[\w.-]+\.(png|jpg|jpeg|webp)", outfit["image"]):
        raise ValueError("穿搭插画须为本目录内的图片文件名")
    stems = [name.removesuffix("色") for name in data["搭配灵感"]["主色"].split("、")]
    if not any(stem in outfit["formula"] for stem in stems):
        raise ValueError("穿搭搭配句须包含当日主色")
    if any(word in outfit["formula"] for word in EFFECT_WORDS):
        raise ValueError("穿搭搭配句不得包含运势效果承诺词汇")
    if not content.get("color_prose"):
        raise ValueError("新版正文须在 color_prose 写出具体穿搭")


def uses_search_format(content):
    return content["date"] >= SEARCH_FORMAT_START


def build_publication_title(content):
    _, month, day = map(int, content["date"].split("-"))
    if not uses_search_format(content):
        return f"{month}月{day}日｜{content['title']}"
    title = f"{month}月{day}日黄历宜忌｜{content['title']}"
    if len(title) > TITLE_MAX_CHARS:
        raise ValueError(f"发布标题共 {len(title)} 字，超过 {TITLE_MAX_CHARS} 字上限，请缩短 title：{title}")
    return title


def build_tags(data, content):
    """新格式：固定搜索词 + 节气 + 品牌，再追加 extra_tags；旧稿沿用 content['tags']。"""
    if not uses_search_format(content):
        return content["tags"]
    _, month, day = map(int, content["date"].split("-"))
    tags = ["#今日黄历", "#每日黄历", "#黄历宜忌", f"#{month}月{day}日黄历"]
    if data["日期"].get("节气"):
        tags.append(f"#{data['日期']['节气']}")
    tags += ["#今日穿搭", "#穿搭配色", "#知宜"]
    for extra in content.get("extra_tags", []):
        tag = extra if extra.startswith("#") else "#" + extra
        if tag not in tags:
            tags.append(tag)
    if len(tags) > TAG_MAX_COUNT:
        raise ValueError(f"标签共 {len(tags)} 个，超过 {TAG_MAX_COUNT} 个，请精简 extra_tags")
    return tags


def validate_inputs(data, content):
    if data.get("status") != "success":
        raise ValueError("黄历取数未成功")
    date = data["日期"]["公历"]
    if content["date"] != date:
        raise ValueError("编辑日期与黄历日期不一致")
    if data != get_huangli_info(date):
        raise ValueError("黄历数据与本地脚本本次输出不一致，请重新取数后核查")
    if not 1 <= len(content["actions"]) <= 3:
        raise ValueError("生活提案应为一至三条")
    if not content["recent_review"]:
        raise ValueError("缺少最近三篇正文的比较记录")
    review_dates = []
    for item in content["recent_review"]:
        if not isinstance(item, dict) or not str(item.get("date", "")).strip() or not str(item.get("decision", "")).strip():
            raise ValueError("最近三篇比较记录缺少日期或取舍说明")
        if item["date"] >= date:
            raise ValueError(f"比较记录日期须早于当前日期：{item['date']}")
        review_dates.append(item["date"])
    if len(review_dates) != len(set(review_dates)):
        raise ValueError("最近三篇比较记录存在重复日期")
    if content.get("presentation", "current") not in {"current", "classic", "sep16"}:
        raise ValueError("未知正文样式")
    if content.get("presentation") in {"classic", "sep16"}:
        opening = content.get("opening_paragraphs")
        if not isinstance(opening, list) or not opening or not all(isinstance(item, str) and item.strip() for item in opening):
            raise ValueError("旧版正文缺少开场段落")
    if content.get("presentation") != "sep16" and (not isinstance(content.get("intro_proposal"), str) or not content["intro_proposal"].strip()):
        raise ValueError("正文缺少自然开场后的生活方向，请按确认的参考稿补写")
    if content.get("presentation") != "sep16" and not content.get("zodiac_reminders"):
        raise ValueError("正文缺少生肖生活提醒；仅需原始信息时请直接使用取数脚本")
    if content.get("zodiac_style", "combined") not in {"combined", "separate"}:
        raise ValueError("生肖表述只支持合称或分写两种形式")
    if content.get("climate_note") and not content.get("climate_rationale"):
        raise ValueError("今日气象解读缺少依据说明")
    if content.get("zodiac_reminders"):
        reminders = content["zodiac_reminders"]
        if set(reminders) != {"冲", "合"} or not all(isinstance(value, str) and value.strip() for value in reminders.values()):
            raise ValueError("生肖生活提醒须分别提供冲、合两段文字")
        if not content.get("zodiac_rationale"):
            raise ValueError("生肖生活提醒缺少事实与编辑联想的区分记录")
    if content.get("card_layout") == "sep18" or "card_copy" in content:
        copy = content.get("card_copy")
        if not isinstance(copy, dict):
            raise ValueError("sep18 卡片版式缺少 card_copy 配置")
        for req_key in ("eyebrow", "guide_title", "rhythm_label", "rhythm_text"):
            if not isinstance(copy.get(req_key), str) or not copy[req_key].strip():
                raise ValueError(f"卡片配置缺少有效字段：{req_key}")
        tag = copy.get("building_star_tag")
        if tag is not None and (not isinstance(tag, str) or not tag.strip() or tag not in data["今日能量"]["建星释义"]):
            raise ValueError("卡片建星标签不在当日释义中")
        energy_text = copy.get("energy_text")
        if (
            not isinstance(energy_text, dict)
            or set(energy_text) != {"building_star", "deity"}
            or not all(isinstance(lines, list) and lines and all(isinstance(line, str) and line.strip() for line in lines) for lines in energy_text.values())
        ):
            raise ValueError("卡片气象短句须包含 building_star 与 deity 非空行列表")
        card_reminders = copy.get("zodiac_reminders")
        if not isinstance(card_reminders, dict) or set(card_reminders) != {"冲", "合"} or not all(isinstance(v, str) and v.strip() for v in card_reminders.values()):
            raise ValueError("卡片须分别提供冲、合提示")
        labels = copy.get("almanac_labels")
        if labels is not None and (not isinstance(labels, dict) or set(labels) != {"宜", "忌"} or not all(isinstance(v, str) and v.strip() for v in labels.values())):
            raise ValueError("卡片宜忌标签须包含非空的宜、忌字段")
    selected = content["selected_yi"]
    if len(selected) != len(set(selected)):
        raise ValueError("宜项节选重复")
    if any(item not in data["宜忌"]["宜"] for item in selected):
        raise ValueError("宜项节选包含原始数据中不存在的条目")
    limits = {"诸事不宜", "馀事勿取", "余事勿取"}
    if (limits & set(data["宜忌"]["宜"])) - set(selected):
        raise ValueError("宜项节选遗漏强限制词")
    for action in content["actions"]:
        if not action["title"].strip() or not action["text"].strip() or not action["basis"]:
            raise ValueError("提案标题、内容或原始依据为空")
        if action["nature"] != "生活提案":
            raise ValueError("现代动作须注明生活提案性质")
        if not action["scope"] or not action["rationale"]:
            raise ValueError("提案缺少适用范围或依据说明")
        for basis in action["basis"]:
            column, item = basis.split("·", 1)
            if column in ("宜", "忌"):
                valid = item in data["宜忌"][column]
            elif column == "日期":
                valid = item == data["日期"]["星期"]
            elif column == "建星":
                valid = item == data["今日能量"]["十二建星"]
            elif column == "节日":
                source = content.get("real_world_sources", {}).get(basis, {})
                valid = (
                    source.get("date") == date and source.get("name") == item
                    and str(source.get("url", "")).startswith("https://")
                    and bool(source.get("fact")) and bool(source.get("verification"))
                )
            else:
                valid = False
            if not valid:
                raise ValueError(f"提案依据不存在：{basis}")
    if not all(content[key].strip() for key in ("title", "wish", "blessing")):
        raise ValueError("标题、吉言或祝福为空")
    if uses_search_format(content):
        if "tags" in content:
            raise ValueError("新格式标签由脚本生成，请删除 tags，补充话题改写在 extra_tags")
        extra = content.get("extra_tags", [])
        if not isinstance(extra, list) or not all(isinstance(item, str) and item.strip("# ") for item in extra):
            raise ValueError("extra_tags 须为非空字符串列表")
    elif not content.get("tags"):
        raise ValueError("旧格式稿件缺少 tags")
    if uses_guide_v2(content):
        validate_guide_v2(data, content)
    if content["wish"].strip() in {"满心欢喜", "心情愉快", "开心快乐"}:
        raise ValueError("今日吉言应采用可补成“愿我……”的祝愿结果词，不使用单纯情绪状态词")
    if "color_prose" in content and content["color_prose"] is not None:
        cp = content["color_prose"]
        if not isinstance(cp, str) or not cp.strip():
            raise ValueError("自定义穿搭段落 color_prose 不能为空")
        wear = data["搭配灵感"]
        main_colors = wear["主色"].split("、")
        sub_colors = wear["搭配色"].split("、")
        if not any(c in cp for c in main_colors) or not any(c in cp for c in sub_colors):
            raise ValueError("自定义穿搭段落须包含当日主色与搭配色中的颜色")
        if any(bad in cp for bad in ("开运", "招财", "旺运", "转运", "挡灾", "庇佑", "磁场")):
            raise ValueError("自定义穿搭段落不得包含运势效果承诺词汇")


def build_public_sections(data, content):
    """返回正文与卡片共用的展示文字，原始字段只在这里转为展示标签。"""
    validate_inputs(data, content)
    calendar = data["日期"]
    date = calendar["公历"]
    year, month, day = map(int, date.split("-"))
    lunar_date = calendar["农历"].split("年", 1)[1]
    day_ganzhi = calendar["干支"].split()[-1]
    energy = data["今日能量"]
    zodiac = data["生肖"]
    directions = data["方位"]
    wear = data["搭配灵感"]
    join = lambda items: "、".join(items)
    secondary = wear["搭配色"].split("、")
    if content.get("color_prose"):
        color_prose = content["color_prose"].strip()
    elif len(secondary) == 3:
        color_prose = f"今日配色以{wear['主色']}为灵感，用{secondary[0]}或{secondary[1]}相配，也可以选一件喜欢的{secondary[2]}单品。"
    else:
        color_prose = f"今日配色以{wear['主色']}为灵感，用{wear['搭配色']}相配。"
    def spoken_time(value):
        hour, minute = map(int, value.split(":"))
        return f"{hour}时" + (f"{minute}分" if minute else "")
    hour_prose = "、".join("至".join(spoken_time(value) for value in item["时段"].split("-")) for item in data["吉时"]["白天黄道吉时"])
    intro = "今天宜" + join(content["selected_yi"])
    if data["宜忌"]["忌"] == ["无"]:
        intro += "，忌栏为“无”。"
    else:
        intro += "，忌" + join(data["宜忌"]["忌"]) + "。"
    zodiac_text = f"冲{zodiac['相冲生肖']}；六合{join(zodiac['六合生肖'])}；三合{join(zodiac['三合生肖'])}。"
    if content.get("zodiac_reminders"):
        reminders = content["zodiac_reminders"]
        first = f"小{zodiac['相冲生肖']}今日逢冲，{reminders['冲']}；"
        if content.get("zodiac_style", "combined") == "separate":
            second = (
                f"{join('小' + item for item in zodiac['六合生肖'])}为六合，"
                f"{join('小' + item for item in zodiac['三合生肖'])}为三合，{reminders['合']}"
            )
        else:
            matched = zodiac["六合生肖"] + zodiac["三合生肖"]
            second = f"{join('小' + item for item in matched)}今日逢合，{reminders['合']}"
        zodiac_text = first + second
    return {
        "presentation": content.get("presentation", "current"),
        "real_world_sources": content.get("real_world_sources", {}),
        "opening_paragraphs": content.get("opening_paragraphs", []),
        "reflection": content.get("reflection", ""),
        "date": date,
        "date_text": f"{month}月{day}日，{calendar['星期']}，农历{lunar_date}，{day_ganzhi}。",
        "narrative_date_text": f"{month}月{day}日，{calendar['星期']}，农历{lunar_date}，{energy['十二建星']}，{energy['值神']}值神。",
        "publication_title": build_publication_title(content),
        "intro": intro + content.get("intro_proposal", ""),
        "actions": [
            {"title": item["title"], "text": item["text"], "audience": item.get("audience"), "card_text": item.get("card_text", item["text"])}
            for item in content["actions"]
        ],
        "outfit": content.get("outfit"),
        "climate": f"{energy['十二建星']}，{energy['值神']}值日，属{energy['黄黑道']}。" + content.get("climate_note", ""),
        "zodiac": zodiac_text,
        "hours": "、".join(f"{item['时段'].replace('-', '—')}［{item['值神']}］" for item in data["吉时"]["白天黄道吉时"]) or "本次数据无白天黄道吉时",
        "hour_lines": [f"{item['时段'].replace('-', '—')}［{item['值神']}］" for item in data["吉时"]["白天黄道吉时"]],
        "hour_prose": f"吉时参考为{hour_prose}。" if hour_prose else "本次数据无白天黄道吉时。",
        "color_prose": color_prose,
        "directions": f"喜神{directions['喜神']}，财神{directions['财神']}，福神{directions['福神']}，煞{directions['煞方']}。",
        "wear": f"{wear['主色']}可作主色，{wear['搭配色']}可作搭配。" + content.get("wear_tip", ""),
        "accessories": f"手边若有{wear['配饰'].replace('、', '或')}，也可作配饰。数字灵感：{join(map(str, wear['数字']))}。",
        "wish": content["wish"],
        "blessing": content["blessing"],
        "tags": build_tags(data, content),
        "year": year,
    }


def render_caption(sections):
    if sections.get("presentation") == "sep16":
        return render_sep16_caption(sections)
    if sections.get("presentation") == "classic":
        return render_classic_caption(sections)
    parts = [f"# {sections['date']}发布文案", "## 小红书", "### 首选标题", sections["publication_title"], "### 正文", sections["date_text"], sections["intro"], "**今日生活提案**"]
    for number, action in enumerate(sections["actions"], 1):
        parts += [f"{number}. **{action['title']}**", "   " + action["text"]]
    parts += [
        "**今日气象**：" + sections["climate"] + "\n\n生肖参考：" + sections["zodiac"],
        "**白天吉时**：" + sections["hours"] + "。",
        "**方位参考**：" + sections["directions"],
        "**穿搭灵感**：" + sections["wear"] + "\n\n" + sections["accessories"],
        f"今日吉言「{sections['wish']}」。",
        sections["blessing"],
        "### 标签", " ".join(sections["tags"]),
        "### 来源说明（不属于发布正文）",
        "- 黄历信息：本目录 huangli.json，已与项目本地脚本按指定日期重新取数的结果一致。",
        "- 生活提案、穿搭示例与自创祝愿：本目录 daily-content.json；逐项依据及最近三篇比较见 editorial-notes.md。",
        "- 配色、配饰与数字为项目自定映射，按搭配灵感展示；不从建星、值神或生肖冲合推导现实风险。",
    ]
    return "\n\n".join(parts) + "\n"


def render_classic_caption(sections):
    """用户指定的旧版结构：主题开场、宜顺慎、生肖、参考信息与吉言。"""
    parts = [f"# {sections['date']}发布文案", "## 小红书", "### 首选标题", sections["publication_title"], "### 正文", sections["date_text"], *sections["opening_paragraphs"]]
    for number, action in enumerate(sections["actions"], 1):
        parts += [f"{number}. **{action['title']}**", "   " + action["text"]]
    parts += [
        "**生肖提醒**：" + sections["zodiac"],
        "**吉时参考**：\n\n" + ("\n".join("- " + hour for hour in sections["hour_lines"]) or "本次数据无白天黄道吉时。"),
        "**方位参考**：" + sections["directions"],
        "**今日穿搭**：" + sections["wear"] + "\n\n" + sections["accessories"],
        f"今日吉言「{sections['wish']}」。",
        sections["blessing"],
    ]
    if sections["reflection"]:
        parts.append("今日微自省：" + sections["reflection"])
    parts += [
        "### 标签", " ".join(sections["tags"]),
        "### 来源说明（不属于发布正文）",
        "- 黄历信息：本目录 huangli.json，已与项目本地脚本按指定日期重新取数的结果一致。",
        "- 本篇按用户指定的9月16日、18日、23日旧稿结构呈现；编辑文字保存于 daily-content.json，依据与取舍见 editorial-notes.md。",
        "- 配色、配饰与数字为项目搭配映射；吉时不附加没有来源的任务分配，祝愿和生活提案不作为现实效果预测。",
    ]
    return "\n\n".join(parts) + "\n"


def render_sep16_caption(sections):
    """以用户亲自提供的9月16日正文为结构参考。"""
    # 保持本机归档的来源说明兼容，独立克隆时指向仓库内的写作规则。
    reference = Path(__file__).resolve().parents[1] / "references" / "sep16-user-reference.md"
    source_note = ("- 结构以用户在对话中提供的9月16日正文为准，参考原文另存于技能 references/sep16-user-reference.md。"
                   if reference.is_file() else "- 叙述版正文的栏目与写作规则见技能 references/body-writing.md。")
    action_count = {1: "一件", 2: "两件", 3: "三件"}[len(sections["actions"])]
    parts = [f"# {sections['date']}发布文案", "## 小红书", "### 首选标题", sections["publication_title"], "### 正文", sections["narrative_date_text"], *sections["opening_paragraphs"]]
    actions = []
    for number, action in enumerate(sections["actions"], 1):
        if action.get("audience"):
            actions.append(f"{number}. {action['audience'].rstrip('：:')}：{action['text']}")
        else:
            actions.append(f"{number}. {action['title'].rstrip('。')}。{action['text']}")
    parts += [
        "\n".join(actions), sections["color_prose"], sections["hour_prose"],
        f"今日吉言「{sections['wish']}」。{sections['blessing']}",
        "### 标签", " ".join(sections["tags"]),
        "### 来源说明（不属于发布正文）",
        source_note,
        f"- 日期、建星、值神、配色与吉时取自本目录 huangli.json；叙述和{action_count}小事属于编辑提案，依据见 editorial-notes.md。",
    ]
    for basis, source in sections["real_world_sources"].items():
        parts.append(f"- 现实信息：{basis}；{source['verification'].rstrip('。；')}；来源：{source['url']}")
    return "\n\n".join(parts) + "\n"


def render_notes(data, content):
    energy = data["今日能量"]
    limits = {"诸事不宜", "馀事勿取", "余事勿取"}
    yi, ji = data["宜忌"]["宜"], data["宜忌"]["忌"]
    action_count = {1: "一件", 2: "两件", 3: "三件"}[len(content["actions"])]
    paragraph_count = {1: "一段", 2: "两段"}.get(len(content.get("opening_paragraphs", [])), "若干段")
    grade = "C" if limits & set(yi + ji) else "A" if ji == ["无"] and any(x != "无" for x in yi) else "B"
    parts = [f"# {content['date']}编辑依据", "## 原始信息", f"- 日期：{data['日期']['公历']}，{data['日期']['星期']}；{data['日期']['农历']}；{data['日期']['干支']}。", "- 完整宜：" + "、".join(yi) + "。", "- 完整忌：" + "、".join(ji) + "。", f"- {energy['十二建星']}；{energy['值神']}，{energy['黄黑道']}。", f"- 编辑排序：{grade}档，仅决定写作顺序。", "- 节选外宜项仍保存在原始数据，不作未核验的词义扩展。", "## 生活提案依据"]
    for number, action in enumerate(content["actions"], 1):
        parts += [f"### {number}. {action['title']}"]
        if action.get("audience"):
            parts += [f"- 读者人群：{action['audience']}。"]
        parts += [f"- 原始依据：{'、'.join(action['basis'])}。", f"- 性质：{action['nature']}。", f"- 适用范围：{action['scope']}", f"- 依据与边界：{action['rationale']}"]
    if isinstance(content.get("outfit"), dict):
        outfit = content["outfit"]
        parts += ["## 穿搭示例与插画", f"- 卡片搭配句：{outfit['formula']}", f"- 插画文件：{outfit['image']}", f"- 插画说明：{outfit['image_rationale']}", "- 具体单品为编辑提案，颜色取自当日搭配灵感映射，不表示效果。"]
    parts += ["## 最近三篇比较"]
    parts += [f"- {item['date']}：{item['decision']}" for item in content["recent_review"]]
    if content.get("reference_review"):
        parts += ["## 指定参考与表达", content["reference_review"]]
    if content.get("real_world_sources"):
        parts += ["## 现实信息核验"]
        for basis, source in content["real_world_sources"].items():
            parts += [f"### {basis}", f"- 核验结论：{source['fact']}", f"- 核验方法：{source['verification']}", f"- 来源：{source['url']}"]
    if content.get("climate_note"):
        parts += ["## 今日气象解读依据", content["climate_rationale"]]
    if content.get("zodiac_reminders"):
        parts += ["## 生肖生活提醒的性质", content["zodiac_rationale"]]
    if content.get("presentation") == "sep16":
        parts += ["## 用户指定的正文范围", f"本篇采用用户提供的9月16日叙述版：一句日历信息、{paragraph_count}主题叙述、{action_count}连贯小事、配色、吉时、吉言祝愿和标签。正文省略生肖、方位、配饰数字、微自省与宜顺慎分类，完整原始字段仍保留在huangli.json。"]
    if isinstance(content.get("card_rationale"), dict) and content["card_rationale"]:
        parts += ["## 卡片栏目与短句依据"]
        parts += [f"- {key}：{value}" for key, value in content["card_rationale"].items()]
    facts_note = f"- 正文的日期、建星、值神、配色和时段来自脚本；{action_count}小事属于编辑提案，完整宜忌与冲合留在原始数据中。" if content.get("presentation") == "sep16" else "- 今日气象保留脚本事实，解读另注明依据；生肖关系来自脚本，附加提醒另记为编辑提案，不作现实风险或效果预测。"
    parts += ["## 定稿与核验", facts_note, "- 全部白天吉时和完整忌项从原始数据提取，宜项节选经原始列表校验。", "- 穿搭示例为编辑提案；配色、配饰、数字为项目自定映射，保留中性标签。", "- 吉言与祝福为自创祝愿，没有古籍引用或效果保证。", "- 未加入天气、调休或交通等现实背景事实。", "- 图片导出和版面检查由卡片步骤另行完成。"]
    return "\n\n".join(parts) + "\n"


def _load_recent_issues(directory, current_date, limit=5):
    parent = directory.parent
    if not parent.is_dir():
        return []
    social_root = parent.parent if re.fullmatch(r"\d{4}-\d{2}", parent.name) and parent.parent.is_dir() else parent
    paths = list(social_root.glob("202*-*/daily-content.json")) + list(social_root.glob("202*-*/202*-*/daily-content.json"))
    by_date = {}
    for p in paths:
        folder_date = p.parent.name
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", folder_date) and folder_date < current_date:
            by_date[folder_date] = p
    candidates = []
    for folder_date in sorted(by_date):
        try:
            candidates.append(json.loads(by_date[folder_date].read_text(encoding="utf-8")))
        except Exception:
            continue
    return candidates[-limit:]


def validate_cross_issue_uniqueness(directory, content):
    """对 2026-10-25 及之后的新稿，强制检查与近 5 期的标题、吉言、节奏词及连续前缀不重复。"""
    current_date = content["date"]
    if current_date < "2026-10-25":
        return
    recent = _load_recent_issues(directory, current_date, limit=5)
    if not recent:
        return
    for prev in recent:
        if prev.get("title") == content["title"]:
            raise ValueError(f"主标题与近期（{prev['date']}）完全重复：{content['title']}")
        if prev.get("wish") == content["wish"]:
            raise ValueError(f"今日吉言与近 5 期（{prev['date']}）重复：{content['wish']}")
        prev_rhythm = (prev.get("card_copy") or {}).get("rhythm_label")
        curr_rhythm = (content.get("card_copy") or {}).get("rhythm_label")
        if prev_rhythm and curr_rhythm and prev_rhythm == curr_rhythm:
            raise ValueError(f"卡片节奏词与近 5 期（{prev['date']}）重复：{curr_rhythm}")
    last_issue = recent[-1]
    last_rhythm = (last_issue.get("card_copy") or {}).get("rhythm_label", "")
    curr_rhythm = (content.get("card_copy") or {}).get("rhythm_label", "")
    if len(last_rhythm) >= 2 and len(curr_rhythm) >= 2 and last_rhythm[:2] == curr_rhythm[:2]:
        raise ValueError(f"卡片节奏词前缀「{curr_rhythm[:2]}」与上一期（{last_issue['date']}：{last_rhythm}）连续重复，请换用不同表达")


def init_daily_directory(directory):
    """一键初始化指定日期目录：生成 huangli.json 并输出近期去重摘要与日况提示。"""
    date_str = directory.name
    directory.mkdir(parents=True, exist_ok=True)
    data = get_huangli_info(date_str)
    (directory / "huangli.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    recent = _load_recent_issues(directory, date_str, limit=5)
    limits = {"诸事不宜", "馀事勿取", "余事勿取"}
    yi, ji = data["宜忌"]["宜"], data["宜忌"]["忌"]
    grade = "C" if limits & set(yi + ji) else "A" if ji == ["无"] and any(x != "无" for x in yi) else "B"
    summary = {
        "date": date_str,
        "calendar": data["日期"],
        "energy": data["今日能量"],
        "grade": grade,
        "yi": yi,
        "ji": ji,
        "zodiac": data["生肖"],
        "daytime_lucky_hours": data["吉时"]["白天黄道吉时"],
        "dressing": data["搭配灵感"],
        "recent_5_avoid": {
            "titles": [r.get("title") for r in recent],
            "wishes": [r.get("wish") for r in recent],
            "rhythm_labels": [(r.get("card_copy") or {}).get("rhythm_label") for r in recent],
            "last_rhythm_prefix": ((recent[-1].get("card_copy") or {}).get("rhythm_label", "")[:2] if recent else ""),
        },
        "recent_3_actions": [
            {"date": r.get("date"), "title": r.get("title"), "actions": [a.get("title") for a in r.get("actions", [])]}
            for r in recent[-3:]
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true", help="只核对正文与底稿，不写入")
    parser.add_argument("--init", action="store_true", help="初始化日期目录、生成 huangli.json 并输出近期去重摘要")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if args.init:
        init_daily_directory(directory)
        return
    data = json.loads((directory / "huangli.json").read_text(encoding="utf-8"))
    content = json.loads((directory / "daily-content.json").read_text(encoding="utf-8"))
    if directory.name != content["date"]:
        raise ValueError("输出目录日期与正文日期不一致")
    validate_cross_issue_uniqueness(directory, content)
    sections = build_public_sections(data, content)
    outputs = {"captions.md": render_caption(sections), "editorial-notes.md": render_notes(data, content)}
    for name, rendered in outputs.items():
        target = directory / name
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != rendered:
                raise ValueError(f"{name} 与共同来源不一致，请重新生成")
        else:
            target.write_text(rendered, encoding="utf-8")
    print("正文与底稿一致性检查通过" if args.check else "正文与依据底稿已生成")


if __name__ == "__main__":
    main()
