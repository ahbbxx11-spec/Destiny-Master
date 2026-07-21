import sys
import json
from py_iztro import Astro

def calculate_ziwei(date_str, gender):
    try:
        # date_str format: YYYY-MM-DD HH:MM
        date_parts = date_str.split(" ")
        ymd = date_parts[0]
        hm = date_parts[1].split(":")
        
        hour = int(hm[0])
        
        # Convert hour to shichen index (0: zi, 1: chou, ... 11: hai)
        time_index = (hour + 1) // 2 % 12
        
        astro = Astro()
        # by_solar takes (date: str, time_index: int, gender: str)
        result = astro.by_solar(ymd, time_index, gender)
        
        # Py-iztro result has a built-in method to export json
        print(result.model_dump_json(by_alias=True, indent=2))
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(json.dumps({"error": str(e)}, ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Missing arguments. Usage: python ziwei_calc.py 'YYYY-MM-DD HH:MM' '男/女'"}, ensure_ascii=False))
        sys.exit(1)
    
    date_str = sys.argv[1]
    gender = sys.argv[2]
    calculate_ziwei(date_str, gender)
