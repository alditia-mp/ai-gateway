import os

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

import db

app = FastAPI()
db.setup()

PROVIDERS = [
    ("utama", os.getenv("PRIMARY_URL", "http://localhost:8001/generate")),
    ("cadangan", os.getenv("BACKUP_URL", "http://localhost:8002/generate")),
]

TEAMS = {
    "key-cs": {"name": "Tim CS", "limit": 3},
    "key-hr": {"name": "Tim HR", "limit": 5},
}


class Question(BaseModel):
    message: str


@app.post("/v1/chat")
def chat(q: Question, x_api_key: str = Header()):
    team = TEAMS.get(x_api_key)
    if team is None:
        raise HTTPException(status_code=401, detail="API key tidak dikenal")

    answer = db.cache_get(x_api_key, q.message)
    if answer is not None:
        db.add_log(team["name"], "cache")
        return {"team": team["name"], "provider": "cache", "answer": answer}

    if not db.take_quota(x_api_key, team["limit"]):
        raise HTTPException(status_code=429, detail="Kuota tim sudah habis")

    for name, url in PROVIDERS:
        try:
            response = httpx.post(url, json={"message": q.message}, timeout=5)
            response.raise_for_status()
            answer = response.json()["answer"]
            db.cache_put(x_api_key, q.message, answer)
            db.add_log(team["name"], name)
            return {"team": team["name"], "provider": name, "answer": answer}
        except httpx.HTTPError:
            print(f"AI {name} gagal, coba berikutnya")

    db.refund_quota(x_api_key)
    raise HTTPException(status_code=503, detail="Semua AI sedang tidak bisa diakses")


@app.get("/v1/usage")
def get_usage():
    return db.get_logs()