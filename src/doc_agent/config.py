"""全局配置"""

import os

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://10.168.59.67:11434")
MODEL = os.environ.get("DOC_AGENT_MODEL", "qwen2.5:32b")

LLM_TEMPERATURE = 0.2
LLM_MAX_TOKENS = 8192
LLM_TIMEOUT = 300  # 秒

DOC_MAX_CHARS = 3000  # 每份文档送入LLM的最大字符数
MAX_DEBATE_ROUNDS = 10  # 辩论安全上限（正常由全员共识终止）
