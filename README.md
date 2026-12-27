# ☯️ Destiny Master (命理大师)

> 🤖 **一个由“算法算力”与“大模型智力”联合驱动的顶尖 AI 命理咨询师。**

Destiny Master 是一套面向 Agent 的传统命理、生活指南和西方占星技能。Python 脚本负责排盘和分类，大模型依据知识库解释相应体系的规则，区分计算结果、传统象征和实际经历。

## 本机可视化工作台

在 Mac 上双击 [启动命理大师.command](启动命理大师.command) 即可打开[工作台](http://127.0.0.1:8716/)。首次启动服务后保持终端窗口打开，按 Control+C 停止。已有服务时再次双击会直接打开页面。也可以从项目根目录运行以下命令。

```bash
./venv/bin/python3 -B webapp/server.py --open
```

工作台仅监听本机。若默认端口被占用，可加 `--port 0` 使用系统分配的端口。使用项目虚拟环境和 `scripts/requirements.txt` 中的依赖，紫微十二宫另需 Node.js。页面无需前端构建工具。

- 首页粒子图可以旋转、放大、暂停和点选十二星座。选择「查看示例」可直接查看当前模块的实算结果。首页动画为装饰示意，实际盘面在提交后显示。
- 西方占星支持本命盘、双人比较盘、相位筛选和离线 HTML 报告。出生城市可按中文、拼音或英文检索。城市名录使用 [GeoNames 地名数据](webapp/cities.md)，可在高级设置中修正参考坐标与时区。
- 其他工具包括八字命理、紫微斗数、奇门遁甲、风水罗盘、每日黄历和中文取名。每日黄历下的「知宜生活卡片库」读取 `output/social` 的已有双卡，支持按日期浏览和下载。工作台不自动生成插画或对外发布。
- 「历史记录」中的临时查询保留至页面刷新。「保存排盘」保留输入资料，「保存解读」同时保留输入资料和本次分析报告。保存在当前浏览器本地，可逐条删除。切换浏览器、主机名或端口时，保存的记录独立。所有模块支持导出 JSON，分享文件前请核对其中的个人资料。

接口与本地资源访问测试可运行 `./venv/bin/python3 -B scripts/test_ui_api.py`。

### 排盘后的 AI 深度解读

1. 排盘或查看示例后，点结果页的「AI 深度解读」。可以选主题、填写具体问题，也可留空生成综合分析。
2. 展开「查看将发送的盘面与引用资料」核对字段与来源。点击「确认发送并生成」后才通过本机 Codex 向 OpenAI 联网请求报告，使用当前账号额度。排盘和预览均在本机完成。
3. 生成期间可收起面板查看原盘或取消任务。请保持工作台服务和页面打开。完成后可按目录查看盘面依据、分析、建议及资料边界。下载 HTML 可离线阅读、打印或另存 PDF，也可导出 Markdown。
4. 已保存的解读可从历史记录重读，盘面匹配时无需再次调用模型。重新生成须再次确认。若数据变化，旧报告不会绑定到新盘。

| 排盘类型 | 动态读取的项目 Skill |
|---|---|
| 本命星盘、双人合盘 | `western-astrology-skill` |
| 八字、紫微、取名 | `mingli-master-skill` |
| 奇门、风水、每日黄历 | 分别使用 `qimen-divining-skill`、`fengshui-master-skill`、`huangli-daily-skill` |

工作台按原始输入在服务端复算盘面，核对与页面结果的一致性。[解读规则](webapp/reading_skills.py)读取项目内对应的 `SKILL.md` 和相关知识库章节，复用其中适用于当前盘面的解读步骤。排盘、问诊和制图已由工作台处理或不在本次任务内。只分析当前选择的模式。例如紫微没有独立理法库，报告以实际宫位、星曜和四化标记为依据，不能据此补造流年四化。

[发送字段](webapp/reading_data.py)默认剔除称呼、原始出生时间、出生地、时区和经纬度。取名保留姓氏和候选姓名，奇门、黄历保留起局时刻或查询日期。推导出来的盘面仍可能具有识别性。用户问题会原样发送，请勿在问题中附加隐私信息。双人合盘请先确认有权使用双方资料。验证盘面一致性不等于验证模型的每一句解释，涉及现实决策时请另核实事实。

[服务端](webapp/reading.py)调用本机已登录的 [Codex CLI](https://developers.openai.com/codex/noninteractive/)，用临时工作目录、只读模式、标准输入和结构化输出。网页不要求输入 API 密钥。本机验证版本为 `0.180.0-alpha.5.1`。若无法生成，检查 `codex login status`、CLI 版本、网络与额度。最多同时生成两份，单次限时 240 秒，服务端完成任务在内存中最多保留 15 分钟。取消会停止本机任务，无法撤回已发送的请求。

解读回归测试使用本机样例和模拟进程，不发起模型请求。

```bash
./venv/bin/python3 -B -m unittest discover -s scripts -p 'test_reading*.py'
```

---

## 🔮 核心能力模块 (Skills)

本项目包含五个可分别调用的 Agent 技能。

### 1. `mingli-master-skill` (宏观命运推演)
专精于长线命理预测（“断一生”），整合了**八字、紫微斗数、奇门终身局**三大东方命理体系。
- **完整八字数据**：四柱干支、地支藏干、十神、纳音、地势（长生十二宫）、旬空、命宫/身宫/胎元，以及**大运序列与流年干支**（性别决定大运顺逆）。
- **交叉验证**：不仅仅依赖单一体系，而是对比三大体系寻找共振点（如八字显示利创业，紫微显示官禄宫破军化禄，即构成交叉印证）。
- **五行开运指南**：精准判定八字喜用神，提供包括从事行业、有利方位、穿衣颜色等实操性后天补救方案。
- **中文取名**：根据完整命局复核喜用五行，再从人工审读搭配中生成候选，综合音律、文化出处、日常可用性与可选姓名语料进行解释性评分。

### 2. `qimen-divining-skill` (微观事件决断)
专精于短期特定事件的成败预测（“断一事”）。
- **完整九宫排盘**：拆补法定局（以符头地支定三元）、转盘法排盘，输出地盘三奇六仪、天盘九星与天盘干、八门、八神，并自动标注**门迫/门制/门义/门和、六仪击刑、入墓、空亡、伏吟/反吟**。
- **用神自动定位**：日干、时干与开门/生门/景门/伤门/值符/六合/乙庚戊丁等专有用神的落宫由脚本给出，模型只负责判生克、下断语，不参与排盘。
- **行动决策**：针对事业抉择、寻人寻物、短期投资等提供极具参考价值的进退指导。

### 3. `huangli-daily-skill` (每日黄历与生活指南)
集黄历取数、生活指南正文生成与双卡视觉渲染于一体的日更工作流。
- **同源双态输出**：基于同一份 `huangli.json` 与 `daily-content.json`，同步生成叙述版生活指南正文（`captions.md`）、内部依据底稿（`editorial-notes.md`）及 `2160×2880` 高清竖版双卡（`MM-DD-card-01.png` / `MM-DD-card-02.png`）。
- **严格事实与去重校验**：内置词条白名单、情绪夸张词拦截、近期 5 篇标题/吉言/节奏词跨期查重，以及无头浏览器版面溢出与 PNG 尾部 `IEND` 完整性自动校验。
- **多套东方视觉方案**：支持宋式庭院水彩、极简细线枝叶、暖金窗影、案头器物、远山水纹等多套背景体系（详见 `output/design/README.md` 与 `huangli-daily-skill/CHANGELOG.md`）。

### 4. `fengshui-master-skill`（家居与办公风水）
结合户型图或空间照片进行形峦检查，并用脚本计算八宅命卦、宅卦与流年飞星。
- **形峦诊断**：识别门、窗、床、桌、灶及常见空间冲煞。
- **坐向确认**：通过多轮问诊、现场罗盘度数、户型指北和卫星图交叉核验，低置信或临近二十四山分界时不强行定向。
- **人宅相配**：以用户最终确认的住宅坐向计算宅卦，对照主要使用者命卦。
- **流年飞星**：给出当年五黄、二黑、九紫等重点方位。

### 5. `western-astrology-skill`（西方占星、本命盘与双人比较盘）

[星座速查表](knowledge/08_western_astrology.md)按火、土、风、水四元素和基本、固定、变动三模式整理十二星座，附阴阳性、对宫和传统与现代守护星。[解读手册](western-astrology-skill/references/reading.md)用同一场景比较十二星座，并提供日月上升、关系和工作沟通示例。

[本命盘与双人合盘](western-astrology-skill/references/natal-synastry.md)用 Swiss Ephemeris 计算十天体、逆行、四轴和十二宫。双人比较盘保留各自的本命盘，另列双方跨盘相位和双向落宫。HTML 内嵌可放大的星盘，可切换 A、B、比较盘并按相位筛选。

可以直接问“水瓶属于哪一象”“同为火象，白羊和狮子的表达有何不同”“太阳金牛、月亮巨蟹、上升双子，如何理解这三个位置”。只问星座时独立调用，要求中西并读时分列西方四元素和八字五行。

---

## 📁 目录结构与工作流

Git 仓库保留源代码、技能规则、知识库、工作台界面资源与测试输入。`output/`、`generated_images/`、黄历往期文稿和打包生成的 `.skill` 文件只在本机保存。首次克隆后，工作台的生活卡片库为空。将本机备份的双卡放回 `output/social/` 即可浏览。静态展示站在 `site-release/` 独立管理。

```text
Destiny-Master/
├── 启动命理大师.command             # macOS 双击启动工作台
├── webapp/                       # 本机服务、粒子界面、图表与地名索引
├── mingli-master-skill/          # 命理大局推演技能包
├── qimen-divining-skill/         # 奇门断事技能包
├── huangli-daily-skill/          # 每日黄历与生活指南技能包
│   ├── CHANGELOG.md              # 黄历技能迭代与修改记录
│   ├── assets/                   # 卡片版式与清晰体样式表
│   ├── references/               # 宜忌优先级、正文写作规范与插画说明
│   └── scripts/                  # 黄历取数、正文/底稿生成与高清卡片渲染脚本
├── fengshui-master-skill/        # 家居/办公风水技能包
├── western-astrology-skill/      # 西方占星技能，含星历引擎、星图、星座速查和解读手册
├── knowledge/                    # 八字、奇门、风水、取名与西方占星知识库
├── output/                       # 仅本机保存的品牌资产、设计提案与每日黄历归档
│   ├── brand/                    # 知宜品牌标识与规范
│   ├── design/                   # 卡片背景画方案（窗影、器物、远山）与字体实验
│   └── social/                   # 每日黄历产物（往月按 2026-08/、2026-09/ 按月归档）
└── scripts/                      # 核心底层算法引擎
    ├── bazi_calc.py              # 八字（含藏干、十神、大运、流年）
    ├── name_generator.py         # 中文姓名生成、评分与可选语料查重
    ├── ziwei_calc.py             # 紫微斗数命令行与工作台共用入口
    ├── ziwei.js                  # 独立 Node.js 进程运行 iztro
    ├── ziwei_schema.py           # 校验十二宫字段与星曜数据
    ├── qimen_calc.py             # 奇门遁甲九宫排盘（拆补法定局 + 转盘法）
    ├── fengshui_calc.py          # 八宅命卦、宅卦与流年飞星
    ├── test_engines.py           # 排盘引擎与黄历管线回归测试
    ├── test_astro*.py            # 公开事件盘对照和引擎边界测试
    ├── package_western_astrology.py # 占星技能测试、打包与解压验证
    ├── test_zodiac.py            # 西方星座分类、换座、落座统计独立测试
    └── requirements.txt
```

> 所有脚本均**在项目根目录执行**，路径相对项目根目录，解释器统一为 `python3`。

**工作流原理**：
1. Agent 接收用户自然语言提问。
2. 根据问题选择 Skill，按需核对时间、时区或已有盘面资料。
3. 按所选技能调用项目或技能目录中的 Python 脚本，检查输入、计算口径和结果是否完整。
4. 挂载 `knowledge/` 下的理法知识库，引导 LLM 根据盘面事实形成可核验的依据摘要。
5. 最终输出“去 AI 腔”、极具活人温度的命理咨询报告。

**职责边界（重要）**：盘面数据一律由脚本排定，模型不得自行推算干支、宫位、大运、局数、命卦或飞星；模型只负责依据 `knowledge/` 的理法**解读**盘面。这条边界同时写入了各 SKILL.md 与知识库。

---

## 🚀 安装与使用

### 环境依赖
项目底层依赖 Python 3.8+。在项目根目录安装依赖：

```bash
pip install -r scripts/requirements.txt
```

*(核心依赖包括 `lunar-python` 和用于紫微斗数的 `py-iztro`)*

如需隔离环境，可自行创建虚拟环境后再安装；此时请把各 SKILL.md 中的 `python3` 替换为该环境的解释器路径：

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r scripts/requirements.txt
```

### 验证排盘引擎
```bash
python3 scripts/test_engines.py
```
覆盖奇门定局与九宫排盘（含 1080 组「局 × 时辰」自洽性校验）、八字大运顺逆、中文取名与过滤、黄历字段完整性、紫微时辰索引和十二宫，以及风水坐方解析、性别校验与流年飞星。未安装 `py-iztro` 时，上述脚本会跳过紫微端到端用例。

### 紫微斗数

命令行与工作台都需要本机安装 Node.js，运行 `node --version` 可检查命令是否可用。安装 Python 依赖后即可排盘，无需另装 npm 包。

```bash
python3 scripts/ziwei_calc.py "1990-05-04 14:30" 男
python3 scripts/test_ziwei.py
```

排盘脚本在独立 Node.js 进程中调用 `py-iztro` 自带的 iztro，用项目的 Pydantic 模型核对返回字段和十二宫索引，避开导入 PythonMonkey 时可能出现的进程退出。成功时输出含 `input` 与 `chart` 的 JSON。参数错误、缺少依赖或排盘失败时，输出含 `status: "error"` 和 `message` 的 JSON 并以状态码 1 退出。

### 西方星座与四元素

在项目根目录运行。前两项只使用标准库。太阳星座使用 `lunar-python` 的中气时刻，传地区时区名时需要 Python 3.9+ 和时区数据库。

```bash
python3 western-astrology-skill/scripts/zodiac.py lookup 火象
python3 western-astrology-skill/scripts/zodiac.py chart 太阳=金牛 月亮=巨蟹 上升=双子
python3 western-astrology-skill/scripts/zodiac.py sun "2026-03-20 23:15" --tz +08:00
python3 scripts/test_zodiac.py
```

`lookup` 不带参数时列出十二星座。`sun` 支持仅给公历日期，可能跨越换座时返回两项候选和分界时间。`chart` 只统计已知落座，天体与上升、天顶分开计数。完整排盘用下方的 `astro.py`。详见[使用说明](western-astrology-skill/SKILL.md)。

### 西方本命盘与双人合盘

推荐 Python 3.9+。从项目根目录调用，已有项目虚拟环境可直接使用。单独安装占星依赖可执行 `./venv/bin/python3 -m pip install -r western-astrology-skill/requirements.txt`。

以下演示使用[两张公开事件盘的数据](western-astrology-skill/assets/example-pair.json)，不含私人出生记录。地点按纬度、经度输入，北纬和东经为正。带地区时区名可以核对历史夏令时。

```bash
./venv/bin/python3 western-astrology-skill/scripts/astro.py natal \
  --birth "2023-10-14 18:56" --tz Europe/London --lat 51.47694444444 --lon 0 \
  --label "格林尼治 · 事件样盘" --html output/astrology/examples/natal.html \
  --json-out output/astrology/examples/natal.json
./venv/bin/python3 western-astrology-skill/scripts/astro.py synastry \
  --input western-astrology-skill/assets/example-pair.json \
  --html output/astrology/examples/synastry.html --json-out output/astrology/examples/synastry.json
./venv/bin/python3 -m unittest discover -s scripts -p 'test_astro*.py'
```

默认采用热带黄道、Placidus 宫制和内置 Moshier 星历。可选整宫制 `--houses whole`、等宫制 `--houses equal`。相位容许度可通过 `--orbs` 调整。详细输入与输出见[技能说明](western-astrology-skill/SKILL.md)。不传文件参数时只输出 JSON。报告会包含出生资料，建议用代号并保存在私人目录。

更新技能后运行 `./venv/bin/python3 scripts/package_western_astrology.py`。脚本先运行占星测试，解压候选包、逐文件核对并试排双人样盘，验证成功后才替换 `western-astrology-skill.skill`。

[pyswisseph](https://pypi.org/project/pyswisseph/2.10.3.2/) 标注为 AGPL v3。项目当前只在本地引用依赖，未在技能包中附带该库。对外分发或部署前请核对[Swiss Ephemeris 授权说明](https://www.astro.com/swisseph/swephprg.htm)及绑定库许可。

### 中文取名

已确认命局喜用五行时，建议显式传入：

```bash
python3 scripts/name_generator.py 张 "2024-06-15 10:30" 男 \
  --count 12 --element 水,木 --style 端方
```

如需基于真实姓名样本提示同名记录，可下载 [Chinese-Names-Corpus](https://github.com/wainshine/Chinese-Names-Corpus) 的 `Chinese_Names_Corpus（120W）.txt`，再追加：

```bash
--corpus "/绝对路径/Chinese_Names_Corpus（120W）.txt"
```

未传 `--element` 时，引擎只做四柱表层五行数量补偏，并在结果中明确标注“不等同于喜用神”；未传 `--corpus` 时也不会声称候选名罕见或无重名。

### 技能导入
如果你使用的是支持本地 Skill 挂载的 Agent 系统：
1. 克隆本仓库到本地。
2. 将对应 `*-skill/` 目录挂载到你的 Agent 中，或者使用官方工具将其打包为 `.skill` 压缩包后安装。
3. 直接与 Agent 对话，例如：
   > *"帮我算一下 1990年5月4日 14:30 男的命盘，重点看看近两年的事业财运。"*
   > *"姓张，2024年6月15日10:30出生，男孩，想取一个端方但不老气的名字。"*
   > *"排一下明天的黄历，做成纯文字卡片发给我。"*

---

## 📜 声明
本项目中的命理解读和占星象征供文化研究与生活娱乐参考。实际决策应以可核实的事实和相应专业意见为依据。
