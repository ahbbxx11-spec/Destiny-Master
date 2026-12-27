#!/usr/bin/env python3
"""命理大师本机界面。运行 ./venv/bin/python3 -B webapp/server.py --open。"""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import webbrowser
import reading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STATIC = HERE / "static"
SOCIAL = ROOT / "output" / "social"
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "western-astrology-skill" / "scripts"),
                str(ROOT / "huangli-daily-skill" / "scripts")]
MAX_BODY = 32 * 1024
STATIC_TYPES = {".html", ".css", ".js", ".mjs", ".json", ".svg", ".png", ".jpg", ".jpeg",
                ".gif", ".webp", ".avif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".webmanifest"}


def field(payload, key, label, default=None):
    value = payload.get(key)
    if value is None or value == "":
        if default is not None:
            return default
        raise ValueError(f"请填写{label}")
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"请核对{label}")
    return value.strip()


def integer(payload, key, label, default=None):
    value = payload.get(key)
    if value is None or value == "":
        return default
    if not re.fullmatch("[0-9]{1,4}", str(value)) or int(value) == 0:
        raise ValueError(f"请核对{label}")
    return int(value)


def date_input(payload, day_only=False):
    key = "date" if day_only else "birth"
    label = "公历日期" if day_only else "公历日期与时刻"
    value = field(payload, key, label).replace("T", " ")
    fmt = "%Y-%m-%d" if day_only else "%Y-%m-%d %H:%M"
    try:
        return datetime.strptime(value, fmt).strftime(fmt)
    except ValueError as exc:
        raise ValueError(f"{label}无效，请核对年月日" + ("" if day_only else "和时分")) from exc


def calculate(data):
    """从白名单字段构造调用。接口不接受脚本名、文件路径或命令行选项。"""
    mode = field(data, "mode", "排盘类型")
    if mode in ("natal", "synastry"):
        import astro
        houses = field(data, "houses", "宫制", "placidus")
        orbs = data.get("orbs")
        if orbs is not None and not isinstance(orbs, dict):
            raise ValueError("请按相位角度提供容许度")
        if mode == "natal":
            return astro.natal(**astro.checked_person(data.get("person"), "本命盘"),
                               houses=houses, orbs=orbs)
        return astro.synastry(data.get("a"), data.get("b"), houses=houses, orbs=orbs)

    if mode == "zodiac":
        import zodiac
        return {"status": "success", "signs": zodiac.lookup(field(data, "query", "查询词", ""))}
    if mode == "sun":
        import zodiac
        return zodiac.sun_sign(date_input(data, day_only=True), field(data, "tz", "时区", "") or None)
    if mode == "huangli":
        from get_huangli import get_huangli_info
        return get_huangli_info(date_input(data, day_only=True))
    if mode == "qimen":
        from qimen_calc import calculate_qimen
        return calculate_qimen(date_input(data))
    if mode not in ("bazi", "name", "fengshui", "ziwei"):
        raise ValueError("不支持该排盘类型")

    gender = field(data, "gender", "性别")
    if gender not in ("男", "女"):
        raise ValueError("性别请选择男或女")
    if mode == "fengshui":
        from fengshui_calc import analyze_fengshui
        year = integer(data, "birth_year", "出生年份")
        if year is None:
            raise ValueError("请填写出生年份")
        return json.loads(analyze_fengshui(year, gender, field(data, "orientation", "坐向"),
                                           integer(data, "year", "流年年份")))
    birth = date_input(data)
    if mode == "ziwei":
        from ziwei_adapter import calculate_ziwei
        return calculate_ziwei(birth, gender)
    if mode == "bazi":
        from bazi_calc import calculate_bazi
        return calculate_bazi(birth, gender, integer(data, "year", "流年起始年份"))

    from name_generator import generate_names
    elements = data.get("elements") or ""
    if isinstance(elements, list) and all(isinstance(x, str) for x in elements):
        elements = ",".join(elements)
    if not isinstance(elements, str):
        raise ValueError("请核对指定的五行")
    if re.fullmatch("[金木水火土]+", elements):
        elements = ",".join(elements)
    return generate_names(field(data, "surname", "姓氏"), birth, gender,
                          count=integer(data, "count", "候选数量", 10),
                          style=field(data, "style", "取名风格", ""), elements=elements,
                          preferred_chars=field(data, "preferred_chars", "偏好字", ""),
                          avoid_chars=field(data, "avoid_chars", "避用字", ""))


def card_pairs():
    """仅列出标准双卡，排除软链、底稿和编辑过程文件。"""
    result = {}
    if SOCIAL.resolve() != SOCIAL:
        return result
    for pattern in ("????-??/????-??-??", "????-??-??"):
        for day in SOCIAL.glob(pattern):
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day.name):
                continue
            if day.parent != SOCIAL and day.parent.name != day.name[:7]:
                continue
            pair = [day / f"{day.name[5:]}-card-0{n}.png" for n in (1, 2)]
            if all(p.is_file() and p.resolve() == p for p in pair):
                result[day.name] = pair
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # 不写入请求路径、查询参数和出生资料。
        pass

    def respond(self, status, content, mime="application/json; charset=utf-8", chart_key=None):
        if isinstance(content, dict):
            content = json.dumps(content, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        if chart_key:
            self.send_header("X-Chart-Key", chart_key)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(content)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def error(self, code, message):
        self.respond(code, {"status": "error", "message": message})

    def local_request(self):
        port = self.server.server_port
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            hosts.update(("localhost", "127.0.0.1"))
        if host not in hosts or (origin is not None and origin != f"http://{host}"):
            self.error(403, "请在本机服务页面访问")
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        try:
            path = unquote(urlsplit(self.path).path, errors="strict")
            if path == "/api/health":
                return self.respond(200, {"status": "success", "service": "destiny-master"})
            if path == "/api/cards":
                return self.respond(200, {"status": "success", "dates": sorted(card_pairs())})
            card = re.fullmatch(r"/api/cards/(\d{4}-\d{2}-\d{2})/([12])\.png", path)
            if card:
                pair = card_pairs().get(card[1])
                if not pair:
                    return self.error(404, "此日期没有存档双卡")
                return self.respond(200, pair[int(card[2]) - 1].read_bytes(), "image/png")
            if path == "/":
                path = "/index.html"
            target = (STATIC / path.lstrip("/")).resolve()
            target.relative_to(STATIC)
            if (target.suffix.lower() not in STATIC_TYPES or not target.is_file()
                    or any(p.startswith(".") for p in path.split("/"))):
                return self.error(404, "找不到该资源")
            content = target.read_bytes()
            mime = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            if mime.startswith("text/"):
                mime += "; charset=utf-8"
        except (OSError, ValueError, RuntimeError):
            return self.error(404, "找不到该资源")
        self.respond(200, content, mime)

    do_HEAD = do_GET

    def do_POST(self):
        if not self.local_request():
            return
        path = self.path.partition("?")[0]
        ai = re.fullmatch(r"/api/reading/(preview|start|status|cancel)", path)
        if ai and self.headers.get("Origin") != "http://" + self.headers["Host"]:
            return self.error(403, "请从本机工作台发起解读")
        if not ai and path not in ("/api/calculate", "/api/report"):
            return self.error(404, "找不到该接口")
        if self.headers.get_content_type() != "application/json":
            return self.error(415, "请使用 JSON 提交排盘资料")
        size = self.headers.get("Content-Length", "")
        if not re.fullmatch("[0-9]{1,10}", size) or "Transfer-Encoding" in self.headers:
            return self.error(400, "请求长度无效")
        if int(size) > MAX_BODY:
            return self.error(413, "排盘资料过长，请精简后重试")
        try:
            data = json.loads(self.rfile.read(int(size)).decode("utf-8"))
            if not isinstance(data, dict):
                return self.error(400, "请使用 JSON 对象提交排盘资料")
        except (UnicodeError, ValueError, RecursionError):
            return self.error(400, "无法解析排盘资料，请核对 JSON 格式")
        if path == "/api/report" and data.get("mode") not in ("natal", "synastry"):
            return self.error(400, "独立星盘报告仅支持本命盘和双人比较盘")
        try:
            if ai:
                return self.respond(200, reading.dispatch(ai[1], data, calculate))
            result = calculate(data)
            if result.get("status") == "error":
                return self.error(422, result.get("message") or "请核对排盘资料")
            result["status"] = "success"
            if path == "/api/report":
                from chart_report import render_report
                page = render_report(result).encode("utf-8")
                return self.respond(200, page, "text/html; charset=utf-8")
            self.respond(200, result, chart_key=reading.digest(result))
        except (OverflowError, UnicodeError):
            self.error(422, "请核对输入字符、数值和日期范围")
        except ValueError as exc:
            self.error(422, str(exc))
        except (ImportError, RuntimeError, TimeoutError):
            self.error(503, "排盘引擎暂时不可用，请检查项目虚拟环境和相关依赖")
        except Exception:
            self.error(500, "计算未完成，请核对输入资料及本地引擎")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8716, help="本机端口，0 为自动分配")
    parser.add_argument("--open", action="store_true", help="启动后打开默认浏览器")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("端口范围为 0 至 65535")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        parser.error(f"无法启动本地服务。请检查端口是否被占用，或指定 --port 0。{exc}")
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"命理大师已启动　{url}　按 Ctrl+C 停止服务。", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            reading.jobs.shutdown()


if __name__ == "__main__":
    main()
