# CyberGuard AI — Part 2: Machine-Learning Detection

Graduation project — Arab American University (AAUP).
An AI-based **Intrusion Detection System** (detection + alerting only, never
blocking). This archive is **Part 2 of 3**. It is a complete project folder:
Part 1 (secure foundation) plus the machine-learning detection engine.

| Part | Scope |
|------|-------|
| 1 | Authentication, roles, database, user management, activity log, system health, bilingual UI |
| **2 (this archive)** | CIC-IDS2017 + Random Forest pipeline, Threat Detection with explanations, Alerts with a full lifecycle |
| 3 | Dashboard KPIs and time ranges, Simulation, Analytics, dataset validation, model management, email alerts |

## What Part 2 adds

- **ML pipeline** (`ml/`): load CIC-IDS2017 CSVs, clean (NaN/Infinity, duplicates), train/test split (stratified), Random Forest with class-imbalance handling, evaluation, and saving of the model plus metadata/metrics.
- **A trained model is included** (`ml/models/`): binary classifier (BENIGN / ATTACK). It was trained on a stratified ~18% sample of the real dataset (478,601 rows after cleaning); metrics on the held-out test set are stored in `ml/models/metadata.json` and are never hard-coded.
- **Threat Detection** (`/detection.html`, `POST /api/detection/predict`): validates the input, runs the model, saves a Detection (prediction, confidence, IPs, ports, protocol, timestamp).
- **Explainability:** every prediction returns the top features the model relied on (the Random Forest's real feature importances) next to the submitted values.
- **Alerts** (`/alerts.html`): an ATTACK at or above the confidence threshold raises an alert. Severity (Low/Medium/High/Critical) is computed by rules from the confidence - it is not output by the model. Lifecycle: New -> Acknowledged -> Investigating -> Resolved, filterable by severity/status, every change recorded in the activity log.
- **Detection threshold** (Settings, admin): below it an attack is still recorded but raises no alert.
- **Settings validation:** only known settings with valid values are accepted.
- System page shows whether the model is loaded.

Not in this part: dashboard KPIs/charts, simulation, analytics, email alerts.

## Run it

Requires Python 3.9+.

```bash
python -m venv venv
# Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # Windows: copy .env.example .env
python scripts/init_db.py
python scripts/seed_admin.py --name "Admin" --email admin@cyberguard.local --password "ChooseAStrongPass1"

python app.py                   # open http://localhost:5000
```

Open **Threat Detection**, fill the traffic features (or submit the example), and see the classification, confidence, explanation and (for attacks) the alert.

## Train the model yourself (optional)

1. Put the 8 CIC-IDS2017 "MachineLearningCSV" files in `ml/data/raw/` (names are listed in `ml/data/loader.py`).
2. Run:
   ```bash
   python ml/training/train.py
   ```
   The full dataset is about 2.8 million rows and needs several GB of RAM. On a small machine train on a sample: `python ml/training/train.py --raw-dir <folder with sampled CSVs>`.
3. This overwrites `ml/models/random_forest_pipeline.joblib` and `metadata.json` and stores the metrics in the database.

## Change a password

```bash
python scripts/reset_password.py --email admin@cyberguard.local
```

## Tests

```bash
python -m pytest -q             # 113 tests
```

The ML tests train on a small **synthetic** CIC-like file so they run in seconds; they never touch the shipped model.

## API additions in Part 2 (all under `/api`, sign-in required)

| Method | Path | Notes |
|--------|------|-------|
| POST | `/detection/predict` | classify one traffic flow (503 if no model) |
| GET | `/detection`, `/detection/<id>` | stored detections |
| GET | `/alerts` | filters: `severity`, `status`, `attack_type` |
| GET | `/alerts/<id>` | alert details |
| PATCH | `/alerts/<id>/acknowledge`, `/investigate`, `/resolve`, `/status` | lifecycle |

## Known limitations

- The model is **binary** (BENIGN/ATTACK): it does not name the attack type, so the attack-type filter stays empty until a multi-class model is trained.
- The shipped model was trained on a ~18% sample, not all 2.8M rows (RAM limits of the build machine). Retrain on the full set for the final numbers.
- Explanations are the model's global feature importances paired with the submitted values (not per-sample SHAP), and are available only in the prediction response, not when re-opening an old detection.
- CIC-IDS2017 is an offline lab dataset; results do not guarantee the same accuracy on live traffic.
- The Content-Security-Policy allows inline scripts (the pages bootstrap with small inline scripts).
