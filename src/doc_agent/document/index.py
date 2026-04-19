"""质量文档语句索引与引用查找"""

import re
from dataclasses import dataclass


@dataclass
class IndexEntry:
    """一条索引记录"""
    filename: str       # 简化后的文件名
    section: str        # 章节号（如 "4.1.2"）
    line: str           # 原文语句
    is_template: bool   # 是否来自模板


# 每种文档类型对应的搜索关键词
DOC_KEYWORDS: dict[str, list[str]] = {
    "质量计划": ["质量计划", "应编制.*质量计划"],
    "设计输入清单": ["设计输入", "设计和开发输入"],
    "风险分析": ["风险分析", "风险评估"],
    "风险管理": ["风险管理", "风险.*措施"],
    "设计和开发计划": ["设计和开发计划", "设计开发计划", "设计.*策划"],
    "设计开发任务书": ["任务书", "设计任务"],
    "设计评审": ["设计评审", "设计和开发评审"],
    "研制方案": ["研制方案", "研制.*方案"],
    "技术要求": ["技术要求", "技术规格", "技术条件"],
    "电磁兼容": ["电磁兼容", "EMC"],
    "环境试验": ["环境试验", "环境适应性"],
    "出所交验": ["出所交验", "出所检验", "最终检验", "放行"],
    "入所检验": ["入所检验", "入所复验", "采购.*复验", "采购.*检验"],
}

_WORD_TAGS = ["HYPERLINK", "PAGEREF", "sectPr", "TOC ", "_Toc"]


def _resolve_keywords(doc_name: str) -> list[str]:
    """根据文档名称匹配搜索关键词"""
    for key, kws in DOC_KEYWORDS.items():
        if key in doc_name:
            return kws
    return [doc_name]


def build_sentence_index(docs_content: dict[str, str]) -> list[IndexEntry]:
    """为质量文档建立带章节号的语句索引"""
    index: list[IndexEntry] = []
    for filename, content in docs_content.items():
        short_name = re.sub(r'^【公开】', '', filename)
        short_name = re.sub(r'\.docx$', '', short_name)
        is_template = "模板" in filename
        current_section = ""

        for line in content.split('\n'):
            line = line.strip()
            if not line or len(line) < 8:
                continue
            if any(tag in line for tag in _WORD_TAGS):
                continue

            section_match = re.match(r'^([\d]+(?:\.[\d]+)*)\s+(.+)', line)
            if section_match:
                current_section = section_match.group(1)
            elif line in ("目的", "范围", "职责分工", "工作程序及要求"):
                current_section = ""

            index.append(IndexEntry(
                filename=short_name,
                section=current_section,
                line=line,
                is_template=is_template,
            ))

    return index


def find_citations(
    doc_name: str,
    sentence_index: list[IndexEntry],
    top_n: int = 3,
) -> list[IndexEntry]:
    """为指定文档名称查找最相关的原文引用"""
    combined = re.compile("|".join(_resolve_keywords(doc_name)))
    scored: list[tuple[int, IndexEntry]] = []

    for entry in sentence_index:
        if not combined.search(entry.line):
            continue
        score = 0
        if any(w in entry.line for w in ["应编制", "需编制", "应提交"]):
            score += 20
        if "按" in entry.line and "《" in entry.line:
            score += 10
        if len(entry.line) > 20:
            score += 3
        if entry.is_template:
            score -= 3
        if "编写提示" in entry.line:
            score -= 8
        scored.append((score, entry))

    scored.sort(key=lambda x: -x[0])
    return [entry for _, entry in scored[:top_n]]


def truncate_at_sentence(text: str, max_len: int = 80) -> str:
    """在自然断点处截断文本"""
    if len(text) <= max_len:
        return text
    for sep in ["。", "；", "，", "、"]:
        pos = text.rfind(sep, 0, max_len)
        if pos > max_len // 2:
            return text[:pos + 1]
    return text[:max_len] + "..."


def get_relevant_paragraphs(
    doc_name: str,
    docs_content: dict[str, str],
    max_chars: int = 2000,
) -> str:
    """为指定文档类型从质量文档中提取最相关的段落（用于 CitationAgent LLM 调用）"""
    combined = re.compile("|".join(_resolve_keywords(doc_name)))
    paragraphs: list[tuple[str, str]] = []  # (文件名, 段落)

    for filename, content in docs_content.items():
        short_name = re.sub(r'^【公开】', '', filename)
        short_name = re.sub(r'\.docx$', '', short_name)
        for line in content.split('\n'):
            line = line.strip()
            if len(line) < 10:
                continue
            if combined.search(line):
                paragraphs.append((short_name, line))

    # 按长度排序（更长的段落通常信息更丰富）
    paragraphs.sort(key=lambda x: -len(x[1]))

    result_parts = []
    total = 0
    for fname, para in paragraphs:
        entry = f"[{fname}] {para}"
        if total + len(entry) > max_chars:
            break
        result_parts.append(entry)
        total += len(entry)

    return "\n".join(result_parts)
