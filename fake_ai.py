from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Question(BaseModel):
    message: str

@app.post("/generate")
def generate(q: Question):
    return {"answer": f"Jawaban palsu untuk: {q.message}"}