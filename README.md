# Card Fraud Detection and Alert Prioritization

A review team has limited capacity. This prototype ranks anonymized transactions and shows how many false alarms and missed frauds accompany each cutoff.

**Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives.**

![Running dashboard](dashboard.png)

## What the analysis supports

Recall fell from 75.9% on validation to 56.1% on test. False alerts had a median amount of 538.71 versus 14.85 for missed frauds. Review workload and missed value separately before setting a cost policy.

## Pipeline

```mermaid
flowchart LR
  N0["ULB card data"] --> N1["Quality checks"] --> N2["Time splits"] --> N3["Model selection"] --> N4["Queue and API"]
```

Use seconds 0–86,399 for training (144,236 rows), the next 12 hours for validation (47,292) and the rest for testing (92,198). Exclude time, apply log1p to amount and retain V1–V28. Compare a constant prior, balanced standardized logistic regression and histogram gradient boosting. Validation average precision was 0.00184, 0.7708 and 0.7444 respectively. Select the logistic model by average precision and freeze its maximum-validation-F1 cutoff of 0.9999935937. Class weights shift the score scale. This is a ranking score, not a calibrated probability.

**Stack** — Python 3.12, pandas, NumPy, FastAPI, Plotly, pytest, scikit-learn, class weighting, precision–recall analysis, joblib.

## Data and attribution

[MLG, Université Libre de Bruxelles • European card transactions • ODbL / DbCL](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)

The September 2013 sample covers two days and 284,807 transactions. Time, amount, 28 PCA components and a binary label have zero missing cells. Removing 1,081 identical rows leaves 473 positives. Identical transactions could be distinct events, so this assumption can change prevalence.

[ODbL](https://opendatacommons.org/licenses/odbl/1-0/) and [DbCL](https://opendatacommons.org/licenses/dbcl/1-0/). Keep attribution and apply database share-alike obligations when distributing adapted databases. These terms cover data and applicable derivatives separately from the MIT code license. Only aggregate results are tracked. The raw download stays in `.cache`.

## Run locally

From a clean checkout in Windows PowerShell, use Python 3.12 and run these commands in order.

```powershell
uv venv --python 3.12 --seed
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python pipeline.py
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m uvicorn app:app --port 8000
```

Install uv first or use `python -m venv .venv` with Python 3.12 instead of line one. On Linux use `python3.12 -m venv .venv` and `.venv/bin/python`. Open [the dashboard](http://127.0.0.1:8000) and [interactive API docs](http://127.0.0.1:8000/docs). Stop with Ctrl+C. The report is included for quick viewing. Run the pipeline before testing all features. Use `python source.py` in the activated environment to refresh the pinned input. Investigate any checksum change before updating it. Restart the server after rebuilding. Only load artifacts generated locally. The container downloads the pinned dataset and trains at startup. The Docker job in GitHub Actions checks permissions, training and the live service.

GitHub Actions runs `python pipeline.py` before pytest. The pipeline downloads the checksum-pinned dataset and trains the model from scratch. The job checks the generated files and fails if any test skips or if `test_batch` is missing. To exercise batch scoring locally, run the pipeline first with network access. The files under `.cache/` stay on the runner.

Move the threshold slider, then restore the validation setting. In Score a transaction, try a synthetic vector. POST /predict accepts an amount and 28 ordered components. POST /batch accepts 1–100 such objects. The five largest signed changes compare the score with one feature reset to its training median.

## Validation and scope

Local pytest run — 5 passed with warnings treated as errors. Edge was used to exercise the local interface. Hosted checks run separately. Portfolio prototype only. Two days cannot establish stability. PCA obscures meaning and its upstream fit cannot be audited here. Median substitution shows sensitivity, not causation. No live banking use.

**Next experiment** — Compare cost-weighted cutoffs on a new validation period with a fixed daily review budget.

## Repository map

- `source.py` checks the SHA-256 digest before replacing a cached snapshot.
- `pipeline.py` builds [report.json](report.json). `/predict` and `/batch` use the locally trained model.
- `app.py` serves the report and local Plotly bundle. `index.html` handles interaction and chart updates.
- `test_*.py` contains automated checks. GitHub Actions runs pytest without downloading raw data.

[Learning path](LEARNING_GUIDE.md) · [Interview practice](INTERVIEW_GUIDE.md) · [Résumé notes](RESUME_GUIDE.md)

[Karan Sampat Bise](https://github.com/Karanaldo-07) · [MIT code license](LICENSE)

**Machine Learning Project** · Personal portfolio work. AI tools supported development and documentation.


## Docker startup and verification

Run from the repository root with Docker and network access. The image starts as `analyst`. Application code stays root-owned. Only the cache directory and the initially empty report are writable by the service under `/app`. The public dataset is checksum-verified before training. The API becomes available once training finishes.

```sh
docker build -t fraud-demo .
docker run --rm -p 127.0.0.1:8000:8000 fraud-demo
```

In a second terminal, run `python smoke.py` to wait for the report and exercise the dashboard, scoring and invalid-input handling. Use `python smoke.py 8080` if you publish on port 8080 instead. Stop the container with Ctrl+C. The disposable run discards its model and data when stopped.
