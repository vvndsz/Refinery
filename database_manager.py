import sqlite3
from datetime import datetime

DB_NAME = "prompt_history.db"

def init_db():
    """Initializes the database and creates the history table if it doesn't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            rough_prompt TEXT,
            optimized_prompt TEXT,
            model_used TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_prompt(rough, optimized, model):
    """Saves a successful optimization entry to the database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO history (timestamp, rough_prompt, optimized_prompt, model_used) VALUES (?, ?, ?, ?)",
        (timestamp, rough, optimized, model)
    )
    conn.commit()
    conn.close()

def get_history(limit=10):
    """Retrieves the last N prompts from the database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT timestamp, rough_prompt, optimized_prompt, model_used FROM history ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows