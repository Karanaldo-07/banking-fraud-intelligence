# Learning guide · Card Fraud Detection and Alert Prioritization

Start with Python functions, DataFrame indexing, HTTP and basic probability. Review scikit-learn, class weighting, precision–recall analysis, joblib. Keep a copy of the baseline report before experimenting.

## 1. Understand the observation

The September 2013 sample covers two days and 284,807 transactions. Time, amount, 28 PCA components and a binary label have zero missing cells. Removing 1,081 identical rows leaves 473 positives. Identical transactions could be distinct events, so this assumption can change prevalence.

## 2. Trace the code in execution order

- `source.py` checks the SHA-256 digest before replacing a cached snapshot.
- `pipeline.py` builds [report.json](report.json). `/predict` and `/batch` use the locally trained model.
- `app.py` serves the report and local Plotly bundle. `index.html` handles interaction and chart updates.
- `test_*.py` contains automated checks. GitHub Actions runs pytest without downloading raw data.

## 3. Work through the reasoning

Use seconds 0–86,399 for training (144,236 rows), the next 12 hours for validation (47,292) and the rest for testing (92,198). Exclude time, apply log1p to amount and retain V1–V28. Compare a constant prior, balanced standardized logistic regression and histogram gradient boosting. Validation average precision was 0.00184, 0.7708 and 0.7444 respectively. Select the logistic model by average precision and freeze its maximum-validation-F1 cutoff of 0.9999935937. Class weights shift the score scale. This is a ranking score, not a calibrated probability.

**7. Why avoid accuracy?**

Flagging nothing gets nearly every transaction right but catches zero fraud.

**8. How do you compute precision?**

Divide 64 true alerts by 75 alerts.

**9. What is recall?**

Divide 64 detected frauds by all 114 frauds in the test window.

**10. What is F1?**

The harmonic mean of precision and recall. It ignores monetary costs.



## 4. Run your own copy

From a clean checkout in Windows PowerShell, use Python 3.12 and run these commands in order.

```powershell
uv venv --python 3.12 --seed
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python pipeline.py
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m uvicorn app:app --port 8000
```

Install uv first or use `python -m venv .venv` with Python 3.12 instead of line one. On Linux use `python3.12 -m venv .venv` and `.venv/bin/python`. Open [the dashboard](http://127.0.0.1:8000) and [interactive API docs](http://127.0.0.1:8000/docs). Stop with Ctrl+C. The report is included for quick viewing. Run the pipeline before testing all features. Use `python source.py` in the activated environment to refresh the pinned input. Investigate any checksum change before updating it. Restart the server after rebuilding. Only load artifacts generated locally. The container downloads the pinned dataset and trains at startup. The Docker job in GitHub Actions checks permissions, training and the live service.

Move the threshold slider, then restore the validation setting. In Score a transaction, try a synthetic vector. POST /predict accepts an amount and 28 ordered components. POST /batch accepts 1–100 such objects. The five largest signed changes compare the score with one feature reset to its training median.

## 5. Exercises

1. Reconstruct F1 from the four confusion counts.
2. Set the slider to its lowest value and record the extra alerts per additional fraud.
3. Refit without class weights and compare validation average precision.
4. Compare cost-weighted cutoffs on a new validation period with a fixed daily review budget.

## Self-check

- [ ] I can sketch ULB card data → Quality checks → Time splits → Model selection → Queue and API from memory.
- [ ] I can explain the denominator behind this result — Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives.
- [ ] I can change one input, predict the direction of the change and test it.
- [ ] I can explain the main caveat in my own words — Portfolio prototype only. Two days cannot establish stability. PCA obscures meaning and its upstream fit cannot be audited here. Median substitution shows sensitivity, not causation. No live banking use.
