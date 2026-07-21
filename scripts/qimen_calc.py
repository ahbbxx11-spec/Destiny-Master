import sys
import json
from datetime import datetime
from lunar_python import Solar, Lunar

# 节气对应的阴阳遁和局数（上中下三元）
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

# 地支对应的三元（子午卯酉为上元，寅申巳亥为中元，辰戌丑未为下元）
ZHI_YUAN_MAP = {
    "子": 0, "午": 0, "卯": 0, "酉": 0,
    "寅": 1, "申": 1, "巳": 1, "亥": 1,
    "辰": 2, "戌": 2, "丑": 2, "未": 2
}

def calculate_qimen(dt_str=None):
    try:
        if dt_str:
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        else:
            dt = datetime.now()
            
        solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
        lunar = solar.getLunar()
        bazi = lunar.getEightChar()
        
        # 提取四柱
        year_ganzhi = bazi.getYear()
        month_ganzhi = bazi.getMonth()
        day_ganzhi = bazi.getDay()
        time_ganzhi = bazi.getTime()
        
        # 提取当前节气
        jieqi_obj = lunar.getPrevJieQi(True) # 获取当前所属的节气
        jieqi_name = jieqi_obj.getName()
        
        # 推算遁局（采用简化的拆补法：看日支所属三元）
        day_zhi = day_ganzhi[1]
        yuan_index = ZHI_YUAN_MAP.get(day_zhi, 0)
        
        dun_type = "未知"
        ju_num = 0
        
        if jieqi_name in QIMEN_JU_MAP:
            dun_type, ju_list = QIMEN_JU_MAP[jieqi_name]
            ju_num = ju_list[yuan_index]
            
        result = {
            "status": "success",
            "time_info": {
                "solar_time": dt.strftime("%Y-%m-%d %H:%M"),
                "lunar_date": f"农历 {lunar.getYear()}年 {lunar.getMonthInChinese()}月 {lunar.getDayInChinese()}"
            },
            "bazi_info": {
                "year": year_ganzhi,
                "month": month_ganzhi,
                "day": day_ganzhi,
                "time": time_ganzhi
            },
            "qimen_info": {
                "solar_term": jieqi_name,
                "dun_type": dun_type,
                "ju_number": f"{dun_type}{ju_num}局",
                "yuan_period": ["上元", "中元", "下元"][yuan_index]
            },
            "message": "请 Agent 基于上述干支与局数，结合 knowledge/05_qimen.md 中的理法，自行推演九宫八卦的星门神落宫状态并给出咨询建议。"
        }
        
        return json.dumps(result, ensure_ascii=False, indent=2)
        
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)

if __name__ == "__main__":
    time_arg = sys.argv[1] if len(sys.argv) > 1 else None
    print(calculate_qimen(time_arg))
