"""为本地界面隔离运行 py-iztro 自带的排盘程序，避免加载 PythonMonkey。"""
import json
import shutil
import subprocess
import sys
from datetime import datetime
from functools import lru_cache
from importlib import util
from pathlib import Path
from threading import Lock

try:
    from ziwei_calc import VALID_GENDER, hour_to_time_index
except ModuleNotFoundError:
    from scripts.ziwei_calc import VALID_GENDER, hour_to_time_index


_model_lock = Lock()


@lru_cache(maxsize=1)
def _resources():
    # 不导入 py_iztro 包本身。其 __init__ 会启动与某些本机环境不兼容的原生运行时。
    package = util.find_spec("py_iztro")
    if not package or not package.origin:
        raise ValueError("紫微排盘需要 py-iztro，请使用已安装项目依赖的 Python 环境。")
    root = Path(package.origin).parent
    scripts = list((root / "res").glob("iztro-*.min.js"))
    if len(scripts) != 1 or not (root / "models.py").is_file():
        raise ValueError("无法确定 py-iztro 的排盘资源，请检查安装版本。")

    # 复用原包 Pydantic 模型。JS 对象已通过 JSON 展开，无需 PythonMonkey 的代理转换。
    spec = util.spec_from_file_location("_webapp_iztro_models", root / "models.py")
    models = util.module_from_spec(spec)
    sys.modules[spec.name] = models
    try:
        spec.loader.exec_module(models)
        return scripts[0], models.AstrolabeModel
    except (AttributeError, ImportError, OSError, TypeError, ValueError) as exc:
        sys.modules.pop(spec.name, None)
        raise ValueError("无法载入紫微数据模型，请核对 py-iztro 及其依赖。") from exc


def calculate_ziwei(birth, gender):
    if not isinstance(gender, str) or gender not in VALID_GENDER:
        raise ValueError("紫微排盘的性别应为男或女。")
    try:
        when = datetime.strptime(birth, "%Y-%m-%d %H:%M")
    except (TypeError, ValueError) as exc:
        raise ValueError("请提供有效的公历出生时间，格式为 YYYY-MM-DD HH:MM。") from exc
    index = hour_to_time_index(when.hour)
    node = shutil.which("node") or shutil.which("node", path="/opt/homebrew/bin:/usr/local/bin")
    if not node:
        raise ValueError("紫微排盘需要 Node.js，请确认已安装并能运行 node。")
    with _model_lock:
        library, model = _resources()
    args = [node, str(Path(__file__).with_name("ziwei.js")), str(library)]
    data = [when.date().isoformat(), index, gender]
    try:
        result = subprocess.run(args, input=json.dumps(data), capture_output=True,
                                encoding="utf-8", timeout=8, check=True)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("紫微排盘超时，请稍后重试。") from exc
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("紫微排盘进程未完成，请核对出生资料和本地 Node.js、py-iztro 环境。") from exc
    try:
        chart = model.model_validate_json(result.stdout).model_dump(mode="json", by_alias=True)
    except ValueError as exc:
        raise ValueError("紫微排盘返回了不完整的数据，请核对引擎版本。") from exc
    if len(chart["palaces"]) != 12 or {p["index"] for p in chart["palaces"]} != set(range(12)):
        raise ValueError("紫微十二宫不完整，请核对出生时间。")
    return {"status": "success", "input": {"solar": birth, "gender": gender, "time_index": index},
            "chart": chart}
