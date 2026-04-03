from __future__ import annotations
from pathlib import Path
import joblib

BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_FILE = BASE_DIR / "data" / "model.joblib"

def load_model():
    if not MODEL_FILE.exists():
        return None
    try:
        return joblib.load(MODEL_FILE)
    except Exception:
        return None

def predict_model_prob(model, features: list[float]) -> float | None:
    if model is None:
        return None
    try:
        proba = model.predict_proba([features])[0][1]
        return float(proba)
    except Exception:
        return None
