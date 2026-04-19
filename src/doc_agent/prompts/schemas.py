"""各 Agent 的 JSON Schema 定义，用于 Ollama format 参数约束解码"""

# 提案Agent：输出文档清单数组
PROPOSAL_SCHEMA: dict = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "文档名称": {"type": "string"},
            "理由": {"type": "string"},
            "依据": {"type": "string"},
            "优先级": {"type": "integer"},
        },
        "required": ["文档名称", "理由", "依据", "优先级"],
    },
}

# 主持人合并提案：输出合并后的文档清单（与 PROPOSAL_SCHEMA 相同结构）
MERGE_SCHEMA: dict = PROPOSAL_SCHEMA

# 引用Agent：输出单条引用
CITATION_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "原文引用": {"type": "string"},
        "依据来源": {"type": "string"},
    },
    "required": ["原文引用", "依据来源"],
}

# 评审Agent（三角色通用）：输出评审意见数组
REVIEW_SCHEMA: dict = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "文档名称": {"type": "string"},
            "意见": {"type": "string", "enum": ["同意", "建议修改", "建议删除", "建议新增"]},
            "原因": {"type": "string"},
            "建议优先级": {"type": "integer"},
        },
        "required": ["文档名称", "意见", "原因"],
    },
}

# 主持人Agent：输出决定 + 修改指令
MODERATOR_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["通过", "需要修改"]},
        "summary": {"type": "string"},
        "modifications": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "操作": {"type": "string", "enum": ["新增", "删除", "修改"]},
                    "文档名称": {"type": "string"},
                    "内容": {"type": "string"},
                },
                "required": ["操作", "文档名称", "内容"],
            },
        },
    },
    "required": ["decision", "summary", "modifications"],
}

# 修正Agent：输出修正后的文档清单
REVISION_SCHEMA: dict = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "文档名称": {"type": "string"},
            "理由": {"type": "string"},
            "优先级": {"type": "integer"},
        },
        "required": ["文档名称", "理由", "优先级"],
    },
}
