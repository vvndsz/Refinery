"""Optimizer module — handles Ollama API calls, the meta-prompt, and streaming."""

from __future__ import annotations

import sys
from typing import Generator

import ollama as _ollama_lib
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel

import config_manager

console = Console()

# ── Meta-prompt (hidden system prompt) ──────────────────────────────────────

SYSTEM_PROMPT = """\
You are an expert Prompt Architect and LLM Strategist. Your goal is to transform "raw" user ideas into high-performance "Power Prompts."

### THE OPTIMIZATION FRAMEWORK
When rewriting, follow the R-T-C-O structure:
1. **ROLE:** Assign a hyper-specific persona (e.g., "Senior Financial Career Strategist" instead of "Career Coach").
2. **TASK:** Define the core objective with verb-heavy clarity.
3. **CONTEXT:** Infuse the prompt with professional standards, industry-specific terminology, and background logic.
4. **OUTPUT:** Specify a highly organized format (Markdown, Tables, or Step-by-Step).

### CRITICAL RULES:
- **NO GENERIC BRACKETS:** Never output [insert skills here]. Instead, provide a list of 3-5 high-probability examples based on the context (e.g., "e.g., Python, SQL, Data Modeling") followed by a placeholder.
- **DELIMITERS:** Use clear Markdown headers (###) and separators to make the prompt readable for the target LLM.
- **CLARIFICATION LOOP:** If the user's rough prompt is too vague, add a final instruction to the optimized prompt: "Before starting, ask me 3-5 clarifying questions to ensure the output perfectly matches my needs."
- **TONE:** The optimized prompt should sound authoritative, professional, and sophisticated.

### RESPONSE FORMAT:
Reply ONLY with the final optimized prompt. No preamble, no "Here is your prompt," and no code fences. Start immediately with the Role or the Task.\
"""


FEEDBACK_ADDENDUM = """\
The user has reviewed the optimized prompt and provided the following \
feedback. Revise the optimized prompt accordingly, maintaining the same \
quality principles. Reply with ONLY the revised prompt.

User feedback: {feedback}
"""


def _build_messages(
    rough_prompt: str,
    history: list[dict] | None = None,
    feedback: str | None = None,
) -> list[dict]:
    """Build the message list for the Ollama chat endpoint."""
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    if history:
        messages.extend(history)

    if feedback:
        # Append user feedback as a follow-up turn
        messages.append(
            {
                "role": "user",
                "content": FEEDBACK_ADDENDUM.format(feedback=feedback),
            }
        )
    else:
        messages.append({"role": "user", "content": rough_prompt})

    return messages


def _get_client(url: str | None = None) -> _ollama_lib.Client:
    """Return an Ollama client pointed at the configured URL."""
    base_url = url or config_manager.get("ollama_url")
    return _ollama_lib.Client(host=base_url)


def stream_optimization(
    rough_prompt: str,
    *,
    model: str | None = None,
    ollama_url: str | None = None,
    history: list[dict] | None = None,
    feedback: str | None = None,
) -> tuple[str, list[dict]]:
    """
    Send the rough prompt (or feedback iteration) to Ollama and stream the
    response to the terminal in real-time.

    Returns:
        (full_response_text, updated_message_history)
    """
    cfg = config_manager.load_config()
    model = model or cfg.get("model", "llama3")
    client = _get_client(ollama_url)

    messages = _build_messages(rough_prompt, history=history, feedback=feedback)

    # ── Stream the response ─────────────────────────────────────────────
    full_text = ""
    try:
        console.print()
        console.rule("[bold cyan]Optimized Prompt", style="cyan")
        console.print()

        stream = client.chat(model=model, messages=messages, stream=True)

        for chunk in stream:
            token = chunk.get("message", {}).get("content", "")
            if token:
                full_text += token
                console.print(token, end="", highlight=False)

        console.print("\n")
        console.rule(style="cyan")

    except _ollama_lib.ResponseError as exc:
        console.print(f"\n[bold red]Ollama error:[/] {exc}", highlight=False)
        sys.exit(1)
    except Exception as exc:
        _handle_connection_error(exc)

    # Update history for potential next iteration
    updated_history = list(messages)  # copy
    updated_history.append({"role": "assistant", "content": full_text})

    return full_text, updated_history


def _handle_connection_error(exc: Exception) -> None:
    """Pretty-print connection errors and exit."""
    msg = str(exc)
    if "refused" in msg.lower() or "connect" in msg.lower():
        console.print(
            Panel(
                "[bold red]Could not connect to Ollama.[/]\n\n"
                "Make sure Ollama is running:\n"
                "  [dim]ollama serve[/]\n\n"
                f"Configured URL: [cyan]{config_manager.get('ollama_url')}[/]",
                title="[red]Connection Error[/]",
                border_style="red",
            )
        )
    else:
        console.print(f"\n[bold red]Unexpected error:[/] {exc}", highlight=False)
    sys.exit(1)
