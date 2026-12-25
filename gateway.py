import json
import os

import boto3
import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

import alert
import db

app = FastAPI()
db.setup()

PROVIDERS = [
    ("utama", os.getenv("PRIMARY_URL", "http://localhost:8001/generate")),
    ("cadangan", os.getenv("BACKUP_URL", "http://localhost:8002/generate")),
]


def load_teams():
    # Di AWS diambil dari Parameter Store, di laptop dari environment variable.
    name = os.getenv("API_KEYS_PARAMETER")
    if name:
        ssm = boto3.client("ssm", region_name="ap-southeast-2")
        result = ssm.get_parameter(Name=name, WithDecryption=True)
        return json.loads(result["Parameter"]["Value"])
    return json.loads(os.environ["API_KEYS"])


TEAMS = load_teams()


class Question(BaseModel):
    message: str


@app.post("/v1/chat")
def chat(q: Question, x_api_key: str = Header()):
    team = TEAMS.get(x_api_key)
    if team is None:
        raise HTTPException(status_code=401, detail="API key tidak dikenal")

    # Yang disimpan di database nama tim, bukan API key.
    answer = db.cache_get(team["name"], q.message)
    if answer is not None:
        db.add_log(team["name"], "cache")
        return {"team": team["name"], "provider": "cache", "answer": answer}

    if not db.take_quota(team["name"], team["limit"]):
        raise HTTPException(status_code=429, detail="Kuota tim sudah habis")

    for name, url in PROVIDERS:
        try:
            response = httpx.post(url, json={"message": q.message}, timeout=5)
            response.raise_for_status()
            answer = response.json()["answer"]
            db.cache_put(team["name"], q.message, answer)
            db.add_log(team["name"], name)
            return {"team": team["name"], "provider": name, "answer": answer}
        except httpx.HTTPError:
            print(f"AI {name} gagal, coba berikutnya")
            alert.ai_failed(name)

    db.refund_quota(team["name"])
    raise HTTPException(status_code=503, detail="Semua AI sedang tidak bisa diakses")


@app.get("/v1/usage")
def get_usage():
    return db.get_logs()