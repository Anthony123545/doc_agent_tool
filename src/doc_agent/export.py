"""运行记录导出"""

import json
import os
from dataclasses import asdict
from datetime import datetime

from doc_agent.models import PipelineState


def _get_runs_dir() -> str:
    """获取 runs/ 目录路径（项目根目录下）"""
    base_dir = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    return os.path.join(base_dir, "runs")


def save_run(state: PipelineState) -> str:
    """将运行记录保存为 JSON 文件，返回文件路径"""
    runs_dir = _get_runs_dir()
    os.makedirs(runs_dir, exist_ok=True)

    data = asdict(state)

    # docs_content 体积大且无需留存，替换为文件名列表
    data["docs_content"] = list(state.docs_content.keys())

    # 统计信息
    data["stats"] = {
        "total_documents": len(state.documents),
        "total_debate_rounds": len(state.debate_rounds),
        "total_llm_calls": len(state.agent_log),
        "tokens_prompt": sum(l.tokens_prompt for l in state.agent_log),
        "tokens_completion": sum(l.tokens_completion for l in state.agent_log),
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"run_{timestamp}.json"
    filepath = os.path.join(runs_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return filepath
