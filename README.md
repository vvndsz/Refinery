# PromptOpt

A local CLI tool that transforms rough ideas into high-performance LLM prompts using [Ollama](https://ollama.com). No API keys, no cloud — everything runs on your machine.

## Features

- **Smart Optimization** — Rewrites prompts using a structured R-T-C-O framework (Role, Task, Context, Output)
- **Real-time Streaming** — Watch the optimized prompt generate token-by-token in your terminal
- **Feedback Loop** — Iteratively refine results with natural-language feedback
- **Clipboard Integration** — Copies the final prompt to your clipboard automatically
- **Configurable** — Choose any Ollama model and server URL

## Prerequisites

- **Python 3.10+**
- **[Ollama](https://ollama.com)** installed and running (`ollama serve`)
- A downloaded model (e.g. `ollama pull llama3`)

## Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/prompt-optimizer.git
cd prompt-optimizer

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Optimize a prompt (interactive)

```bash
python main.py
```

You'll be asked to enter your rough prompt, then PromptOpt will stream an optimized version. You can:

- **Accept** — copies the result to your clipboard
- **Edit** — provide feedback and iterate
- **Discard** — exit without copying

### Optimize with inline arguments

```bash
python main.py optimize -p "write a cover letter for a data science job" -m mistral
```

| Flag | Description |
|------|-------------|
| `-p`, `--prompt` | Pass the rough prompt directly (skips interactive input) |
| `-m`, `--model` | Override the Ollama model for this session |

### Configure defaults

```bash
python main.py config
```

Sets the default Ollama model and server URL. Configuration is stored in `~/.promptopt/config.json`.

## Configuration

| Key | Default | Description |
|-----|---------|-------------|
| `model` | `llama3` | Ollama model to use |
| `ollama_url` | `http://localhost:11434` | Ollama server address |

## Project Structure

```
├── main.py            # CLI entry point & interactive loop
├── optimizer.py       # Ollama API calls, meta-prompt & streaming
├── config_manager.py  # JSON config read/write (~/.promptopt/)
└── requirements.txt   # Python dependencies
```

## Dependencies

- [ollama](https://pypi.org/project/ollama/) — Ollama Python client
- [rich](https://pypi.org/project/rich/) — Beautiful terminal formatting
- [questionary](https://pypi.org/project/questionary/) — Interactive CLI prompts
- [pyperclip](https://pypi.org/project/pyperclip/) — Cross-platform clipboard access

## License

MIT
