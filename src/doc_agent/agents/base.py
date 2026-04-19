"""Agent 基类"""

from __future__ import annotations

from doc_agent.llm.client import get_client
from doc_agent.models import PipelineState


class BaseAgent:
    """所有 Agent 的基类"""

    name: str = "BaseAgent"
    role_description: str = ""

    def run(self, state: PipelineState) -> PipelineState:
        raise NotImplementedError

    def call_llm(
        self,
        state: PipelineState,
        system_prompt: str,
        user_message: str,
        **kwargs,
    ) -> str:
        """调用 LLM 并自动记录日志"""
        client = get_client()
        content, log = client.chat(
            system_prompt=system_prompt,
            user_message=user_message,
            agent_name=self.name,
            **kwargs,
        )
        state.agent_log.append(log)
        return content
