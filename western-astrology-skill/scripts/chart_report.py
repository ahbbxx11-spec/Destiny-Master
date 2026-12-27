"""生成自含、可筛选、可打印的星盘报告，从计算结果读取所有位置。"""
from html import escape
from pathlib import Path

from astro_wheel import render_wheel, _degree

ASSETS = Path(__file__).resolve().parent.parent / "assets"
HOUSE_NAMES = {"placidus": "Placidus", "whole": "整宫制", "equal": "等宫制"}
AXES = {"ASC": "上升", "MC": "天顶", "DSC": "下降", "IC": "天底"}
TITLES = ["自我呈现", "个人资源", "日常沟通", "家庭居所", "创意与恋爱", "工作习惯",
          "伴侣与合作", "共享资源", "远行与深造", "职业角色", "朋友与社群", "独处与隐私"]
LEGEND = {0: "合相", 60: "六合", 90: "刑相", 120: "拱相", 180: "对冲"}


def table(head, rows, tag=""):
    headers = "".join(f"<th scope='col'>{s}</th>" for s in head)
    return (f'<div class="scroll"><table class="{tag}"><thead><tr>{headers}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def row(*fields, attrs=""):
    return f"<tr {attrs}>" + "".join(f"<td>{v}</td>" for v in fields) + "</tr>"


def pos(p):
    return f'{p["sign"]} <span class="num">{_degree(p["longitude"])}</span>'


def heading(index, title, note=""):
    return f'<h2><em>{index:02}</em>{title}<small>{note}</small></h2>'


def identity(c, key):
    s = c["input"]
    date, when = s["local"].split("T")
    date = date.replace("-", ".")
    loc = f'{s["lat"]:.5f}°, {s["lon"]:.5f}°'
    return (f'<div class="person {key}"><b>{key}</b><div><h3>{escape(s["label"])}</h3>'
            f'<div class="meta">{date} &nbsp; {when[:8]} &nbsp; UTC{when[8:]}<br>'
            f'{escape(s["tz"])} &nbsp;·&nbsp; {loc}</div></div></div>')


def summary(c, key, paired):
    counts = c["distribution"]["bodies"]
    amounts = counts["elements"]
    bars = "".join(f'<i class="e{i}" style="flex:{n}"></i>' for i, n in enumerate(amounts.values()) if n)
    labels = "".join(f'<span><i class="e{i}"></i>{k} {n}</span>' for i, (k, n) in enumerate(amounts.items()))
    modes = "　".join(f"{k} {n}" for k, n in counts["modalities"].items())
    points = {**c["bodies"], **c["angles"]}
    keys = ["太阳", "月亮", "ASC"] if paired else ["太阳", "月亮", "ASC", "MC", "DSC", "IC"]
    key_rows = [row(AXES.get(k, k), pos(points[k]), f'{points[k]["house"]} 宫') for k in keys]
    return (identity(c, key) + table(["点位", "黄道位置", "本盘落宫"], key_rows, "summary")
            + f'<div class="bar">{bars}</div><div class="counts">{labels}</div>'
            + f'<div class="modes">{modes}<small>十天体</small></div>')


def aspect_table(rows, paired):
    cols = ["A 盘" if paired else "点位", "相位", "B 盘" if paired else "点位", "实际夹角", "实际偏差", "容许度"]
    if not paired:
        cols.append("状态")
    items = []
    for r in rows:
        fields = [r["a"], f'<span class="deg d{r["angle"]}">{r["name"]} {r["angle"]}°</span>', r["b"],
                  f'{r["separation"]:.3f}°', f'{r["orb"]:.3f}°', f'{r["limit"]:g}°']
        if not paired:
            fields.append(r.get("phase", "—"))
        items.append(row(*fields, attrs=f'data-angle="{r["angle"]}"'))
    return table(cols, items, "aspect") + '<p class="empty" hidden>该筛选条件下没有相位。</p>'


def aspect_filters(rows):
    buttons = [f'<button data-filter="all" aria-pressed="true">全部 {len(rows)}</button>']
    for angle, name in LEGEND.items():
        n = sum(r["angle"] == angle for r in rows)
        if n:
            buttons.append(f'<button class="d{angle}" data-filter="{angle}" aria-pressed="false">'
                           f'<i></i>{name} {n}</button>')
    return '<div class="filters">' + "".join(buttons) + '</div>'


def bodies_table(c):
    items = []
    for name, p in {**c["bodies"], **c["angles"]}.items():
        if name in AXES:
            motion, speed = "—", "—"
            name = f"{AXES[name]} {name}"
        else:
            motion = '<span class="rev">逆行</span>' if p["retrograde"] else "顺行" if p["speed"] else "停留"
            speed = f'{p["speed"]:+.5f}'
        items.append(row(name, pos(p), f'{p["house"]} 宫', p["element"]+" · "+p["modality"],
                         f'{p["longitude"]:.5f}°', speed, motion))
    return table(["点位", "黄道位置", "落宫", "元素与模式", "黄经", "度 / 日", "方向"], items)


def houses_table(c):
    items = []
    for h in c["houses"]:
        ruler = f'{h["traditional_ruler"]} · {h["ruler_house"]} 宫'
        if h["modern_ruler"] != h["traditional_ruler"]:
            ruler += f' / {h["modern_ruler"]} · {h["modern_ruler_house"]} 宫'
        items.append(row(f'{h["number"]} 宫', TITLES[h["number"]-1], pos(h),
                         f'{h["span"]:.2f}°', ruler, "、".join(h["occupants"]) or "—"))
    return table(["宫位", "传统主题", "宫头位置", "宫宽", "宫主星及其落宫 · 传统 / 现代", "宫内天体"], items)


def overlays(d):
    a, b = d["a"], d["b"]
    rows = []
    for key, house in d["overlays"]["a_in_b"].items():
        x = (a["bodies"] if key in a["bodies"] else a["angles"])[key]
        y = (b["bodies"] if key in b["bodies"] else b["angles"])[key]
        rows.append(row(key, pos(x), f'<b class="A">第 {house} 宫</b>', pos(y),
                        f'<b class="B">第 {d["overlays"]["b_in_a"][key]} 宫</b>'))
    return table(["点位", "A 的位置", "A 落在 B 的", "B 的位置", "B 落在 A 的"], rows)


def panel(d, section):
    paired = d["kind"] == "synastry"
    a, b = (d["a"], d["b"]) if paired else (d, None)
    key = "B" if section == "second" else "A"
    settings = d["settings"]
    title = "双人比较盘" if paired else "本命盘"
    note = "内圈 A · 外圈 B · 宫线采用 A 盘" if paired else "上升点在左 · 黄经逆时针递增"
    html = [f'<article id="{section}"><div class="intro"><section class="diagram">'
            f'<button class="zoom" aria-label="放大星盘">{render_wheel(a, b, d["aspects"])}</button>'
            f'<div class="caption">{note}　·　点击放大</div>{aspect_filters(d["aspects"])}</section>',
            f'<section class="details"><div class="overline">{"SYNASTRY" if paired else "NATAL CHART"}</div>'
            f'<h1>{title}</h1><p class="system">热带黄道　/　{HOUSE_NAMES[settings["house_system"]]}　/　地心视黄经</p>',
            summary(a, key, paired)]
    if paired:
        html.append(summary(b, "B", True))
    else:
        backwards = "、".join(n for n, p in a["bodies"].items() if p["retrograde"])
        html.append(f'<div class="motion">逆行天体　{backwards or "无"}</div>')
    html.append('</section></div>')
    if paired:
        html.extend([heading(1, "双向落宫", "按对方的十二宫划分"), overlays(d)])
    else:
        html.extend([heading(1, "天体与四轴", "宫位按未取整的黄经计算"), bodies_table(a),
                     heading(2, "十二宫", "空宫以横线标出"), houses_table(a)])
    html.extend([heading(2 if paired else 3, "跨盘相位" if paired else "本命相位", "按实际偏差从小到大"),
                 aspect_filters(d["aspects"]), aspect_table(d["aspects"], paired),
                 '<p class="fine">合相用金色弧线，六合与拱相用青色，刑相与对冲用朱色。虚线代表六合与刑相。'
                 '上升和天顶参与相位计算，反向轴不重复计入。'
                 + ('两张盘的时刻各自独立，跨盘相位不标入相、出相。' if paired else '入相、出相仅按两天体当时的相对黄经速度判定。')
                 + '</p></article>'])
    return "".join(html)


def render_report(data):
    paired = data["kind"] == "synastry"
    views = [("main", "双人比较盘" if paired else "本命盘", data)]
    if paired:
        views.extend([("first", "A 本命盘", data["a"]), ("second", "B 本命盘", data["b"])])
    tabs = "".join(f'<button data-view="{key}" aria-pressed="{str(key=="main").lower()}">{name}</button>'
                   for key, name, _ in views) if paired else ""
    panels = "".join(panel(d, k) for k, _, d in views)
    style = (ASSETS / "report.css").read_text(encoding="utf-8")
    script = (ASSETS / "report.js").read_text(encoding="utf-8")
    s = data["settings"]
    limits = "　".join(f'{LEGEND[int(k)]} {v:g}°' for k,v in s["orbs"].items())
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{views[0][1]} · 命理大师</title><style>{style}</style></head>
<body><header><div class="brand"><span>✳</span>命理大师 <em>星图</em></div>
<nav>{tabs}</nav><button id="print" title="打印当前盘的全部相位">打印当前盘</button></header>
<main>{panels}</main>
<footer>容许度　{limits}<br>Swiss Ephemeris {escape(s["version"])} · Moshier　 /　坐标依次为纬度、经度，南纬和西经取负值。盘面度分截取至整分，圆点标出真实位置。<br>
星盘计算与象征解读分开使用。宫位主题供文化参考。转发前请确认姓名、时间与坐标是否适合公开。</footer>
<dialog><form method="dialog"><button>关闭</button></form><div></div></dialog>
<script>{script}</script></body></html>"""
