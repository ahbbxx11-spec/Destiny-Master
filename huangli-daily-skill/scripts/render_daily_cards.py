#!/usr/bin/env python3
"""从已确认正文的共同来源生成两张生活卡片的 HTML。"""

import argparse
import json
import os
import re
import shutil
from html import escape
from pathlib import Path

from render_daily_text import build_public_sections, render_caption


def html(value):
    return escape(str(value), quote=True)


def split_title(title):
    parts = title.split("，", 1)
    if len(parts) == 2:
        return f"{html(parts[0])}<br><em>{html(parts[1])}</em>"
    return html(title)


def emphasize(source, phrases):
    result = html(source)
    for phrase, css_class in phrases:
        needle = html(phrase)
        result = result.replace(needle, f'<strong class="{css_class}">{needle}</strong>', 1)
    return result


def color_style(name):
    colors = {
        "红色": ("#9b4742", "#fff"), "紫色": ("#6d536d", "#fff"),
        "橙色": ("#c98955", "#32271f"), "黄色": ("#d8b36a", "#342b1d"),
        "咖啡色": ("#765642", "#fff"), "棕色": ("#9d7859", "#fff"),
        "绿色": ("#617b5c", "#fff"), "青色": ("#4b7370", "#fff"),
        "白色": ("#f3eee1", "#403d34"), "金色": ("#bea364", "#403d34"),
        "银色": ("#cfd1ce", "#403d34"), "黑色": ("#333333", "#fff"),
        "蓝色": ("#576e93", "#fff"), "灰色": ("#777777", "#fff"),
    }
    background, text = colors.get(name, ("#5f7879", "#fff"))
    return f"background:{background};color:{text}"


def sentence_clauses(source):
    """短分句整体换行，避免窄栏末行仅剩一两个字。"""
    clauses = re.findall(r"[^，。；！？]+[，。；！？]?|[，。；！？]", source)
    return "".join(
        f'<span class="clause">{html(clause)}</span>' if len(clause) <= 26 else html(clause)
        for clause in clauses
    )


def layout_script(outfit=False):
    selectors = "h1,h2,h3,p,.choice strong,.time,.swatch,.wear-meta span"
    outfit_check = ""
    outfit_pass = ""
    if outfit:
        # 穿搭插画版额外检查插画加载与新增文字块，旧稿脚本保持原样以便 --check。
        selectors += ",.audience,.outfit-formula,.color-dots span"
        outfit_check = """
        const outfit = el.querySelector('.outfit-art');
        const outfitLoaded = !outfit || (outfit.complete && outfit.naturalWidth > 0);"""
        outfit_pass = " && item.outfitLoaded"
    return """<script>
document.addEventListener('DOMContentLoaded', () => {
  const card = new URLSearchParams(location.search).get('card');
  if (card) { document.body.classList.add('render'); document.body.dataset.card = card; }
  document.fonts.ready.then(() => {
    const report = [...document.querySelectorAll('.card')]
      .filter(el => getComputedStyle(el).display !== 'none')
      .map(el => {
        const inner = el.querySelector('.inner');
        const footer = el.querySelector('.footer');
        const previous = footer.previousElementSibling;
        const bounds = inner.getBoundingClientRect();
        const clipped = [...inner.querySelectorAll('""" + selectors + """')]
          .filter(node => {
            const r = node.getBoundingClientRect();
            return r.left < bounds.left - 1 || r.right > bounds.right + 1 ||
              r.top < bounds.top - 1 || r.bottom > bounds.bottom + 1;
          }).map(node => node.tagName + ':' + node.textContent.slice(0, 24));
        const logo = el.querySelector('.brand-logo');
        const art = el.querySelector('.card-art');""" + outfit_check + """
        return {card: el.id, overflow: inner.scrollHeight > inner.clientHeight + 1,
          footerOverlap: previous.getBoundingClientRect().bottom > footer.getBoundingClientRect().top + 1,
          clipped, logoLoaded: !logo || (logo.complete && logo.naturalWidth > 0),
          backgroundLoaded: !art || (art.complete && art.naturalWidth > 0)""" + (", outfitLoaded" if outfit else "") + """};
      });
    document.body.dataset.layoutReport = JSON.stringify(report);
    document.body.dataset.layoutCheck = report.length === 1 &&
      report.every(item => !item.overflow && !item.footerOverlap && !item.clipped.length && item.logoLoaded && item.backgroundLoaded""" + outfit_pass + """)
      ? 'pass' : 'fail';
  });
});
</script>"""


def render_sep16_html(sections, data, css):
    """保留用户提供的叙述版正文，沿用9月16日浅纸色与枝叶线稿。"""
    calendar = data["日期"]
    year, month, day = map(int, sections["date"].split("-"))
    lunar_date = calendar["农历"].split("年", 1)[1]
    energy = data["今日能量"]
    short_weekday = calendar["星期"].removeprefix("星期")
    opening = "\n".join(
        '<p>' + html(paragraph).replace('。', '。<br>').removesuffix('<br>') + '</p>'
        for paragraph in sections["opening_paragraphs"]
    )
    times = "\n".join(
        f'<div class="time">{html(item["时段"].replace("-", "—"))}<small>{html(item["值神"])}</small></div>'
        for item in data["吉时"]["白天黄道吉时"]
    )
    time_count = max(1, len(data["吉时"]["白天黄道吉时"]))
    if not times:
        times = '<div class="time">本次数据无白天黄道吉时</div>'
    colors = data["搭配灵感"]["主色"].split("、")
    palette = "\n".join(
        f'<div class="swatch" style="{color_style(name)}">{html(name)}</div>' for name in colors
    )
    actions = "\n".join(
        f'<div class="action"><div class="number">{number:02d}</div><div><h3>{html(action["title"])}</h3><p>{html(action["text"])}</p></div></div>'
        for number, action in enumerate(sections["actions"], 1)
    )
    ganzhi = " · ".join(calendar["干支"].split())
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html(sections["date"])}生活指南 | 知宜</title>
<style>{css}</style>
{layout_script()}
</head>
<body>
<section class="card cover" id="card-01" aria-label="{month}月{day}日生活指南封面">
  <svg class="reed" viewBox="0 0 336 430" fill="none" aria-hidden="true">
    <circle cx="232" cy="152" r="137" fill="#c8d1d1" fill-opacity=".2"/>
    <g stroke="#899998" stroke-width="1.35" stroke-linecap="round">
      <path d="M88 430C121 311 167 207 209 67M156 430C181 317 239 232 277 139M46 414C97 332 89 254 119 166"/>
      <path d="M171 185Q115 148 149 99Q178 138 171 185ZM188 133Q223 131 242 84Q205 90 188 133ZM201 94Q175 57 199 28Q216 54 201 94ZM219 280Q186 227 211 190Q231 228 219 280ZM240 228Q286 222 305 181Q263 184 240 228ZM106 294Q64 275 68 241Q101 253 106 294Z" fill="#bcc7c1" fill-opacity=".26"/>
    </g>
    <path d="M157 211c-14 19-14 29 0 29s14-10 0-29Z" fill="#9bafb7" fill-opacity=".4"/>
    <path d="M281 255c-9 13-9 20 0 20s9-7 0-20Z" fill="#9bafb7" fill-opacity=".35"/>
  </svg>
  <div class="inner">
    <div class="top"><span>知宜 · 东方生活日历</span><span class="badge">周{html(short_weekday)} · 生活指南</span></div>
    <div class="date-row"><div class="date">{month:02d} / {day:02d}</div><div class="calendar">{year} · {html(calendar["星期"])}<br>农历{html(lunar_date)}<br>{html(energy["十二建星"])} · {html(energy["值神"])}值神</div></div>
    <div class="hero"><h1>{split_title(sections["title"])}</h1></div>
    <div class="narrative">{opening}</div>
    <div class="section-heading">■ 白天吉时参考</div>
    <div class="time-grid" style="grid-template-columns:repeat({time_count},1fr)">{times}</div>
    <div class="wish"><div class="wish-label">今日吉言</div><div class="wish-phrase">{html(sections["wish"])}</div><p class="wish-prompt">{html(sections["blessing"])}</p></div>
    <div class="footer"><span>传统民俗文化与生活方式参考</span></div>
  </div>
</section>
<section class="card life" id="card-02" aria-label="{month}月{day}日穿搭与三件小事">
  <div class="inner">
    <div class="top"><span>知宜 · {month}月{day}日生活指南</span><span>02 / 02</span></div>
    <div class="life-title"><h2>{split_title(sections["title"])}</h2><div class="seal">{html(energy["十二建星"].removesuffix("日"))}</div></div>
    <div class="palette-label"><span>■ 今日穿搭</span><span>配色灵感 · {html('、'.join(colors))}</span></div>
    <div class="palette" style="grid-template-columns:repeat({len(colors)},1fr)">{palette}</div>
    <p class="wear-prose">{html(sections["color_prose"])}</p>
    <div class="section-heading">■ 今日三件小事</div>
    <div class="actions">{actions}</div>
    <div class="footer"><span><strong>{html(ganzhi)}</strong><br>农历{html(lunar_date)}</span><span>知宜 · 东方生活日历</span></div>
  </div>
</section>
</body>
</html>
'''


def render_sep18_html(sections, data, css, has_artwork=False):
    """以9月18日成图为版式参考；正文风格与卡片分区分别选择。"""
    calendar = data["日期"]
    energy = data["今日能量"]
    zodiac = data["生肖"]
    directions = data["方位"]
    wear = data["搭配灵感"]
    copy = sections["card_copy"]
    action_count = len(sections["actions"])
    action_heading = "今日" + {1: "一", 2: "两", 3: "三"}[action_count] + "件小事"
    building_star_tag = copy.get("building_star_tag")
    if building_star_tag is not None and (
        not isinstance(building_star_tag, str) or not building_star_tag.strip()
        or building_star_tag not in energy["建星释义"]
    ):
        raise ValueError("卡片建星标签不在当日释义中")
    building_star_tag_html = f'<span class="tag">{html(building_star_tag)}</span>' if building_star_tag else ""
    reminders = copy.get("zodiac_reminders", {})
    if set(reminders) != {"冲", "合"} or not all(isinstance(value, str) and value.strip() for value in reminders.values()):
        raise ValueError("卡片须分别提供冲、合提示")
    labels = copy.get("almanac_labels", {"宜": "今日宜", "忌": "今日忌"})
    year, month, day = map(int, sections["date"].split("-"))
    lunar_date = calendar["农历"].split("年", 1)[1]
    ganzhi = " · ".join(calendar["干支"].split())
    short_weekday = calendar["星期"].removeprefix("星期")
    join = lambda items: "、".join(items)
    combined = join("小" + item for item in zodiac["六合生肖"] + zodiac["三合生肖"])
    times = "\n".join(
        f'<div class="time">{html(item["时段"].replace("-", "—"))}<small>{html(item["值神"])}</small></div>'
        for item in data["吉时"]["白天黄道吉时"]
    )
    time_count = max(1, len(data["吉时"]["白天黄道吉时"]))
    if not times:
        times = '<div class="time">本次数据无白天黄道吉时</div>'
    colors = wear["主色"].split("、")
    palette = "\n".join(
        f'<div class="swatch" style="{color_style(name)}">{html(name)}</div>' for name in colors
    )
    actions = "\n".join(
        f'<div class="action" data-num="{number:02d}"><h3>{html(action["title"])}</h3><p>{sentence_clauses(action["text"])}</p></div>'
        for number, action in enumerate(sections["actions"], 1)
    )
    outfit = sections.get("outfit")
    if outfit:
        actions = "\n".join(
            f'<div class="action" data-num="{number:02d}"><div class="audience">{html(action["audience"])}</div>'
            f'<h3>{html(action["title"])}</h3><p>{sentence_clauses(action["card_text"])}</p></div>'
            for number, action in enumerate(sections["actions"], 1)
        )
        dot = lambda name: f'<i style="{color_style(name)}"></i>{html(name)}'
        wear_block = (
            f'<div class="wear-head"><span>■ 今日穿搭</span><span>照着穿就行</span></div>\n'
            f'      <img class="outfit-art" src="{html(outfit["image"])}" alt="今日穿搭插画">\n'
            f'      <div class="outfit-formula">{html(outfit["formula"])}</div>\n'
            f'      <div class="color-dots"><span><b>主色</b>{"".join(dot(n) for n in wear["主色"].split("、"))}</span>'
            f'<span><b>搭配</b>{"".join(dot(n) for n in wear["搭配色"].split("、"))}</span></div>\n'
            f'      <div class="wear-meta"><span>配饰灵感　<b>{html(wear["配饰"].replace("、", " · "))}</b></span>'
            f'<span>数字灵感　<b>{html(" · ".join(map(str, wear["数字"])))}</b></span></div>'
        )
    energy_text = {
        key: "<br>".join(html(line) for line in value)
        for key, value in copy["energy_text"].items()
    }
    color_tip = sections["color_prose"].split("，", 1)[-1]
    artwork = '<img class="card-art" src="background.png" alt="" aria-hidden="true">' if has_artwork else ""
    bottom_art = '<div class="bottom-art" aria-hidden="true"></div>' if has_artwork else ""
    art_class = " has-artwork" if has_artwork else ""
    guide_class = art_class + (" has-outfit" if outfit else "")
    ji_items = data["宜忌"]["忌"]
    if outfit:
        # 新版：分隔点跟随前一项，换行时不会出现以“·”开头的行。
        ji_html = "".join(
            f'<span class="ji-item">{html(item)}{" · " if index < len(ji_items) - 1 else ""}</span>'
            for index, item in enumerate(ji_items)
        )
    else:
        ji_html = html(" · ".join(ji_items))
    if not outfit:
        wear_block = (
            f'<div class="wear-head"><span>■ 今日穿搭</span><span>配色灵感 · {html("、".join(colors))}</span></div>\n'
            f'      <div class="palette" style="grid-template-columns:repeat({len(colors)},1fr)">{palette}</div>\n'
            f'      <div class="wear-tip">{html(color_tip)}</div>\n'
            f'      <div class="wear-meta"><span>搭配色　<b>{html(wear["搭配色"].replace("、", " · "))}</b></span><span>配饰灵感　<b>{html(wear["配饰"].replace("、", " · "))}</b><br>数字灵感　<b>{html(" · ".join(map(str, wear["数字"])))}</b></span></div>'
        )
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html(sections["date"])}生活指南 | 知宜</title>
<style>{css}</style>
{layout_script(outfit=bool(outfit))}
</head>
<body>
<section class="card cover{art_class}" id="card-01" aria-label="{month}月{day}日生活指南封面">
  {artwork}
  {bottom_art}
  <svg class="botanical" viewBox="0 0 330 412" fill="none" aria-hidden="true"><circle cx="229" cy="145" r="134" fill="#bdc8c8" fill-opacity=".21"/><g stroke="#849797" stroke-width="1.4" stroke-linecap="round"><path d="M84 412C118 300 161 204 204 58M152 412C180 308 231 226 274 127M45 395C90 322 87 247 116 159"/><path d="M166 180Q114 146 145 99Q175 135 166 180ZM186 127Q220 126 239 82Q203 88 186 127ZM215 269Q186 222 209 188Q230 225 215 269ZM237 221Q279 215 299 177Q259 180 237 221ZM104 286Q65 270 69 238Q99 250 104 286Z" fill="#bac6c1" fill-opacity=".26"/></g></svg>
  <div class="inner">
    <div class="top"><span>知宜 · 东方生活日历</span><span class="badge">周{html(short_weekday)} · 生活指南</span></div>
    <div class="date-row"><div class="date">{month:02d} / {day:02d}</div><div class="calendar">{year} · {html(calendar["星期"])}<br>农历{html(lunar_date)}<br>{html(ganzhi)}</div></div>
    <div class="hero"><div class="eyebrow">{html(copy["eyebrow"])}</div><h1>{split_title(sections["title"])}</h1></div>
    <div class="judgment"><div class="judgment-key"><small>今日节奏</small><strong>{html(copy["rhythm_label"])}</strong></div><div class="judgment-copy">{html(copy["rhythm_text"])}</div></div>
    <div class="section">■ 今日气象</div>
    <div class="energy-grid">
      <div class="energy"><h3>{html(energy["十二建星"])} {building_star_tag_html}</h3><p>{energy_text["building_star"]}</p></div>
      <div class="energy"><h3>{html(energy["值神"])} <span class="tag">{html(energy["黄黑道"])}</span></h3><p>{energy_text["deity"]}</p></div>
    </div>
    <div class="do-dont">
      <div class="choice good"><div class="label">{html(labels["宜"])} <small>· 节选</small></div><strong>{html(' · '.join(sections["selected_yi"]))}</strong></div>
      <div class="choice caution"{' data-ji-density="extreme"' if len(data["宜忌"]["忌"]) >= 12 else ' data-ji-density="high"' if len(data["宜忌"]["忌"]) >= 9 else ""}><div class="label">{html(labels["忌"])}</div><strong>{ji_html}</strong></div>
    </div>
    <div class="section">■ 白天吉时参考</div>
    <div class="time-grid" style="grid-template-columns:repeat({time_count},1fr)">{times}</div>
    <div class="zodiac">
      <div class="zodiac-item conflict"><h3>小{html(zodiac["相冲生肖"])}今日逢冲</h3><p>{sentence_clauses(reminders["冲"])}</p></div>
      <div class="zodiac-item harmony"><h3>{html(combined)}今日逢合</h3><p>{sentence_clauses(reminders["合"])}</p></div>
    </div>
    <div class="meta"><span><b>六合</b> {html(join(zodiac["六合生肖"]))}　<b>三合</b> {html(join(zodiac["三合生肖"]))}<br><b>喜神</b> {html(directions["喜神"])}　<b>财神</b> {html(directions["财神"])}</span><span><b>福神</b> {html(directions["福神"])}　<b>煞</b> {html(directions["煞方"])}</span></div>
    <div class="wish"><div class="wish-label">今日吉言</div><strong>{html(sections["wish"])}</strong><p>{html(sections["blessing"])}</p></div>
    <div class="footer"><span>传统民俗文化与生活方式参考</span></div>
  </div>
</section>
<section class="card guide{guide_class}" id="card-02" data-action-count="{action_count}" aria-label="{month}月{day}日{html(action_heading)}与穿搭">
  {artwork}
  {bottom_art}
  <div class="inner">
    <div class="top"><span>知宜 · {month}月{day}日生活指南</span><span>02 / 02</span></div>
    <div class="guide-title"><h2>{split_title(copy["guide_title"])}</h2><div class="seal">{html(energy["十二建星"].removesuffix("日"))}</div></div>
    <div class="guide-kicker">■ {html(action_heading)}</div>
    <div class="actions">{actions}</div>
    <div class="wear">
      {wear_block}
    </div>
    <div class="footer"><span><strong>{html(ganzhi)}</strong><br>农历{html(lunar_date)}</span><span>知宜 · 东方生活日历</span></div>
  </div>
</section>
</body>
</html>
'''


def _ensure_background(folder, content):
    """当 sep18 版式未提供 background.png 且未显式禁用时，自动从相邻近期目录软链/复用同源庭院底图。"""
    target = folder / "background.png"
    if target.is_file() or content.get("use_background") is False:
        return target.is_file()
    if content.get("card_layout", "current") != "sep18":
        return False
    skill_bg = Path(__file__).resolve().parent.parent / "assets" / "background.png"
    candidates = [skill_bg] if skill_bg.is_file() else []
    if folder.parent.is_dir():
        parent = folder.parent
        social_root = parent.parent if re.fullmatch(r"\d{4}-\d{2}", parent.name) and parent.parent.is_dir() else parent
        found = list(social_root.glob("202*-*/background.png")) + list(social_root.glob("202*-*/202*-*/background.png"))
        candidates.extend(sorted(found, key=lambda p: p.parent.name, reverse=True))
    for candidate in candidates:
        if candidate.is_file() and candidate.resolve() != target.resolve():
            try:
                rel_source = os.path.relpath(candidate.resolve(), folder)
                os.symlink(rel_source, target)
            except OSError:
                shutil.copy2(candidate.resolve(), target)
            return True
    return False


def render_html(sections, data, css, has_artwork=False, has_logo=True):
    if sections.get("card_layout") == "sep18":
        return render_sep18_html(sections, data, css, has_artwork)
    if sections.get("card_layout") == "sep16":
        return render_sep16_html(sections, data, css)
    calendar = data["日期"]
    zodiac = data["生肖"]
    wear = data["搭配灵感"]
    yi = sections["selected_yi"]
    ji = data["宜忌"]["忌"]
    year, month, day = map(int, sections["date"].split("-"))
    lunar_date = calendar["农历"].split("年", 1)[1]
    day_ganzhi = calendar["干支"].split()[-1]
    ganzhi = " · ".join(calendar["干支"].split())
    short_weekday = calendar["星期"].removeprefix("星期")
    times = "\n".join(
        f'<div class="time">{html(item["时段"].replace("-", "—"))}<small>{html(item["值神"])}</small></div>'
        for item in data["吉时"]["白天黄道吉时"]
    )
    if not times:
        times = '<div class="time">本次数据无白天黄道吉时</div>'
    actions = "\n".join(
        f'<div class="action" data-num="{number:02d}"><h3>{html(action["title"])}</h3><p>{html(action["text"])}</p></div>'
        for number, action in enumerate(sections["actions"], 1)
    )
    colors = wear["主色"].split("、")
    palette = "\n".join(
        f'<div class="swatch" style="{color_style(name)}">{html(name)}</div>'
        for name in colors
    )
    zodiac_phrases = [(f"小{zodiac['相冲生肖']}今日逢冲", "caution")]
    combined = "、".join("小" + name for name in zodiac["六合生肖"] + zodiac["三合生肖"]) + "今日逢合"
    if combined in sections["zodiac"]:
        zodiac_phrases.append((combined, ""))
    else:
        zodiac_phrases.extend([
            ("、".join("小" + name for name in zodiac["六合生肖"]) + "为六合", ""),
            ("、".join("小" + name for name in zodiac["三合生肖"]) + "为三合", ""),
        ])
    zodiac_text = emphasize(sections["zodiac"], zodiac_phrases)
    climate = emphasize(sections["climate"], [
        (data["今日能量"]["十二建星"], ""),
        (data["今日能量"]["值神"], ""),
    ])
    logo = '../../brand/知宜-logo-v10-挺拔比例.png'
    artwork = '<img class="card-art" src="background.png" alt="" aria-hidden="true">' if has_artwork else ""
    bottom_art = '<div class="bottom-art" aria-hidden="true"></div>' if has_artwork else ""
    cover_logo = f'\n<img class="brand-logo" src="{logo}" alt="知宜 Logo">' if has_logo else ""
    guide_logo = "" if (has_artwork or not has_logo) else f'<img class="brand-logo" src="{logo}" alt="知宜 Logo">'
    script = layout_script()
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html(sections["date"])}生活指南 | 知宜</title>
<style>
{css}
</style>
{script}
</head>
<body>
<section class="card cover" id="card-01" aria-label="{month}月{day}日今日气象与日历信息">
<div class="day-shadow" aria-hidden="true">{html(data["今日能量"]["十二建星"].removesuffix("日"))}</div>
{artwork}
{bottom_art}{cover_logo}
<div class="inner">
  <div class="top"><span>知宜 · 东方生活日历</span><span class="badge">周{html(short_weekday)} · 生活指南</span></div>
  <div class="date-row"><div class="date">{month:02d} / {day:02d}</div><div class="calendar">{year} · {html(calendar["星期"])}<br>农历{html(lunar_date)}<br>{html(ganzhi)}</div></div>
  <div class="hero"><h1>{split_title(sections["title"])}</h1></div>
  <div class="section">■ 今日气象</div>
  <div class="climate"><p>{climate}</p><p>{zodiac_text}</p></div>
  <div class="do-dont">
    <div class="choice good"><div class="label">黄历宜 <small>· 节选</small></div><strong>{html(' · '.join(yi))}</strong></div>
    <div class="choice caution"><div class="label">黄历忌</div><strong>{html(' · '.join(ji))}</strong></div>
  </div>
  <div class="section">■ 白天吉时</div>
  <div class="time-grid">
    {times}
  </div>
  <div class="meta"><span><b>喜神</b> {html(data["方位"]["喜神"])}　<b>财神</b> {html(data["方位"]["财神"])}</span><span><b>福神</b> {html(data["方位"]["福神"])}　<b>煞</b> {html(data["方位"]["煞方"])}</span></div>
  <div class="wish"><div class="wish-label">今日吉言</div><strong>{html(sections["wish"])}</strong><p>{html(sections["blessing"])}</p></div>
  <div class="footer"><span>传统民俗文化与生活方式参考</span></div>
</div>
</section>
<section class="card guide" id="card-02" aria-label="{month}月{day}日生活提案与穿搭">
{artwork}
{bottom_art}
{guide_logo}
<div class="inner">
  <div class="top"><span>知宜 · {month}月{day}日生活指南</span><span>02 / 02</span></div>
  <div class="guide-title"><h2>{split_title(sections["title"])}</h2></div>
  <div class="guide-kicker">■ 今日生活提案</div>
  <div class="actions">
    {actions}
  </div>
  <div class="wear">
    <div class="wear-head"><span>■ 今日穿搭</span><span>配色灵感 · {html('、'.join(colors))}</span></div>
    <div class="palette" style="grid-template-columns:repeat({len(colors)},1fr)">{palette}</div>
    <div class="wear-tip">{html(sections["wear"])}</div>
    <div class="wear-meta"><span>配饰　<b>{html(wear["配饰"].replace('、', ' · '))}</b></span><span>数字灵感　<b>{html(' · '.join(map(str, wear["数字"])))}</b></span></div>
  </div>
  <div class="footer"><span>农历{html(lunar_date)} · {html(day_ganzhi)}</span><span>知宜 · 东方生活日历</span></div>
</div>
</section>
</body>
</html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true", help="只核对 cards.html 是否与来源一致，不写入")
    args = parser.parse_args()
    folder = args.directory.resolve()
    data = json.loads((folder / "huangli.json").read_text(encoding="utf-8"))
    content = json.loads((folder / "daily-content.json").read_text(encoding="utf-8"))
    sections = build_public_sections(data, content)
    if folder.name != sections["date"]:
        raise ValueError("日期目录与正文日期不一致")
    if (folder / "captions.md").read_text(encoding="utf-8") != render_caption(sections):
        raise ValueError("发布正文与共同来源不一致，先核对定稿")
    sections["title"] = content["title"]
    sections["selected_yi"] = content["selected_yi"]
    sections["card_layout"] = content.get("card_layout", "current")
    sections["card_copy"] = content.get("card_copy", {})
    if sections["card_layout"] not in {"current", "sep16", "sep18"}:
        raise ValueError("未知卡片版式")
    css_name = "cards.css" if sections["card_layout"] == "current" else f'cards-{sections["card_layout"]}.css'
    css = (Path(__file__).resolve().parent.parent / "assets" / css_name).read_text(encoding="utf-8")
    typography = content.get("card_typography", "original")
    if typography not in {"original", "clear"}:
        raise ValueError("未知文字清晰度样式")
    if typography == "clear":
        css += "\n" + (Path(__file__).resolve().parent.parent / "assets/cards-clear.css").read_text(encoding="utf-8")
    if sections.get("outfit"):
        if sections["card_layout"] != "sep18":
            raise ValueError("穿搭插画版只支持 sep18 卡片版式")
        if not (folder / sections["outfit"]["image"]).is_file():
            raise ValueError(f"缺少穿搭插画：{sections['outfit']['image']}（先生成并转为透明 PNG）")
        css += "\n" + (Path(__file__).resolve().parent.parent / "assets/cards-outfit.css").read_text(encoding="utf-8")
    almanac_layout = content.get("almanac_layout", "columns")
    if almanac_layout not in {"columns", "rows"}:
        raise ValueError("宜忌版式须为 columns 或 rows")
    if almanac_layout == "rows":
        if sections["card_layout"] != "sep18":
            raise ValueError("整行宜忌版式只支持 sep18 卡片")
        css += "\n" + (Path(__file__).resolve().parent.parent / "assets/cards-almanac-rows.css").read_text(encoding="utf-8")
    artwork_scale = content.get("artwork_scale")
    if artwork_scale is not None:
        if isinstance(artwork_scale, bool) or not isinstance(artwork_scale, (int, float)) or not 0.6 <= artwork_scale <= 1.1:
            raise ValueError("背景插画缩放须为0.6至1.1之间的数字")
        # 个别纵向器物需要略缩小，避免被下方文字面板遮住。
        css += f"\n.cover .card-art{{width:{550 * artwork_scale:.2f}px}}.guide .card-art{{width:{405 * artwork_scale:.2f}px}}\n"
    guide_artwork_right = content.get("guide_artwork_right")
    if guide_artwork_right is not None:
        if isinstance(guide_artwork_right, bool) or not isinstance(guide_artwork_right, (int, float)) or not 0 <= guide_artwork_right <= 240:
            raise ValueError("第二张插画右侧留白须为0至240之间的数字")
        css += f"\n.guide .card-art{{right:{guide_artwork_right:.2f}px}}\n"
    has_artwork = (folder / "background.png").is_file() if args.check else _ensure_background(folder, content)
    has_logo = (folder / "../../brand/知宜-logo-v10-挺拔比例.png").resolve().is_file()
    rendered = render_html(sections, data, css, has_artwork, has_logo)
    target = folder / "cards.html"
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != rendered:
            raise ValueError("cards.html 与共同来源不一致，请重新生成")
        print("卡片 HTML 一致性检查通过")
    else:
        target.write_text(rendered, encoding="utf-8")
        print("两张卡片的 HTML 已从定稿正文与原始数据生成")


if __name__ == "__main__":
    main()
