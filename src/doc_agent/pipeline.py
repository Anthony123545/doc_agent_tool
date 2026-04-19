"""纯辩论式多Agent Pipeline 编排"""

import os
from datetime import datetime

from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
)

from doc_agent import config
from doc_agent.agents.citation import CitationAgent
from doc_agent.agents.moderator import ModeratorAgent
from doc_agent.agents.reviewer import ReviewerAgent
from doc_agent.agents.revision import RevisionAgent
from doc_agent.document.reader import load_history_doc_names, scan_docs
from doc_agent.models import DebateRound, PipelineState
from doc_agent.prompts import reviewer as reviewer_prompts
from doc_agent.ui import agent_label, console, info, ok, step_title, warn


def _get_base_dir() -> str:
    """获取项目根目录"""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _all_agreed(all_comments) -> bool:
    """检查所有评审意见是否都是'同意'（全员共识）"""
    for c in all_comments:
        if c.opinion and c.opinion != "同意":
            return False
    return True


def _cite_with_progress(citation_agent, state, docs):
    """带进度条的引用查找"""
    with Progress(
        SpinnerColumn(),
        TextColumn("  {task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("引用查找", total=len(docs))

        def on_progress(idx, total, name):
            progress.update(task, completed=idx, description=name)

        state = citation_agent.run_for_docs(state, docs, on_progress=on_progress)
    return state


def run_pipeline(
    project_description: str,
    docs_dir: str | None = None,
) -> PipelineState:
    """执行完整的纯辩论式Pipeline"""

    state = PipelineState(
        project_description=project_description,
        start_time=datetime.now().isoformat(),
    )
    base_dir = _get_base_dir()

    # ── Step 1: 读取文档 ──
    step_title(1, "读取质量文档")
    if docs_dir is None:
        docs_dir = os.path.join(base_dir, "[公开]质量文档")
    info(f"目录: {docs_dir}")
    state.docs_content = scan_docs(docs_dir)

    template_dir = os.path.join(base_dir, "输出文档模板")
    if os.path.isdir(template_dir):
        info(f"补充读取模板: {template_dir}")
        state.docs_content.update(scan_docs(template_dir))

    if not state.docs_content:
        console.print("  [bold red]未读取到任何 .docx 文件[/]")
        return state

    history_dir = os.path.join(base_dir, "项目文档")
    state.history_doc_names = load_history_doc_names(history_dir)
    if state.history_doc_names:
        info(f"加载历史文档参考: {len(state.history_doc_names)} 份")

    ok(f"共读取 [bold]{len(state.docs_content)}[/] 份文档")

    # 构建文档文本（供提案使用）
    doc_sections = []
    for name, content in state.docs_content.items():
        doc_sections.append(
            f"=== 文件: {name} ===\n{content[:config.DOC_MAX_CHARS]}"
        )
    docs_text = "\n\n".join(doc_sections)
    history_names = "\u3001".join(state.history_doc_names) if state.history_doc_names else ""

    # ── Step 2: 三位专家各自独立提案 ──
    step_title(2, "三位专家各自提出文档清单")
    info(f"模型: {config.MODEL}")

    reviewers = [
        ReviewerAgent(
            "质量工程师", "评审引用准确性和标准覆盖度",
            reviewer_prompts.QUALITY_ENGINEER_SYSTEM,
            reviewer_prompts.QE_PROPOSE_SYSTEM,
        ),
        ReviewerAgent(
            "项目经理", "评审优先级和项目适用性",
            reviewer_prompts.PROJECT_MANAGER_SYSTEM,
            reviewer_prompts.PM_PROPOSE_SYSTEM,
        ),
        ReviewerAgent(
            "合规审查员", "评审文档完整性和合规风险",
            reviewer_prompts.COMPLIANCE_AUDITOR_SYSTEM,
            reviewer_prompts.CA_PROPOSE_SYSTEM,
        ),
    ]

    proposals = {}
    for reviewer in reviewers:
        raw = reviewer.propose(state, docs_text, history_names, stream=True)
        ok(f"{agent_label(reviewer.name)} 提案完成")
        proposals[reviewer.name] = raw

    # ── Step 3: 主持人合并提案 ──
    step_title(3, "主持人合并提案")
    moderator = ModeratorAgent()
    documents = moderator.merge_proposals(
        state,
        qe_raw=proposals.get("质量工程师", ""),
        pm_raw=proposals.get("项目经理", ""),
        ca_raw=proposals.get("合规审查员", ""),
        stream=True,
    )

    if not documents:
        console.print("  [bold red]未能生成文档清单[/]")
        return state

    state.documents = documents
    ok(f"合并后 [bold]{len(documents)}[/] 份文档")

    # ── Step 4: 引用查找 ──
    step_title(4, "查找原文引用")
    citation_agent = CitationAgent()
    state = _cite_with_progress(citation_agent, state, state.documents)
    ok("引用查找完成")

    # ── Step 5: 辩论循环（直到全员共识） ──
    revision = RevisionAgent()

    for round_num in range(1, config.MAX_DEBATE_ROUNDS + 1):
        step_title(5, f"辩论评审 第{round_num}轮")

        all_comments = []
        raw_reviews = {}

        for reviewer in reviewers:
            comments, raw = reviewer.review(state, stream=True)
            all_comments.extend(comments)
            raw_reviews[reviewer.name] = raw

            # 实时展示该评审员的意见概况
            disagree = sum(
                1 for c in comments if c.opinion and c.opinion != "同意"
            )
            if disagree == 0:
                ok(f"{agent_label(reviewer.name)} [green]全部同意[/]")
            else:
                ok(f"{agent_label(reviewer.name)} {disagree} 项分歧")

        # 检查全员共识
        if _all_agreed(all_comments):
            console.print(f"\n  [bold green]>>> 全员共识达成 <<<[/]")
            state.debate_rounds.append(DebateRound(
                round_number=round_num,
                comments=all_comments,
                moderator_summary="全员共识达成，所有专家同意当前文档清单。",
                decision="通过",
            ))
            break

        # 主持人汇总分歧
        warn("存在分歧")
        summary = moderator.summarize(
            state,
            qe_raw=raw_reviews.get("质量工程师", ""),
            pm_raw=raw_reviews.get("项目经理", ""),
            ca_raw=raw_reviews.get("合规审查员", ""),
            stream=True,
        )

        debate_round = DebateRound(
            round_number=round_num,
            comments=all_comments,
            moderator_summary=summary["summary"],
            decision="需要修改",
        )

        if not summary["modifications"]:
            info("主持人未提出具体修改，以当前清单结束")
            debate_round.decision = "通过"
            state.debate_rounds.append(debate_round)
            break

        ok(f"{agent_label('主持人')} 决定修改 [bold]{len(summary['modifications'])}[/] 项")

        # 执行修改
        old_names = {d.name for d in state.documents}
        state = revision.run(state, summary["modifications"], stream=True)
        debate_round.changes_made = [
            f"{m.get('操作', '')}: {m.get('文档名称', '')}"
            for m in summary["modifications"]
        ]
        state.debate_rounds.append(debate_round)
        ok(f"修改完成，当前 [bold]{len(state.documents)}[/] 份文档")

        # 为新增文档补充引用
        new_docs = [d for d in state.documents if d.name not in old_names and not d.citation]
        if new_docs:
            info(f"为 {len(new_docs)} 份新增文档补充引用...")
            state = _cite_with_progress(citation_agent, state, new_docs)
            ok("引用补充完成")

    else:
        # 达到安全上限
        warn(f"已达到 {config.MAX_DEBATE_ROUNDS} 轮安全上限，以当前清单结束")

    # ── 输出 ──
    state.end_time = datetime.now().isoformat()

    return state
