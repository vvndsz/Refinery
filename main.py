#!/usr/bin/env python3
"""Refinery — Optimize your LLM prompts locally with Ollama."""

from __future__ import annotations

import argparse
import sys

import pyperclip
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

import config_manager
import optimizer
import database_manager  # New import

console = Console()

# ── Branding ────────────────────────────────────────────────────────────────
BANNER = """
[bold cyan]╭──────────────────────────────────────────────╮[/]
[bold cyan]│[/]                                              [bold cyan]│[/]
[bold cyan]│[/]  [bold bright_white]╦═╗ ╔═╗ ╔═╗ ╦ ╔╗╔ ╔═╗ ╦═╗ ╦ ╦[/]  [bold cyan]│[/]
[bold cyan]│[/]  [bold bright_white]╠╦╝ ║╣  ╠╣  ║ ║║║ ║╣  ╠╦╝ ╚╦╝[/]  [bold cyan]│[/]
[bold cyan]│[/]  [bold bright_white]╩╚═ ╚═╝ ╚   ╩ ╝╚╝ ╚═╝ ╩╚═  ╩[/]   [bold cyan]│[/]
[bold cyan]│[/]                                              [bold cyan]│[/]
[bold cyan]│[/]  [dim italic]✦ Local prompt optimization via Ollama[/]     [bold cyan]│[/]
[bold cyan]│[/]                                              [bold cyan]│[/]
[bold cyan]╰──────────────────────────────────────────────╯[/]
"""

def exit_gracefully():
    """Shuts down the Ollama background process and exits the script."""
    optimizer.shutdown_ollama()
    sys.exit(0)

# ── Config sub-command ──────────────────────────────────────────────────────
def run_config() -> None:
    """Interactive configuration wizard."""
    console.print("\n[bold cyan]⚙  Refinery Configuration[/]\n")

    current = config_manager.load_config()

    model = questionary.text(
        "Default Ollama model:",
        default=current.get("model", "llama3"),
    ).ask()
    if model is None:
        return

    url = questionary.text(
        "Ollama server URL:",
        default=current.get("ollama_url", "http://localhost:11434"),
    ).ask()
    if url is None:
        return

    config_manager.save_config({"model": model, "ollama_url": url})
    console.print(
        Panel(
            f"[green]Model:[/]  {model}\n[green]URL:[/]    {url}",
            title="[bold green]Configuration saved[/]",
            border_style="green",
        )
    )

# ── History sub-command ─────────────────────────────────────────────────────
def run_history() -> None:
    """Displays recent prompt history in a beautiful table."""
    history = database_manager.get_history(limit=10)
    if not history:
        console.print("[yellow]No history found yet. Start optimizing![/]")
        return

    table = Table(title="Recent Optimizations", show_lines=True)
    table.add_column("Time", style="dim", no_wrap=True)
    table.add_column("Rough Prompt", style="white")
    table.add_column("Model", style="cyan")

    for row in history:
        # Truncate long prompts for readability
        short_rough = (row[1][:75] + '...') if len(row[1]) > 75 else row[1]
        table.add_row(row[0], short_rough, row[3])

    console.print(table)

# ── Optimize sub-command (core interactive loop) ────────────────────────────
def run_optimize(initial_prompt: str | None = None, model: str | None = None) -> None:
    """Main optimization loop: input → optimize → feedback → clipboard."""
    console.print(BANNER)

    if initial_prompt:
        rough = initial_prompt
        console.print(f"[dim]Prompt:[/] {rough}\n")
    else:
        try:
            rough = questionary.text(
                "Enter your rough prompt:",
                multiline=True,
                instruction="(press ESC then Enter to submit)",
            ).ask()
        except KeyboardInterrupt:
            exit_gracefully()

        if not rough:
            console.print("[yellow]No prompt entered. Exiting.[/]")
            exit_gracefully()

    history: list[dict] | None = None
    feedback: str | None = None

    while True:
        optimized, history = optimizer.stream_optimization(
            rough,
            model=model,
            history=history,
            feedback=feedback,
        )

        if not optimized.strip():
            console.print("[yellow]Received an empty response. Try again.[/]")
            exit_gracefully()

        try:
            choice = questionary.select(
                "Are you satisfied with the optimized prompt?",
                choices=[
                    questionary.Choice("Yes — copy to clipboard & exit", value="y"),
                    questionary.Choice("Edit — give feedback to refine", value="e"),
                    questionary.Choice("No — discard & exit", value="n"),
                ],
            ).ask()
        except KeyboardInterrupt:
            exit_gracefully()

        if choice is None or choice == "n":
            console.print("[dim]Discarded. Goodbye![/]")
            exit_gracefully()

        if choice == "y":
            # ── Save to Database ─────────────────────────────────────────
            cfg = config_manager.load_config()
            active_model = model or cfg.get("model", "llama3")
            database_manager.save_prompt(rough, optimized.strip(), active_model)
            
            # ── Copy to clipboard ───────────────────────────────────────────
            try:
                pyperclip.copy(optimized.strip())
                console.print(
                    Panel(
                        "[bold green]Optimized prompt saved to history and copied to clipboard![/]",
                        border_style="green",
                    )
                )
            except pyperclip.PyperclipException:
                console.print("[yellow]Could not access clipboard, but prompt was saved to history.[/]\n")
                console.print(optimized.strip())
            
            exit_gracefully()

        try:
            feedback = questionary.text(
                "What should be changed?",
                instruction="(e.g., 'Make it shorter', 'Add an example')",
            ).ask()
        except KeyboardInterrupt:
            exit_gracefully()

        if not feedback:
            console.print("[yellow]No feedback given. Exiting.[/]")
            exit_gracefully()

        console.print(f"\n[dim]Re-optimizing with feedback:[/] {feedback}\n")

# ── CLI argument parsing ────────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="refinery",
        description="Refinery — Optimize LLM prompts locally with Ollama.",
    )
    sub = parser.add_subparsers(dest="command")

    # config
    sub.add_parser("config", help="Configure default model and Ollama URL.")

    # history
    sub.add_parser("history", help="Show recent optimization history.")

    # optimize (default)
    opt_parser = sub.add_parser("optimize", help="Optimize a prompt (default).")
    opt_parser.add_argument(
        "-p", "--prompt", type=str, default=None,
        help="Pass the rough prompt directly (skip interactive input).",
    )
    opt_parser.add_argument(
        "-m", "--model", type=str, default=None,
        help="Override the Ollama model for this session.",
    )

    return parser

def main() -> None:
    database_manager.init_db()  # Initialize DB on start
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "config":
            run_config()
        elif args.command == "history":
            run_history()
        elif args.command == "optimize":
            run_optimize(initial_prompt=args.prompt, model=args.model)
        else:
            run_optimize()
    except KeyboardInterrupt:
        exit_gracefully()

if __name__ == "__main__":
    main()