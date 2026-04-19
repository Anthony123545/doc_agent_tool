"""修正Agent：根据评审意见修改文档清单"""

import json

from doc_agent.agents.base import BaseAgent
from doc_agent.models import Document, PipelineState
from doc_agent.prompts import revision as prompts
from doc_agent.prompts.schemas import REVISION_SCHEMA
from doc_agent.ui import ok


class RevisionAgent(BaseAgent):
    name = "修正Agent"
    role_description = "根据评审意见修改文档清单"

    def run(
        self, state: PipelineState, modifications: list[dict],
        stream: bool = False,
    ) -> PipelineState:
        if not modifications:
            return state

        # 格式化当前文档清单
        current_docs = []
        for doc in state.documents:
            current_docs.append({
                "\u6587\u6863\u540d\u79f0": doc.name,
                "\u7406\u7531": doc.reason,
                "\u4f18\u5148\u7ea7": doc.priority,
            })
        current_str = json.dumps(current_docs, ensure_ascii=False, indent=2)

        # 格式化修改指令
        mod_lines = []
        for m in modifications:
            op = m.get("\u64cd\u4f5c", m.get("action", ""))
            name = m.get("\u6587\u6863\u540d\u79f0", m.get("document", ""))
            detail = m.get("\u5185\u5bb9", m.get("content", ""))
            mod_lines.append(f"- {op}：{name}，{detail}")
        mod_str = "\n".join(mod_lines)

        user_msg = prompts.user_prompt(current_str, mod_str)
        llm_output = self.call_llm(
            state, prompts.SYSTEM, user_msg,
            format=REVISION_SCHEMA, stream=stream,
        )

        try:
            data = json.loads(llm_output)
        except (json.JSONDecodeError, TypeError):
            return state

        if not isinstance(data, list):
            return state

        new_docs = []
        for item in data:
            if not isinstance(item, dict):
                continue
            name = item.get("文档名称", "")
            if not name:
                continue
            new_docs.append(Document(
                name=name,
                reason=item.get("理由", ""),
                priority=max(1, min(3, item.get("优先级", 2))),
            ))

        if new_docs:
            # 保留原有的 citation 和 source（修正Agent不处理引用）
            old_by_name = {d.name: d for d in state.documents}
            for doc in new_docs:
                if doc.name in old_by_name:
                    old = old_by_name[doc.name]
                    doc.citation = old.citation
                    doc.source = old.source
            state.documents = new_docs
            ok(f"修正后 [bold]{len(new_docs)}[/] 份文档")

        return state
