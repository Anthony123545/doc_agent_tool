"""评审Agent：参数化的评审角色（提案 + 评审两种模式）"""

import json

from doc_agent.agents.base import BaseAgent
from doc_agent.models import Document, PipelineState, ReviewComment
from doc_agent.prompts import reviewer as prompts
from doc_agent.prompts.schemas import PROPOSAL_SCHEMA, REVIEW_SCHEMA


def format_documents(documents: list[Document]) -> str:
    """将文档列表格式化为评审用摘要"""
    lines = []
    priority_labels = {1: "优先", 2: "中期", 3: "后期"}
    for i, doc in enumerate(documents, 1):
        p = priority_labels.get(doc.priority, str(doc.priority))
        lines.append(f"[{i}] {doc.name}（优先级：{p}）")
        if doc.reason:
            lines.append(f"    理由: {doc.reason}")
        if doc.citation:
            lines.append(f'    原文: \u201c{doc.citation}\u201d')
        if doc.source:
            lines.append(f"    依据: {doc.source}")
    return "\n".join(lines)


def _parse_review(llm_output: str, reviewer_name: str) -> list[ReviewComment]:
    """解析评审意见"""
    try:
        data = json.loads(llm_output)
    except (json.JSONDecodeError, TypeError):
        return [ReviewComment(
            reviewer=reviewer_name,
            comment=llm_output[:500],
        )]

    if not isinstance(data, list):
        return [ReviewComment(
            reviewer=reviewer_name,
            comment=llm_output[:500],
        )]

    comments = []
    for item in data:
        if not isinstance(item, dict):
            continue
        comments.append(ReviewComment(
            reviewer=reviewer_name,
            doc_name=item.get("文档名称", ""),
            opinion=item.get("意见", ""),
            comment=item.get("原因", ""),
            suggestion=str(item.get("建议优先级", "")),
        ))

    return comments


class ReviewerAgent(BaseAgent):
    """参数化评审Agent，通过 prompt 区分角色"""

    def __init__(
        self,
        name: str,
        role_description: str,
        system_prompt: str,
        propose_prompt: str = "",
    ):
        self.name = name
        self.role_description = role_description
        self.system_prompt = system_prompt
        self.propose_prompt = propose_prompt

    def propose(
        self,
        state: PipelineState,
        docs_text: str,
        history_names: str = "",
        stream: bool = False,
    ) -> str:
        """独立提出文档清单，返回 raw JSON 字符串"""
        user_msg = prompts.propose_user_prompt(
            docs_text, state.project_description, history_names,
        )
        return self.call_llm(
            state, self.propose_prompt, user_msg,
            format=PROPOSAL_SCHEMA, stream=stream,
        )

    def review(
        self, state: PipelineState, stream: bool = False,
    ) -> tuple[list[ReviewComment], str]:
        """评审当前文档清单"""
        doc_summary = format_documents(state.documents)
        user_msg = prompts.review_user_prompt(
            state.project_description, doc_summary,
        )
        llm_output = self.call_llm(
            state, self.system_prompt, user_msg,
            format=REVIEW_SCHEMA, stream=stream,
        )
        comments = _parse_review(llm_output, self.name)
        return comments, llm_output
