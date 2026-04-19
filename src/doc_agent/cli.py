"""CLI 入口"""

import sys

from doc_agent.models import PipelineState
from doc_agent.pipeline import run_pipeline


def display_result(state: PipelineState) -> None:
    """格式化展示最终结果"""
    print("\n" + "=" * 70)
    print("  最终文档清单")
    print("=" * 70)

    docs = sorted(state.documents, key=lambda x: x.priority)
    if not docs:
        print("\n  （无文档）")
        return

    print(f"\n  需要编制的文档（共 {len(docs)} 份）:")
    print("  " + "-" * 66)

    current_priority = None
    priority_labels = {1: "优先编制", 2: "中期编制", 3: "后期编制"}

    for i, doc in enumerate(docs, 1):
        if doc.priority != current_priority:
            current_priority = doc.priority
            label = priority_labels.get(doc.priority, f"优先级 {doc.priority}")
            print(f"\n  [ {label} ]")

        print(f"\n    [{i}] {doc.name}")
        if doc.reason:
            print(f"        理由: {doc.reason}")
        if doc.citation:
            print(f"        原文: \u201c{doc.citation}\u201d")
        if doc.source:
            print(f"        依据: {doc.source}")

    print("\n  " + "-" * 66)

    # 展示辩论记录
    if state.debate_rounds:
        print("\n" + "=" * 70)
        print("  评审辩论记录")
        print("=" * 70)

        for debate_round in state.debate_rounds:
            print(f"\n  --- 第{debate_round.round_number}轮 ---")

            # 按评审角色分组展示
            by_reviewer: dict[str, list] = {}
            for c in debate_round.comments:
                by_reviewer.setdefault(c.reviewer, []).append(c)

            for reviewer, comments in by_reviewer.items():
                print(f"\n  [{reviewer}]")
                for c in comments:
                    if c.doc_name:
                        opinion_str = f"    {c.doc_name}: {c.opinion}"
                        if c.comment:
                            opinion_str += f" - {c.comment}"
                        print(opinion_str)
                    elif c.comment:
                        print(f"    总体: {c.comment[:150]}")

            if debate_round.moderator_summary:
                print(f"\n  [主持人总结]")
                print(f"    {debate_round.moderator_summary[:300]}")
                print(f"    决定: {debate_round.decision}")

            if debate_round.changes_made:
                print(f"    执行修改: {', '.join(debate_round.changes_made)}")

    # LLM 调用统计
    print(f"\n  LLM 调用次数: {len(state.agent_log)}")
    total_prompt = sum(l.tokens_prompt for l in state.agent_log)
    total_comp = sum(l.tokens_completion for l in state.agent_log)
    if total_prompt or total_comp:
        print(f"  Token 用量: 输入 {total_prompt:,} + 输出 {total_comp:,}")
    print()


def main():
    print("=" * 70)
    print("  文档 Agent — 纯辩论式分析系统")
    print("  流程: 专家提案 → 合并 → 引用查找 → 辩论至共识")
    print("=" * 70)

    # 管道模式
    if not sys.stdin.isatty():
        project_desc = sys.stdin.read().strip()
        if not project_desc:
            print("[错误] 未提供项目描述。")
            return
        state = run_pipeline(project_desc)
        display_result(state)
        return

    # 命令行参数模式
    if len(sys.argv) > 1:
        project_desc = ' '.join(sys.argv[1:])
        state = run_pipeline(project_desc)
        display_result(state)
        return

    # 交互模式
    print("\n请输入项目描述（输入 q 退出）:")
    print("=" * 70)

    while True:
        print()
        try:
            project_desc = input("项目描述> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n退出。")
            break

        if not project_desc:
            continue
        if project_desc.lower() in ('q', 'quit', 'exit'):
            print("退出。")
            break

        state = run_pipeline(project_desc)
        display_result(state)

        print("=" * 70)
        print("继续输入新的项目描述，或输入 q 退出:")


if __name__ == "__main__":
    main()
