"""Ollama LLM 客户端"""

import requests

from doc_agent import config
from doc_agent.models import AgentLog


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
    ) -> tuple[str, AgentLog]:
        """调用 LLM，返回 (响应文本, 调用日志)

        Args:
            format: JSON Schema dict，传入时 Ollama 将使用约束解码保证输出符合 schema。
        """
        log = AgentLog(
            agent_name=agent_name,
            system_prompt=system_prompt,
            user_message=user_message[:500],  # 日志只保留前500字
            response="",
        )

        try:
            body: dict = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "stream": False,
                "options": {
                    "temperature": temperature if temperature is not None else config.LLM_TEMPERATURE,
                    "num_predict": max_tokens if max_tokens is not None else config.LLM_MAX_TOKENS,
                },
            }
            if format is not None:
                body["format"] = format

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


# 全局单例
_client: LLMClient | None = None


def get_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
