# 出生地离线检索数据

[本地城市表](static/cities.json)摘编自 [GeoNames](https://www.geonames.org/) 的[开放地名库](https://www.geonames.org/export/)，遵循 [Creative Commons 署名 4.0 国际许可](https://creativecommons.org/licenses/by/4.0/)。本项目做了筛选、中文本地化、名称简化、去重和格式转换。数据按原样提供，GeoNames 未为本项目背书。复用这份表时请保留来源、许可链接和修改说明。

## 数据和获取方式

本地于 2026-12-27 按 HTTPS 下载下列公开数据，解压后按 UTF-8 和制表符解析。字段和许可可查 [GeoNames 原始说明](https://download.geonames.org/export/dump/readme.txt)。原文件由 GeoNames 定期更新，同名文件在其他日期可能不同。下列 SHA-256 记录对应本次使用的文件。

| 原始下载 | 用途 | 本次 SHA-256 |
|---|---|---|
| [cities500.zip](https://download.geonames.org/export/dump/cities500.zip) | 地名、类别、人口字段、坐标、行政区代码及 IANA 时区 | `91954fd823dcda6a595ce063abe35f235b759e8c542866ec1841650372584f55` |
| [alternateNamesV2.zip](https://download.geonames.org/export/dump/alternateNamesV2.zip) | 按 geonameid 关联中文异名 | `7b41ecd967a0d46a5edd69c6e45e8c90e75f2fdd1f71b44b06ae035f67a78daf` |
| [admin1CodesASCII.txt](https://download.geonames.org/export/dump/admin1CodesASCII.txt) | 关联内地省级区域 | `f8f097f17c62ce2d751a235be3cae5ca5d099c5794d8eab3afb0385f08f05813` |
| [countryInfo.txt](https://download.geonames.org/export/dump/countryInfo.txt) | 取得港澳台地区名称对应的 GeoNames ID | `79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04` |

## 收录规则

筛选仅使用原表中的人口和地点分类字段，不代表最新人口或行政区划。类别代码见 [GeoNames 地物分类](https://www.geonames.org/export/codes.html)。

1. 内地取国家代码 CN 下的 PPLC、PPLA、PPLA2，以及人口字段至少 15,000 的 PPLA3、PPL。非前述三级所在地、且人口字段不足 100,000 又无可用汉字名称的记录不收。排除 CN 下标注 Asia/Macau 的四条记录，以免在广东检索结果中混入澳门堂区。
2. 港澳台取 HK、MO、TW 下的 PPLC、PPLA、PPLA2，另收人口字段至少 100,000 的 PPLA3、PPL。
3. 其他区域取 PPLC，另收人口字段至少 400,000 的 PPLA、PPLA2、PPLA3、PPL。补录 14 个参考点，包括格林尼治、牛津、剑桥、日内瓦、清迈等。补录的 GeoNames ID 为 2660646、2661604、2640729、2647937、2653941、3164603、3176959、1856035、1151254、1153671、1614295、4931972、5350734、5359777。
4. 中文名优先选 GeoNames 中文别名，排除中文异名表中标为历史或口语的记录。部分地点使用原表所列汉字别名，借助 OpenCC 繁简转换及 pypinyin 对照原表 ASCII 名，在多种译名中选用常见写法，部分“市”字尾省略。缺少可确认的中文名时保留原名。其他国家或地区的显示名由 Node.js 的 `Intl.DisplayNames` 按原表地区代码转换为简体中文。
5. 内地及港澳台排在前面，两组分别按原表人口字段降序。地区显示名与地点显示名均相同的记录仅保留第一条。该表用于辅助查找，可能遗漏同名地点及部分地级市和县区，不能当作完整的行政区名录。

## 字段与核对

每项为 `[显示名, 省级区域或国家地区, 纬度, 经度, IANA 时区, ASCII 名]`。共 2,316 项，其中内地 1,026 项、香港 26 项、澳门 4 项、台湾 38 项，其他区域 1,222 项。内地覆盖 31 个省级区域。按原始 ID 逐条对照经纬度、时区和 ASCII 名，检查经纬度范围，并用本机 Python 标准库 ZoneInfo 验证全部 305 个时区名可解析。以上检查只保证转录一致和时区名可用。

坐标是地名的参考点。排本命盘时应优先使用确认过的具体出生地点。出生证或口述记录所用的时区可能与当地默认设置不同。例如新疆若采用北京时间记录，应确认并选用 Asia/Shanghai，不能直接套用地名库中的 Asia/Urumqi。时区名只负责解析当地规则，历史时钟回拨和跳时仍需结合原始记录核对。
