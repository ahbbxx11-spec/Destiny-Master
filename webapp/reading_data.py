"""将本机引擎结果按用途投影到白名单，供 AI 解读；不接收客户端自制盘面。"""

_FOUR = ("year", "month", "day", "time")
_BODIES = ("太阳", "月亮", "水星", "金星", "火星", "木星", "土星", "天王星", "海王星", "冥王星")
_AXES = ("ASC", "MC", "DSC", "IC")
_SCORES = ("element_fit", "sound", "culture", "usability")
_DETAIL_LIMIT = 12


def _leaf(value):
    """标量和标量列表可直接保留；结构变化时拒绝隐式传递新的嵌套字段。"""
    if isinstance(value, list):
        return [_leaf(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise ValueError("盘面字段格式已改变，请核对引擎输出")


def _pick(src, *names):
    return {key: _leaf(src[key]) for key in names}


def _bazi(d):
    out = _pick(d, "gender", "day_master", "day_master_wuxing", "ming_gong", "shen_gong", "tai_yuan")
    out["pillars"] = {
        k: _pick(d["pillars"][k], "ganzhi", "wuxing", "nayin", "hide_gan",
                 "shishen_gan", "shishen_zhi", "dishi", "xun_kong") for k in _FOUR
    }
    # 仅保留起运后的年份窗口，不传起运日期或与出生日期的精确年月日差值。
    y = d["yun"]
    out["yun"] = {
        **_pick(y, "liu_nian_from", "current_da_yun"),
        "da_yun": [_pick(x, "ganzhi", "start_year", "end_year", "xun_kong") for x in y["da_yun"]],
        "liu_nian": [_pick(x, "year", "ganzhi", "xun_kong") for x in y["liu_nian"]],
    }
    out["晚子时"] = bool(d.get("late_zi_note"))
    if d.get("late_zi_note"):
        out["late_zi_note"] = _pick(d["late_zi_note"], "本盘所用（日柱不换日）", "另一派（日柱进为次日）")
    return out


def _ziwei(d):
    c = d["chart"]
    out = _pick(c, "gender", "chineseDate", "earthlyBranchOfSoulPalace",
                "earthlyBranchOfBodyPalace", "soul", "body", "fiveElementsClass")
    if len(c["palaces"]) != 12:
        raise ValueError("紫微十二宫不完整")
    out["palaces"] = []
    for p in c["palaces"]:
        palace = _pick(p, "name", "heavenlyStem", "earthlyBranch", "isBodyPalace",
                       "changsheng12", "boshi12", "jiangqian12", "suiqian12")
        for kind in ("majorStars", "minorStars"):
            palace[kind] = [_pick(s, "name", "brightness", "mutagen") for s in p[kind]]
        palace["adjectiveStars"] = [_leaf(s["name"]) for s in p["adjectiveStars"]]
        palace["decadal"] = _pick(p["decadal"], "range", "heavenlyStem", "earthlyBranch")
        out["palaces"].append(palace)
    return out


def _qimen(d):
    ys = d["yong_shen"]
    targets = _pick(ys, "开门（事业/工作）", "生门（财富/资产）", "景门（合同/文书）", "伤门（车辆/出行）",
                    "值符（领导/贵人）", "六合（婚姻/中介）", "乙（女方/柔顺）", "庚（男方/阻隔）",
                    "戊（资本/本金）", "丁（文书/信息）")
    for key in ("日干（求测人）", "时干（所测之事）"):
        targets[key] = _pick(ys[key], "干", "落宫")
    cells = {}
    for i in range(1, 10):
        p = d["palaces"][str(i)]
        cells[str(i)] = {**_pick(p, "八卦", "方位", "宫五行", "地盘干", "八门", "八神", "标记"),
                         "天盘": [_pick(s, "star", "gan") for s in p["天盘"]]}
    return {
        "起局时间": _leaf(d["time_info"]["solar_time"]),
        "bazi_info": _pick(d["bazi_info"], *_FOUR),
        "qimen_info": _pick(d["qimen_info"], "solar_term", "futou", "yuan_period",
                            "dun_type", "ju_number", "ju_method", "pan_method"),
        "zhi_fu_zhi_shi": _pick(d["zhi_fu_zhi_shi"], "旬首", "旬首遁干", "时辰旬内序数",
                               "值符星", "值符原落宫", "值符所临宫", "值使门", "值使所落宫",
                               "旬空", "空亡落宫", "盘态"),
        "palaces": cells, "yong_shen": targets,
    }


def _fengshui(d):
    stars = d["yearly_flying_stars"]
    return {
        "user_info": _pick(d["user_info"], "ming_gua", "group", "lucky_directions", "unlucky_directions"),
        "house_info": _pick(d["house_info"], "sitting_direction", "sitting_degree",
                            "facing_direction", "facing_degree", "mountain_boundary_distance",
                            "sitting_mountain_candidates", "zai_gua", "house_group", "is_match"),
        "角度说明": "仅有方位时，度数为引擎采用的方位代表值，未经现场测量核验。",
        "yearly_flying_stars": {
            "year": _leaf(stars["year"]),
            "stars_position": _pick(stars["stars_position"], "中宫", "西北", "正西", "东北",
                                    "正南", "正北", "西南", "正东", "东南"),
        },
    }


def _huangli(d):
    return {
        "日期": _pick(d["日期"], "公历", "星期", "农历", "干支", "生肖", "节气"),
        "今日能量": _pick(d["今日能量"], "十二建星", "建星释义", "值神", "黄黑道", "纳音", "吉神宜趋", "凶煞宜忌"),
        "宜忌": _pick(d["宜忌"], "宜", "忌"),
        "生肖": _pick(d["生肖"], "冲", "相冲生肖", "六合生肖", "三合生肖"),
        "方位": _pick(d["方位"], "煞方", "喜神", "财神", "福神", "阳贵神", "阴贵神"),
        "吉时": {key: [_pick(t, "时辰", "时段", "值神") for t in d["吉时"][key]]
               for key in ("全部黄道吉时", "白天黄道吉时")},
        "搭配灵感": _pick(d["搭配灵感"], "性质", "依据", "日干五行", "主色", "搭配色", "配饰", "数字"),
    }


def _name(d):
    basis, method = d["bazi_basis"], d["method"]
    out = {
        "input": _pick(d["input"], "surname", "gender", "style"),
        "bazi_basis": {
            "pillars": _pick(basis["pillars"], *_FOUR),
            "visible_element_counts": _pick(basis["visible_element_counts"], *"金木水火土"),
            **_pick(basis, "target_elements", "target_source", "important_note"),
        },
        "method": {**_pick(method, "generated_candidates", "returned_candidates"),
                   "weights": _pick(method["weights"], *_SCORES)},
        "corpus": _pick(d["corpus"], "loaded_names"),
        "candidates": [],
    }
    for c in d["candidates"][:_DETAIL_LIMIT]:
        out["candidates"].append({
            **_pick(c, "name", "pinyin", "tones", "elements", "styles", "meaning",
                    "score", "score_before_cap", "sound_notes", "warnings"),
            "score_breakdown": _pick(c["score_breakdown"], *_SCORES, "preference_bonus"),
            "allusion": _pick(c["allusion"], "verified", "source", "quote", "interpretation"),
        })
    rest = d["candidates"][_DETAIL_LIMIT:]
    if rest:
        out["其余候选"] = [_pick(c, "name", "score") for c in rest]
        out["范围"] = f"本次返回 {len(d['candidates'])} 名，仅前 {_DETAIL_LIMIT} 名有评分和出处等详情，其余仅附姓名与总分。"
    return out


def _aspects(rows, cross=False):
    # 相位表保留所有行，以共用列名减少重复文本。未提供入出相时使用 null。
    pair = ["A盘点位", "B盘点位"] if cross else ["点位一", "点位二"]
    return {
        "列": pair + ["相位", "实际夹角°", "偏差°", "容许度°", "入出相"],
        "行": [[_leaf(r["a"]), _leaf(r["b"]), _leaf(r["name"]), round(r["separation"], 4),
               round(r["orb"], 4), _leaf(r["limit"]), _leaf(r.get("phase"))] for r in rows],
    }


def _natal(d):
    if len(d["houses"]) != 12:
        raise ValueError("星盘十二宫不完整")
    out = {
        "bodies": {k: _pick(d["bodies"][k], "sign", "degree", "house", "retrograde", "element",
                            "modality") for k in _BODIES},
        "angles": {k: _pick(d["angles"][k], "sign", "degree", "house") for k in _AXES},
        "houses": [_pick(h, "number", "sign", "degree", "occupants", "traditional_ruler",
                         "ruler_house", "modern_ruler", "modern_ruler_house") for h in d["houses"]],
        "aspects": _aspects(d["aspects"]),
        "distribution": {},
    }
    for key in ("bodies", "angles"):
        group = d["distribution"][key]
        out["distribution"][key] = {
            "total": _leaf(group["total"]),
            "elements": _pick(group["elements"], "火象", "土象", "风象", "水象"),
            "modalities": _pick(group["modalities"], "基本", "固定", "变动"),
        }
    return out


def _western(d):
    settings = d["settings"]
    out = {"settings": {
        **_pick(settings, "zodiac", "frame", "house_system", "house_assignment", "ephemeris"),
        "orbs": _pick(settings["orbs"], "0", "60", "90", "120", "180"),
        "口径": "degree 为星座内度数。相位角度约至小数点后四位。天体与角点分计，角点只统计 ASC 和 MC。",
    }}
    if d["kind"] == "natal":
        return {**out, **_natal(d)}
    return {
        **out, "A": _natal(d["a"]), "B": _natal(d["b"]),
        "aspects": _aspects(d["aspects"], cross=True),
        "overlays": {k: _pick(d["overlays"][k], *_BODIES, "ASC", "MC") for k in ("a_in_b", "b_in_a")},
    }


_PROJECTORS = {"bazi": _bazi, "ziwei": _ziwei, "qimen": _qimen, "fengshui": _fengshui,
               "huangli": _huangli, "name": _name, "natal": _western, "synastry": _western}


def chart_facts(mode: str, data: dict) -> dict:
    """仅传入同一请求经 server.calculate 得到的结果，不能据此主张盘面已匿名。"""
    if not isinstance(mode, str) or mode not in _PROJECTORS:
        raise ValueError("该模式不支持深度解读")
    if not isinstance(data, dict) or data.get("status") != "success":
        raise ValueError("排盘未成功，请先重新计算")
    if mode in ("natal", "synastry") and data.get("kind") != mode:
        raise ValueError("星盘类型与解读模式不一致")
    try:
        return _PROJECTORS[mode](data)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("排盘数据不完整或与解读模式不一致，请重新计算") from exc
