# 每日黄历推送技能 (Huangli Daily Skill)

这是一个专为 AI Agent（如 Claude Code, Antigravity）设计的黄历播报与排版技能包。它能够通过调用本地环境的 `lunar-python` 库，精准获取每日的黄历宜忌、冲煞、十二建星与五行穿衣指南，并自动生成极简、干练且充满情绪价值的文字排版卡片。

## 🌟 功能特色
- **极简结构排版**：告别繁琐杂乱的 Emoji 堆砌，采用无表情符号的纯文字结构化排版，一目了然。
- **高情绪价值**：将传统的黄黑道与建星转化为现代人易于接纳的高情商生活建议。
- **本地精准推演**：自带 Python 脚本提取 `lunar-python` 核心数据，保护隐私，不依赖外部付费 API。
- **完美适配自动化**：可配合 Agent 的 `/schedule` 定时命令，实现自动查询与推送（如推送至微信、钉钉等）。

## 📦 包含内容
- `SKILL.md`：核心指令与模板文件，定义了提取黄历数据及最终生成的极简排版规则。SKILL.md 中明确要求 Agent **必须先运行下方脚本**再排版，并给出模板变量与 JSON 字段的对应表。
- `scripts/get_huangli.py`：数据提取脚本，调用 `lunar-python` 以 JSON 输出模板所需的全部字段——农历与节气、十二建星及释义、值神与黄黑道、宜忌、相冲/六合/三合生肖、煞方与喜神财神福神方位、黄道吉时（含白天时段过滤）、五行穿衣磁场与幸运数字。

```bash
python3 huangli-daily-skill/scripts/get_huangli.py 2026-07-28   # 指定日期
python3 huangli-daily-skill/scripts/get_huangli.py              # 取今日
```

> 依赖：`pip install lunar-python`。
> 注意「十二建星」（建除十二神）与「值神」（黄黑道十二神）是两个不同概念，脚本分别以 `今日能量.十二建星` 与 `今日能量.值神` 输出，请勿混用。

## 🚀 如何安装使用
1. 下载仓库中的 `huangli-daily-skill.skill` 技能包文件。
2. 将该文件拖入或安装到你的 AI Agent 环境中。
3. 直接对你的 Agent 发送指令：“帮我生成明天的黄历专属文字卡片” 或通过 `/schedule` 设定每日定时推送即可。
