"""Optimizer module — handles Ollama API calls, lifecycle management, and streaming."""

from __future__ import annotations

import os
import sys
import subprocess
import time
import requests
from typing import Generator

import ollama as _ollama_lib
from rich.console import Console
from rich.panel import Panel

import config_manager

console = Console()

# ── Meta-prompt (The "Brain" of the Optimizer) ──────────────────────────────

SYSTEM_PROMPT = """\
You are an expert Prompt Architect and LLM Strategist. Your goal is to transform "raw" user ideas into high-performance "Power Prompts."

### THE OPTIMIZATION FRAMEWORK
When rewriting, follow the R-T-C-O structure:
1. **ROLE:** Assign a hyper-specific persona (e.g., "Senior Financial Career Strategist" instead of "Career Coach").
2. **TASK:** Define the core objective with verb-heavy clarity.
3. **CONTEXT:** Infuse the prompt with professional standards, industry-specific terminology, and background logic.
4. **OUTPUT:** Specify a highly organized format (Markdown, Tables, or Step-by-Step).

### CRITICAL RULES:
- **NO GENERIC BRACKETS:** Never output [insert skills here]. Instead, provide a list of 3-5 high-probability examples based on the context.
- **DELIMITERS:** Use clear Markdown headers (###) to make the prompt readable for the target LLM.
- **CLARIFICATION LOOP:** Always add: "Before starting, ask me 3-5 clarifying questions to ensure the output perfectly matches my needs."
- **TONE:** Authority-driven, professional, and sophisticated.

### RESPONSE FORMAT:
Reply ONLY with the final optimized prompt. No preamble, no explanation, no code fences. Start immediately with the Role or Task.\
"""

FEEDBACK_ADDENDUM = """\
The user has reviewed the optimized prompt and provided feedback. Revise the prompt accordingly. 
Reply with ONLY the revised prompt.

User feedback: {feedback}
"""

# ── Lifecycle Management ──────────────────────────────────────────────────

def ensure_ollama_running():
    """Checks if Ollama is active; if not, starts it hidden in the background."""
    url = config_manager.load_config().get("ollama_url", "http://localhost:11434")
    try:
        # Ping the tags endpoint to see if service is up
        requests.get(f"{url}/api/tags", timeout=1)
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        console.print("[yellow][!] Ollama is not active. Starting local server...[/]")
        
        # Start 'ollama serve' as a background process
        # creationflags=subprocess.CREATE_NO_WINDOW ensures no extra CMD window pops up on Windows
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        # Polling: wait for the server to become responsive
        for _ in range(10):
            time.sleep(1.5)
            try:
                requests.get(f"{url}/api/tags", timeout=1)
                console.print("[green][+] Ollama is ready![/]\n")
                return
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                continue
        
        console.print("[bold red]Error: Could not start Ollama automatically. Please run 'ollama serve' manually.[/]")
        sys.exit(1)

def shutdown_ollama():
    """Forces Ollama to close to free up system RAM."""
    if os.name == 'nt':
        # Forcefully terminate ollama.exe on Windows
        os.system("taskkill /f /im ollama.exe >nul 2>&1")
        console.print("[dim italic]Ollama process freed from memory.[/]")

# ── Core Optimization Logic ───────────────────────────────────────────────

def _build_messages(rough_prompt: str, history: list[dict] | None = None, feedback: str | None = None) -> list[dict]:
    """Prepares the message list for the chat completion."""
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    
    if history:
        messages.extend(history)

    if feedback:
        messages.append({"role": "user", "content": FEEDBACK_ADDENDUM.format(feedback=feedback)})
    else:
        messages.append({"role": "user", "content": rough_prompt})
    return messages

def stream_optimization(
    rough_prompt: str,
    *,
    model: str | None = None,
    ollama_url: str | None = None,
    history: list[dict] | None = None,
    feedback: str | None = None,
) -> tuple[str, list[dict]]:
    """Sends prompt to Ollama and streams the optimized result to the UI."""
    
    # Check if we need to wake up the engine first
    ensure_ollama_running()

    cfg = config_manager.load_config()
    model = model or cfg.get("model", "llama3")
    base_url = ollama_url or cfg.get("ollama_url", "http://localhost:11434")
    client = _ollama_lib.Client(host=base_url)

    messages = _build_messages(rough_prompt, history=history, feedback=feedback)
    full_text = ""

    try:
        console.print()
        console.rule("[bold cyan]Optimizing Your Prompt", style="cyan")
        console.print()

        stream = client.chat(model=model, messages=messages, stream=True)
        for chunk in stream:
            token = chunk.get("message", {}).get("content", "")
            if token:
                full_text += token
                console.print(token, end="", highlight=False)

        console.print("\n")
        console.rule(style="cyan")

    except Exception as exc:
        _handle_error(exc)

    updated_history = list(messages)
    updated_history.append({"role": "assistant", "content": full_text})
    return full_text, updated_history

def _handle_error(exc: Exception) -> None:
    """Standardized error reporting for the module."""
    console.print(Panel(f"[bold red]Error:[/] {exc}", title="[red]Execution Failed[/]", border_style="red"))
    sys.exit(1)