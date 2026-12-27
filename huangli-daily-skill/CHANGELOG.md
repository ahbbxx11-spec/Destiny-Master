# 每日黄历与生活指南（`huangli-daily-skill`）修改与迭代记录

本文档记录 `huangli-daily-skill` 技能包、生成脚本、卡片样式及 `output/` 归档目录的历次重要更新。

---

## 2026-11-09：卡片出图流程文档补齐

1. `SKILL.md` 交付步骤由两步改为四步：生成两张插画 → 白底转透明 → 生成 HTML → 导出 PNG；写明背景画每期新画、不再默认复用旧庭院图，版面不通过时先精简短句。
2. `references/body-writing.md` 第二张卡规则改为“人群小字 + 标题 + 短句”与穿搭插画区，新增穿搭主单品与近三期错开。
3. `references/outfit-illustration.md` 补充单品错开规则与右上角背景画要求。
4. 本次只改文档，脚本未动；11-08、11-09 已按此流程出图。

## 2026-11-07（二）：提案按人群写、具体穿搭与穿搭插画卡

1. `scripts/render_daily_text.py`：自 2026-11-08 起，提案须写 `audience`，正文渲染为“1. 人群：内容”，可选 `card_text`；新增 `outfit`（`formula`、`image`、`image_rationale`）校验，搭配句须含主色字、不得含效果词；`color_prose` 必填；底稿新增人群与“穿搭示例与插画”章节。
2. `scripts/render_daily_cards.py`：检测到 `outfit` 时第二张卡改为“人群小字 + 标题 + 短句”的自然高度提案，穿搭区换成插画、搭配句、主色/搭配色色点与配饰数字；第一张卡忌项改为分隔点随前项换行。版面检查额外核对插画加载。无 `outfit` 的旧稿 HTML 与脚本输出保持不变（11-06、11-07 `--check` 通过）。
3. 新增 `assets/cards-outfit.css`、`scripts/white_to_alpha.py`（白底水彩转透明 PNG）、`references/outfit-illustration.md`（搭配与插画流程、提示词模板）。
4. `SKILL.md`、`references/body-writing.md`：写入人群写法、具体穿搭，以及正文不加宜忌速览、冲合、互动、预告。
5. 首篇 `output/social/2026-11-08/` 按新格式完成正文、底稿与双卡。

## 2026-11-07：发布标题与标签改为搜索友好格式

1. `scripts/render_daily_text.py`：自 2026-11-07 起，发布标题自动拼为「M月D日黄历宜忌｜`title`」，超过 20 字报错；标签改由脚本生成（今日黄历、每日黄历、黄历宜忌、M月D日黄历、节气、今日穿搭、穿搭配色、知宜），补充话题写 `extra_tags`，上限 10 个；新稿写 `tags` 会被拦截。早于该日期的旧稿保持原格式，`--check` 不受影响。
2. `output/social/2026-11-07/`：`tags` 改为 `extra_tags: []` 并重新生成 `captions.md`；卡片与底稿内容不变。
3. `SKILL.md`、`references/body-writing.md` 同步写明新规则。

## 2026-10-24：工程化全面升级、新增两套矢量背景方案与历史归档整理

### 一、目录整理与按月归档
1. **10月份以前历史产物按月归档**：
   - 将 `output/social/2026-08-10` 至 `2026-08-31`（共 22 个日期目录）统一归档至 `output/social/2026-08/`。
   - 将 `output/social/2026-09-01` 至 `2026-09-30`（共 30 个日期目录）及 2 份 9 月正文审阅稿统一归档至 `output/social/2026-09/`。
   - `output/social/` 根目录当前仅保留 `2026-08/`、`2026-09/` 两个月度归档文件夹及当月 `2026-10-*` 日期目录。
2. **10月份同源背景图去重与软链化**：
   - 将 `output/social/2026-10-16` 至 `2026-10-25` 中与 `2026-10-15/background.png` 哈希完全一致的庭院水彩底图统一转换为指向 `../2026-10-15/background.png` 的相对路径软链，节省约 24MB 重复存储空间。
3. **跨月归档路径自动兼容**：
   - 升级 `scripts/render_daily_text.py` 中的 `_load_recent_issues` 与 `scripts/render_daily_cards.py` 中的 `_ensure_background`，同时支持扫描平铺日期目录（`output/social/YYYY-MM-DD`）和按月归档子目录（`output/social/YYYY-MM/YYYY-MM-DD`）。

### 二、新增两套东方极简矢量背景方案（`output/design/`）
基于 `2026-10-25` 内容与 `sep18 + clear` 高清双卡版式，完成两套新背景构想的矢量绘制与 `2160×2880` 双卡成品渲染，并建立 `output/design/README.md` 索引：
1. **案头器物风（`output/design/still-life/2026-10-25/`）**：
   - 暖米宣纸底配灰橄榄青、琥珀茶金；右上角绘制宋式长颈素陶瓶插疏梅、白瓷茶盏、竹托、袅袅茶烟与半卷线装古籍；右下角延伸斜向晨光、器物模糊长影与散落花瓣。
   - 采用上下分层定位（`.guide .bg-scene::before` / `::after`），确保在封面卡与指南卡上均完整露出茶盏、书页与陶瓶，且不遮挡右上角建星印章。
2. **远山水纹风（`output/design/distant-hills/2026-10-25/`）**：
   - 天青宣纸底配远山黛青、晨曦金；右上角绘制暖金日晕、三叠青绿远山、丝绸山岚、水岸扁舟与远空归鸟，配合横向渐隐遮罩保证左侧标题区干净开阔；右下角延伸水中远山倒影与多层舒缓水波纹。

### 三、技能规范与脚本引擎 8 项核心优化
1. **统一文档与默认交付规范（`SKILL.md`、`README.md`、`references/body-writing.md`）**：
   - 明确默认采用**叙述版正文（`presentation: "sep16"`，参考 `references/oct18-user-reference.md`）+ 高清双卡版（`card_layout: "sep18"`、`card_typography: "clear"`、`export_scale: 2`）**。
2. **收紧 `card_copy` 校验与 `wish` 情绪词拦截（`scripts/render_daily_text.py`）**：
   - 强制校验 `sep18` 版式下 `card_copy` 的 6 个必填字段、长度上限及换行结构。
   - 将 `wish`（四字吉言）纳入 `UNGROUNDED_TERMS` 禁用词拦截范围。
   - 将 `card_rationale` 自动写入 `editorial-notes.md` 的「五、卡片短句依据」章节。
3. **支持自定义色彩自然句 `color_prose`（`scripts/render_daily_text.py`）**：
   - 允许在 `daily-content.json` 中提供自定义 `color_prose`，并自动校验是否完整包含当日全部主色、次色且不出现五行生克术语。
4. **超长忌项自适应排版与 `--check` 模式（`scripts/render_daily_cards.py`、`assets/cards-sep18.css`、`assets/cards-clear.css`）**：
   - 根据忌项数量与总字数自动标注 `data-ji-density="high|extreme"`，动态微调字号与内边距，防止忌项过多导致卡片溢出。
   - 为 `render_daily_cards.py` 新增 `--check` 只读一致性校验模式。
5. **无损截图轮询、临时目录清理与自动生成 `verification.json`（`scripts/render_cards.js`）**：
   - 新增 PNG 尾部 `IEND` 块完整性校验（`hasCompletePng`），防止高清大图写入中途被截断。
   - 每次渲染结束后在 `finally` 中自动清理系统临时目录 `daily-card-*`。
   - 截图完成后自动计算 SHA256、读取像素尺寸与版面报告，生成/更新 `verification.json`。
6. **近期跨日自动查重（`scripts/render_daily_text.py`）**：
   - 新增 `validate_cross_issue_uniqueness`：对 `2026-10-25` 及之后的新稿，自动比对前 5 期的 `title`、`wish`、`card_copy.rhythm_label`，并拦截与上一期连续相同的节奏词二字前缀。
7. **一键起稿脚手架 `--init`（`scripts/render_daily_text.py`）**：
   - 支持 `render_daily_text.py output/social/YYYY-MM-DD --init`，自动创建目录、写入 `huangli.json`，并输出日况等级（A/B/C）、近 5 期避重清单与近 3 期提案摘要。
8. **单元测试全覆盖（`scripts/test_engines.py`）**：
   - 新增 `TestHuangliDailyPipeline` 测试套件，覆盖 `render_daily_text.py` 与 `render_daily_cards.py` 的全部校验规则与渲染一致性（全库 92 项测试全部通过）。
