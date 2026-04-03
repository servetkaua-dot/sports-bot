# Sports Signal Bot v5 — Real Odds + Value + VIP + ML

## What is included
- hybrid worker
- cache refresh in background
- real odds integration (The Odds API)
- value edge calculation
- VIP tiers
- training row storage
- trainable logistic regression model

## Required env
```env
TELEGRAM_BOT_TOKEN=...
ODDS_API_KEY=...
THESPORTSDB_API_KEY=123
ENABLE_REAL_ODDS=true
```

## Local
```bash
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m app.jobs.run_hybrid_worker
```

## Train ML
```bash
python -m app.ml.train_model
```

## Render
Use Background Worker.

Build:
```bash
pip install -r requirements.txt
```

Start:
```bash
python -m app.jobs.run_hybrid_worker
```

Environment:
- TELEGRAM_BOT_TOKEN
- ODDS_API_KEY
- THESPORTSDB_API_KEY
- PYTHON_VERSION=3.11.9

## Notes
- If real odds are unavailable, synthetic benchmark odds are used.
- ML becomes useful after enough settled rows are collected.
