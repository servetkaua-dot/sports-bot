from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
CACHE_FILE = DATA_DIR / "matches_cache.json"
HISTORY_FILE = DATA_DIR / "predictions_history.json"
TRAIN_ROWS_FILE = DATA_DIR / "training_rows.jsonl"
DATA_DIR.mkdir(parents=True, exist_ok=True)

def load_cache() -> dict:
    if not CACHE_FILE.exists():
        return {"updated_at": "", "sports": {}, "top_signals": []}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"updated_at": "", "sports": {}, "top_signals": []}

def save_cache(payload: dict) -> None:
    payload["updated_at"] = datetime.utcnow().isoformat()
    CACHE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

def load_history() -> list[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []

def save_history(items: list[dict]) -> None:
    HISTORY_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

def append_training_row(row: dict) -> None:
    with TRAIN_ROWS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
