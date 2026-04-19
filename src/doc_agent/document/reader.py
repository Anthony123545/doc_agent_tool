"""用 officecli 读取 .docx 文档"""

import os
import re
import subprocess

from doc_agent.ui import console


def read_docx(filepath: str, max_lines: int = 200) -> str | None:
    """用 officecli 读取 .docx 文件，返回纯文本内容"""
    try:
        result = subprocess.run(
            ["officecli", "view", filepath, "text", "--max-lines", str(max_lines)],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None

    lines = []
    for line in result.stdout.split('\n'):
        if '] ' in line:
            text = line.split('] ', 1)[1].strip()
            if text and not text.startswith('[Table:') and not text.startswith('[sectPr'):
                lines.append(text)
        elif line.strip() and not line.startswith('['):
            lines.append(line.strip())
    return '\n'.join(lines)


def scan_docs(directory: str) -> dict[str, str]:
    """扫描目录下所有 .docx 文件，返回 {相对路径: 文本内容}"""
    docs = {}
    if not os.path.isdir(directory):
        return docs

    docx_files = []
    for root, _dirs, files in os.walk(directory):
        for f in files:
            if f.endswith('.docx'):
                docx_files.append(os.path.join(root, f))
    docx_files.sort()

    for filepath in docx_files:
        filename = os.path.relpath(filepath, directory)
        console.print(f"  [dim]读取:[/] {filename}")
        content = read_docx(filepath)
        if content:
            docs[filename] = content

    return docs


def load_history_doc_names(directory: str) -> list[str]:
    """扫描历史项目文档目录，提取通用文档类型名"""
    if not os.path.isdir(directory):
        return []

    names = []
    for f in sorted(os.listdir(directory)):
        if not f.endswith(('.docx', '.doc')):
            continue
        name = os.path.splitext(f)[0]
        name = re.sub(r'^\d+-', '', name)
        for prefix in [
            "基于FPGA的安全图形显示装置",
            "一体化显控终端", "FPGA机箱", "FPGA安全图形显示装置",
            "MJ发002-1",
        ]:
            name = name.replace(prefix, "").strip()
        name = re.sub(r'[Vv]\d+\.\d+$', '', name).strip()
        name = re.sub(r'（[^）]*）$', '', name).strip()
        if name:
            names.append(name)

    return list(dict.fromkeys(names))  # 去重保序
