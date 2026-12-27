"""校验 iztro 的 JSON，保留命令行和工作台使用的字段名及空值。

直接定义对外输出结构，避免导入 py_iztro 的原生运行时和依赖高版本
Python 语法的模型。未声明的内部字段（如 rawDates）不进入报告。
"""
from typing import List, Literal, Optional

from pydantic import BaseModel


class Star(BaseModel):
    name: str
    type: Literal["major", "soft", "tough", "adjective", "flower", "helper", "lucun", "tianma"]
    scope: str
    brightness: Optional[str] = None
    mutagen: Optional[str] = None


class Decadal(BaseModel):
    range: List[int]
    heavenlyStem: str
    earthlyBranch: str


class Palace(BaseModel):
    index: int
    name: str
    isBodyPalace: bool
    isOriginalPalace: bool
    heavenlyStem: str
    earthlyBranch: str
    majorStars: List[Star]
    minorStars: List[Star]
    adjectiveStars: List[Star]
    changsheng12: str
    boshi12: str
    jiangqian12: str
    suiqian12: str
    decadal: Decadal
    ages: List[int]


class Chart(BaseModel):
    gender: str
    solarDate: str
    lunarDate: str
    chineseDate: str
    time: str
    timeRange: str
    sign: str
    zodiac: str
    earthlyBranchOfSoulPalace: str
    earthlyBranchOfBodyPalace: str
    soul: str
    body: str
    fiveElementsClass: str
    palaces: List[Palace]
