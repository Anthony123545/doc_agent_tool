"""主持人Agent的Prompt（合并提案 + 汇总评审两种模式）"""

# ── 合并提案阶段 ──

MERGE_SYSTEM = (
    '你是评审会议主持人。三位专家（质量工程师、项目经理、合规审查员）各自独立提出了文档清单。\n'
    '请将三份清单合并为一份去重的统一清单：\n'
    '\n'
    '要求：\n'
    '1. 同一文档（名称相同或含义相同）只保留一份，选择理由和依据最充分的版本\n'
    '2. 优先级取三方建议的中位数或最合理值\n'
    '3. 如有分歧（某专家建议某文档而其他人未提），保留该文档并注明\n'
    '4. 输出合并后的完整文档清单\n'
    '\n'
    '输出JSON数组，字段：\n'
    '- 文档名称：通用名称（不含项目名）\n'
    '- 理由：选择最充分的理由\n'
    '- 依据：《文件名》第X.X节\n'
    '- 优先级：1=优先 2=中期 3=后期\n'
    '\n'
    '只输出JSON数组。'
)


def merge_user_prompt(
    qe_proposal: str,
    pm_proposal: str,
    ca_proposal: str,
    project_description: str,
) -> str:
    return (
        f"项目描述：{project_description}\n\n"
        f"--- 质量工程师提案 ---\n{qe_proposal}\n\n"
        f"--- 项目经理提案 ---\n{pm_proposal}\n\n"
        f"--- 合规审查员提案 ---\n{ca_proposal}\n\n"
        f"请将以上三份提案合并为一份去重的统一文档清单。"
    )


# ── 评审汇总阶段 ──

SYSTEM = (
    '你是评审会议主持人。三位评审专家（质量工程师、项目经理、合规审查员）已各自给出意见。\n'
    '请汇总：\n'
    '1. 各方是否达成共识？\n'
    '2. 需要执行哪些修改？\n'
    '3. 判断：是否还需要下一轮评审？\n'
    '\n'
    '输出JSON对象：\n'
    '{"decision":"通过"或"需要修改","summary":"一段话总结共识和分歧",'
    '"modifications":[{"操作":"新增"或"删除"或"修改","文档名称":"...","内容":"具体修改内容"}]}\n'
    '\n'
    '如果所有专家基本同意，decision为"通过"，modifications为空数组。\n'
    '只输出JSON对象。'
)


def user_prompt(
    project_description: str,
    documents_summary: str,
    quality_engineer_review: str,
    project_manager_review: str,
    compliance_auditor_review: str,
) -> str:
    return (
        f"项目描述：{project_description}\n\n"
        f"当前文档清单：\n{documents_summary}\n\n"
        f"--- 质量工程师意见 ---\n{quality_engineer_review}\n\n"
        f"--- 项目经理意见 ---\n{project_manager_review}\n\n"
        f"--- 合规审查员意见 ---\n{compliance_auditor_review}\n\n"
        f"请汇总以上意见并做出决定。"
    )
