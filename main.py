#!/usr/bin/env python3
"""PromptOpt — Optimize your LLM prompts locally with Ollama."""

from __future__ import annotations

import argparse
import sys

import pyperclip
import questionary
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

import config_manager
import optimizer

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


# ── Config sub-command ──────────────────────────────────────────────────────
def run_config() -> None:
    """Interactive configuration wizard."""
    console.print("\n[bold cyan]⚙  PromptOpt Configuration[/]\n")

    current = config_manager.load_config()

    model = questionary.text(
        "Default Ollama model:",
        default=current.get("model", "llama3"),
    ).ask()
    if model is None:  # user cancelled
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


# ── Optimize sub-command (core interactive loop) ────────────────────────────
def run_optimize(initial_prompt: str | None = None, model: str | None = None) -> None:
    """Main optimization loop: input → optimize → feedback → clipboard."""
    console.print(BANNER)

    # Get rough prompt ────────────────────────────────────────────────────
    if initial_prompt:
        rough = initial_prompt
        console.print(f"[dim]Prompt:[/] {rough}\n")
    else:
        rough = questionary.text(
            "Enter your rough prompt:",
            multiline=True,
            instruction="(press ESC then Enter to submit)",
        ).ask()
        if not rough:
            console.print("[yellow]No prompt entered. Exiting.[/]")
            return

    history: list[dict] | None = None
    feedback: str | None = None

    while True:
        # Call Ollama and stream the result ───────────────────────────────
        optimized, history = optimizer.stream_optimization(
            rough,
            model=model,
            history=history,
            feedback=feedback,
        )

        if not optimized.strip():
            console.print("[yellow]Received an empty response. Try again.[/]")
            return

        # Ask the user if they are satisfied ──────────────────────────────
        choice = questionary.select(
            "Are you satisfied with the optimized prompt?",
            choices=[
                questionary.Choice("Yes — copy to clipboard & exit", value="y"),
                questionary.Choice("Edit — give feedback to refine", value="e"),
                questionary.Choice("No — discard & exit", value="n"),
            ],
        ).ask()

        if choice is None or choice == "n":
            console.print("[dim]Discarded. Goodbye![/]")
            return

        if choice == "y":
            # Copy to clipboard ───────────────────────────────────────────
            try:
                pyperclip.copy(optimized.strip())
                console.print(
                    Panel(
                        "[bold green]Optimized prompt copied to clipboard![/]",
                        border_style="green",
                    )
                )
            except pyperclip.PyperclipException:
                console.print(
                    "[yellow]Could not access the clipboard. "
                    "Here is the optimized prompt:[/]\n"
                )
                console.print(optimized.strip())
            return

        # choice == "e" — collect feedback ────────────────────────────────
        feedback = questionary.text(
            "What should be changed?",
            instruction="(e.g., 'Make it shorter', 'Add an example')",
        ).ask()
        if not feedback:
            console.print("[yellow]No feedback given. Keeping current prompt.[/]")
            try:
                pyperclip.copy(optimized.strip())
                console.print("[green]Copied current version to clipboard.[/]")
            except pyperclip.PyperclipException:
                pass
            return

        console.print(f"\n[dim]Re-optimizing with feedback:[/] {feedback}\n")


# ── CLI argument parsing ────────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptopt",
        description="PromptOpt — Optimize LLM prompts locally with Ollama.",
    )
    sub = parser.add_subparsers(dest="command")

    # config
    sub.add_parser("config", help="Configure default model and Ollama URL.")

    # optimize (default)
    opt_parser = sub.add_parser("optimize", help="Optimize a prompt (default).")
    opt_parser.add_argument(
        "-p",
        "--prompt",
        type=str,
        default=None,
        help="Pass the rough prompt directly (skip interactive input).",
    )
    opt_parser.add_argument(
        "-m",
        "--model",
        type=str,
        default=None,
        help="Override the Ollama model for this session.",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "config":
        run_config()
    elif args.command == "optimize":
        run_optimize(initial_prompt=args.prompt, model=args.model)
    else:
        # Default to optimize when no sub-command is given
        run_optimize()


if __name__ == "__main__":
    main()
