#!/usr/bin/env python3
"""
agent.py — Autonomous Lead Research Agent
Uses Claude claude-sonnet-4-6 with tool use to research, score, and draft outreach for inbound leads.
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime

import anthropic
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich import print as rprint
from rich.rule import Rule

from tools import TOOLS, execute_tool

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

load_dotenv()
console = Console()

MODEL = "claude-sonnet-4-6"
SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.txt"
MAX_ITERATIONS = 20  # Safety limit on the agentic loop


def load_system_prompt() -> str:
    if not SYSTEM_PROMPT_PATH.exists():
        raise FileNotFoundError(f"System prompt not found at {SYSTEM_PROMPT_PATH}")
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Agentic loop
# ---------------------------------------------------------------------------

def run_agent(name: str, company: str, email: str) -> dict:
    """
    Run the lead qualification agent for a single lead.

    The loop continues until the model returns stop_reason == 'end_turn'.
    Tool calls are intercepted, dispatched to mock functions, and results
    are fed back as tool_result blocks in the next message.

    Returns the parsed JSON qualification report from the final response.
    """

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[bold red]Error:[/] ANTHROPIC_API_KEY not set. Copy .env.example → .env and add your key.")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = load_system_prompt()

    # Initial user message
    user_message = (
        f"Please qualify this inbound lead:\n\n"
        f"**Name:** {name}\n"
        f"**Company:** {company}\n"
        f"**Email:** {email}\n\n"
        f"Research the company and contact thoroughly, score them against our ICP, "
        f"draft a personalized outreach email, and produce a full qualification report."
    )

    messages = [{"role": "user", "content": user_message}]

    console.print(Rule("[bold cyan]AI Lead Researcher[/bold cyan]"))
    console.print(Panel(
        f"[bold]Lead:[/bold] {name}  |  [bold]Company:[/bold] {company}  |  [bold]Email:[/bold] {email}",
        title="[cyan]Qualifying Lead[/cyan]",
        border_style="cyan",
    ))

    iteration = 0
    final_text = ""

    while iteration < MAX_ITERATIONS:
        iteration += 1
        console.print(f"\n[dim]→ Agent turn {iteration}[/dim]")

        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=system_prompt,
            tools=TOOLS,
            messages=messages,
        )

        # Append assistant response to message history
        messages.append({"role": "assistant", "content": response.content})

        # ----------------------------------------------------------------
        # Handle stop reasons
        # ----------------------------------------------------------------

        if response.stop_reason == "end_turn":
            # Collect all text blocks
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text
            console.print("[bold green]✓ Agent finished.[/bold green]")
            break

        elif response.stop_reason == "tool_use":
            # Process every tool_use block in this response
            tool_results = []

            for block in response.content:
                if block.type == "tool_use":
                    tool_name = block.name
                    tool_input = block.input
                    tool_use_id = block.id

                    # Pretty-print the tool call
                    console.print(Panel(
                        Syntax(json.dumps(tool_input, indent=2), "json", theme="monokai"),
                        title=f"[yellow]Tool Call: {tool_name}[/yellow]",
                        border_style="yellow",
                    ))

                    # Execute the tool (mock)
                    result_str = execute_tool(tool_name, tool_input)
                    result_data = json.loads(result_str)

                    # Pretty-print the result (truncated for readability)
                    result_preview = json.dumps(result_data, indent=2)
                    if len(result_preview) > 800:
                        result_preview = result_preview[:800] + "\n  ... (truncated for display)"

                    console.print(Panel(
                        Syntax(result_preview, "json", theme="monokai"),
                        title=f"[green]Tool Result: {tool_name}[/green]",
                        border_style="green",
                    ))

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": result_str,
                    })

            # Feed all tool results back in one user message
            messages.append({"role": "user", "content": tool_results})

        else:
            # Unexpected stop reason — log and break
            console.print(f"[bold red]Unexpected stop_reason:[/bold red] {response.stop_reason}")
            break

    else:
        console.print(f"[bold red]Warning:[/bold red] Agent hit max iterations ({MAX_ITERATIONS}).")

    # ----------------------------------------------------------------
    # Parse the JSON report from the final text
    # ----------------------------------------------------------------
    report = _extract_json_report(final_text)
    _print_report(final_text, report)
    return report


def _extract_json_report(text: str) -> dict:
    """Extract the first ```json ... ``` block from the agent's final response."""
    import re
    pattern = r"```json\s*([\s\S]+?)\s*```"
    matches = re.findall(pattern, text)
    if matches:
        try:
            return json.loads(matches[-1])  # Take the last (most complete) JSON block
        except json.JSONDecodeError as e:
            console.print(f"[yellow]Warning: Could not parse JSON report — {e}[/yellow]")
    return {}


def _print_report(full_text: str, report: dict) -> None:
    """Pretty-print the qualification report to the terminal."""

    console.print(Rule("[bold cyan]Full Agent Response[/bold cyan]"))

    # Print prose sections (strip JSON block for cleaner display)
    import re
    prose = re.sub(r"```json[\s\S]+?```", "[dim](JSON report below)[/dim]", full_text)
    console.print(prose)

    if not report:
        console.print("[yellow]No structured report extracted.[/yellow]")
        return

    console.print(Rule("[bold cyan]Qualification Report[/bold cyan]"))

    # Score summary table
    qual = report.get("qualification", {})
    table = Table(title="ICP Score Breakdown", border_style="cyan")
    table.add_column("Dimension", style="bold")
    table.add_column("Score", justify="right")

    dim_scores = qual.get("dimension_scores", {})
    for dim, score in dim_scores.items():
        colour = "green" if score >= 70 else ("yellow" if score >= 40 else "red")
        table.add_row(dim.replace("_", " ").title(), f"[{colour}]{score}[/{colour}]")

    total = qual.get("total_score", 0)
    bucket = qual.get("bucket", "N/A")
    bucket_colour = {"HOT": "bold green", "WARM": "yellow", "COLD": "dim", "DISQUALIFIED": "bold red"}.get(bucket, "white")

    table.add_row("", "")
    table.add_row("[bold]TOTAL SCORE[/bold]", f"[bold]{total}[/bold]")
    table.add_row("[bold]BUCKET[/bold]", f"[{bucket_colour}]{bucket}[/{bucket_colour}]")

    console.print(table)

    # Outreach email
    outreach = report.get("outreach", {})
    if outreach:
        console.print(Panel(
            f"[bold]Subject:[/bold] {outreach.get('subject_line', '')}\n\n"
            + outreach.get("email_body", ""),
            title="[cyan]Drafted Outreach Email[/cyan]",
            border_style="cyan",
        ))

    # Full JSON
    console.print(Rule("[bold cyan]Raw JSON Report[/bold cyan]"))
    console.print(Syntax(json.dumps(report, indent=2), "json", theme="monokai"))


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Autonomous AI lead qualification agent powered by Claude."
    )
    parser.add_argument("--name",    required=True, help="Lead's full name")
    parser.add_argument("--company", required=True, help="Lead's company name")
    parser.add_argument("--email",   required=True, help="Lead's email address")
    args = parser.parse_args()

    run_agent(name=args.name, company=args.company, email=args.email)


if __name__ == "__main__":
    main()
