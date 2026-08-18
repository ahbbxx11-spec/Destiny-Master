# -*- coding: utf-8 -*-
"""中文姓名候选生成与可解释评分引擎。

设计目标：
1. 复用八字脚本的排盘事实，但不把简单五行计数冒充喜用神判断。
2. 先生成，再按音律、文化出处、日常可用性和可选姓名语料过滤。
3. 所有出处只使用本文件中逐条核对过的原文，不让模型临场编造典故。

用法：
    python3 scripts/name_generator.py 张 "2024-06-15 10:30" 男 --count 10
    python3 scripts/name_generator.py 林 "2024-06-15 10:30" 女 --element 水,木 --style 清雅
    python3 scripts/name_generator.py 陈 "2024-06-15 10:30" 男 --corpus /path/to/names.txt
"""

import argparse
import json
import os
import re
import sys
from collections import Counter

from bazi_calc import calculate_bazi


ELEMENTS = ("木", "火", "土", "金", "水")

# 字库刻意保持小而可审计。字段含义：字、拼音、声调、五行、适用性、风格、简义。
# 五行归类流派不一，这里采用常见姓名学归类，只作为候选过滤条件。
CHARACTERS = [
    ("安", "an", 1, "土", "中", "温润,端方", "安定从容"),
    ("川", "chuan", 1, "金", "中", "旷达,清雅", "川流广远"),
    ("澄", "cheng", 2, "水", "中", "清雅,明朗", "澄澈明净"),
    ("初", "chu", 1, "金", "中", "清雅,明朗", "守初向新"),
    ("岱", "dai", 4, "土", "男", "旷达,端方", "山岳沉稳"),
    ("和", "he", 2, "水", "中", "温润,端方", "和合平正"),
    ("衡", "heng", 2, "土", "男", "端方,旷达", "持衡有度"),
    ("弘", "hong", 2, "水", "男", "旷达,端方", "弘毅宽广"),
    ("怀", "huai", 2, "水", "中", "温润,端方", "胸怀仁厚"),
    ("嘉", "jia", 1, "木", "中", "温润,明朗", "美善嘉许"),
    ("既", "ji", 4, "木", "中", "明朗,端方", "既定有成"),
    ("简", "jian", 3, "木", "中", "清雅,端方", "简静守正"),
    ("景", "jing", 3, "木", "中", "明朗,端方", "景明行远"),
    ("谨", "jin", 3, "木", "中", "端方,温润", "谨厚自持"),
    ("瑾", "jin", 3, "火", "中", "温润,清雅", "美玉比德"),
    ("朗", "lang", 3, "火", "男", "明朗,旷达", "开朗清明"),
    ("乐", "le", 4, "火", "中", "明朗,温润", "乐观和悦"),
    ("令", "ling", 4, "火", "中", "端方,清雅", "美善有仪"),
    ("明", "ming", 2, "火", "中", "明朗,端方", "明澈通达"),
    ("宁", "ning", 2, "火", "中", "温润,清雅", "安宁笃定"),
    ("清", "qing", 1, "水", "中", "清雅,端方", "清正澄明"),
    ("然", "ran", 2, "金", "中", "温润,清雅", "明理自然"),
    ("韶", "shao", 2, "金", "女", "清雅,明朗", "韶华美好"),
    ("舒", "shu", 1, "金", "女", "温润,清雅,旷达", "舒展从容"),
    ("思", "si", 1, "金", "中", "清雅,端方", "慎思明辨"),
    ("树", "shu", 4, "木", "男", "端方,旷达", "立身有本"),
    ("望", "wang", 4, "水", "中", "旷达,明朗", "志有所向"),
    ("微", "wei", 1, "水", "女", "清雅,温润", "细致明微"),
    ("维", "wei", 2, "土", "中", "端方,清雅", "维系持守"),
    ("文", "wen", 2, "水", "中", "清雅,端方", "文质彬彬"),
    ("溪", "xi", 1, "水", "女", "清雅,温润", "清溪灵动"),
    ("熙", "xi", 1, "水", "中", "明朗,温润", "光明和乐"),
    ("行", "xing", 2, "水", "中", "旷达,端方", "知行合一"),
    ("修", "xiu", 1, "金", "男", "端方,清雅", "修身行远"),
    ("煦", "xu", 4, "金", "中", "温润,明朗", "和煦温暖"),
    ("言", "yan", 2, "木", "中", "端方,清雅", "言而有信"),
    ("晏", "yan", 4, "土", "中", "温润,清雅", "安和清朗"),
    ("遥", "yao", 2, "火", "女", "旷达,清雅", "心向高远"),
    ("扬", "yang", 2, "火", "中", "明朗,旷达", "昂扬向上"),
    ("宜", "yi", 2, "木", "中", "温润,端方", "从容合宜"),
    ("仪", "yi", 2, "木", "女", "端方,清雅", "仪度端雅"),
    ("屹", "yi", 4, "土", "男", "旷达,端方", "坚定屹立"),
    ("亦", "yi", 4, "土", "中", "清雅,温润", "从容自持"),
    ("攸", "you", 1, "土", "中", "清雅,端方", "安然有归"),
    ("予", "yu", 3, "土", "中", "温润,清雅", "给予宽厚"),
    ("渊", "yuan", 1, "水", "男", "端方,旷达", "深静博雅"),
    ("远", "yuan", 3, "土", "男", "旷达,端方", "志存高远"),
    ("云", "yun", 2, "水", "中", "旷达,清雅", "自在高远"),
    ("章", "zhang", 1, "火", "男", "端方,明朗", "文采成章"),
    ("昭", "zhao", 1, "火", "中", "明朗,端方", "昭明坦荡"),
    ("知", "zhi", 1, "火", "中", "清雅,端方", "知理明辨"),
    ("舟", "zhou", 1, "金", "中", "旷达,清雅", "行稳致远"),
    ("竹", "zhu", 2, "木", "中", "清雅,端方", "虚心有节"),
    ("卓", "zhuo", 2, "火", "男", "明朗,端方", "卓然不群"),
]


ALLUSIONS = {
    "嘉树": ("《楚辞·九章·橘颂》", "后皇嘉树，橘徕服兮", "美好而坚贞，自有根柢"),
    "修远": ("《楚辞·离骚》", "路漫漫其修远兮，吾将上下而求索", "道路虽远，仍坚持求索"),
    "怀瑾": ("《楚辞·九章·怀沙》", "怀瑾握瑜兮，穷不知所示", "怀抱美德，如握美玉"),
    "景行": ("《诗经·小雅·车舝》", "高山仰止，景行行止", "德行高尚，令人景仰"),
    "清扬": ("《诗经·郑风·野有蔓草》", "有美一人，清扬婉兮", "眉目清秀，气质婉然"),
    "令仪": ("《诗经·小雅·湛露》", "岂弟君子，莫不令仪", "仪度美好，端方有礼"),
    "攸宁": ("《诗经·小雅·斯干》", "君子攸宁", "安居有定，内心从容"),
    "维清": ("《诗经·周颂·维清》", "维清缉熙，文王之典", "清明光盛，文德相承"),
    "既明": ("《楚辞·九歌·东君》", "夜皎皎兮既明", "破夜见明，通透坚定"),
    "望舒": ("《楚辞·离骚》", "前望舒使先驱兮，后飞廉使奔属", "以月御为名，取光明引路之意"),
}

# 人工审读后的双字搭配白名单。高分只能在自然、可用的组合中产生，
# 避免“每个字都吉祥，连起来却不像姓名”的机械拼接。
CURATED_PAIRS = {
    "安和", "安宁", "安然", "安澄", "安言", "川宁", "川远", "澄安", "澄川", "澄宁",
    "澄远", "初宁", "初言", "岱川", "岱远", "和安", "和宁", "衡远", "弘远", "怀安",
    "怀瑾", "怀远", "嘉明", "嘉宁", "嘉树", "嘉熙", "嘉言", "嘉昭", "简宁", "简言", "既明", "景澄", "景朗", "景明",
    "景熙", "景昭", "谨安", "谨言", "瑾安", "瑾宁", "瑾言", "朗川", "朗宁", "朗昭", "乐熙", "乐昭", "令仪", "明川",
    "明远", "宁安", "宁川", "宁远", "清安", "清和", "清宁", "清晏", "清言", "然安",
    "然宁", "韶宁", "舒宁", "舒言", "思安", "思宁", "思远", "望川", "望舒", "望遥", "望云", "微宁", "维清",
    "文澄", "文宁", "文昭", "溪宁", "熙宁", "修远", "煦宁", "言初", "言宁", "晏清",
    "遥清", "宜安", "宜宁", "仪安", "屹川", "屹然", "亦安", "亦宁", "攸宁", "予安",
    "予澄", "予宁", "渊宁", "渊明", "远川", "远舟", "云川", "云宁", "云遥", "云舟", "章宁",
    "昭安", "昭朗", "昭明", "昭宁", "昭熙", "知安", "知宁", "知远", "知言", "舟安", "舟遥", "舟远", "竹安", "竹宁",
    "卓明", "卓然", "卓远", "川望", "川遥", "川云", "川舟", "扬川", "扬明", "扬云", "扬舟",
}

# 常见模板化组合只降分，不武断认定为“坏名字”。
OVERUSED_PAIRS = {"一诺", "子涵", "梓涵", "梓轩", "宇轩", "浩宇", "语桐", "欣怡", "若曦", "沐宸"}
AWKWARD_PAIRS = {"思远", "文清"}  # 与部分常见姓组合后易形成熟词，最终仍需结合全名复核
BLOCKED_TEXT = {"病", "死", "穷", "殇", "凶", "恶", "毒", "亡"}

# 高频姓氏声调，用于全名声调节奏；未知姓氏只评名字内部声调。
SURNAME_TONES = {
    "赵": 4, "钱": 2, "孙": 1, "李": 3, "周": 1, "吴": 2, "郑": 4, "王": 2,
    "冯": 2, "陈": 2, "褚": 3, "卫": 4, "蒋": 3, "沈": 3, "韩": 2, "杨": 2,
    "朱": 1, "秦": 2, "尤": 2, "许": 3, "何": 2, "吕": 3, "施": 1, "张": 1,
    "孔": 3, "曹": 2, "严": 2, "华": 2, "金": 1, "魏": 4, "陶": 2, "姜": 1,
    "戚": 1, "谢": 4, "邹": 1, "喻": 4, "柏": 3, "水": 3, "窦": 4, "章": 1,
    "云": 2, "苏": 1, "潘": 1, "葛": 3, "奚": 1, "范": 4, "彭": 2, "郎": 2,
    "鲁": 3, "韦": 2, "昌": 1, "马": 3, "苗": 2, "凤": 4, "花": 1, "方": 1,
    "俞": 2, "任": 4, "袁": 2, "柳": 3, "鲍": 4, "史": 3, "唐": 2, "费": 4,
    "廉": 2, "岑": 2, "薛": 1, "雷": 2, "贺": 4, "倪": 2, "汤": 1, "滕": 2,
    "殷": 1, "罗": 2, "毕": 4, "郝": 3, "邬": 1, "安": 1, "常": 2, "乐": 4,
    "于": 2, "时": 2, "傅": 4, "皮": 2, "卞": 4, "齐": 2, "康": 1, "伍": 3,
    "余": 2, "元": 2, "卜": 3, "顾": 4, "孟": 4, "平": 2, "黄": 2, "和": 2,
    "穆": 4, "萧": 1, "尹": 3, "姚": 2, "邵": 4, "湛": 4, "汪": 1, "祁": 2,
    "毛": 2, "禹": 3, "狄": 2, "米": 3, "贝": 4, "明": 2, "臧": 1, "计": 4,
    "伏": 2, "成": 2, "戴": 4, "谈": 2, "宋": 4, "茅": 2, "庞": 2, "熊": 2,
    "纪": 3, "舒": 1, "屈": 1, "项": 4, "祝": 4, "董": 3, "梁": 2, "杜": 4,
    "阮": 3, "蓝": 2, "闵": 3, "席": 2, "季": 4, "麻": 2, "强": 2, "贾": 3,
    "路": 4, "娄": 2, "危": 1, "江": 1, "童": 2, "颜": 2, "郭": 1, "梅": 2,
    "林": 2, "刁": 1, "钟": 1, "徐": 2, "邱": 1, "骆": 4, "高": 1, "夏": 4,
    "蔡": 4, "田": 2, "樊": 2, "胡": 2, "凌": 2, "霍": 4, "虞": 2, "万": 4,
    "支": 1, "柯": 1, "昝": 3, "管": 3, "卢": 2, "莫": 4, "经": 1, "房": 2,
    "裘": 2, "缪": 4, "干": 1, "解": 4, "应": 1, "宗": 1, "丁": 1, "宣": 1,
    "贲": 1, "邓": 4, "郁": 4, "单": 4, "杭": 2, "洪": 2, "包": 1, "诸": 1,
    "左": 3, "石": 2, "崔": 1, "吉": 2, "龚": 1, "程": 2, "嵇": 1, "邢": 2,
    "裴": 2, "陆": 4, "荣": 2, "翁": 1, "荀": 2, "羊": 2, "惠": 4, "甄": 1,
    "曲": 1, "封": 1, "芮": 4, "储": 3, "靳": 4, "汲": 2, "邴": 3, "糜": 2,
    "松": 1, "井": 3, "段": 4, "富": 4, "巫": 1, "乌": 1, "焦": 1, "巴": 1,
    "弓": 1, "牧": 4, "隗": 3, "山": 1, "谷": 3, "车": 1, "侯": 2, "宓": 4,
    "蓬": 2, "全": 2, "郗": 1, "班": 1, "仰": 3, "秋": 1, "仲": 4, "伊": 1,
    "宫": 1, "宁": 2, "仇": 2, "栾": 2, "暴": 4, "甘": 1, "钭": 3, "厉": 4,
    "戎": 2, "祖": 3, "武": 3, "符": 2, "刘": 2, "景": 3, "詹": 1, "束": 4,
    "龙": 2, "叶": 4, "幸": 4, "司": 1, "韶": 2, "黎": 2, "乔": 2, "苍": 1,
    "双": 1, "闻": 2, "莘": 1, "党": 3, "翟": 2, "谭": 2, "贡": 4, "劳": 2,
    "逄": 2, "姬": 1, "申": 1, "扶": 2, "堵": 3, "冉": 3, "宰": 3, "郦": 4,
    "雍": 1, "郤": 4, "璩": 2, "桑": 1, "桂": 4, "濮": 2, "牛": 2, "寿": 4,
    "通": 1, "边": 1, "扈": 4, "燕": 1, "冀": 4, "郏": 2, "浦": 3, "尚": 4,
    "农": 2, "温": 1, "别": 2, "庄": 1, "晏": 4, "柴": 2, "瞿": 2, "阎": 2,
    "充": 1, "慕": 4, "连": 2, "茹": 2, "习": 2, "宦": 4, "艾": 4, "鱼": 2,
    "容": 2, "向": 4, "古": 3, "易": 4, "慎": 4, "戈": 1, "廖": 4, "庾": 3,
    "终": 1, "暨": 4, "居": 1, "衡": 2, "步": 4, "都": 1, "耿": 3, "满": 3,
    "弘": 2, "匡": 1, "国": 2, "文": 2, "寇": 4, "广": 3, "禄": 4, "阙": 1,
    "东": 1, "欧": 1, "欧阳": (1, 2), "司马": (1, 3), "上官": (4, 1),
    "诸葛": (1, 3), "夏侯": (4, 2),
}


def _character_records(gender, style):
    records = []
    for char, pinyin, tone, element, sex, styles, meaning in CHARACTERS:
        style_set = set(styles.split(","))
        if sex not in ("中", gender):
            continue
        if style and style not in style_set:
            continue
        records.append({
            "char": char,
            "pinyin": pinyin,
            "tone": tone,
            "element": element,
            "gender": sex,
            "styles": sorted(style_set),
            "meaning": meaning,
        })
    return records


def _visible_element_counts(bazi):
    counts = Counter({element: 0 for element in ELEMENTS})
    for wuxing_pair in bazi["wuxing"].values():
        for element in wuxing_pair:
            if element in counts:
                counts[element] += 1
    return dict(counts)


def _suggest_elements(counts):
    minimum = min(counts.values())
    return [element for element in ELEMENTS if counts[element] == minimum][:2]


def _parse_elements(raw):
    if not raw:
        return []
    values = [x for x in re.split(r"[,，、\s]+", raw) if x]
    invalid = [x for x in values if x not in ELEMENTS]
    if invalid:
        raise ValueError(f"无法识别的五行：{','.join(invalid)}")
    return list(dict.fromkeys(values))


def _load_corpus(path):
    if not path:
        return set(), None
    if not os.path.isfile(path):
        raise ValueError(f"姓名语料文件不存在：{path}")

    names = set()
    with open(path, "r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            # 兼容“一行一名”、逗号分隔和带频次的常见格式。
            for token in re.findall(r"[\u3400-\u9fff]{2,5}", line):
                names.add(token)
    return names, {"path": os.path.abspath(path), "loaded_names": len(names)}


def _sound_score(surname, first, second):
    tones = [first["tone"], second["tone"]]
    surname_tone = SURNAME_TONES.get(surname)
    surname_tones = list(surname_tone) if isinstance(surname_tone, tuple) else [surname_tone]
    surname_tones = [tone for tone in surname_tones if tone]
    tones = surname_tones + tones

    score = 25
    notes = []
    if first["tone"] == second["tone"]:
        score -= 7
        notes.append("名字两字同调，朗读起伏稍弱")
    if surname_tones and len(set(tones)) == 1:
        score -= 6
        notes.append("全名声调一致")
    if first["pinyin"] == second["pinyin"]:
        score -= 5
        notes.append("名字两字同音")
    if not notes:
        notes.append("声调有起伏，朗读较顺")
    return max(score, 0), notes, tones


def _element_score(first, second, target_elements):
    hits = [item["element"] for item in (first, second) if item["element"] in target_elements]
    if not target_elements:
        return 18, [], "未指定喜用五行，按中性权重评分"
    score = 14 + min(len(hits), 2) * 8
    detail = f"名字五行为{first['element']}、{second['element']}"
    return min(score, 30), hits, detail


def _culture_score(given_name, first, second):
    if given_name in ALLUSIONS:
        source, quote, interpretation = ALLUSIONS[given_name]
        return 25, {
            "source": source,
            "quote": quote,
            "interpretation": interpretation,
            "verified": True,
        }
    return 17, {
        "source": None,
        "quote": None,
        "interpretation": f"{first['meaning']}；{second['meaning']}",
        "verified": False,
    }


def _usability_score(full_name, given_name, corpus):
    score = 20
    warnings = []
    if first := next((x for x in BLOCKED_TEXT if x in full_name), None):
        return 0, [f"含避讳字“{first}”"]
    if given_name[0] == given_name[1]:
        score -= 9
        warnings.append("叠字辨识度较低")
    if given_name in OVERUSED_PAIRS:
        score -= 7
        warnings.append("近年模板化组合倾向较强")
    if given_name in AWKWARD_PAIRS:
        score -= 2
        warnings.append("建议结合姓氏复核是否形成熟词或歧义")
    if corpus and full_name in corpus:
        score -= 6
        warnings.append("在所提供姓名语料中已有同名记录")
    if not warnings:
        warnings.append("未发现内置避讳、叠字或模板化风险")
    return max(score, 0), warnings


def generate_names(surname, birth, gender, count=10, elements=None, style=None,
                   preferred_chars="", avoid_chars="", corpus_path=None):
    if not re.fullmatch(r"[\u3400-\u9fff]{1,2}", surname):
        raise ValueError("姓氏应为 1—2 个汉字")
    if gender not in ("男", "女"):
        raise ValueError("性别应为 男 或 女")
    if not 1 <= count <= 50:
        raise ValueError("候选数量应在 1—50 之间")
    if style and style not in {"清雅", "温润", "明朗", "旷达", "端方"}:
        raise ValueError("风格应为 清雅、温润、明朗、旷达、端方之一")

    bazi = calculate_bazi(birth, gender)
    counts = _visible_element_counts(bazi)
    user_elements = _parse_elements(elements) if isinstance(elements, str) else (elements or [])
    target_elements = user_elements or _suggest_elements(counts)
    corpus, corpus_info = _load_corpus(corpus_path)
    records = _character_records(gender, style)
    avoid_set = set(avoid_chars)
    preferred_set = set(preferred_chars)

    candidates = []
    for first in records:
        for second in records:
            given_name = first["char"] + second["char"]
            full_name = surname + given_name
            if given_name not in CURATED_PAIRS and given_name not in ALLUSIONS:
                continue
            if first["char"] == second["char"]:
                continue
            if avoid_set.intersection(given_name) or any(x in full_name for x in BLOCKED_TEXT):
                continue

            sound, sound_notes, tones = _sound_score(surname, first, second)
            element, hits, element_detail = _element_score(first, second, target_elements)
            culture, allusion = _culture_score(given_name, first, second)
            usability, warnings = _usability_score(full_name, given_name, corpus)
            preference_bonus = 4 if preferred_set.intersection(given_name) else 0
            score_before_cap = sound + element + culture + usability + preference_bonus
            total = min(score_before_cap, 100)

            candidates.append({
                "name": full_name,
                "given_name": given_name,
                "pinyin": f"{first['pinyin']}{first['tone']} {second['pinyin']}{second['tone']}",
                "tones": tones,
                "elements": [first["element"], second["element"]],
                "target_element_hits": hits,
                "styles": sorted(set(first["styles"]).intersection(second["styles"])),
                "meaning": f"{first['meaning']}；{second['meaning']}",
                "allusion": allusion,
                "score": total,
                "score_before_cap": score_before_cap,
                "score_breakdown": {
                    "element_fit": element,
                    "sound": sound,
                    "culture": culture,
                    "usability": usability,
                    "preference_bonus": preference_bonus,
                },
                "sound_notes": sound_notes,
                "element_note": element_detail,
                "warnings": warnings,
            })

    candidates.sort(key=lambda item: (
        item["score"],
        bool(item["allusion"]["verified"]),
        len(item["target_element_hits"]),
        item["given_name"],
    ), reverse=True)

    return {
        "status": "success",
        "input": {
            "surname": surname,
            "birth": birth,
            "gender": gender,
            "style": style,
            "preferred_chars": preferred_chars,
            "avoid_chars": avoid_chars,
        },
        "bazi_basis": {
            "pillars": bazi["bazi"],
            "visible_element_counts": counts,
            "target_elements": target_elements,
            "target_source": "user_confirmed_xiyong" if user_elements else "visible_element_balance",
            "important_note": (
                "用户指定五行按已确认喜用处理。" if user_elements else
                "目标五行仅由八字表层八字的五行数量补偏得出，不等同于喜用神；"
                "正式命名前应依月令、根气、调候与格局复核后用 --element 覆盖。"
            ),
        },
        "corpus": corpus_info or {
            "path": None,
            "loaded_names": 0,
            "note": "未提供外部姓名语料，重名风险只做内置模板化检查。",
        },
        "method": {
            "weights": {"element_fit": 30, "sound": 25, "culture": 25, "usability": 20},
            "generated_candidates": len(candidates),
            "returned_candidates": min(count, len(candidates)),
        },
        "candidates": candidates[:count],
        "disclaimer": "姓名评分是候选筛选工具，不代表人生吉凶；最终应由本人或监护人结合读写体验与家庭意见决定。",
    }


def _build_parser():
    parser = argparse.ArgumentParser(description="中文姓名候选生成与可解释评分")
    parser.add_argument("surname", help="姓氏，支持单姓或复姓")
    parser.add_argument("birth", help="阳历出生时间：YYYY-MM-DD HH:MM")
    parser.add_argument("gender", choices=("男", "女"))
    parser.add_argument("--count", type=int, default=10, help="返回数量，默认 10，最多 50")
    parser.add_argument("--element", default="", help="已确认的喜用五行，如 水,木")
    parser.add_argument("--style", choices=("清雅", "温润", "明朗", "旷达", "端方"))
    parser.add_argument("--prefer", default="", help="偏好用字，可连续输入，如 清宁")
    parser.add_argument("--avoid", default="", help="避用字，可连续输入")
    parser.add_argument("--corpus", help="可选姓名语料文本路径，用于同名记录检查")
    return parser


if __name__ == "__main__":
    args = _build_parser().parse_args()
    try:
        output = generate_names(
            surname=args.surname,
            birth=args.birth,
            gender=args.gender,
            count=args.count,
            elements=args.element,
            style=args.style,
            preferred_chars=args.prefer,
            avoid_chars=args.avoid,
            corpus_path=args.corpus,
        )
    except Exception as exc:  # noqa: BLE001 - CLI 统一返回 JSON
        output = {"status": "error", "message": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(output, ensure_ascii=False, indent=2))
        sys.exit(1)
    print(json.dumps(output, ensure_ascii=False, indent=2))
