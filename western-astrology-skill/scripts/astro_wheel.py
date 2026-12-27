"""用 SVG 绘制本命盘、双人比较盘。所有黄经、宫头和相位来自排盘引擎。"""

import math
from html import escape

if __package__:
    from .zodiac import SIGNS
else:
    from zodiac import SIGNS


_INK, _PAPER = "#142f42", "#fffdf8"
_A, _B, _GOLD = "#15766d", "#b64f35", "#b18432"
_SIGN_PALETTE = (
    ("#f9e7de", "#a2442c"), ("#f2ead7", "#896528"),
    ("#e0f0ec", "#116b65"), ("#e6edf6", "#315c87"),
)

# 以线条绘制黄道符号，避免系统将部分星座显示为彩色表情。
_GLYPHS = (
    "M12 22V12C12 0 2 1 2 7Q2 11 5 11M12 12C12 0 22 1 22 7Q22 11 19 11",
    "M2 3C6 3 4 9 12 9S18 3 22 3M12 9a6.5 6.5 0 1 1 0 13a6.5 6.5 0 1 1 0-13",
    "M3 3Q12 6 21 3M3 21Q12 18 21 21M8 5V19M16 5V19",
    "M3 10C6 2 15 2 21 6M3 10a3.5 3.5 0 1 1 7 0a3.5 3.5 0 1 1-7 0"
    "M21 14C18 22 9 22 3 18M21 14a3.5 3.5 0 1 1-7 0a3.5 3.5 0 1 1 7 0",
    "M8 13a3.5 3.5 0 1 0 0.5 1C7 10 5 3 12 3C20 3 15 13 15 17C15 22 20 22 21 18",
    "M2 4Q4 4 4 8V17M4 8C4 2 10 2 10 8V17M10 8C10 2 15 2 15 8V16Q15 20 21 21"
    "M15 11C20 1 25 14 12 21",
    "M2 20H22M2 15H9a6 6 0 1 1 6 0H22",
    "M2 4Q4 4 4 8V17M4 8C4 2 10 2 10 8V17M10 8C10 2 16 2 16 8V17"
    "Q16 20 22 18L20 16M22 18L20 21",
    "M3 21L20 4M11 4H20V13M5 10L14 19",
    "M1 6Q4 1 6 6L9 16L12 5Q14 1 15 7L16 16C18 24 25 15 21 12Q17 9 13 16Q11 21 8 21",
    "M1 10L6 6L8 10L13 6L15 10L20 6L23 10M1 18L6 14L8 18L13 14L15 18L20 14L23 18",
    "M4 3Q13 12 4 21M20 3Q11 12 20 21M2 12H22",
)


def _spread(angles, gap):
    """在圆周上按原顺序隔开文字，最小化角位移平方和。原始标记不移动。"""
    if not angles:
        return []
    indices = sorted(range(len(angles)), key=lambda i: angles[i] % 360)
    if gap * len(indices) >= 360:
        raise ValueError("盘圈文字过密，无法区分各个点位")
    best, cost = None, math.inf
    # 至少有一处空隙大于 gap，枚举该处将圆展开。扣掉最小间距后做保序回归。
    for cut in range(len(indices)):
        order = indices[cut:] + indices[:cut]
        target = [angles[i] % 360 for i in order]
        for j in range(len(order) - cut, len(order)):
            target[j] += 360
        blocks = []
        for j, value in enumerate(target):
            total, size = value - gap * j, 1
            while blocks and blocks[-1][0] > total / size:
                mean, n = blocks.pop()
                total, size = total + mean * n, size + n
            blocks.append((total / size, size))
        means = [mean for mean, n in blocks for _ in range(n)]
        shifted = [v + j * gap for j, v in enumerate(means)]
        if shifted[-1] + gap > shifted[0] + 360 + 1e-8:
            continue
        error = sum((x - y) ** 2 for x, y in zip(shifted, target))
        if error < cost:
            cost, best = error, [0.0] * len(order)
            for i, value in zip(order, shifted):
                best[i] = value % 360
            if error < 1e-8:
                break
    return best


def _polar(radius, angle):
    a = math.radians(angle)
    return -radius * math.cos(a), radius * math.sin(a)


def _point(radius, angle):
    return "%.2f,%.2f" % _polar(radius, angle)


def _leader(radius, end, angle, label):
    # 径向插值时逐步调整角度，避免相邻指针因跨过零度而交错。
    delta = (label - angle + 180) % 360 - 180
    steps = max(1, math.ceil(abs(delta) / 4))
    return "M" + "L".join(
        _point(radius + (end - radius) * i / steps, angle + delta * i / steps)
        for i in range(steps + 1)
    )


def _degree(longitude):
    minutes = int((longitude % 30) * 60)
    return f"{minutes // 60}°{minutes % 60:02d}′"


def _ring(r, fill, stroke="#ced4cd", width=1):
    return f'<circle r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def _translate(radius, angle):
    return f'transform="translate({_point(radius, angle)})"'


def _rim(asc):
    parts = [_ring(448, _PAPER, "#94a19d", 1.2)]
    for i, (sign, *_) in enumerate(SIGNS):
        start = i * 30 - asc
        end = start + 30
        tint, ink = _SIGN_PALETTE[i % 4]
        parts.append(
            f'<path d="M{_point(378, start)}L{_point(445, start)}'
            f'A445 445 0 0 0 {_point(445, end)}L{_point(378, end)}'
            f'A378 378 0 0 1 {_point(378, start)}Z" fill="{tint}" stroke="{_PAPER}" stroke-width="2"/>'
            f'<g {_translate(411, start + 15)}>'
            f'<path transform="translate(-12,-25)" d="{_GLYPHS[i]}" fill="none" stroke="{ink}" stroke-width="2"/>'
            f'<text y="20" fill="{ink}" font-size="21" font-weight="600">{sign}</text></g>'
        )
    for step, size, width in ((1, 3, 0.7), (5, 7, 1), (10, 10, 1.4)):
        ticks = "".join(f"M{_point(376, d - asc)}L{_point(376 - size, d - asc)}"
                        for d in range(0, 360, step) if step == 10 or d % (5 if step == 1 else 10))
        parts.append(f'<path d="{ticks}" stroke="#7e9292" stroke-width="{width}"/>')
    return parts


def _houses(chart, asc, radius, edge):
    parts = [_ring(edge, "#f3f2e9")]
    houses = chart["houses"]
    starts = [(h["longitude"] - asc) % 360 for h in houses]
    centers = []
    for i, start in enumerate(starts):
        span = (starts[(i + 1) % 12] - start) % 360
        centers.append((start + span / 2) % 360)
        color = "#9dafa9" if i % 3 == 0 else "#d4dbd7"
        parts.append(f'<path d="M{_point(radius, start)}L{_point(365, start)}" stroke="{color}"/>')
    mid = (radius + edge) / 2
    for h, actual, label in zip(houses, centers, _spread(centers, math.degrees(32 / mid))):
        if abs((label - actual + 180) % 360 - 180) > 0.1:
            parts.append(f'<path d="{_leader(radius, mid - 11, actual, label)}" fill="none" stroke="#879c99"/>')
        parts.append(
            f'<g {_translate(mid, label)}><title>第 {h["number"]} 宫 · 宫头黄经 {h["longitude"]:.4f}°</title>'
            f'<text y="6" font-size="17" font-weight="600" fill="{_INK}" stroke="#f3f2e9" '
            f'stroke-width="4" paint-order="stroke">{h["number"]}</text></g>'
        )
    parts.append(_ring(radius, _PAPER))
    return parts


def _dots(chart):
    return {key: data["longitude"] for key, data in {**chart["bodies"], **chart["angles"]}.items()}


def _cords(first, second, aspects, asc, radius):
    parts = []
    for asp in sorted(aspects, key=lambda x: x["orb"], reverse=True):
        a, b, angle = asp["a"], asp["b"], asp["angle"]
        x, y = first[a] - asc, second[b] - asc
        color = {0: _GOLD, 60: _A, 90: _B, 120: _A, 180: _B}[angle]
        dash = ' stroke-dasharray="5 4"' if angle in (60, 90) else ""
        title = f'{escape(a)} · {escape(b)}  {angle:g}°，偏差 {asp["orb"]:.2f}°'
        if angle == 0:
            mid = x + ((y - x + 180) % 360 - 180) / 2
            d = f'M{_point(radius, x)}Q{_point(radius - 25, mid)} {_point(radius, y)}'
        else:
            d = f'M{_point(radius, x)}L{_point(radius, y)}'
        parts.append(f'<path data-angle="{angle}" d="{d}" fill="none" stroke="{color}" stroke-opacity=".68" '
                     f'stroke-width="{2.5 if angle == 0 else 1.5}"{dash}><title>{title}</title></path>')
    return parts


def _labels(chart, asc, radius, outer, center, ink, prefix):
    positions = {k: v for k, v in _dots(chart).items() if k not in ("DSC", "IC")}
    angles = [(value - asc) % 360 for value in positions.values()]
    labels = _spread(angles, math.degrees(2 * math.asin(39 / center)))
    parts = []
    for (key, longitude), actual, label in zip(positions.items(), angles, labels):
        axis = key in ("ASC", "MC")
        name = escape(key)
        sign = SIGNS[int(longitude % 360 // 30)][0]
        parts.append(
            f'<g><title>{prefix}{name} · {sign}座 {_degree(longitude)} · 黄经 {longitude:.4f}°</title>'
            f'<path d="{_leader(outer, center + 37, actual, label)}" fill="none" stroke="{ink}" stroke-width="1.25"/>'
            f'<circle {_translate(outer, actual)} r="3.8" fill="{ink}" stroke="{_PAPER}" stroke-width="1"/>'
            f'<circle {_translate(radius, actual)} r="3" fill="{ink}" stroke="{_PAPER}" stroke-width=".9"/>'
            f'<g {_translate(center, label)}>'
        )
        if axis:
            parts.append(f'<rect x="-24" y="-22" width="48" height="24" rx="5" fill="{ink}"/>')
        bg = ink if axis else _PAPER
        fg = _PAPER if axis else ink
        parts.append(
            f'<text y="-3" font-size="{17 if axis else 20}" font-weight="600" fill="{fg}" '
            f'stroke="{bg}" stroke-width="{0 if axis else 5}" paint-order="stroke">{name}</text>'
            f'<text y="18" font-size="16" fill="{ink}" stroke="{_PAPER}" '
            f'stroke-width="4" paint-order="stroke">{_degree(longitude)}</text></g></g>'
        )
    return parts


def render_wheel(chart, other=None, aspects=None):
    """生成独立或内嵌 SVG。双盘以 chart 的宫头和 ASC 定向。"""
    double = other is not None
    radius, edge = (134, 172) if double else (211, 252)
    asc = chart["angles"]["ASC"]["longitude"]
    title = "双人比较盘 · 内圈 A，外圈 B，宫位以 A 为准" if double else "本命盘"
    if aspects is None:
        aspects = [] if double else chart.get("aspects", [])
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-454 -454 908 908" width="100%" '
        'style="display:block;height:auto;max-width:100%" role="img" text-anchor="middle" '
        'font-family="Arial, PingFang SC, Microsoft YaHei, sans-serif" stroke-linecap="round" stroke-linejoin="round">',
        f'<title>{title}</title><desc>上升点居左，黄经逆时针递增。圆点标示真实黄经，文字列出星座内度分。</desc>',
    ]
    parts.extend(_rim(asc))
    if double:
        parts.append(_ring(267, "none"))
    parts.extend(_houses(chart, asc, radius, edge))
    a = _dots(chart)
    parts.extend(_cords(a, _dots(other) if double else a, aspects, asc, radius))
    parts.extend(_labels(chart, asc, radius, 264 if double else 363, 212 if double else 307, _A, "A · " if double else ""))
    if double:
        parts.extend(_labels(other, asc, radius, 363, 308, _B, "B · "))
    parts.append("</svg>")
    return "".join(parts)
