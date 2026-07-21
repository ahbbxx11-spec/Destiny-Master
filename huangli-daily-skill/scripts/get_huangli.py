import sys
from lunar_python import Lunar
import datetime

def get_huangli_info(date_str=None):
    if date_str:
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d")
    else:
        dt = datetime.datetime.now()
        
    lunar = Lunar.fromDate(dt.year, dt.month, dt.day)
    
    print(f"公历日期: {dt.strftime('%Y-%m-%d')}")
    print(f"农历日期: {lunar.getYearInChinese()}年 {lunar.getMonthInChinese()}月 {lunar.getDayInChinese()}")
    print(f"节气: {lunar.getJieQi() or '无'}")
    print(f"十二建星: {lunar.getJian()}日")
    print(f"值神: {lunar.getZhiXing()} ({'黄道' if lunar.getDayTianShenType() == '黄道' else '黑道'})")
    print(f"当日宜: {', '.join(lunar.getDayYi())}")
    print(f"当日忌: {', '.join(lunar.getDayJi())}")
    print(f"冲煞: 冲{lunar.getDayChongDesc()} 煞{lunar.getDaySha()}")
    print(f"吉神宜趋: {', '.join(lunar.getDayJiShen())}")
    print(f"天干五行: {lunar.getDayGan()} ({lunar.getDayNaYin()})")

if __name__ == "__main__":
    date_input = sys.argv[1] if len(sys.argv) > 1 else None
    get_huangli_info(date_input)
