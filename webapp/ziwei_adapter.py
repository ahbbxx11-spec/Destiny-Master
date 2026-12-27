"""沿用工作台的 birth 参数，排盘与校验统一由命令行引擎完成。"""
try:
    from ziwei_calc import calculate_ziwei as _calculate
except ModuleNotFoundError:
    from scripts.ziwei_calc import calculate_ziwei as _calculate


def calculate_ziwei(birth, gender):
    return _calculate(date_str=birth, gender=gender)
