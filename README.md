# CyberGuard AI

Graduation project at Arab American University (AAUP). CyberGuard AI is a network intrusion detection system that uses a Random Forest model to classify network flows as benign or suspicious. It records detections, generates alerts, and provides a bilingual analyst dashboard.

| Milestone | Scope |
| --- | --- |
| [1. Foundation](part-1-foundation/) | JWT authentication, admin and analyst roles, activity logs, and system health |
| [2. ML Detection](part-2-ml-detection/) | CIC-IDS2017 training pipeline, flow classification, and alert triage |
| [3. Complete System](part-3-complete/) | Dashboard, analytics, recorded-traffic simulation, dataset checks, and optional email alerts |

Each milestone is a standalone application. Start with **Part 3** for the full demo.

## Run locally

Use Python 3.12. From a PowerShell terminal at the repository root:

```powershell
cd part-3-complete
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe scripts/init_db.py
.\.venv\Scripts\python.exe scripts/seed_admin.py --email admin@cyberguard.local
.\.venv\Scripts\python.exe app.py
```

Set your local admin password when prompted. Open <http://127.0.0.1:5000> and sign in. In **Threat Detection**, select a bundled example, click **Load**, then **Run Prediction**. Open **Alerts** to see alerts generated at the configured confidence threshold.

The bundled examples and trained model are sufficient for the single-flow demo. For simulation and training, obtain the eight MachineLearningCSV files from [CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html) and place them in `part-3-complete/ml/data/raw/`.

## Model and evaluation

The training pipeline cleans the data, uses a stratified split, and trains a Random Forest on 78 flow features. The shipped model used a stratified sample of approximately 18% of CIC-IDS2017. The project reports these metrics on its held-out test split.

| Accuracy | Precision | Recall | F1 score |
| --- | --- | --- | --- |
| 99.83% | 99.58% | 99.48% | 99.53% |

See the [model metadata](part-3-complete/ml/models/metadata.json) and [limitations](part-3-complete/README.md#known-limitations-please-read). Predictions are binary. Simulation classifies recorded feature rows. Performance on live networks and rare attack categories can differ from the aggregate test scores.

## Stack and tests

Python, Flask, SQLite, SQLAlchemy, JWT, scikit-learn, pandas, NumPy, HTML, CSS, JavaScript, and pytest. To run the tests, execute `.\.venv\Scripts\python.exe -m pytest -q` from Part 3.
