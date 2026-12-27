---
name: western-astrology-skill
description: "西方占星本命盘、双人合盘（比较盘 Synastry）、太阳月亮上升、四轴、十二宫、天体逆行和主要相位。支持跨盘相位、双方互落宫位、离线星图、四元素、三模式、守护星、已有落座统计及按需与八字并读。"
---

# 西方占星 · 本命与合盘

用户只问星座归类、生日或已知落座时用下方的快速查询。用户要排盘时运行[本地引擎](scripts/astro.py)。读盘时参考[本命与双人比较盘](references/natal-synastry.md)及[星座与四元素](references/reading.md)。

以下命令以本技能目录为工作目录。项目模式下先解析技能目录的真实路径，优先用同级项目环境 `../venv/bin/python3` 替换示例中的 `python3`。独立安装可用 Python 3.9+ 运行 `python3 -m pip install -r requirements.txt`。生成文件用用户工作区的独立目录，避免写到技能安装目录。没有要求保存文件时可直接读标准输出的 JSON。

## 先核对出生资料

- 本命盘需要出生地当地的公历年月日、时分、出生地和当时的时区。可选秒、代号，无需真实姓名或性别。农历先核对闰月再转换。
- 若只有地名，核实城市和国家或地区，再查可靠资料取得坐标及 IANA 时区名。地点有歧义先确认。若用城区中心近似，说明取值及其影响。查询地名无需发送个人姓名和生辰。
- 纬度北正南负，经度东正西负。推荐地区名（如 Asia/Shanghai）以处理历史夏令时。已确认出生当时的偏移量也可用 `+08:00`、`--tz=-05:00`。遇到时钟回拨需明确是哪次，跳时造成的不存在时刻需先纠正。
- 不补造时辰、坐标或时区。只知生日可查太阳候选，无法据此确定上升或宫位。双人资料分开核实。HTML、JSON 保留时间和坐标，分享前提醒用户检查个人信息。

## 本命盘与双人比较盘

以下为公开事件盘演示。实际使用时替换为核实过的资料，交付时附上本地报告链接。

```bash
python3 scripts/astro.py natal --birth "2023-10-14 18:56" --tz Europe/London \
  --lat 51.47694444444 --lon 0 --label "格林尼治 · 事件样盘" \
  --html natal.html --json-out natal.json
python3 scripts/astro.py synastry --input assets/example-pair.json \
  --html synastry.html --json-out synastry.json
```

- 本命输入文件为一个对象，含 `birth`、`tz`、`lat`、`lon` 和可选 `label`。双人文件用 [a、b 两个对象](assets/example-pair.json)。使用 `--input -` 可从标准输入读取，也可分别传 `--a-birth`、`--a-tz`、`--a-lat`、`--a-lon` 和对应的 `--b-*` 参数。
- 默认热带黄道、地心视黄经、Placidus 宫制。可选 `--houses whole`（整宫）或 `--houses equal`（上升点起算的等宫）。Placidus 在高纬度计算失败时先说明限制，不能悄悄替换。点位按未取整黄经分宫，落在宫头归新宫。
- 本命读取 `input` 核对当地时间、偏移、UTC 和坐标，`settings` 核对算法及宫制。查 `angles.ASC` 取上升，`MC`、`DSC`、`IC` 取其余三轴。`bodies` 给十天体黄经、星座内度数、宫位、速度和逆行状态。`houses` 列宫头、宫宽、宫内天体及传统和现代宫主星落宫。`distribution` 分开统计天体和 ASC、MC。
- `aspects` 检查十天体及 ASC、MC。下降、天底为相反端点，不重复计入。容许度为项目默认值，合相和对冲 8°，刑、拱 6°，六合 4°。可用 `--orbs 0=6,60=3,90=5,120=5,180=6` 覆盖。报告列出实际夹角、偏差和上限，入相与出相仅看本命天体当时的相对速度。
- 合盘默认采用双人比较盘。先说明 A、B 各是谁。`a` 和 `b` 各自保留整张本命盘。顶层 `aspects` 的左端来自 A、右端来自 B。`overlays.a_in_b` 表示 A 的点落入 B 的宫，`b_in_a` 反向。双圈图内 A 外 B，宫线以 A 为准。组合中点盘、时空中点盘和恒星黄道不在本引擎范围。
- 若返回 error，先解决输入或依赖问题。解读优先呈现与问题相关的点位和精确角度。用双方可核对的经历讨论关系，避免相位数量打分、判定品行或代替专业意见。中西并读时，西方四元素和八字五行分别判断。

## 快速查询

| 已知资料 | 命令 |
|---|---|
| 星座、元素或模式 | `python3 scripts/zodiac.py lookup 火象`，可换成 `水瓶座`、`固定` 或留空列出全部 |
| 公历生日或当地时间 | `python3 scripts/zodiac.py sun 2026-03-20 --tz +08:00` |
| 已有星盘落座 | `python3 scripts/zodiac.py chart 太阳=白羊 月亮=金牛 上升=水瓶 金星=双鱼` |

查询和手动统计只用标准库。太阳速查用 `lunar-python` 按[十二中气](https://www.hko.gov.hk/sc/gts/time/24solarterms.htm)分界。只有月日时先确认年份。时刻或时区缺失时检查可能区间，`resolution=uncertain` 时给出两个候选和分界，前后两分钟为项目复核窗口。时间准确且有地点时可用完整星历复核，区分计算值和出生记录本身的精度。

手动统计先看 `warnings`。脚本按[水星和金星最大离日角](https://www.tup.tsinghua.edu.cn/upload/books/yz/078808-01.pdf#page=60)初筛。提示矛盾时先核对原盘。阴阳性和守护星参照 [Wiley 表 1-2](https://catalogimages.wiley.com/images/db/pdf/9781119594161.excerpt.pdf#page=10)和[守护星章节](https://catalogimages.wiley.com/images/db/pdf/9781119594161.excerpt.pdf#page=14)。

## 计算依据

[pyswisseph 2.10.3.2](https://pypi.org/project/pyswisseph/2.10.3.2/) 调用 [Swiss Ephemeris](https://www.astro.com/swisseph/swephprg.htm) 内置 Moshier 算法。时间转换用 utc_to_jd，1972 年前输入按库的 UT1 规则处理。示例来自公开的[华盛顿事件盘](https://www.astro.com/forarch/pdf/1568038465.pdf#page=3)和[格林尼治事件盘](https://www.astro.com/forarch/pdf/1669818082.pdf#page=18)，用于核对角度。公开分发或部署服务前请核对上述软件的许可条款。
