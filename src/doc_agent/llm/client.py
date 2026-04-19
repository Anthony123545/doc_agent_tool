"""Ollama LLM 客户端"""

import json

import requests

from doc_agent import config
from doc_agent.models import AgentLog
from doc_agent.ui import agent_label, console


class LLMClient:
    """Ollama API 客户端"""

    def __init__(self, url: str | None = None, model: str | None = None):
        self.url = url or config.OLLAMA_URL
        self.model = model or config.MODEL

    def chat(
        self,
        system_prompt: str,
        user_message: str,
        agent_name: str = "",
        temperature: float | None = None,
        max_tokens: int | None = None,
        format: dict | None = None,
        stream: bool = False,
    ) -> tuple[str, AgentLog]:
        """调用 LLM，返回 (响应文本, 调用日志)

        Args:
            format: JSON Schema dict，传入时 Ollama 将使用约束解码保证输出符合 schema。
            stream: 是否流式输出到终端。
        """
        log = AgentLog(
            agent_name=agent_name,
            system_prompt=system_prompt,
            user_message=user_message[:500],
            response="",
        )

        try:
            body: dict = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "stream": stream,
                "options": {
                    "temperature": temperature if temperature is not None else config.LLM_TEMPERATURE,
                    "num_predict": max_tokens if max_tokens is not None else config.LLM_MAX_TOKENS,
                },
            }
            if format is not None:
                body["format"] = format

            if stream:
                content = self._stream_chat(body, agent_name, log)
            else:
                content = self._batch_chat(body, log)

            return content, log

        except requests.exceptions.ConnectionError:
            err = f"[错误] 无法连接 Ollama 服务 ({self.url})"
            log.response = err
            return err, log
        except requests.exceptions.Timeout:
            err = f"[错误] LLM 请求超时（{config.LLM_TIMEOUT}秒）"
            log.response = err
            return err, log
        except Exception as e:
            err = f"[错误] LLM 调用失败: {e}"
            log.response = err
            return err, log

    def _batch_chat(self, body: dict, log: AgentLog) -> str:
        """非流式调用"""
        response = requests.post(
            f"{self.url}/api/chat",
            json=body,
            timeout=config.LLM_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
        content = result.get("message", {}).get("content", "")
        log.response = content[:500]
        log.tokens_prompt = result.get("prompt_eval_count", 0)
        log.tokens_completion = result.get("eval_count", 0)
        return content

    def _stream_chat(self, body: dict, agent_name: str, log: AgentLog) -> str:
        """流式调用，实时打印到终端"""
        response = requests.post(
            f"{self.url}/api/chat",
            json=body,
            timeout=config.LLM_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()

        # 打印 agent 标签
        label = agent_label(agent_name) if agent_name else ""
        if label:
            console.print(f"\n  {label}:")

        # 用 sys.stdout 直接写 token，避免 rich 逐 token 渲染开销
        import sys
        out = sys.stdout
        out.write("  ")

        chunks = []
        col = 2  # 当前列位置（缩进2字符开头）
        for line in response.iter_lines():
            if not line:
                continue
            data = json.loads(line)

            token = data.get("message", {}).get("content", "")
            if token:
                chunks.append(token)
                out.write(token)
                out.flush()
                # 跟踪换行以保持缩进
                if "\n" in token:
                    col = len(token.rsplit("\n", 1)[-1])
                else:
                    col += len(token)

            if data.get("done"):
                log.tokens_prompt = data.get("prompt_eval_count", 0)
                log.tokens_completion = data.get("eval_count", 0)

        out.write("\n")
        out.flush()

        content = "".join(chunks)
        log.response = content[:500]
        return content


# 全局单例
_client: LLMClient | None = None


def get_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
