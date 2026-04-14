"""Flow Gate — interactive flow-state dashboard."""

import sys
from datetime import datetime, timedelta

from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TaskID
from rich.prompt import IntPrompt, Prompt
from rich.table import Table
from rich.text import Text

import braille
import state
import store

console = Console()

ACTIVITY_CHOICES = ["deep_work", "social", "shallow", "rest", "creative"]
ACTIVITY_LABELS = {
    "deep_work": "DEEP WORK",
    "social": "SOCIAL",
    "shallow": "SHALLOW",
    "rest": "REST",
    "creative": "CREATIVE",
}


# ─── Input ────────────────────────────────────────────────────────────────────

def ask_activity() -> str:
    console.print("\n[bold cyan]当前活动类型[/bold cyan]")
    for i, a in enumerate(ACTIVITY_CHOICES, 1):
        console.print(f"  [dim]{i}.[/dim] {a}")
    while True:
        choice = IntPrompt.ask("请选择 (1-5)", default=1)
        if 1 <= choice <= len(ACTIVITY_CHOICES):
            return ACTIVITY_CHOICES[choice - 1]
        console.print("[red]请输入 1-5 之间的数字[/red]")


def ask_minutes() -> int:
    while True:
        mins = IntPrompt.ask("距上次切换多少分钟", default=25)
        if mins >= 0:
            return mins
        console.print("[red]请输入非负整数[/red]")


def ask_energy() -> int:
    console.print("\n[bold cyan]当前能量感受[/bold cyan]  (1=很低  5=很高)")
    while True:
        energy = IntPrompt.ask("请选择 (1-5)", default=3)
        if 1 <= energy <= 5:
            return energy
        console.print("[red]请输入 1-5 之间的数字[/red]")


def record_new_entry() -> dict:
    console.rule("[bold green]录入新状态")
    activity = ask_activity()
    minutes = ask_minutes()
    energy = ask_energy()

    records = store.today_records()
    prev_minutes = records[-1]["minutes_since_switch"] if records else None

    current_balance = store.current_social_balance()
    flow_score = state.compute_flow_score(activity, minutes, energy, prev_minutes)
    social_balance = state.compute_social_balance(current_balance, activity)

    record = {
        "timestamp": datetime.now().isoformat(),
        "activity_type": activity,
        "energy": energy,
        "minutes_since_switch": minutes,
        "flow_score": flow_score,
        "social_balance": social_balance,
    }
    store.append_record(record)
    console.print(f"\n[bold green]已记录！Flow Score: {flow_score}[/bold green]\n")
    return record


# ─── Dashboard panels ─────────────────────────────────────────────────────────

def _score_bar(score: float, width: int = 10) -> Text:
    filled = round(score / 100 * width)
    bar = "█" * filled + "░" * (width - filled)
    if score >= 70:
        color = "green"
        label = "HIGH"
    elif score >= 40:
        color = "yellow"
        label = "MED"
    else:
        color = "red"
        label = "LOW"
    t = Text()
    t.append(bar, style=color)
    t.append(f"  {label}", style=f"bold {color}")
    return t


def panel_current(records: list[dict]) -> Panel:
    if not records:
        return Panel(Text("暂无记录，按 [r] 录入", style="dim"), title="FLOW GATE")

    latest = records[-1]
    activity = ACTIVITY_LABELS.get(latest["activity_type"], latest["activity_type"])
    score = latest["flow_score"]
    minutes = latest["minutes_since_switch"]
    ts = datetime.fromisoformat(latest["timestamp"])
    elapsed = int((datetime.now() - ts).total_seconds() / 60)
    session_min = minutes + elapsed

    t = Text()
    t.append(f"  Current State: ", style="dim")
    t.append(f"{activity}\n", style="bold white")
    t.append(f"  Flow Score:    ", style="dim")
    t.append(f"{score}  ", style="bold")
    t.append_text(_score_bar(score))
    t.append(f"\n  Session:       {session_min} min\n", style="dim")

    return Panel(t, title="[bold cyan]FLOW GATE[/bold cyan]", border_style="cyan")


def panel_trend(records: list[dict]) -> Panel:
    scores = [r["flow_score"] for r in records]
    if not scores:
        return Panel(Text("暂无数据", style="dim"), title="Flow Trend (last 20)")

    chart_text = braille.render_chart(scores[-40:])
    mn, avg, mx = braille.chart_stats(scores)

    t = Text()
    t.append("  ")
    t.append_text(chart_text)
    t.append(f"\n  min:{mn:.0f}  avg:{avg:.1f}  max:{mx:.0f}", style="dim")

    return Panel(t, title="[bold]Flow Trend (last 20)[/bold]", border_style="blue")


def panel_social(records: list[dict]) -> Panel:
    balance = records[-1]["social_balance"] if records else 0.0

    bar_width = 20
    center = bar_width // 2
    # Map -100..+100 → 0..bar_width
    pos = round((balance + 100) / 200 * bar_width)
    pos = max(0, min(bar_width, pos))

    bar_chars = [" "] * bar_width
    if balance < 0:
        # Fill red from pos to center
        for i in range(pos, center):
            bar_chars[i] = "█"
        color_fill = "red"
        for i in range(pos, center):
            bar_chars[i] = "█"
    else:
        # Fill green from center to pos
        for i in range(center, pos):
            bar_chars[i] = "█"
        color_fill = "green"

    # Render bar as Rich Text
    bar_text = Text("[")
    for i, ch in enumerate(bar_chars):
        if ch == "█":
            col = "red" if i < center else "green"
            bar_text.append(ch, style=col)
        else:
            bar_text.append("░", style="dim")
    bar_text.append("] ")

    if balance == 0:
        balance_color = "yellow"
    elif balance < 0:
        balance_color = "red"
    else:
        balance_color = "green"

    bar_text.append(f"{balance:+.0f}", style=f"bold {balance_color}")

    t = Text("  ")
    t.append_text(bar_text)
    t.append("\n  ", style="dim")
    t.append("social debt", style="red")
    t.append(" ←" + " " * 8 + "→ ", style="dim")
    t.append("recovered", style="green")

    return Panel(t, title="[bold]Social Balance[/bold]", border_style="magenta")


def panel_summary(records: list[dict]) -> Panel:
    if not records:
        return Panel(Text("暂无数据", style="dim"), title="Today Summary")

    sessions = len(records)
    peak = max(r["flow_score"] for r in records)

    # Tally time per activity
    tally: dict[str, int] = {}
    for r in records:
        act = r["activity_type"]
        tally[act] = tally.get(act, 0) + r["minutes_since_switch"]

    def fmt_time(minutes: int) -> str:
        if minutes >= 60:
            h = minutes // 60
            m = minutes % 60
            return f"{h}h{m:02d}min" if m else f"{h}h"
        return f"{minutes}min"

    lines = []
    for act in ACTIVITY_CHOICES:
        if act in tally:
            lines.append(f"{ACTIVITY_LABELS[act]}: {fmt_time(tally[act])}")

    t = Text()
    t.append(f"  Sessions: {sessions}  |  Peak Flow: {peak}\n", style="bold")
    t.append("  " + "  ".join(lines), style="dim")

    return Panel(t, title="[bold]Today Summary[/bold]", border_style="green")


# ─── Main loop ────────────────────────────────────────────────────────────────

def render_dashboard() -> None:
    records = store.today_records()
    console.clear()
    console.print(panel_current(records))
    console.print(panel_trend(records))
    console.print(panel_social(records))
    console.print(panel_summary(records))
    console.print(
        "\n  [bold][r][/bold] 录入新状态  "
        "[bold][q][/bold] 退出  "
        "[bold][c][/bold] 清空今日数据\n"
    )


def main() -> None:
    console.clear()
    console.rule("[bold cyan]FLOW GATE[/bold cyan]")

    records = store.today_records()
    if not records:
        console.print("[dim]今天还没有记录，开始录入第一条。[/dim]\n")
        record_new_entry()

    while True:
        render_dashboard()
        try:
            cmd = Prompt.ask("命令", default="q", show_default=False).strip().lower()
        except (KeyboardInterrupt, EOFError):
            break

        if cmd == "q":
            console.print("[dim]Bye.[/dim]")
            break
        elif cmd == "r":
            record_new_entry()
        elif cmd == "c":
            confirm = Prompt.ask(
                "[yellow]确定清空今日数据？(yes/no)[/yellow]", default="no"
            )
            if confirm.lower() in ("yes", "y"):
                store.clear_today()
                console.print("[green]已清空今日数据。[/green]")
        else:
            console.print("[dim]未知命令，请输入 r / q / c[/dim]")


if __name__ == "__main__":
    main()
