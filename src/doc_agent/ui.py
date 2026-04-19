"""终端 UI 工具（基于 rich）"""

from rich.console import Console

console = Console(highlight=False)

AGENT_STYLES = {
    "质量工程师": "bold cyan",
    "项目经理": "bold yellow",
    "合规审查员": "bold magenta",
    "主持人": "bold blue",
}

PRIORITY_STYLES = {
    1: ("优先编制", "red"),
    2: ("中期编制", "yellow"),
    3: ("后期编制", "dim"),
}


def step_title(num: int, text: str) -> None:
    """打印步骤标题"""
    console.print(f"\n[bold]── Step {num} ── {text}[/]")


def agent_label(name: str) -> str:
    """返回带颜色的 Agent 名称 markup"""
    style = AGENT_STYLES.get(name, "bold white")
    return f"[{style}]{name}[/]"


def ok(text: str) -> None:
    """打印成功消息"""
    console.print(f"  [green]✓[/] {text}")


def warn(text: str) -> None:
    """打印警告消息"""
    console.print(f"  [yellow]![/] {text}")


def info(text: str) -> None:
    """打印信息消息"""
    console.print(f"  [dim]▸[/] {text}")
