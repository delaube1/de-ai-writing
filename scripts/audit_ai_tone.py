#!/usr/bin/env python3
"""Audit Chinese technical/report Markdown or text files for common AI-writing tells.

Skips fenced code blocks and inline code spans so shell commands, YAML keys,
and raw error logs do not trigger false positives.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Finding:
    severity: str  # HIGH, MEDIUM, STYLE
    category: str
    line: int
    match: str
    excerpt: str


HIGH_BUZZWORDS = [
    r"赋能",
    r"抓手",
    r"生态闭环",
    r"业务闭环",
    r"形成闭环",
    r"底层逻辑",
    r"组合拳",
    r"全方位",
    r"多维度",
    r"深度融合",
    r"无缝衔接",
    r"无缝对接",
    r"颠覆性",
    r"里程碑式",
    r"前所未有",
    r"不容忽视",
    r"强有力支撑",
    r"保驾护航",
    r"显著提升",
    r"全面提升",
    r"大幅跃升",
    r"核心引擎",
    r"立体化格局",
    r"高质量发展",
    r"质效",
    r"游刃有余",
    r"如虎添翼",
    r"锦上添花",
    r"重塑.{0,8}(格局|体验|范式|生态|架构)",
    r"打造.{0,12}(底座|基座|生态|闭环|引擎)",
]

HIGH_FILLERS = [
    r"值得注意的是",
    r"不可否认",
    r"毋庸置疑",
    r"显而易见",
    r"总而言之",
    r"综上所述",
    r"由此可见",
    r"众所周知",
    r"不言而喻",
    r"归根结底",
    r"毫无疑问",
    r"展望未来",
    r"砥砺前行",
    r"迈上新台阶",
    r"开启新篇章",
    r"让我们共同期待",
    r"迎接更加美好的",
    r"随着.{1,20}(飞速|快速|不断|蓬勃)?发展",
    r"在当今.{1,20}背景下",
    r"在某种程度上",
    r"需要根据实际情况综合评估",
    r"结合实际.{0,12}综合评估",
]

HIGH_PROMPT_ECHO = [
    r"全用.{0,12}(Shell|命令|命令行).{0,6}完成",
    r"全程纯\s*(?:Shell|Bash|命令行)",
    r"不(需要|用)(碰|写|编写).{0,10}(Python|py|脚本|代码)",
    r"无需(编写|修改|碰).{0,10}(Python|py|脚本|代码)",
    r"不需要写任何.{0,10}(脚本|代码)",
]

HIGH_SYMMETRY = [
    r"不仅仅是?.{1,30}更是",
    r"不是简单的?.{1,25}而是",
    r"不仅.{1,25}(而且|还|更能|也能)",
    r"一方面.{1,35}另一方面",
]

MEDIUM_ANNOUNCER = [
    r"以下[一二三四五六七八九十\d]+[类种项个点条组].{0,18}(改动|操作|步骤|场景|细节|问题|命令)",
    r"(用|通过|运行|执行)以下.{0,14}(命令|步骤).{0,6}即可",
    r"只需.{1,24}即可",
    r"下面(我们)?(将|就来|通过).{0,16}(介绍|展示|演示|完成)",
    r"接下来(我们)?(将|就).{0,16}(介绍|展示|演示|进入)",
]

SCENARIO_CARD_RE = re.compile(r"^\s*\*\*场景\s*[A-Za-z0-9一二三四五六七八九十]+[：:]")
STACKED_HEADING_RE = re.compile(r"^#{2,3}\s+(?:[一二三四五六七八九十]+、|\d+(?:\.\d+)*[、.\s]+)?[^#\n]*、[^#\n]*与[^#\n]*$")

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+"
)

MEDIUM_TRANSITIONS = re.compile(r"^\s*(?:此外|另外|与此同时|同时|进而|从而|换言之)[，,、\s]")
MEDIUM_ENUM_SEQ = re.compile(r"^\s*(?:首先|其次|再次|最后)[，,、\s]")
BOLD_LEAD_BULLET = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\*\*[^*]{2,20}\*\*\s*[：:]")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
MD_LINK_URL_RE = re.compile(r"\]\([^)]+\)")


def strip_inline_code(line: str) -> str:
    cleaned = INLINE_CODE_RE.sub("", line)
    cleaned = MD_LINK_URL_RE.sub("]()", cleaned)
    return cleaned


def audit_file(path: Path) -> tuple[list[Finding], dict[str, int]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    findings: list[Finding] = []
    in_code_fence = False
    fence_marker = ""

    transition_lines: list[tuple[int, str]] = []
    enum_lines: list[tuple[int, str]] = []
    bold_bullet_run: list[int] = []
    jike_lines: list[int] = []
    stacked_headings: list[tuple[int, str]] = []
    hr_count = 0
    emdash_count = 0
    prose_lines = 0

    def flush_bold_run() -> None:
        if len(bold_bullet_run) >= 3:
            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="bold_lead_list",
                    line=bold_bullet_run[0],
                    match=f"连续 {len(bold_bullet_run)} 行“加粗短语+冒号”列表",
                    excerpt=lines[bold_bullet_run[0] - 1].strip()[:80],
                )
            )
        bold_bullet_run.clear()

    start_line = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                start_line = i + 1
                break

    for idx, raw in enumerate(lines[start_line:], start_line + 1):
        stripped = raw.strip()

        # Handle fenced code blocks (``` or ~~~)
        fence_match = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence_match:
            flush_bold_run()
            marker = fence_match.group(1)[0]
            if not in_code_fence:
                in_code_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_code_fence = False
                fence_marker = ""
            continue

        if in_code_fence:
            continue

        if re.match(r"^([-*_])\1{2,}\s*$", stripped):
            flush_bold_run()
            hr_count += 1
            continue

        cleaned = strip_inline_code(raw)
        if not stripped:
            flush_bold_run()
            continue

        prose_lines += 1

        # Track consecutive bold-lead-in bullets
        if BOLD_LEAD_BULLET.match(raw):
            bold_bullet_run.append(idx)
        else:
            flush_bold_run()

        # HIGH: Emoji in prose/headers
        for m in EMOJI_RE.finditer(cleaned):
            findings.append(
                Finding(
                    severity="HIGH",
                    category="emoji",
                    line=idx,
                    match=m.group(0),
                    excerpt=stripped[:80],
                )
            )

        # HIGH: Buzzwords
        for pat in HIGH_BUZZWORDS:
            for m in re.finditer(pat, cleaned):
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="buzzword",
                        line=idx,
                        match=m.group(0),
                        excerpt=stripped[:80],
                    )
                )

        # HIGH: Filler / signpost phrases
        for pat in HIGH_FILLERS:
            for m in re.finditer(pat, cleaned):
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="filler",
                        line=idx,
                        match=m.group(0),
                        excerpt=stripped[:80],
                    )
                )

        # HIGH: Negative parallelism / symmetry formulas
        for pat in HIGH_SYMMETRY:
            for m in re.finditer(pat, cleaned):
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="symmetry",
                        line=idx,
                        match=m.group(0),
                        excerpt=stripped[:80],
                    )
                )

        # HIGH: Prompt echo / self-congratulatory tool commentary
        for pat in HIGH_PROMPT_ECHO:
            for m in re.finditer(pat, cleaned, re.IGNORECASE):
                findings.append(
                    Finding(
                        severity="HIGH",
                        category="prompt_echo",
                        line=idx,
                        match=m.group(0),
                        excerpt=stripped[:80],
                    )
                )

        # MEDIUM: Tour-guide announcer phrases & "只需...即可"
        for pat in MEDIUM_ANNOUNCER:
            for m in re.finditer(pat, cleaned):
                findings.append(
                    Finding(
                        severity="MEDIUM",
                        category="announcer_tone",
                        line=idx,
                        match=m.group(0),
                        excerpt=stripped[:80],
                    )
                )

        # MEDIUM: Rigid "场景 A / 场景 B" card headers
        if SCENARIO_CARD_RE.match(cleaned):
            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="scenario_card",
                    line=idx,
                    match=cleaned[:16],
                    excerpt=stripped[:80],
                )
            )

        # Track "即可" overuse & stacked "A、B与C" headings
        if "即可" in cleaned:
            jike_lines.append(idx)
        if STACKED_HEADING_RE.match(cleaned):
            stacked_headings.append((idx, stripped))

        # MEDIUM: Mechanical opening transitions & first/second/last sequences
        m_tr = MEDIUM_TRANSITIONS.match(cleaned)
        if m_tr:
            transition_lines.append((idx, m_tr.group(0).strip()))

        m_en = MEDIUM_ENUM_SEQ.match(cleaned)
        if m_en:
            enum_lines.append((idx, m_en.group(0).strip()))

        # STYLE: Em-dash density
        emdash_count += cleaned.count("——")

    flush_bold_run()

    if len(transition_lines) >= 3:
        for line_no, tok in transition_lines:
            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="mechanical_transition",
                    line=line_no,
                    match=tok,
                    excerpt=lines[line_no - 1].strip()[:80],
                )
            )

    if len(enum_lines) >= 2:
        for line_no, tok in enum_lines:
            findings.append(
                Finding(
                    severity="MEDIUM",
                    category="mechanical_enum",
                    line=line_no,
                    match=tok,
                    excerpt=lines[line_no - 1].strip()[:80],
                )
            )

    if len(jike_lines) >= 4:
        findings.append(
            Finding(
                severity="MEDIUM",
                category="jike_overuse",
                line=jike_lines[0],
                match=f"全文出现 {len(jike_lines)} 行含“即可”（行号: {', '.join(map(str, jike_lines[:8]))}）",
                excerpt="高频“……即可”带有明显 AI 导游腔，建议多数改为直接陈述句",
            )
        )

    if len(stacked_headings) >= 2:
        for line_no, htext in stacked_headings:
            findings.append(
                Finding(
                    severity="STYLE",
                    category="stacked_heading",
                    line=line_no,
                    match=htext,
                    excerpt="多个“A、B 与 C”堆砌式标题易显模板感，建议精简为短标题",
                )
            )

    if emdash_count >= 6:
        findings.append(
            Finding(
                severity="STYLE",
                category="emdash_overuse",
                line=1,
                match=f"全文出现 {emdash_count} 处破折号（——）",
                excerpt="建议控制在 5 处以内，优先用逗号、句号或括号断句",
            )
        )

    if hr_count >= 5:
        findings.append(
            Finding(
                severity="STYLE",
                category="hr_overuse",
                line=1,
                match=f"全文出现 {hr_count} 条水平分隔线",
                excerpt="过多分隔线会增加机器模板感，靠标题层级区分即可",
            )
        )

    summary = {
        "HIGH": sum(1 for f in findings if f.severity == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f.severity == "MEDIUM"),
        "STYLE": sum(1 for f in findings if f.severity == "STYLE"),
        "prose_lines": prose_lines,
    }
    return findings, summary


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="检查文档中常见的 AI 味词句与排版痕迹")
    parser.add_argument("target", type=Path, help="待检查的 Markdown 或文本文件路径")
    parser.add_argument("--strict", action="store_true", help="存在 HIGH 命中时返回退出码 1")
    parser.add_argument("--json", action="store_true", dest="as_json", help="以 JSON 格式输出结果")
    args = parser.parse_args()

    if not args.target.is_file():
        print(f"错误：找不到文件 {args.target}", file=sys.stderr)
        return 2

    findings, summary = audit_file(args.target)

    if args.as_json:
        print(
            json.dumps(
                {"file": str(args.target), "summary": summary, "findings": [asdict(f) for f in findings]},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"文件: {args.target}")
        print(
            f"统计: HIGH={summary['HIGH']} | MEDIUM={summary['MEDIUM']} | STYLE={summary['STYLE']} "
            f"(正文非空行: {summary['prose_lines']})"
        )
        if not findings:
            print("结果: 通过，未发现明显 AI 味高风险特征。")
        else:
            for f in findings:
                print(f"[{f.severity}][{f.category}] L{f.line}: {f.match} -> {f.excerpt}")

    if args.strict and summary["HIGH"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
