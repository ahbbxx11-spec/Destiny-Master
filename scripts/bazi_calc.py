import sys
import json
from lunar_python import Solar

def calculate_bazi(date_str, gender):
    try:
        # date_str format: YYYY-MM-DD HH:MM
        date_parts = date_str.split(" ")
        ymd = date_parts[0].split("-")
        hm = date_parts[1].split(":")
        
        year = int(ymd[0])
        month = int(ymd[1])
        day = int(ymd[2])
        hour = int(hm[0])
        minute = int(hm[1])
        
        solar = Solar.fromYmdHms(year, month, day, hour, minute, 0)
        lunar = solar.getLunar()
        eight_char = lunar.getEightChar()
        
        result = {
            "solar_date": solar.toYmdHms(),
            "lunar_date": lunar.toString(),
            "gender": gender,
            "bazi": {
                "year": eight_char.getYear(),
                "month": eight_char.getMonth(),
                "day": eight_char.getDay(),
                "time": eight_char.getTime()
            },
            "wuxing": {
                "year": eight_char.getYearWuXing(),
                "month": eight_char.getMonthWuXing(),
                "day": eight_char.getDayWuXing(),
                "time": eight_char.getTimeWuXing()
            },
            "shishen": {
                "year_gan": eight_char.getYearShiShenGan(),
                "month_gan": eight_char.getMonthShiShenGan(),
                "time_gan": eight_char.getTimeShiShenGan(),
                "year_zhi": eight_char.getYearShiShenZhi(),
                "month_zhi": eight_char.getMonthShiShenZhi(),
                "day_zhi": eight_char.getDayShiShenZhi(),
                "time_zhi": eight_char.getTimeShiShenZhi()
            },
            "day_master": eight_char.getDayGan(),
            "xun_kong": {
                "year": eight_char.getYearXunKong(),
                "month": eight_char.getMonthXunKong(),
                "day": eight_char.getDayXunKong(),
                "time": eight_char.getTimeXunKong()
            }
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Missing arguments. Usage: python bazi_calc.py 'YYYY-MM-DD HH:MM' '男/女'"}, ensure_ascii=False))
        sys.exit(1)
    
    date_str = sys.argv[1]
    gender = sys.argv[2]
    calculate_bazi(date_str, gender)
