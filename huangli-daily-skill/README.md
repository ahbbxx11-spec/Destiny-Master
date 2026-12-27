# 每日生活指南

使用本地 `lunar-python` 获取黄历字段，再由 Agent 区分原始条目、项目约定与生活提案，生成每日正文及按需制作的高清卡片。

## 文件职责

- `SKILL.md`：取数、写作、核验与交付入口。
- `scripts/get_huangli.py`：输出日期、宜忌、冲合、吉时、方位及项目配色映射。
- `references/action-priority.md`：宜忌优先级、日况排序和生活提案边界。
- `references/body-writing.md`：正文栏目分工、去重要求及卡片内容组织。
- `references/outfit-illustration.md` 说明穿搭插画的构图和处理步骤。叙述版与完整栏目版的往期参考稿仅保存在本机，克隆后可直接按 `references/body-writing.md` 写作。
- `scripts/render_daily_text.py`：支持 `--init` 一键初始化日期目录与近期避重摘要；统一校验正文与卡片配置，生成发布正文（`captions.md`）与依据底稿（`editorial-notes.md`），并支持 `--check` 一致性核对。
- `scripts/render_daily_cards.py`、`scripts/render_cards.js` 与 `assets/*.css`：从同一份内容生成两张竖版卡片 HTML（支持 `--check` 核对），按 `export_scale: 2` 导出 `2160×2880` 高清 PNG，自动完成页面版面检查、PNG 尾部完整性校验与 `verification.json` 记录生成。
- `CHANGELOG.md`：记录黄历技能规范、脚本管线、背景画方案与历史归档的历次修改。

项目内运行：

```bash
./venv/bin/python3 huangli-daily-skill/scripts/get_huangli.py 2026-10-25
```

独立安装时，使用安装了 `lunar-python` 的解释器运行技能目录下的脚本。黄历取数使用本地脚本；放假、调休、天气等现实信息另查相应来源。

## 正文与卡片来源

默认采用用户最新确认的组合：
- **正文默认采用叙述版（`presentation: "sep16"`）**：一句日历建星值神信息、自然生活寄语开场（不直接照搬“馀事勿取”做首句）、一至三条常见且可选的生活提案、配色灵感、白天吉时参考、今日吉言及一句祝福。若指定完整栏目版，则设为 `presentation: "current"`。
- **卡片默认采用高清双卡版（`card_layout: "sep18"`、`card_typography: "clear"`、`export_scale: 2`）**：第一张呈现今日节奏、建星值神、宜忌（节选宜项 + 完整忌项）、白天吉时、生肖冲合提醒、吉神方位及吉言祝福；第二张呈现同一组生活提案与穿搭灵感。
- **背景画与视觉方案**：当前主力方案为宋式庭院水彩底图（`background.png`）；其他独立矢量背景提案（暖金窗影 `window-light`、案头器物 `still-life`、远山水纹 `distant-hills` 等）归档于 `output/design/`，详见 `output/design/README.md`。

当月项目产物保存在 `output/social/YYYY-MM-DD/`，往月历史产物按月归档于 `output/social/YYYY-MM/YYYY-MM-DD/`（如 `output/social/2026-08/`、`output/social/2026-09/`）。`daily-content.json` 为共同编辑内容，`captions.md` 为生成的发布文案，`huangli.json` 为原始取数，`editorial-notes.md` 为生成的依据底稿（含提案依据、近三篇比较与卡片短句依据）。只要正文时不自动制图；需要卡片时从同一份定稿提取。

起稿前可先运行 `--init` 初始化目录并查看近期避重清单，完成 `daily-content.json` 后运行生成与核对：

```bash
./venv/bin/python3 huangli-daily-skill/scripts/render_daily_text.py output/social/YYYY-MM-DD --init
./venv/bin/python3 huangli-daily-skill/scripts/render_daily_text.py output/social/YYYY-MM-DD
./venv/bin/python3 huangli-daily-skill/scripts/render_daily_text.py output/social/YYYY-MM-DD --check
```

需要卡片时，先核对正文，再运行：

```bash
./venv/bin/python3 huangli-daily-skill/scripts/render_daily_cards.py output/social/YYYY-MM-DD
./venv/bin/python3 huangli-daily-skill/scripts/render_daily_cards.py output/social/YYYY-MM-DD --check
node huangli-daily-skill/scripts/render_cards.js output/social/YYYY-MM-DD
```

若日期目录尚未放置 `background.png` 且未显式设置 `use_background: false`，`render_daily_cards.py` 在 `sep18` 版式下会自动从相邻近期目录复用同源庭院背景图。图片导出为 `MM-DD-card-01.png` 与 `MM-DD-card-02.png`（默认 `2160×2880`），并自动更新 `verification.json`；交付前仍须逐张目视检查。

## 维护与安装

本项目的 `huangli-daily-skill/` 是本地修改的来源。更新后同步已安装技能的入口、脚本和参考文件，并重新打包项目根目录的 `huangli-daily-skill.skill`，避免规则与数据格式不一致。打包内容限本目录的技能文件，不包含每日产物和缓存。

安装时导入 `.skill` 文件或挂载技能目录即可。是否定时生成或对外发布由具体任务授权决定。
