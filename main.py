from fastapi import FastAPI
import threading
import subprocess

app = FastAPI()


@app.get("/")
def read_root():
    return {"status": "bot is running"}


def run_bot():
    subprocess.Popen(["python", "-m", "app.jobs.run_hybrid_worker"])


threading.Thread(target=run_bot, daemon=True).start()