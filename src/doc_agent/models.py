"""数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Document:
    """一份需要编制的项目文档"""
    name: str
    reason: str = ""
    citation: str = ""       # 原文引用
    source: str = ""         # 依据来源（《文件名》第X节）
    priority: int = 2        # 1=优先 2=中期 3=后期


@dataclass
class ReviewComment:
    """一条评审意见"""
    reviewer: str            # 评审角色名
    doc_name: str = ""       # 针对哪份文档（空=总体意见）
    opinion: str = ""        # 同意/建议修改/建议删除/建议新增
    comment: str = ""        # 具体意见
    suggestion: str = ""     # 修改建议


@dataclass
class DebateRound:
    """一轮辩论记录"""
    round_number: int
    comments: list[ReviewComment] = field(default_factory=list)
    moderator_summary: str = ""
    decision: str = ""       # "通过" 或 "需要修改"
    changes_made: list[str] = field(default_factory=list)


@dataclass
class AgentLog:
    """一次LLM调用记录"""
    agent_name: str
    system_prompt: str
    user_message: str
    response: str
    tokens_prompt: int = 0
    tokens_completion: int = 0


@dataclass
class PipelineState:
    """Pipeline 全局状态"""
    project_description: str = ""
    docs_content: dict[str, str] = field(default_factory=dict)
    history_doc_names: list[str] = field(default_factory=list)
    documents: list[Document] = field(default_factory=list)
    debate_rounds: list[DebateRound] = field(default_factory=list)
    agent_log: list[AgentLog] = field(default_factory=list)
    start_time: str = ""
    end_time: str = ""
