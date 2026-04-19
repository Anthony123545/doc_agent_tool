"""引用Agent：为每份文档查找原文引用"""

import json

from doc_agent.agents.base import BaseAgent
from doc_agent.document.index import (
    build_sentence_index,
    find_citations,
    get_relevant_paragraphs,
    truncate_at_sentence,
)
from doc_agent.models import PipelineState
from doc_agent.prompts import citation as prompts
from doc_agent.prompts.schemas import CITATION_SCHEMA


class CitationAgent(BaseAgent):
    name = "引用Agent"
    role_description = "为每份文档查找质量文档中的原文引用"

    def run(self, state: PipelineState) -> PipelineState:
        """为所有文档查找引用"""
        return self.run_for_docs(state, state.documents)

    def run_for_docs(
        self, state: PipelineState, docs: list, on_progress=None,
    ) -> PipelineState:
        """为指定文档列表查找引用"""
        sentence_index = build_sentence_index(state.docs_content)

        for i, doc in enumerate(docs):
            success = self._llm_citation(state, doc)
            if not success:
                self._programmatic_citation(doc, sentence_index)
            if on_progress:
                on_progress(i + 1, len(docs), doc.name)

        return state

    def _llm_citation(self, state: PipelineState, doc) -> bool:
        """用 LLM 在预过滤段落中查找引用"""
        paragraphs = get_relevant_paragraphs(
            doc.name, state.docs_content, max_chars=2000
        )
        if not paragraphs:
            return False

        user_msg = prompts.user_prompt(
            doc_name=doc.name,
            relevant_paragraphs=paragraphs,
        )

        llm_output = self.call_llm(
            state, prompts.SYSTEM, user_msg,
            max_tokens=1024, format=CITATION_SCHEMA,
        )

        try:
            data = json.loads(llm_output)
        except (json.JSONDecodeError, TypeError):
            return False

        citation = data.get("原文引用", "")
        source = data.get("依据来源", "")

        if citation:
            doc.citation = truncate_at_sentence(citation, 100)
            doc.source = source
            return True

        return False

    def _programmatic_citation(self, doc, sentence_index) -> None:
        """程序化关键词匹配兜底"""
        citations = find_citations(doc.name, sentence_index)
        if not citations:
            return

        best = citations[0]
        doc.citation = truncate_at_sentence(best.line, 80)
        if best.section:
            doc.source = f"\u300a{best.filename}\u300b\u7b2c{best.section}\u8282"
        else:
            doc.source = f"\u300a{best.filename}\u300b"
