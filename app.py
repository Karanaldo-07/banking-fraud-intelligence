from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from plotly.offline import get_plotlyjs

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Banking fraud • Alert triage")


@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")


@app.get("/plotly.js")
def plotly():
    return Response(get_plotlyjs(), media_type="application/javascript")


@app.get("/report")
def report():
    path = ROOT / "report.json"
    if not path.exists():
        raise HTTPException(503, "Run python pipeline.py")
    return FileResponse(path)


from functools import lru_cache

import joblib
from pydantic import BaseModel, Field, FiniteFloat

from pipeline import CACHE, V, explain


class Transaction(BaseModel):
    amount: FiniteFloat = Field(ge=0, le=1e9)
    components: list[FiniteFloat] = Field(min_length=28, max_length=28)


@lru_cache
def artifact():
    path = CACHE / "model.joblib"
    if not path.is_file():
        raise HTTPException(503, "Train model first")
    return joblib.load(path)


@app.post("/predict")
def predict(tx: Transaction):
    return explain(artifact(), dict(Amount=tx.amount, **dict(zip(V, tx.components))))


@app.post("/batch")
def batch(rows: list[Transaction]):
    if not 1 <= len(rows) <= 100:
        raise HTTPException(422, "Send 1 to 100 transactions")
    return [predict(row) for row in rows]
