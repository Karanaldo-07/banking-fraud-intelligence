# Banking fraud detection and alert triage

A review team has limited capacity. This prototype ranks anonymized transactions and shows how many false alarms and missed frauds accompany each cutoff.

List under personal projects. This is AI-assisted work. Use these bullets after reproducing the results and checking that you can explain the code. No employment or production deployment is implied.

- Developed a chronological fraud benchmark on 284,807 raw card transactions.
- Evaluated three approaches and measured 85.3% precision at 56.1% recall on the final period.
- Implemented FastAPI single and batch scoring with feature sensitivity explanations and a threshold explorer.

**Skills** — Python 3.12, pandas, NumPy, FastAPI, Plotly, pytest, scikit-learn, class weighting, precision–recall analysis, joblib.

## Evidence

Holdout average precision 0.677, precision 85.3%, recall 56.1% and F1 0.677. The 75 alerts include 64 true positives and 11 false positives. There were 50 misses and 92,073 true negatives. Portfolio prototype only. Two days cannot establish stability. PCA obscures meaning and its upstream fit cannot be audited here. Median substitution shows sensitivity, not causation. No live banking use.

## Tailor the emphasis

- **Data Scientist** — Explain the validation ranking and recall decline.
- **ML Engineer** — Demonstrate model persistence, batch limits and API tests.
- **Python Developer** — Walk through request validation and dashboard error states.

[GitHub repository](https://github.com/Karanaldo-07/banking-fraud-intelligence)
