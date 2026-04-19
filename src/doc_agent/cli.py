"""CLI 入口"""

import sys

from rich.panel import Panel
from rich.table import Table

from doc_agent.export import save_run
from doc_agent.models import PipelineState
from doc_agent.pipeline import run_pipeline
from doc_agent.ui import AGENT_STYLES, PRIORITY_STYLES, console


def display_result(state: PipelineState) -> None:
    """格式化展示最终结果"""
    docs = sorted(state.documents, key=lambda x: x.priority)
    if not docs:
        console.print("\n  [dim]（无文档）[/]")
        return

    # ── 文档清单表格 ──
    table = Table(
        title=f"最终文档清单（共 {len(docs)} 份）",
        show_header=True,
        header_style="bold",
        title_style="bold",
        padding=(0, 1),
        expand=True,
    )
    table.add_column("#", justify="right", style="dim", width=3)
    table.add_column("文档名称", style="bold", no_wrap=True)
    table.add_column("优先级", justify="center", width=8)
    table.add_column("详情")

    for i, doc in enumerate(docs, 1):
        label, color = PRIORITY_STYLES.get(doc.priority, (f"P{doc.priority}", ""))
        detail_parts = []
        if doc.reason:
            detail_parts.append(doc.reason)
        if doc.citation:
            detail_parts.append(f"[dim]引用: \u201c{doc.citation}\u201d[/]")
        if doc.source:
            detail_parts.append(f"[cyan]依据: {doc.source}[/]")
        detail = "\n".join(detail_parts)
        table.add_row(str(i), doc.name, f"[{color}]{label}[/]", detail)

    console.print()
    console.print(table)

    # ── 辩论记录 ──
    if state.debate_rounds:
        console.print()
        console.rule("[bold]评审辩论记录[/]")

        for debate_round in state.debate_rounds:
            lines = []

            by_reviewer: dict[str, list] = {}
            for c in debate_round.comments:
                by_reviewer.setdefault(c.reviewer, []).append(c)

            for reviewer, comments in by_reviewer.items():
                style = AGENT_STYLES.get(reviewer, "bold")
                lines.append(f"[{style}]{reviewer}[/]")
                for c in comments:
                    if c.doc_name:
                        opinion_str = f"  {c.doc_name}: {c.opinion}"
                        if c.comment:
                            opinion_str += f" — {c.comment}"
                        lines.append(opinion_str)
                    elif c.comment:
                        lines.append(f"  总体: {c.comment[:150]}")
                lines.append("")

            if debate_round.moderator_summary:
                lines.append(f"[bold blue]主持人总结[/]")
                lines.append(f"  {debate_round.moderator_summary[:300]}")
                lines.append(f"  决定: [bold]{debate_round.decision}[/]")

            if debate_round.changes_made:
                lines.append(
                    f"  执行修改: {', '.join(debate_round.changes_made)}"
                )

            console.print(Panel(
                "\n".join(lines),
                title=f"第{debate_round.round_number}轮",
                border_style="dim",
            ))

    # ── 统计 ──
    console.print()
    total_calls = len(state.agent_log)
    total_prompt = sum(l.tokens_prompt for l in state.agent_log)
    total_comp = sum(l.tokens_completion for l in state.agent_log)
    parts = [f"LLM 调用 [bold]{total_calls}[/] 次"]
    if total_prompt or total_comp:
        parts.append(f"Token: [cyan]{total_prompt:,}[/] 输入 + [green]{total_comp:,}[/] 输出")
    if state.start_time and state.end_time:
        from datetime import datetime
        t0 = datetime.fromisoformat(state.start_time)
        t1 = datetime.fromisoformat(state.end_time)
        elapsed = (t1 - t0).total_seconds()
        m, s = divmod(int(elapsed), 60)
        parts.append(f"耗时 [bold]{m}分{s}秒[/]")
    console.print(f"  {'  |  '.join(parts)}")
    console.print()


def _save_and_print(state: PipelineState) -> None:
    """保存运行记录并打印路径"""
    filepath = save_run(state)
    console.print(f"  [dim]运行记录已保存: {filepath}[/]")


def main():
    console.print(Panel.fit(
        "[bold]文档 Agent[/] — 纯辩论式分析系统\n"
        "[dim]专家提案 → 合并 → 引用查找 → 辩论至共识[/]",
        border_style="blue",
        padding=(1, 4),
    ))

    # 管道模式
    if not sys.stdin.isatty():
        project_desc = sys.stdin.read().strip()
        if not project_desc:
            console.print("[red]未提供项目描述。[/]")
            return
        state = run_pipeline(project_desc)
        display_result(state)
        _save_and_print(state)
        return

    # 命令行参数模式
    if len(sys.argv) > 1:
        project_desc = ' '.join(sys.argv[1:])
        state = run_pipeline(project_desc)
        display_result(state)
        _save_and_print(state)
        return

    # 交互模式
    console.print("\n请输入项目描述（输入 q 退出）:")
    console.rule()

    while True:
        console.print()
        try:
            project_desc = input("项目描述> ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n退出。")
            break

        if not project_desc:
            continue
        if project_desc.lower() in ('q', 'quit', 'exit'):
            console.print("退出。")
            break

        state = run_pipeline(project_desc)
        display_result(state)
        _save_and_print(state)

        console.rule()
        console.print("继续输入新的项目描述，或输入 q 退出:")


if __name__ == "__main__":
    main()
