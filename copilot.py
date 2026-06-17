#!/usr/bin/env python3
"""DevOps AI Copilot — AI-powered container log and metrics analyzer."""

import sys
import time
from pathlib import Path

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))
from src.collector import collect
from src.analyzer import analyze
from src.reporter import render_report, console as report_console

err_console = Console(stderr=True)


def _run_analysis(demo: bool) -> None:
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        transient=True,
        console=err_console,
    ) as progress:
        t1 = progress.add_task("Collecting container telemetry...", total=None)
        data = collect(demo=demo)
        progress.update(t1, description=f"Collected {len(data['containers'])} containers")
        time.sleep(0.4)

        progress.update(t1, description="Sending to Claude for analysis...")
        report = analyze(data)

    render_report(report, data["containers"])


@click.group()
def cli() -> None:
    """DevOps AI Copilot — real-time AI-powered incident analysis for containerized infrastructure."""


@cli.command()
@click.option("--demo", is_flag=True, default=False, help="Use built-in demo data (no Docker required)")
def analyze_cmd(demo: bool) -> None:
    """Analyze running containers and generate an AI incident report."""
    if not demo:
        try:
            import docker
            docker.from_env().ping()
        except Exception:
            report_console.print("[yellow]Docker not reachable — falling back to demo data.[/yellow]")
            demo = True
    _run_analysis(demo=demo)


@cli.command()
@click.option("--interval", default=60, show_default=True, help="Polling interval in seconds")
@click.option("--demo", is_flag=True, default=False)
def watch(interval: int, demo: bool) -> None:
    """Continuously monitor containers and re-analyze on each interval."""
    report_console.print(f"[bold blue]Watching containers every {interval}s — Ctrl+C to stop[/bold blue]")
    try:
        while True:
            _run_analysis(demo=demo)
            report_console.print(f"\n[dim]Next scan in {interval}s...[/dim]\n")
            time.sleep(interval)
    except KeyboardInterrupt:
        report_console.print("\n[yellow]Stopped.[/yellow]")


cli.add_command(analyze_cmd, name="analyze")

if __name__ == "__main__":
    cli()
