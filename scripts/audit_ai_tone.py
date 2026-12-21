#!/usr/bin/env python3
"""Local editorial cues & rhythm profile for UTF-8 Chinese Markdown/text. No authorship scoring."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path


@dataclass
class Finding:
    severity: str
    category: str
    line: int
    match: str
    excerpt: str
    suggestion: str


MASKED_SPAN = '\uE000'
# A single limit can carry the most useful information in a paragraph. Only
# flag a combination, a repeated ending, or a specific rhetorical formulation.
SENTENCE_CHAR = rf'[^。！？；;!?{MASKED_SPAN}]'
CLAUSE_CHAR = rf'[^，,。！？；;!?{MASKED_SPAN}]'
SCOPE_OBJECT = rf'(?:把|将){CLAUSE_CHAR}{{1,32}}?'
SCOPE_VERB = r'(?:归结[为于]|归因于|归咎于|理解为|解释为|等同于|视为|看作)'
SIMPLIFY = r'(?:简单|单纯|一概|笼统)地?'
LIMIT = (
    r'(?:不等于|不代表|不意味着|(?:不能|无法|不足以)(?:据此|由此|因此|直接)?'
    rf'(?:证明|说明|代表|推断|推及|断言|判断|认定|认为|排除|得出|(?:{SCOPE_OBJECT})?{SCOPE_VERB}))'
)
# INLINE masks a Markdown link starting at "](". A numeric link label at
# the very end counts as a citation, but masked text never joins clauses.
CITE_NUMBERS = r'\d+(?:\s*[-–—,，、]\s*\d+)*'
CITATION = rf'(?:\[\^?{CITE_NUMBERS}(?:\]|{MASKED_SPAN}{{3,}})|［{CITE_NUMBERS}］)'
END_MARKS = r'[。！？；;!?”’」』）)*]{0,6}'
LIMIT_END = re.compile(
    rf'{LIMIT}{CLAUSE_CHAR}{{0,60}}{END_MARKS}(?:\s*{CITATION}{END_MARKS})*\s*$'
)
# Look for standalone phrases. Leave the punctuation and Markdown outside the match.
OPENING = r'(?:^|(?<=[\s，,。！？；;!?*]))'
PHRASE_END = r'(?=(?:\*\*)?(?:[，,。！；;!：:]|$))'


# HIGH only controls the opt-in legacy --strict exit code, never authorship.
RULES = [
    ('HIGH', 'buzzword', r'全方位赋能|强有力支撑|保驾护航|迈上新台阶|开启新篇章|大幅跃升',
     '写清实际变化。没有依据的评价可以删掉。'),
    ('MEDIUM', 'buzzword', r'(?<!全方位)赋能|抓手|(?:形成|业务|生态)闭环|多维度|无缝衔接|全面提升|底层逻辑',
     '专业术语可以保留。若只是笼统的评价，写清谁做了什么。'),
    ('STYLE', 'buzzword',
     rf'(?:(?:打下|奠定)了?坚实的?基础|注入了?新的?动能|提供了?有力的?支撑){PHRASE_END}',
     '这项工作具体带来了什么变化？只有计划或交付记录时，别把预期写成成效。'),
    ('MEDIUM', 'filler', r'值得注意的是|不可否认|毋庸置疑|显而易见|众所周知|总而言之|综上所述|展望未来|随着[^，。！？；]{1,24}(?:飞速|迅猛|蓬勃)发展',
     '删掉引导语后，是否仍能看懂后面的判断？'),
    ('STYLE', 'filler',
     rf'{OPENING}(?:需要(?:注意|明确|指出|说明|强调)|值得一提|我们?(?:在这里)?想要?强调)的是(?=(?:\*\*)?[，,：:])',
     '试着直接读后半句。若是操作警告，保留风险和条件，放在操作之前。'),
    ('STYLE', 'stock_praise',
     rf'{OPENING}(?:(?:[你您](?:这个问题)?|这个问题)问得(?:很|非常|特别)(?:好|到位|关键)'
     r'|[你您](?:说得(?:完全正确|非常对|太对了)|这个判断(?:很|非常)专业|抓住了问题的(?:核心|本质)))'
     rf'{PHRASE_END}',
     '对方需要评价还是答案？若要给反馈，说清哪一点值得肯定。'),
    ('STYLE', 'reader_assumption',
     rf'{OPENING}[你您](?:一定|肯定)也?(?:有过?|遇到过?)这样的(?:困惑|疑问|问题){PHRASE_END}',
     '读者提过这个困惑吗？若只是猜测，可以从具体问题或现象写起。'),
    ('MEDIUM', 'hedging', r'在(?:某种|一定)程度上(?:或许|可能|也许)?|(?:可能|也许|或许)(?:会)?在(?:某种|一定)程度上|(?:具体情况|实际情况)(?:还需|需要|需)?具体分析|(?:视|因)(?:具体|实际)?情况(?:而定|而异)|(?:还需|需要|需)?(?:根据|结合)(?:具体|实际)[^，。！？；]{0,15}(?:综合|具体|辩证|灵活)(?:判断|评估|考虑|分析|看待|处理)|不能一概而论|仅供参考[，,]请[^。！？；]{0,10}(?:判断|甄别)',
     '哪种条件会改变结论或操作？写明这个条件，保留与证据相符的把握程度。'),
    ('STYLE', 'hedging', rf'{OPENING}当然[，,]?\s*也?不能排除其他因素(?:的影响)?(?=[。！；;!]|$)',
     '还有哪些因素会影响判断？有依据就写具体，原因未明时保留不确定性。'),
    ('MEDIUM', 'prebuttal', r'(?:当然[，,]\s*)?(?:这|这里|我|我们)?(?:也)?(?:并不意味着|并不是说|并非要否定|无意否定|并非否定)',
     '这是否回应了真实误读？若只是在预防反驳，直接写判断及其适用范围。'),
    ('STYLE', 'defensive_scope',
     rf'(?:不能|不宜|不应)(?:(?:{SCOPE_OBJECT}{SIMPLIFY}|{SIMPLIFY}(?:{SCOPE_OBJECT})?){SCOPE_VERB}'
     rf'|{SCOPE_OBJECT}(?:归结[为于]|归因于)(?:单一|唯一|同一)(?:原因|因素))',
     '前文在讨论这个解释吗？若只交代现象，可停在事实处。保留有依据且影响理解的限定。'),
    ('STYLE', 'caveat_chain', rf'{LIMIT}{SENTENCE_CHAR}{{1,48}}?{LIMIT}',
     '这些否定分别约束哪个判断？直接交代证据能说明什么，保留必要的区别和限制。'),
    ('STYLE', 'generic_balance',
     r'(?:另一方面[，,]?[也还]?(?:应当|应|要|需要)(?:看到|正视)(?:其|它的|存在的)?(?:不足|局限|问题)'
     r'|(?:仍需|还需|需要|值得|应当|要)(?:理性|辩证)地?看待)(?=[。！？；;!?]|$)',
     '前后是否有具体得失？保留反例和不利结果，无信息的两面话可以删去。'),
    ('MEDIUM', 'symmetry',
     rf'(?:并?不是|并非){SENTENCE_CHAR}{{1,42}}?(?:[，,]\s*)?(?<!反)而是'
     rf'|不仅{SENTENCE_CHAR}{{1,42}}?[，,]\s*(?:而且|更是|更能|还)',
     '这组对比能纠正什么误解，或补充哪项事实？若两边都没有说清，回到原稿找依据。'),
    ('MEDIUM', 'colon_reveal', r'(?:核心|关键|本质|真相|结论|原因|重点)(?:是|在于|如下)[：:]|一句话总结[：:]',
     '试着直接说后半句。若前面是方便查找的标签，就保留。'),
    ('MEDIUM', 'weasel_attr', r'(?:业内|业界|专家|学者|市场|大众)普遍认为|多项研究表明|相关研究表明|有学者指出|相关数据显示',
     '检查是否有具体来源或数据。缺出处就标出，别替作者认领这项判断。'),
    ('MEDIUM', 'fake_profound', r'这才是(?:真正的)?关键|这正是[^，。！？；]{1,16}的意义|标志着[^，。！？；]{1,18}(?:关键一步|重要里程碑|新阶段)|答案(?:早已|就)藏在',
     '这句评价有前文的事实支持吗？若只是重复夸赞，可以删去。'),
    ('MEDIUM', 'announcer_tone', r'(?:接下来|下面)[，,]?(?:我|我们)?(?:就|将|来|会){0,3}(?:为|给|带|手把手|详细|介绍|演示|讲解)|只需[^。！？；]{1,32}即可',
     '能否直接给出读者需要做的事或判断条件？'),
    ('HIGH', 'prompt_echo', r'(?:按照|根据|按)(?:您|你)的(?:写作|改写|润色|格式)?要求[，,]\s*(?:我|下面|以下|这里|这是)|作为一(?:个|名)\s*(?:AI|人工智能)(?:语言)?(?:模型|助手)',
     '面向读者的成稿通常无需复述写作指令。保留必要的署名或披露。'),
    ('STYLE', 'long_modifier', r'[^，。！？；、,:：]{12,48}的[^，。！？；、,:：]{1,24}的',
     '能一眼看出是谁在做什么吗？读起来费力再拆句，保留必要的术语和限定。'),
    ('STYLE', 'false_range', r'从[^，。！？；]{1,12}到[^，。！？；]{1,12}[，,、]\s*从[^，。！？；]{1,12}到[^，。！？；]{1,12}',
     '这几项有先后顺序或明确范围吗？若只是在换词重复，保留最具体的一项。'),
    ('STYLE', 'scenario_card', r'^\s*\*\*场景\s*[A-Z一二三四五六七八九十0-9]+[：:]',
     '若标题只起编号作用，可直接写任务名。'),
]
PATTERNS = [(level, key, re.compile(expr), tip) for level, key, expr, tip in RULES]
FENCE = re.compile(r'^\s*(`{3,}|~{3,})(.*)$')
INLINE = re.compile(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|\]\((?:[^()\n]|\([^()\n]*\))*\)|https?://[^\s<>，。]+')
BOLD = re.compile(r'^\s*(?:[-*+]|\d+[.)、])\s+\*\*[^*]{2,24}(?:\*\*\s*[：:]|[：:]\*\*)')
HEAD = re.compile(r'^\s*#{1,6}\s')
LIST = re.compile(r'^\s*(?:[-*+]|\d+[.)、])\s+')
STARTER = re.compile(r'^(?:首先|其次|再次|最后|此外|另外|与此同时|进而|从而|换言之)[，,、\s]')
CONNECTOR = re.compile(r'(?:首先|其次|再次|最后|此外|另外|然而|因此|与此同时|进而|从而|换言之|总之|综上所述)(?=[，,、\s])')
CJK_OR_WORD = re.compile(r'[\u4e00-\u9fffA-Za-z0-9]')
SHORT_CLAUSE = re.compile(r'[\u4e00-\u9fff]{6,18}')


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


def shared_middle(group: list[str]) -> str:
    """Compare three short clauses. Leave matching leads to the existing check."""
    if not all(SHORT_CLAUSE.fullmatch(s) for s in group):
        return ''
    if len({lead(s) for s in group}) == 1 or len({s[-2:] for s in group}) == 1:
        return ''
    a, b, c = sorted(group, key=len)
    if len(c) > 2 * len(a):
        return ''
    # Find the longest shared span before checking its position. Trimming
    # first could make a repeated prefix or suffix look like an interior word.
    for size in range(len(a), 1, -1):
        for start in range(len(a) - size + 1):
            piece = a[start:start + size]
            if piece not in b or piece not in c:
                continue
            if not all(piece in s[2:-2] for s in group):
                return ''
            # Check for numbered steps or time conditions before the shared
            # action, without rejecting the same characters in its object.
            timing = ('前', '后', '时')
            if piece.startswith(timing) or all(
                    s.startswith('第') or s.partition(piece)[0].endswith(timing) for s in group):
                return ''
            return piece
    return ''


def repeated_middles(parts: list[str]):
    """Yield one location per run, including runs longer than three clauses."""
    if len(parts) < 3:
        return
    clauses = [part.strip().strip('“”「」『』"') for part in parts]
    i = offset = 0
    while i + 2 < len(clauses):
        shared = shared_middle(clauses[i:i + 3])
        end = i + 1
        if shared:
            end = i + 3
            while (end < len(clauses) and SHORT_CLAUSE.fullmatch(clauses[end])
                   and shared in clauses[end][2:-2]):
                end += 1
            # A longer run can also contain a shorter, already flagged run
            # of three identical openings. Keep the existing cue in that case.
            leads = [lead(s) for s in clauses[i:end]]
            if not any(x == y == z for x, y, z in zip(leads, leads[1:], leads[2:])):
                yield offset, end - i, shared
        offset += sum(len(s) + 1 for s in parts[i:end])
        i = end


def audit_file(path: Path) -> tuple[list[Finding], dict[str, int | float]]:
    return audit_text(path.read_text(encoding='utf-8-sig'))


def audit_text(text: str) -> tuple[list[Finding], dict[str, int | float]]:
    lines = text.splitlines()
    results: list[Finding] = []
    prose = 0
    total_chars = 0
    connector_hits = 0
    sentence_lens: list[int] = []
    runs: dict[str, list[tuple[int, str, int]]] = {'clause': [], 'bold': [], 'jike': []}
    last_prose_line: tuple[int, str] | None = None
    limited_ends: list[tuple[int, int]] = []

    @lru_cache(maxsize=1)
    def excerpt_line(number: int) -> str:
        # Redact only once even when a long paragraph has many findings.
        return INLINE.sub(lambda span: ' ' * len(span[0]), lines[number - 1])

    def add(level, category, number, matched, tip, pos: int | None = None):
        left = max(0, pos - 25) if pos is not None else 0
        results.append(Finding(level, category, number, matched,
                               excerpt_line(number)[left:left + 100].strip(), tip))

    def push(key, number, token='', pos=0):
        run = runs[key]
        if run and run[-1][1] != token:
            first, label, start = run[0]
            if len(run) >= (4 if key == 'jike' else 3):
                category, tip = {
                    'bold': ('bold_lead_list', '若不是便于查找的标签，考虑直接写条目内容。'),
                    'jike': ('jike_overuse', '合并重复预告，保留必要的操作和结果。'),
                    'clause': ('parallelism', '意思相同的几项可以合并。步骤、条件和独立证据可以并列。'),
                }[key]
                if key == 'clause' and label in ('顺序词', '连接词'):
                    category = 'mechanical_enum' if label == '顺序词' else 'mechanical_transition'
                add('STYLE' if key == 'bold' else 'MEDIUM', category, first,
                    f'连续 {len(run)} 处「{label}」（L{first}–L{run[-1][0]}）', tip, start)
            run.clear()
        if token:
            run.append((number, token, pos))

    def finish_paragraph(*, reset: bool):
        """Blank lines separate paragraphs. A structural break ends the whole run."""
        nonlocal last_prose_line
        if last_prose_line is not None:
            n, line = last_prose_line
            marker = LIMIT_END.search(line)
            if marker:
                limited_ends.append((n, marker.start()))
            else:
                reset = True
            last_prose_line = None
        if reset:
            if len(limited_ends) >= 3:
                first, pos = limited_ends[0]
                add('STYLE', 'repeated_caveat', first,
                    f'连续 {len(limited_ends)} 段以否定式限定收尾（L{first}–L{limited_ends[-1][0]}）',
                    '连读段尾，合并重复的限制。涉及不同证据或会影响单独阅读的条件须保留。', pos)
            limited_ends.clear()

    for number, text in clean_lines(lines):
        structural_break = text is None or HEAD.match(text) is not None
        if structural_break or not text.strip():
            finish_paragraph(reset=structural_break)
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
            last_prose_line = (number, text)
            prose += 1
            total_chars += len(CJK_OR_WORD.findall(text))
            connector_hits += len(CONNECTOR.findall(text))
            for sentence in re.finditer(r'[^。；！？;!?]+', text):
                cleaned = sentence[0].strip()
                if not cleaned:
                    continue
                slen = len(CJK_OR_WORD.findall(cleaned))
                if slen >= 2:
                    sentence_lens.append(slen)
                pos = sentence.start()
                jike = sentence[0].find('即可')
                push('jike', number, '即可' if jike >= 0 else '', pos + jike)
                # An opening connective and its clause count once, not as two cues.
                parts = re.split('[，,]', sentence[0])
                if STARTER.match(cleaned):
                    push('clause', number, lead(cleaned), pos)
                else:
                    for part in parts:
                        push('clause', number, lead(part.strip()), pos)
                        pos += len(part) + 1
                for offset, count, shared in repeated_middles(parts):
                    add('STYLE', 'repeated_middle', number,
                        f'连续 {count} 个分句中都有「{shared}」',
                        '各句分别补充了什么？意思相同可以合并，分工、条件或步骤不同就保留。',
                        sentence.start() + offset)
        else:
            finish_paragraph(reset=True)
            push('clause', number)
            push('jike', number)
    finish_paragraph(reset=True)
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
    parser = argparse.ArgumentParser(description='在中文稿件中定位重复表达，统计句长和连接词。只读原稿。')
    parser.add_argument('target', type=Path, help='UTF-8 Markdown 或纯文本文件，用 - 从标准输入读取')
    parser.add_argument('--json', action='store_true', dest='as_json', help='以 JSON 输出统计、行号、摘录与编辑建议')
    parser.add_argument('--strict', action='store_true', help='有 HIGH 提示时返回 1')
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
        print(f'{args.target} 共找到 {len(findings)} 处可复核的表达。')
        if summary['sentence_count']:
            print(
                f"正文 {summary['total_chars']} 字，"
                f"{summary['sentence_count']} 句，均长 {summary['avg_sentence_len']} 字，"
                f"句长变异系数 CV={summary['sentence_len_cv']}，"
                f"显性连接词 {summary['connector_per_1k']}/千字。"
            )
        for hit in findings:
            print(f'L{hit.line} [{hit.category}] {hit.match}：{hit.suggestion}\n  {hit.excerpt}')
    return int(args.strict and summary['HIGH'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
