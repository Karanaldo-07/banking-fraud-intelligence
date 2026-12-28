"""Chronological model comparison and queue design."""

import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from source import CACHE, acquire

V = [f"V{i}" for i in range(1, 29)]


def validate(df):
    if list(df) != ["Time", *V, "Amount", "Class"] or not np.isfinite(df.values).all():
        raise ValueError("Unexpected schema or missing values")
    if not df.Class.isin([0, 1]).all() or (df[["Amount", "Time"]] < 0).any().any():
        raise ValueError("Bad class, amount or clock")
    return (
        df.drop_duplicates().sort_values("Time", kind="stable").reset_index(drop=True)
    )


def features(df):
    # Exclude the clock to avoid learning the collection window.
    return df[V].assign(log_amount=np.log1p(df.Amount))


def choose(y, s):
    p, r, t = precision_recall_curve(y, s)
    f = 2 * p[:-1] * r[:-1] / np.maximum(p[:-1] + r[:-1], 1e-12)
    return float(t[f.argmax()])


def measure(y, s, t):
    tn, fp, fn, tp = map(int, confusion_matrix(y, s >= t, labels=[0, 1]).ravel())
    return dict(
        threshold=float(t),
        precision=tp / max(1, tp + fp),
        recall=tp / max(1, tp + fn),
        f1=2 * tp / max(1, 2 * tp + fp + fn),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        alerts=tp + fp,
    )


def explain(bundle, row):
    # One-at-a-time reference substitutions. These effects need not add up.
    x = features(pd.DataFrame([row]))
    probes = np.repeat(x.to_numpy(), len(x.columns) + 1, axis=0)
    np.fill_diagonal(probes[1:], bundle["median"])
    scores = bundle["model"].predict_proba(pd.DataFrame(probes, columns=x.columns))[
        :, 1
    ]
    effects = sorted(
        zip(x.columns, scores[0] - scores[1:]), key=lambda pair: -abs(pair[1])
    )
    return dict(
        score=float(scores[0]),
        alert=bool(scores[0] >= bundle["cut"]),
        drivers={k: float(v) for k, v in effects[:5]},
    )


def main():
    raw = pd.read_csv(acquire(), compression="zip")
    df = validate(raw)
    train = df[df.Time < 86400]
    valid = df[df.Time.between(86400, 129599)]
    test = df[df.Time >= 129600]
    models = {
        "Prior": None,
        "Balanced logit": make_pipeline(
            StandardScaler(),
            LogisticRegression(class_weight="balanced", max_iter=600, random_state=42),
        ),
        "Boosted trees": HistGradientBoostingClassifier(
            max_iter=95,
            max_leaf_nodes=12,
            min_samples_leaf=35,
            learning_rate=0.07,
            l2_regularization=2,
            early_stopping=False,
            random_state=42,
        ),
    }
    results = []
    fitted = {}
    for name, m in models.items():
        logging.info("Evaluating %s", name)
        if m is not None:
            m.fit(features(train), train.Class)
        score = (
            m.predict_proba(features(valid))[:, 1]
            if m is not None
            else np.full(len(valid), train.Class.mean())
        )
        t = choose(valid.Class, score)
        results.append(
            dict(
                model=name,
                ap=average_precision_score(valid.Class, score),
                **measure(valid.Class, score, t),
            )
        )
        fitted[name] = (m, t)
    best = max(results, key=lambda x: x["ap"])
    m, t = fitted[best["model"]]
    s = m.predict_proba(features(test))[:, 1]
    final = dict(ap=average_precision_score(test.Class, s), **measure(test.Class, s, t))
    bundle = dict(model=m, cut=t, median=features(train).median().values)
    joblib.dump(bundle, CACHE / "model.joblib")
    grid = np.unique(
        np.r_[t, np.quantile(s, np.linspace(0.98, 1, 41)), np.linspace(0.01, 0.99, 25)]
    )
    hourly = (
        df.assign(hour=df.Time.floordiv(3600).astype(int))
        .groupby("hour")
        .agg(
            volume=("Class", "size"),
            frauds=("Class", "sum"),
            median_amount=("Amount", "median"),
        )
    )
    errors = (
        test.assign(score=s)
        .assign(
            result=np.select(
                [(s >= t) & test.Class.eq(0), (s < t) & test.Class.eq(1)],
                ["False alert", "Miss"],
                default="Correct",
            )
        )
        .groupby("result")
        .Amount.agg(["size", "median"])
    )
    report = dict(
        raw=len(raw),
        duplicates=len(raw) - len(df),
        missing=int(raw.isna().sum().sum()),
        positives=int(df.Class.sum()),
        splits=[[len(d), int(d.Class.sum())] for d in (train, valid, test)],
        validation=results,
        selected=best["model"],
        test=final,
        curve=[measure(test.Class, s, x) for x in grid],
        hourly=hourly.reset_index().to_dict("records"),
        errors=errors.to_dict("index"),
    )
    Path("report.json").write_text(json.dumps(report, indent=2))
    print(best["model"], final)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with threadpool_limits(limits=3):
        main()
