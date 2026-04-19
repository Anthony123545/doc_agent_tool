"""主持人Agent：合并提案 + 汇总评审意见"""

import json

from doc_agent.agents.base import BaseAgent
from doc_agent.agents.reviewer import format_documents
from doc_agent.models import Document, PipelineState
from doc_agent.prompts import moderator as prompts
from doc_agent.prompts.schemas import MERGE_SCHEMA, MODERATOR_SCHEMA


class ModeratorAgent(BaseAgent):
    name = "主持人"
    role_description = "合并提案、汇总评审意见"

    def merge_proposals(
        self,
        state: PipelineState,
        qe_raw: str,
        pm_raw: str,
        ca_raw: str,
        stream: bool = False,
    ) -> list[Document]:
        """将三位专家的提案合并为一份去重清单"""
        user_msg = prompts.merge_user_prompt(
            qe_proposal=qe_raw[:3000],
            pm_proposal=pm_raw[:3000],
            ca_proposal=ca_raw[:3000],
            project_description=state.project_description,
        )

        llm_output = self.call_llm(
            state, prompts.MERGE_SYSTEM, user_msg,
            format=MERGE_SCHEMA, stream=stream,
        )

        try:
            data = json.loads(llm_output)
        except (json.JSONDecodeError, TypeError):
            return []

        documents = []
        seen = set()
        for item in data:
            if not isinstance(item, dict):
                continue
            name = item.get("文档名称", "")
            if not name or name in seen:
                continue
            seen.add(name)
            documents.append(Document(
                name=name,
                reason=item.get("理由", ""),
                source=item.get("依据", ""),
                priority=max(1, min(3, item.get("优先级", 2))),
            ))

        return documents

    def summarize(
        self,
        state: PipelineState,
        qe_raw: str,
        pm_raw: str,
        ca_raw: str,
        stream: bool = False,
    ) -> dict:
        """汇总三位评审意见，返回 {decision, summary, modifications}"""
        doc_summary = format_documents(state.documents)
        user_msg = prompts.user_prompt(
            project_description=state.project_description,
            documents_summary=doc_summary,
            quality_engineer_review=qe_raw[:1500],
            project_manager_review=pm_raw[:1500],
            compliance_auditor_review=ca_raw[:1500],
        )

        llm_output = self.call_llm(
            state, prompts.SYSTEM, user_msg,
            format=MODERATOR_SCHEMA, stream=stream,
        )

        try:
            data = json.loads(llm_output)
        except (json.JSONDecodeError, TypeError):
            return {
                "decision": "\u901a\u8fc7",
                "summary": llm_output[:500],
                "modifications": [],
            }

        return {
            "decision": data.get("decision", "\u901a\u8fc7"),
            "summary": data.get("summary", ""),
            "modifications": data.get("modifications", []),
        }
