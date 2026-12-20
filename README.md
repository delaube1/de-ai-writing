# de-ai-writing

辅助起草、修改和审阅中文论文、教程、报告与工作总结。重点是把论点、依据、步骤和结论写具体，减少无信息量的套话、排比、防杠、翻译腔与宣告式句式，同时保留作者观点、体裁规范、自然人类表达（白名单）和事实边界。

本技能不判断文本是否由 AI 撰写，也不承诺外部 AI 检测分数或“无法识别”。文风建议是编辑线索，不是禁词清单；是否改动应结合语境和读者判断。

## 文件

```text
de-ai-writing/
├── README.md
├── SKILL.md
├── LICENSE
├── references/
│   ├── ai-patterns.md
│   └── source-notes.md
└── scripts/
    └── audit_ai_tone.py
```

## 安装

将整个目录放进所用助手的技能目录，并按该助手的方式启用 `de-ai-writing`。Codex 用户可以将目录放在 `~/.codex/skills/de-ai-writing`；Windows 默认用户目录通常是 `%USERPROFILE%\.codex\skills\de-ai-writing`。

## 可选的文本线索与节奏扫描

脚本使用 Python 3 标准库，不需要安装依赖：

```bash
python scripts/audit_ai_tone.py path/to/document.md
python scripts/audit_ai_tone.py path/to/document.md --json
```

脚本会跳过 YAML frontmatter、Markdown 标题、围栏代码块、行内代码、表格与引用块，报告预设词句/句式线索（套话、排比、防杠、提示语冒号、模糊权威归因、假深刻收尾、过长前置定语等），并附带正文句长均长、变异系数（CV）与显性连接词密度供人工复核。它不是 AI 检测器、质量评分或交稿门槛，无需为了清空命中项而修改合理表达；列表正文可扫描线索，但不计入节奏画像。

旧自动化若依赖 `--strict` 可继续使用；该选项仅在命中少数 HIGH 提示时返回非零，不是文稿准入判断。

## 研究记录

维护参考汇总了中文媒体评论、小红书与 V2EX 讨论、36氪实操手册、开源项目自报的中文语料对照、B 站教程及学术检测平台实测报道。研究口径和限制见 [`references/source-notes.md`](references/source-notes.md)。

## 许可证

本项目采用 [MIT License](./LICENSE)。

研究记录只引用或概述第三方材料；各来源仍适用其自身许可，未因本项目的 MIT 许可证而重新授权。
