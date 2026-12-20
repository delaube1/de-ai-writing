#!/usr/bin/env python3
"""Local editorial cues & rhythm profile for UTF-8 Chinese Markdown/text. No authorship scoring."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Finding:
    severity: str
    category: str
    line: int
    match: str
    excerpt: str
    suggestion: str


# HIGH only controls the opt-in legacy --strict exit code, never authorship.
RULES = [
    ('HIGH', 'buzzword', r'全方位赋能|强有力支撑|保驾护航|迈上新台阶|开启新篇章|大幅跃升',
     '写清实际变化。没有依据的评价可以删掉。'),
    ('MEDIUM', 'buzzword', r'(?<!全方位)赋能|抓手|(?:形成|业务|生态)闭环|多维度|无缝衔接|全面提升|底层逻辑',
     '若是术语就保留；否则看能否写出具体对象和动作。'),
    ('MEDIUM', 'filler', r'值得注意的是|不可否认|毋庸置疑|显而易见|众所周知|总而言之|综上所述|展望未来|随着[^，。！？；]{1,24}(?:飞速|迅猛|蓬勃)发展',
     '删掉引导语后，是否仍能看懂后面的判断？'),
    ('MEDIUM', 'hedging', r'在(?:某种|一定)程度上(?:或许|可能|也许)?|(?:可能|也许|或许)(?:会)?在(?:某种|一定)程度上|(?:具体情况|实际情况)(?:还需|需要|需)?具体分析|(?:视|因)(?:具体|实际)?情况(?:而定|而异)|(?:还需|需要|需)?(?:根据|结合)(?:具体|实际)[^，。！？；]{0,15}(?:综合|具体|辩证|灵活)(?:判断|评估|考虑|分析|看待|处理)|不能一概而论|仅供参考[，,]请[^。！？；]{0,10}(?:判断|甄别)',
     '能指出哪种条件会改变结论或操作吗？保留证据的限度，删掉多余的保险话。'),
    ('MEDIUM', 'prebuttal', r'(?:当然[，,]\s*)?(?:这|这里|我|我们)?(?:也)?(?:并不意味着|并不是说|并非要否定|无意否定|不代表所有|并非否定)',
     '这是否回应了真实误读？若只是在预防反驳，直接写判断及其适用范围。'),
    ('MEDIUM', 'symmetry', r'(?:并?不是|并非)[^。！？；]{1,42}?[，,]\s*而是|不仅[^。！？；]{1,42}?[，,]\s*(?:而且|更是|更能|还)',
     '比较两边的信息；纠正真实误解时保留，先立伪误解再推翻或空泛拔高时直接写事实。'),
    ('MEDIUM', 'colon_reveal', r'(?:核心|关键|本质|真相|结论|原因|重点)(?:是|在于|如下)[：:]|一句话总结[：:]',
     '去掉宣告式提示语冒号后，直接陈述后面的观点通常更自然。'),
    ('MEDIUM', 'weasel_attr', r'(?:业内|业界|专家|学者|市场|大众)普遍认为|多项研究表明|相关研究表明|有学者指出|相关数据显示',
     '无出处的模糊权威归因。补出具体来源/数据，或改为作者自己的判断。'),
    ('MEDIUM', 'fake_profound', r'这才是(?:真正的)?关键|这正是[^，。！？；]{1,16}的意义|标志着[^，。！？；]{1,18}(?:关键一步|重要里程碑|新阶段)|答案(?:早已|就)藏在',
     '检查是否为段末强行拔高或假深刻金句；无新增信息时删去。'),
    ('MEDIUM', 'announcer_tone', r'(?:接下来|下面)[，,]?(?:我|我们)?(?:就|将|来|会){0,3}(?:为|给|带|手把手|详细|介绍|演示|讲解)|只需[^。！？；]{1,32}即可',
     '能否直接给出读者需要做的事或判断条件？'),
    ('HIGH', 'prompt_echo', r'(?:按照|根据|按)(?:您|你)的(?:写作|改写|润色|格式)?要求[，,]\s*(?:我|下面|以下|这里|这是)|作为一(?:个|名)\s*(?:AI|人工智能)(?:语言)?(?:模型|助手)',
     '面向读者的成稿通常无需复述写作指令。保留必要的署名或披露。'),
    ('STYLE', 'long_modifier', r'[^，。！？；、,:：]{12,48}的[^，。！？；、,:：]{1,24}的',
     '检查较长的连续前置修饰是否影响理解；地域列举、固定搭配和必要术语不必改。'),
    ('STYLE', 'false_range', r'从[^，。！？；]{1,12}到[^，。！？；]{1,12}[，,、]\s*从[^，。！？；]{1,12}到[^，。！？；]{1,12}',
     '核对前后范围是否确有递进或覆盖关系；若只是堆砌抽象概念，改写具体对象。'),
    ('STYLE', 'scenario_card', r'^\s*\*\*场景\s*[A-Z一二三四五六七八九十0-9]+[：:]',
     '若标题只起编号作用，可直接写任务名。'),
]
PATTERNS = [(level, key, re.compile(expr), tip) for level, key, expr, tip in RULES]
FENCE = re.compile(r'^\s*(`{3,}|~{3,})(.*)$')
INLINE = re.compile(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|\]\((?:[^()\n]|\([^()\n]*\))*\)|https?://[^\s<>，。]+')
MASKED_SPAN = '\uE000'
BOLD = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+\*\*[^*]{2,24}\*\*\s*[：:]')
HEAD = re.compile(r'^\s*#{1,6}\s')
LIST = re.compile(r'^\s*(?:[-*+]|\d+[.)、])\s+')
STARTER = re.compile(r'^(?:首先|其次|再次|最后|此外|另外|与此同时|进而|从而|换言之)[，,、\s]')
CONNECTOR = re.compile(r'(?:首先|其次|再次|最后|此外|另外|然而|因此|与此同时|进而|从而|换言之|总之|综上所述)(?=[，,、\s])')
CJK_OR_WORD = re.compile(r'[\u4e00-\u9fffA-Za-z0-9]')


def clean_lines(lines: list[str]):
    """Keep physical line numbers. None breaks a run; blank lines separate paragraphs."""
    start = 0
    if lines and lines[0].strip() == '---':
        for i, row in enumerate(lines[1:], 1):
            if row.strip() in ('---', '...'):
                if any(re.match(r'^[\w.-]+\s*:', item) for item in lines[1:i]):
                    start = i + 1
                break
    fence = ''
    for number, line in enumerate(lines[start:], start + 1):
        found = FENCE.match(line)
        if fence:
            if found and found[1][0] == fence[0] and len(found[1]) >= len(fence) and not found[2].strip():
                fence = ''
            yield number, None
        elif found:
            fence = found[1]
            yield number, None
        elif line.lstrip().startswith(('>', '|')) or re.fullmatch(r'\s*([-*_])\1{2,}\s*', line):
            yield number, None
        else:
            # Preserve physical offsets while marking excluded spans so a rule
            # cannot accidentally match across the masked code/link content.
            yield number, INLINE.sub(lambda match: MASKED_SPAN * len(match[0]), line)


def lead(text: str) -> str:
    text = text.lstrip('“"\'「『（(')
    if STARTER.match(text):
        return '顺序词' if text.startswith(('首先', '其次', '再次', '最后')) else '连接词'
    if text.startswith(('既要', '也要', '更要', '还要', '又要')):
        return '要字句'
    if text.startswith(('既能', '也能', '更能', '还能', '又能')):
        return '能字句'
    if text.startswith('从') and '到' in text:
        return '从…到…'
    if len(text) >= 4 and re.match(r'^[\u4e00-\u9fff]{2}', text):
        return text[:2]
    return ''


def audit_file(path: Path) -> tuple[list[Finding], dict[str, int | float]]:
    return audit_text(path.read_text(encoding='utf-8-sig'))


def audit_text(text: str) -> tuple[list[Finding], dict[str, int | float]]:
    lines = text.splitlines()
    results: list[Finding] = []
    prose = 0
    total_chars = 0
    connector_hits = 0
    sentence_lens: list[int] = []
    runs: dict[str, list[tuple[int, str]]] = {'clause': [], 'bold': [], 'jike': []}

    def add(level, category, number, matched, tip, pos: int | None = None):
        raw = lines[number - 1]
        idx = pos if pos is not None else raw.find(matched)
        left = max(0, idx - 25) if idx >= 0 else 0
        excerpt_source = INLINE.sub(lambda span: ' ' * len(span[0]), raw)
        results.append(Finding(level, category, number, matched,
                               excerpt_source[left:left + 100].strip(), tip))

    def push(key, number, token=''):
        run = runs[key]
        if run and run[-1][1] != token:
            first, label = run[0]
            if len(run) >= (4 if key == 'jike' else 3):
                category, tip = {
                    'bold': ('bold_lead_list', '若不是便于查找的标签，考虑直接写条目内容。'),
                    'jike': ('jike_overuse', '合并重复预告，保留必要的操作和结果。'),
                    'clause': ('parallelism', '若各项只是同义强调，留具体动作；步骤、条件和独立证据可以并列。'),
                }[key]
                if key == 'clause' and label in ('顺序词', '连接词'):
                    category = 'mechanical_enum' if label == '顺序词' else 'mechanical_transition'
                add('STYLE' if key == 'bold' else 'MEDIUM', category, first,
                    f'连续 {len(run)} 处「{label}」（L{first}–L{run[-1][0]}）', tip)
            run.clear()
        if token:
            run.append((number, token))

    for number, text in clean_lines(lines):
        if text is None or not text.strip() or HEAD.match(text):
            for key in runs:
                push(key, number)
            continue
        for level, category, pattern, tip in PATTERNS:
            for m in pattern.finditer(text):
                if MASKED_SPAN in m[0]:
                    continue
                if category == 'colon_reveal' and LIST.match(text):
                    prefix = LIST.sub('', text[:m.start()], count=1)
                    if not prefix.strip(' \t*_'):
                        continue
                add(level, category, number, m[0], tip, pos=m.start())
        push('bold', number, '加粗标签' if BOLD.match(text) else '')
        if not LIST.match(text):
            prose += 1
            total_chars += len(CJK_OR_WORD.findall(text))
            connector_hits += len(CONNECTOR.findall(text))
            for sentence in re.split(r'[。；！？;!?]+', text):
                cleaned = sentence.strip()
                if not cleaned:
                    continue
                slen = len(CJK_OR_WORD.findall(cleaned))
                if slen >= 2:
                    sentence_lens.append(slen)
                push('jike', number, '即可' if '即可' in cleaned else '')
                # An opening connective and its clause count once, not as two cues.
                if STARTER.match(cleaned):
                    push('clause', number, lead(cleaned))
                else:
                    for part in re.split('[，,]', cleaned):
                        push('clause', number, lead(part.strip()))
        else:
            push('clause', number)
            push('jike', number)
    for key in runs:
        push(key, len(lines) + 1)

    results.sort(key=lambda hit: hit.line)
    summary: dict[str, int | float] = {
        level: sum(hit.severity == level for hit in results) for level in ('HIGH', 'MEDIUM', 'STYLE')
    }
    summary['prose_lines'] = prose
    summary['total_chars'] = total_chars
    summary['sentence_count'] = len(sentence_lens)
    if sentence_lens:
        mean = sum(sentence_lens) / len(sentence_lens)
        var = sum((x - mean) ** 2 for x in sentence_lens) / len(sentence_lens)
        summary['avg_sentence_len'] = round(mean, 1)
        summary['sentence_len_cv'] = round(math.sqrt(var) / mean, 3) if mean else 0.0
    else:
        summary['avg_sentence_len'] = 0.0
        summary['sentence_len_cv'] = 0.0
    summary['connector_per_1k'] = round(connector_hits * 1000 / total_chars, 2) if total_chars else 0.0
    return results, summary


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description='定位中文稿件中值得复核的表达、重复句式与节奏画像。只读，不测 AI 率。')
    parser.add_argument('target', type=Path, help='UTF-8 Markdown 或纯文本文件；用 - 从标准输入读取')
    parser.add_argument('--json', action='store_true', dest='as_json', help='输出结构化的行号、原句、节奏画像与编辑建议')
    parser.add_argument('--strict', action='store_true', help='兼容原有自动化：有 HIGH 提示时返回 1')
    args = parser.parse_args()
    try:
        if str(args.target) == '-':
            findings, summary = audit_text(sys.stdin.buffer.read().decode('utf-8-sig'))
        else:
            findings, summary = audit_file(args.target)
    except (OSError, UnicodeError) as err:
        print(f'读取失败：{args.target}，请检查路径、权限和 UTF-8 编码。{err}', file=sys.stderr)
        return 2
    if args.as_json:
        print(json.dumps({'file': str(args.target), 'summary': summary,
                          'findings': [asdict(item) for item in findings]}, ensure_ascii=False, indent=2))
    else:
        print(f'{args.target}：{len(findings)} 条编辑提示。按原意取舍，不代表 AI 率。')
        if summary['sentence_count']:
            print(
                f"节奏画像（仅供参考）：正文 {summary['total_chars']} 字，"
                f"{summary['sentence_count']} 句，均长 {summary['avg_sentence_len']} 字，"
                f"句长变异系数 CV={summary['sentence_len_cv']}，"
                f"显性连接词 {summary['connector_per_1k']}/千字。"
            )
        for hit in findings:
            print(f'L{hit.line} [{hit.category}] {hit.match}：{hit.suggestion}\n  {hit.excerpt}')
    return int(args.strict and summary['HIGH'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
