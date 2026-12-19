# de-ai-writing

用于消除中文技术文档、汇报材料、操作手册和方案说明中“AI 味”的 Agent Skill，附带反模式对照库与 Python 自动巡检脚本。

## 适用范围

- 适用文档：技术教程、运维与部署手册、架构方案、测试复盘、周报及立项汇报材料。
- 不适用文档：遵循固定公文套红模板的行政文件，或明确要求口语、营销体裁的文案。

目标不是强行口语化，而是删掉模板套话、空泛修饰和机械排版，保留事实依据与工程边界。

## 目录结构

```text
de-ai-writing/
├── SKILL.md                  # 技能主说明（四步清洗流程与事实保真红线）
├── references/
│   └── ai-patterns.md        # 中文技术文档常见 AI 味反模式与改写对照库
├── scripts/
│   └── audit_ai_tone.py      # 自动巡检脚本（Python 3 标准库，零外部依赖）
├── LICENSE
└── README.md
```

## 安装与使用

### 作为 Agent Skill 使用

将本仓库克隆到你的全局技能目录（以常见 Agent 目录为例）：

```bash
git clone https://gitcode.com/delaube/de-ai-writing.git ~/.gemini/config/skills/de-ai-writing
```

如果使用其他支持 `SKILL.md` 规范的编程助手（如 Claude Code、Cursor、Codex 等），将本仓库目录放到对应工具的 `skills/` 目录中，在对话中引用 `de-ai-writing` 技能并指定待改写的文档路径。

### 单独运行巡检脚本

`scripts/audit_ai_tone.py` 基于 Python 3 标准库实现，不依赖第三方包。脚本会自动跳过围栏代码块和行内代码，仅检测正文与标题。

```bash
python scripts/audit_ai_tone.py path/to/doc.md
```

常用参数：

| 参数 | 说明 |
| :--- | :--- |
| `--strict` | 存在 `HIGH` 级别命中项时返回退出码 `1`，适合接入 CI 或提交前检查 |
| `--json` | 以 JSON 格式输出统计结果与明细，便于二次处理 |

输出分为三级：

| 级别 | 检查重点 |
| :--- | :--- |
| `HIGH` | 空泛高频词（如 `赋能`、`抓手`、`闭环`）、路标废话、否定对称句式、宏大开场与升华结尾、指令回声 |
| `MEDIUM` | 导游式预告句、高频“即可”、段首重复机械过渡词、`场景 A/B` 卡片式硬拆 |
| `STYLE` | 装饰性 Emoji、堆砌式对称大标题、密集加粗列表、过多长破折号与水平分隔线 |

## 许可证

本项目采用 [MIT License](./LICENSE) 开源。
