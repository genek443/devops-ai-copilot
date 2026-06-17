from typing import Any

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()

SEVERITY_COLORS = {
    "CRITICAL": "bold red",
    "HIGH": "red",
    "MEDIUM": "yellow",
    "LOW": "cyan",
    "HEALTHY": "bold green",
}

SEVERITY_ICONS = {
    "CRITICAL": "CRIT",
    "HIGH": "HIGH",
    "MEDIUM": " MED",
    "LOW": " LOW",
    "HEALTHY": "  OK",
}


def _severity_badge(level: str) -> Text:
    color = SEVERITY_COLORS.get(level, "white")
    icon = SEVERITY_ICONS.get(level, level)
    return Text(f"[{icon}]", style=color)


def render_metrics(containers: list[dict]) -> None:
    table = Table(
        title="Container Metrics",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold blue",
        border_style="blue",
    )
    table.add_column("Container", style="bold white", min_width=16)
    table.add_column("Status", justify="center")
    table.add_column("CPU %", justify="right")
    table.add_column("Mem %", justify="right")
    table.add_column("Mem (MB)", justify="right")
    table.add_column("Restarts", justify="right")

    for c in containers:
        m = c["metrics"]
        cpu = m["cpu_percent"]
        mem = m["memory_percent"]

        cpu_style = "red bold" if cpu > 85 else ("yellow" if cpu > 60 else "green")
        mem_style = "red bold" if mem > 85 else ("yellow" if mem > 60 else "green")
        restart_style = "red bold" if m["restarts"] >= 3 else ("yellow" if m["restarts"] > 0 else "white")

        status_style = "green" if c["status"] == "running" else "red"

        table.add_row(
            c["name"],
            Text(c["status"], style=status_style),
            Text(f"{cpu:.1f}%", style=cpu_style),
            Text(f"{mem:.1f}%", style=mem_style),
            f"{m['memory_usage_mb']:.0f} / {m['memory_limit_mb']:.0f}",
            Text(str(m["restarts"]), style=restart_style),
        )

    console.print(table)


def render_report(report: dict[str, Any], containers: list[dict]) -> None:
    console.rule("[bold blue]DevOps AI Copilot — Incident Analysis[/bold blue]")
    console.print()

    render_metrics(containers)
    console.print()

    severity = report["overall_severity"]
    sev_color = SEVERITY_COLORS.get(severity, "white")

    title_text = Text()
    title_text.append(f"[{severity}] ", style=sev_color + " bold")
    title_text.append(report["incident_title"], style="bold white")

    console.print(Panel(title_text, border_style=sev_color, expand=False))
    console.print()

    console.print(Panel(
        f"[italic]{report['executive_summary']}[/italic]",
        title="[bold]Executive Summary[/bold]",
        border_style="blue",
    ))
    console.print()

    console.print(Panel(
        report["root_cause"],
        title="[bold red]Root Cause[/bold red]",
        border_style="red",
    ))

    console.print(Panel(
        report["blast_radius"],
        title="[bold yellow]Blast Radius[/bold yellow]",
        border_style="yellow",
    ))
    console.print()

    anomaly_table = Table(
        title="Detected Anomalies",
        box=box.ROUNDED,
        header_style="bold magenta",
        border_style="magenta",
    )
    anomaly_table.add_column("Severity", justify="center", min_width=10)
    anomaly_table.add_column("Container", style="bold")
    anomaly_table.add_column("Type")
    anomaly_table.add_column("Detail")

    for a in sorted(report["anomalies"], key=lambda x: ["CRITICAL","HIGH","MEDIUM","LOW"].index(x["severity"]) if x["severity"] in ["CRITICAL","HIGH","MEDIUM","LOW"] else 99):
        anomaly_table.add_row(
            _severity_badge(a["severity"]),
            a["container"],
            Text(a["type"], style="dim"),
            a["detail"],
        )
    console.print(anomaly_table)
    console.print()

    console.print("[bold green]Remediation Steps[/bold green]")
    for step in report["remediation_steps"]:
        console.print(f"  [bold cyan]{step['priority']}.[/bold cyan] {step['action']}")
        if step.get("command"):
            console.print(f"     [dim]$ {step['command']}[/dim]")
    console.print()

    console.print("[bold blue]Preventive Measures[/bold blue]")
    for measure in report["preventive_measures"]:
        console.print(f"  [dim]•[/dim] {measure}")

    console.print()
    console.print(f"[dim]Estimated impact duration: {report['estimated_impact_duration']}[/dim]")
    console.rule("[dim]end of report[/dim]")
