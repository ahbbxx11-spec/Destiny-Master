import sys
import json
import re
from datetime import datetime
from lunar_python import LunarYear

# 卦象名称与五行、东/西四命对应表
GUA_MAP = {
    1: {"name": "坎水", "group": "东四", "lucky": ["东南/生气", "正南/延年", "正东/天医", "正北/伏位"], "unlucky": ["西南/绝命", "东北/五鬼", "西北/六煞", "正西/祸害"]},
    2: {"name": "坤土", "group": "西四", "lucky": ["东北/生气", "西北/延年", "正西/天医", "西南/伏位"], "unlucky": ["正北/绝命", "东南/五鬼", "正南/六煞", "正东/祸害"]},
    3: {"name": "震木", "group": "东四", "lucky": ["正南/生气", "东南/延年", "正北/天医", "正东/伏位"], "unlucky": ["正西/绝命", "西北/五鬼", "东北/六煞", "西南/祸害"]},
    4: {"name": "巽木", "group": "东四", "lucky": ["正北/生气", "正东/延年", "正南/天医", "东南/伏位"], "unlucky": ["东北/绝命", "西南/五鬼", "正西/六煞", "西北/祸害"]},
    6: {"name": "乾金", "group": "西四", "lucky": ["正西/生气", "西南/延年", "东北/天医", "西北/伏位"], "unlucky": ["正南/绝命", "正东/五鬼", "正北/六煞", "东南/祸害"]},
    7: {"name": "兑金", "group": "西四", "lucky": ["西北/生气", "东北/延年", "西南/天医", "正西/伏位"], "unlucky": ["正东/绝命", "正南/五鬼", "东南/六煞", "正北/祸害"]},
    8: {"name": "艮土", "group": "西四", "lucky": ["西南/生气", "正西/延年", "西北/天医", "东北/伏位"], "unlucky": ["东南/绝命", "正北/五鬼", "正东/六煞", "正南/祸害"]},
    9: {"name": "离火", "group": "东四", "lucky": ["正东/生气", "正北/延年", "东南/天医", "正南/伏位"], "unlucky": ["西北/绝命", "正西/五鬼", "西南/六煞", "东北/祸害"]}
}

# 坐向转宅卦
ZAI_GUA_MAP = {
    "北": 1, "子": 1, "壬": 1, "癸": 1,
    "西南": 2, "未": 2, "坤": 2, "申": 2,
    "东": 3, "甲": 3, "卯": 3, "乙": 3,
    "东南": 4, "辰": 4, "巽": 4, "巳": 4,
    "西北": 6, "戌": 6, "乾": 6, "亥": 6,
    "西": 7, "庚": 7, "酉": 7, "辛": 7,
    "东北": 8, "丑": 8, "艮": 8, "寅": 8,
    "南": 9, "丙": 9, "午": 9, "丁": 9
}

MOUNTAINS = [
    "子", "癸", "丑", "艮", "寅", "甲", "卯", "乙",
    "辰", "巽", "巳", "丙", "午", "丁", "未", "坤",
    "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬",
]

GUA_DIRECTION = {
    1: "北", 2: "西南", 3: "东", 4: "东南",
    6: "西北", 7: "西", 8: "东北", 9: "南",
}

OPPOSITE_GUA = {1: 9, 9: 1, 2: 8, 8: 2, 3: 7, 7: 3, 4: 6, 6: 4}


def normalize_gender(gender):
    """统一并校验性别输入。"""
    aliases = {
        "男": "男", "male": "男", "m": "男", "1": "男",
        "女": "女", "female": "女", "f": "女", "0": "女",
    }
    normalized = aliases.get(str(gender).strip().lower())
    if normalized is None:
        raise ValueError(f"无法识别的性别：{gender}（应为 男 或 女）")
    return normalized


def bearing_to_mountain(bearing):
    """将以正北为 0°、顺时针增加的方位角转换为二十四山。"""
    normalized = float(bearing) % 360
    index = int((normalized + 7.5) // 15) % 24
    return MOUNTAINS[index]


def _token_orientation(token):
    """解析八方、二十四山或度数，返回标准标签、宅卦和中心度数。"""
    cleaned = token.strip().replace("度", "°")
    degree_match = re.fullmatch(r"(\d+(?:\.\d+)?)°?", cleaned)
    if degree_match:
        degree = float(degree_match.group(1)) % 360
        mountain = bearing_to_mountain(degree)
        return mountain, ZAI_GUA_MAP[mountain], degree, True

    if cleaned not in ZAI_GUA_MAP:
        raise ValueError(f"无法识别的方位：{token}")

    gua_num = ZAI_GUA_MAP[cleaned]
    if cleaned in MOUNTAINS:
        degree = MOUNTAINS.index(cleaned) * 15.0
    else:
        degree = {
            "北": 0.0, "东北": 45.0, "东": 90.0, "东南": 135.0,
            "南": 180.0, "西南": 225.0, "西": 270.0, "西北": 315.0,
        }[cleaned]
    return cleaned, gua_num, degree, False


def _angle_distance(first, second):
    return abs((first - second + 180) % 360 - 180)


def distance_to_mountain_boundary(bearing):
    """返回方位角距最近二十四山分界线的角度。"""
    return abs((float(bearing) % 15) - 7.5)


def mountain_candidates(bearing, threshold=2.0):
    """临近二十四山边界时返回两侧候选，否则返回唯一坐山。"""
    normalized = float(bearing) % 360
    if distance_to_mountain_boundary(normalized) > threshold:
        return [bearing_to_mountain(normalized)]
    lower_center_index = int(normalized // 15) % 24
    return [MOUNTAINS[lower_center_index], MOUNTAINS[(lower_center_index + 1) % 24]]


def parse_orientation(sitting_direction):
    """解析明确坐方、坐向组合或带前缀的罗盘度数。

    宅卦以坐方为准。不能把「大门朝东」等门向直接当作住宅坐方，
    但可以把多轮测量后确认的「朝135°」转换为相反的坐方。
    """
    raw = str(sitting_direction).strip().replace(" ", "")
    if not raw:
        raise ValueError("坐方不能为空")

    if raw.startswith("坐"):
        body = raw[1:]
        facing = None
        for separator in ("朝", "向"):
            if separator in body:
                sitting, facing = body.split(separator, 1)
                break
        else:
            sitting = body

        sitting_label, gua_num, sitting_degree, sitting_is_degree = _token_orientation(sitting)
        if facing:
            facing_label, facing_gua, facing_degree, facing_is_degree = _token_orientation(facing)
            if OPPOSITE_GUA[gua_num] != facing_gua:
                raise ValueError(f"坐方“{sitting}”与朝向“{facing}”并非相反方向")
            if sitting_is_degree and facing_is_degree:
                expected_facing = (sitting_degree + 180) % 360
                if _angle_distance(expected_facing, facing_degree) > 5:
                    raise ValueError(
                        f"坐向度数不一致：坐{sitting_degree:g}°对应约朝{expected_facing:g}°，"
                        f"收到朝{facing_degree:g}°"
                    )
        else:
            facing_degree = (sitting_degree + 180) % 360
            facing_label = bearing_to_mountain(facing_degree)
    elif raw.startswith(("朝", "向")):
        facing_token = raw[1:]
        if not re.fullmatch(r"\d+(?:\.\d+)?(?:°|度)?", facing_token):
            raise ValueError(
                f"无法仅凭“{sitting_direction}”确定住宅坐方；"
                "只有经过测量的朝向度数（如“朝135°”）才能自动反算坐方"
            )
        facing_label, facing_gua, facing_degree, _ = _token_orientation(facing_token)
        sitting_degree = (facing_degree + 180) % 360
        sitting_label = bearing_to_mountain(sitting_degree)
        gua_num = ZAI_GUA_MAP[sitting_label]
    else:
        if "朝" in raw or "向" in raw or re.fullmatch(r"\d+(?:\.\d+)?(?:°|度)?", raw):
            raise ValueError(
                f"无法从“{sitting_direction}”确定住宅坐方；"
                "请说明是坐方还是朝向，如“坐315°”或“朝135°”"
            )
        sitting_label, gua_num, sitting_degree, _ = _token_orientation(raw)
        facing_degree = (sitting_degree + 180) % 360
        facing_label = bearing_to_mountain(facing_degree)

    return {
        "input": sitting_direction,
        "sitting": sitting_label,
        "sitting_direction": GUA_DIRECTION[gua_num],
        "sitting_degree": round(sitting_degree, 2),
        "facing": facing_label,
        "facing_direction": GUA_DIRECTION[OPPOSITE_GUA[gua_num]],
        "facing_degree": round(facing_degree, 2),
        "mountain_boundary_distance": round(distance_to_mountain_boundary(sitting_degree), 2),
        "sitting_mountain_candidates": mountain_candidates(sitting_degree),
        "zai_gua_num": gua_num,
    }


def resolve_sitting_direction(sitting_direction):
    """兼容旧调用：返回标准坐方标签和宅卦数。"""
    orientation = parse_orientation(sitting_direction)
    return orientation["sitting"], orientation["zai_gua_num"]


def calculate_ming_gua(year, gender):
    # 计算所有位数的和
    year_sum = sum(int(digit) for digit in str(year))
    r = year_sum % 9
    if r == 0: r = 9
    
    if gender == "男":
        gua_num = (11 - r) % 9
        if gua_num == 0: gua_num = 9
        if gua_num == 5: gua_num = 2 # 男5宫寄坤2
    else:
        gua_num = (4 + r) % 9
        if gua_num == 0: gua_num = 9
        if gua_num == 5: gua_num = 8 # 女5宫寄艮8
        
    return gua_num

def get_yearly_flying_stars(year):
    # 洛书轨迹：中->西北->西->东北->南->北->西南->东->东南
    # 对应的九宫方位索引
    positions = ["中宫", "西北", "正西", "东北", "正南", "正北", "西南", "正东", "东南"]
    
    lunar_year = LunarYear.fromYear(year)
    center_star = lunar_year.getNineStar()
    # 九星名称通常包含如'一白','二黑'等，或者用getNumber()返回'一','二'
    num_str = center_star.getNumber()
    num_map = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
    center_num = num_map.get(num_str, 1)
    
    stars = {}
    current_num = center_num
    
    for pos in positions:
        stars[pos] = current_num
        current_num += 1
        if current_num > 9:
            current_num = 1
            
    return stars

def analyze_fengshui(birth_year, gender, sitting_direction, target_year=None):
    try:
        birth_year = int(birth_year)
        gender = normalize_gender(gender)
        current_year = int(target_year) if target_year is not None else datetime.now().year
        
        # 1. 命卦
        ming_gua_num = calculate_ming_gua(birth_year, gender)
        ming_info = GUA_MAP[ming_gua_num]
        
        # 2. 宅卦
        orientation = parse_orientation(sitting_direction)
        zai_gua_num = orientation["zai_gua_num"]
        zai_info = GUA_MAP[zai_gua_num]
                
        # 3. 流年飞星
        yearly_stars = get_yearly_flying_stars(current_year)
        
        result = {
            "status": "success",
            "user_info": {
                "birth_year": birth_year,
                "gender": gender,
                "ming_gua": f"{ming_info['name']}命",
                "group": f"{ming_info['group']}命",
                "lucky_directions": ming_info["lucky"],
                "unlucky_directions": ming_info["unlucky"]
            },
            "house_info": {
                **orientation,
                "zai_gua": f"{zai_info['name']}宅",
                "house_group": f"{zai_info['group']}宅",
                "is_match": ming_info["group"] == zai_info["group"]
            },
            "yearly_flying_stars": {
                "year": current_year,
                "stars_position": yearly_stars,
                "warning": f"重点排查今年 {list(yearly_stars.keys())[list(yearly_stars.values()).index(5)]} 的五黄大煞，以及 {list(yearly_stars.keys())[list(yearly_stars.values()).index(9)]} 的九紫喜神。"
            },
            "message": "请 Agent 根据上述底层排盘数据，结合 knowledge/06_fengshui.md，以及用户提供的户型图/照片形峦信息，输出最终的风水调理报告。"
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
        
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(json.dumps({"status": "error", "message": "Usage: python3 scripts/fengshui_calc.py <birth_year> <gender> <sitting_direction> [target_year]"}, ensure_ascii=False))
        sys.exit(1)
        
    year = sys.argv[1]
    gender = sys.argv[2]
    sitting = sys.argv[3]
    flying_star_year = sys.argv[4] if len(sys.argv) > 4 else None
    print(analyze_fengshui(year, gender, sitting, flying_star_year))
