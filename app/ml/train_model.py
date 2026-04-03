from __future__ import annotations
import json
from pathlib import Path
import joblib
from sklearn.linear_model import LogisticRegression

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_FILE = BASE_DIR / "data" / "training_rows.jsonl"
MODEL_FILE = BASE_DIR / "data" / "model.joblib"

def main():
    if not DATA_FILE.exists():
        print("No training_rows.jsonl found."); return
    X = []; y = []
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        features = row.get("features")
        result = row.get("result")
        if not features or result is None:
            continue
        X.append(features)
        y.append(1 if str(result).upper() == "HOME_WIN" else 0)
    if len(X) < 20:
        print("Need at least 20 settled rows for training."); return
    model = LogisticRegression(max_iter=1000)
    model.fit(X, y)
    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    print(f"Model saved to {MODEL_FILE}")

if __name__ == "__main__":
    main()
