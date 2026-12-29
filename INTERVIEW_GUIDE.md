# Interview guide · Card Fraud Detection and Alert Prioritization

## 30 seconds

A review team has limited capacity. This prototype ranks anonymized transactions and shows how many false alarms and missed frauds accompany each cutoff. Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives. Recall fell from 75.9% on validation to 56.1% on test. False alerts had a median amount of 538.71 versus 14.85 for missed frauds. Review workload and missed value separately before setting a cost policy.

## Two-minute walkthrough

Rank rare card transactions for analyst review and measure the workload at different thresholds. The September 2013 sample covers two days and 284,807 transactions. Time, amount, 28 PCA components and a binary label have zero missing cells. Removing 1,081 identical rows leaves 473 positives. Identical transactions could be distinct events, so this assumption can change prevalence.

Use seconds 0–86,399 for training (144,236 rows), the next 12 hours for validation (47,292) and the rest for testing (92,198). Exclude time, apply log1p to amount and retain V1–V28. Compare a constant prior, balanced standardized logistic regression and histogram gradient boosting. Validation average precision was 0.00184, 0.7708 and 0.7444 respectively. Select the logistic model by average precision and freeze its maximum-validation-F1 cutoff of 0.9999935937. Class weights shift the score scale. This is a ranking score, not a calibrated probability.

Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives. Recall fell from 75.9% on validation to 56.1% on test. False alerts had a median amount of 538.71 versus 14.85 for missed frauds. Review workload and missed value separately before setting a cost policy. Portfolio prototype only. Two days cannot establish stability. PCA obscures meaning and its upstream fit cannot be audited here. Median substitution shows sensitivity, not causation. No live banking use.

I would open the application and demonstrate the following workflow. Move the threshold slider, then restore the validation setting. In Score a transaction, try a synthetic vector. POST /predict accepts an amount and 28 ordered components. POST /batch accepts 1–100 such objects. The five largest signed changes compare the score with one feature reset to its training median.

## Trace the implementation

ULB card data → Quality checks → Time splits → Model selection → Queue and API

- `source.py` checks the SHA-256 digest before replacing a cached snapshot.
- `pipeline.py` builds [report.json](report.json). `/predict` and `/batch` use the locally trained model.
- `app.py` serves the report and local Plotly bundle. `index.html` handles interaction and chart updates.
- `test_*.py` contains automated checks. GitHub Actions runs pytest without downloading raw data.

## Questions to answer at the keyboard

**1. What decision does the application support?**

Rank rare card transactions for analyst review and measure the workload at different thresholds.

**2. Where does the evidence come from?**

The September 2013 sample covers two days and 284,807 transactions. Time, amount, 28 PCA components and a binary label have zero missing cells. Removing 1,081 identical rows leaves 473 positives. Identical transactions could be distinct events, so this assumption can change prevalence.

**3. How does a raw observation reach the screen?**

ULB card data → Quality checks → Time splits → Model selection → Queue and API. The UI reads the generated report through /report.

**4. Why use a separate pipeline?**

A dashboard interaction should not trigger a new download or change the benchmark. The saved report gives everyone the same starting point.

**5. How can you detect an upstream change?**

source.check hashes the file, then compares it with the pinned digest. Inspect any mismatch before changing the pin.

**6. Why use FastAPI and Plotly together?**

FastAPI provides a typed HTTP boundary and a local JavaScript bundle. Plotly lets the reader inspect points without rerunning Python.

**7. Why avoid accuracy?**

Flagging nothing gets nearly every transaction right but catches zero fraud.

**8. How do you compute precision?**

Divide 64 true alerts by 75 alerts.

**9. What is recall?**

Divide 64 detected frauds by all 114 frauds in the test window.

**10. What is F1?**

The harmonic mean of precision and recall. It ignores monetary costs.

**11. How does average precision summarize PR area?**

It weights precision by increments of recall across ranked thresholds. It differs from trapezoidal interpolation.

**12. Why such a high cutoff?**

Class weighting and strong signals push scores toward one. Validation chooses the cutoff, not a universal probability rule.

**13. Where is leakage prevented?**

Time assigns rows before fitting the scaler or model. The pipeline learns scaling from training only.

**14. Why use log1p?**

It compresses large amounts while retaining zero.

**15. What does choose do with the last PR point?**

It drops the extra endpoint because it has no corresponding threshold.

**16. Can I add up the driver scores?**

No. They are separate what-if changes evaluated on a nonlinear score scale.

**17. How would you read a negative effect?**

The observed value lowers the model score relative to its training median.

**18. Why limit batch size?**

Each row generates 30 probes. A bound keeps a single request from doing unbounded work.

**19. What did the measured run show?**

Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives.

**20. What would you tell a stakeholder?**

Recall fell from 75.9% on validation to 56.1% on test. False alerts had a median amount of 538.71 versus 14.85 for missed frauds. Review workload and missed value separately before setting a cost policy.

**21. What restricts generalization?**

Portfolio prototype only. Two days cannot establish stability. PCA obscures meaning and its upstream fit cannot be audited here. Median substitution shows sensitivity, not causation. No live banking use.

**22. What alternative would you try?**

Compare cost-weighted cutoffs on a new validation period with a fixed daily review budget.

**23. How do you verify a change?**

Run pytest, rebuild the report and compare both totals and denominators against the committed result. Reconstruct F1 from the four confusion counts.

**24. How do you know the demo is using your new result?**

Restart the process, download /report and compare it with report.json. Set the slider to its lowest value and record the extra alerts per additional fraud.

## Reproduce

From a clean checkout in Windows PowerShell, use Python 3.12 and run these commands in order.

```powershell
uv venv --python 3.12 --seed
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python pipeline.py
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m uvicorn app:app --port 8000
```

Install uv first or use `python -m venv .venv` with Python 3.12 instead of line one. On Linux use `python3.12 -m venv .venv` and `.venv/bin/python`. Open [the dashboard](http://127.0.0.1:8000) and [interactive API docs](http://127.0.0.1:8000/docs). Stop with Ctrl+C. The report is included for quick viewing. Run the pipeline before testing all features. Use `python source.py` in the activated environment to refresh the pinned input. Investigate any checksum change before updating it. Restart the server after rebuilding. Only load artifacts generated locally. The container downloads the pinned dataset and trains at startup. The Docker job in GitHub Actions checks permissions, training and the live service.
