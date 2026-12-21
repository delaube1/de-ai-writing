# de-ai-writing

de-ai-writing 是一个中文写作技能，可用于起草、审阅和润色论文、教程、报告与工作总结等。改稿时结合上下文精简套话、重复表述和多余的辩解，保留作者的语气、事实依据和必要的限定。

如果你提供以前写过的文章，助手可以参考你的用词和语气。也可以让它[对照初稿和修改稿](references/ai-patterns.md#对照改稿)，总结哪些改法适合今后的同类文稿。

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

将整个 `de-ai-writing` 文件夹放入所用助手的技能目录，确保 `SKILL.md` 位于该文件夹的第一层。

Codex 的个人技能目录为 `~/.agents/skills/`，在 Windows 下对应 `%USERPROFILE%\.agents\skills\`。仅在当前项目使用时，放入项目下的 `.agents/skills/`。如果原来安装在 `~/.codex/skills/` 的副本已能正常使用，无需重复安装。

## 使用示例

在 Codex 中可用 `$de-ai-writing` 指定技能，附上稿件或文件路径，说明希望改动的范围。

- **审阅**　“帮我看看这份报告，哪些地方反复解释了同一个限制？标出原句和理由，先别改全文。”
- **润色**　“把这篇教程改得容易上手些，保留原来的章节和命令。”
- **比较两稿**　“B 是我改过的周报。对照 A 和 B，列出适用于下次周报的写法，把事实修正单列。”

更多示例见[中文改稿对照](references/ai-patterns.md)。只有在你明确要求时，助手才会更新技能中的写作偏好或收录原文。

## 可选的文本线索与节奏扫描

脚本只用 Python 3 标准库。在项目根目录运行第一条命令可查看提示，第二条以 JSON 格式输出结果。

```bash
python scripts/audit_ai_tone.py path/to/document.md
python scripts/audit_ai_tone.py path/to/document.md --json
```

脚本只读 UTF-8 文件，也可以用 `-` 从标准输入读取。结果包括行号、摘录、修改建议，以及正文平均句长、句长变异系数（CV）和每千字的连接词数。

| 部分提示 | 复核重点 |
| --- | --- |
| `repeated_middle` | 连续至少三个短分句的中间有相同字词。各项的对象、分工或条件有区别吗？ |
| `defensive_scope` | 这段需要讨论成因或解释吗？ |
| `caveat_chain` | 同一句里的几处限定分别约束什么判断？ |
| `repeated_caveat` | 连续至少三段以否定式限定收尾。哪些限制可以合并，哪些需要单独说明？ |
| `generic_balance` | 提到另一面时，有没有具体的反例或代价？ |

脚本按行检查词句，按空行区分段落。段尾检查允许句末带数字引文或数字脚注。脚本跳过常见的 YAML 文件头、井号标题、围栏代码块、行内代码、以竖线开头的表格行和 Markdown 引用行。列表参与词句检查，不计入正文统计。

提示只用于定位，是否修改要看上下文。脚本不判断作者身份，也不计算 AI 生成比例。

使用 `--strict` 时，有 `HIGH` 提示返回 `1`，读取失败返回 `2`。

## 研究记录

[研究与维护记录](references/source-notes.md)列出了社区讨论、同类写作技能、中文语料研究和检测平台实测报道，说明了各项资料对改稿规则的影响。

## 许可证

本项目采用 [MIT License](./LICENSE)。引用的第三方资料沿用各自的许可。
