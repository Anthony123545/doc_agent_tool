"""LLM 输出的 JSON 解析工具"""

import json


def parse_json(text: str):
    """解析 JSON 文本，返回解析后的对象或 None"""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
