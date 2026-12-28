import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app import CACHE, app
from pipeline import V, choose, features, measure, validate

client = TestClient(app)


def test_threshold():
    y = [0, 0, 1, 1]
    s = np.array([0.1, 0.2, 0.3, 0.4])
    assert choose(y, s) == 0.3 and measure(y, s, 0.3)["f1"] == 1
    assert measure(y, s, 0.9)["fn"] == 2


def test_quality():
    df = pd.DataFrame([[1] * 31] * 2, columns=["Time", *V, "Amount", "Class"])
    assert len(validate(df)) == 1
    assert list(features(df)) == V + ["log_amount"]
    with pytest.raises(ValueError):
        validate(df.assign(Amount=-1))


def test_contract():
    assert client.get("/").status_code == 200
    assert (
        client.post("/predict", json={"components": [], "amount": 1}).status_code == 422
    )
    assert client.post("/batch", json=[]).status_code == 422


def test_report():
    d = client.get("/report").json()
    x = d["test"]
    assert x["tp"] + x["fn"] == d["splits"][2][1]
    assert x["precision"] == pytest.approx(x["tp"] / x["alerts"])
    assert x["threshold"] == max(d["validation"], key=lambda v: v["ap"])["threshold"]


@pytest.mark.skipif(
    not (CACHE / "model.joblib").exists(), reason="requires local training"
)
def test_batch():
    tx = {"amount": 20, "components": [0] * 28}
    r = client.post("/predict", json=tx).json()
    assert len(r["drivers"]) == 5 and 0 <= r["score"] <= 1
    assert client.post("/batch", json=[tx, tx]).json() == [r, r]
