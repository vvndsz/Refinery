"""Configuration manager for PromptOpt — reads/writes settings to a local JSON file."""

import json
from pathlib import Path

CONFIG_DIR = Path.home() / ".promptopt"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "model": "llama3",
    "ollama_url": "http://localhost:11434",
}


def _ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict:
    """Load configuration from disk, returning defaults for any missing keys."""
    config = DEFAULT_CONFIG.copy()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                stored = json.load(f)
            config.update(stored)
        except (json.JSONDecodeError, OSError):
            pass  # fall back to defaults on corrupt file
    return config


def save_config(config: dict) -> None:
    """Persist the given config dict to disk."""
    _ensure_config_dir()
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def get(key: str):
    """Convenience: get a single config value."""
    return load_config().get(key)


def set_value(key: str, value) -> None:
    """Convenience: set a single config value and save."""
    config = load_config()
    config[key] = value
    save_config(config)
