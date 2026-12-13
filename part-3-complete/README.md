# CyberGuard AI — Part 3: Complete System

Graduation project — Arab American University (AAUP).
An AI-based **Intrusion Detection System**: it detects and alerts, it **never blocks traffic**.
This archive is **Part 3 of 3** and is the complete project (Parts 1 and 2 plus everything below).

| Part | Scope |
|------|-------|
| 1 | Authentication, roles, database, user management, activity log, system health, bilingual UI |
| 2 | CIC-IDS2017 + Random Forest, Threat Detection with explanations, Alerts with a lifecycle |
| **3 (this archive)** | Dashboard with time ranges, Simulation, Analytics, dataset validation, model management, email alerts, readable IDs |

## What Part 3 adds

- **Dashboard:** KPIs (total detections, attacks, benign, active and critical alerts, attack rate, average confidence), time range (24 h / 7 d / 30 d / custom / all), auto refresh (15 s), "last updated", detections-vs-attacks chart (hourly buckets for 24 h), alerts by severity, recent alerts, and live health of API / database / model / dataset / email. Every number is a database query; "no data" shows as "—", never as an invented zero.
- **Simulation** (`/simulation.html`): replays real CIC-IDS2017 rows through the same detection pipeline (prediction -> database -> alert -> dashboard) with Start / Pause / Stop / Reset. It is labelled "Simulated network traffic - not a live network feed".
- **Analytics:** attack vs benign, detections over time, alerts by severity, the model's metrics, the **confusion matrix**, per-class results, the most influential features, and the composition of the training data.
- **Dataset validation** (System page, `GET /api/system/dataset`): checks the 8 files, that they are readable, the Label column, identical columns in every file, that the dataset contains every feature the model needs, the row count, and missing/infinite values (counted on the first 5,000 rows of each file). Result is cached.
- **Model management** (System page, `GET /api/system/model`): model name/version/algorithm, training date, dataset used, rows, train/test split, feature count, accuracy / precision / recall / F1 - read from `ml/models/metadata.json`, not typed in.
- **Email alerts:** an alert can email the recipients you choose (Critical only / High and Critical / all), test email, digest, SMTP status. At most 10 alert emails per minute (`EMAIL_MAX_PER_MINUTE`) so a burst cannot flood a mailbox; an email failure never breaks detection and is written to the activity log.
- **Readable IDs:** `DET-2026-000123`, `ALT-2026-000042` everywhere (tables, details, emails).
- Everything from Part 2 (detection, explanations, alert lifecycle, threshold) and Part 1 (security, bilingual UI).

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

To use the **Simulation**, **dataset validation** and training, copy the 8 CIC-IDS2017 "MachineLearningCSV" files into `ml/data/raw/`. Without them those features say so clearly instead of showing fake data.

## Email setup

1. In `.env` set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `ALERT_EMAIL_FROM` (Gmail: host `smtp.gmail.com`, port `587`, TLS on, and an **App password**, not your normal password). Restart the server.
2. As an admin open **Settings -> Email alerts**, tick the switch, choose the severity, add recipients, press **Send test email**.

The SMTP password exists only in `.env`: it is never stored in the database, never returned by the API, never logged.

**Daily digest:** schedule `python scripts/send_daily_digest.py` once a day (Windows Task Scheduler, or cron). It sends only if the digest is enabled in Settings. Nothing in the app schedules it by itself.

## Train the model yourself (optional)

```bash
python ml/training/train.py                       # full dataset (needs several GB of RAM)
python ml/training/train.py --raw-dir <folder>    # or a folder of sampled CSVs
```

The shipped model was trained on a stratified ~18% sample (478,601 rows after cleaning). Its held-out metrics are in `ml/models/metadata.json`.

## Change a password

```bash
python scripts/reset_password.py --email admin@cyberguard.local
```

## Tests

```bash
python -m pytest -q             # 156 tests
```

ML tests train on a small synthetic file; email tests use a fake SMTP class (no network).

## API additions in Part 3 (all under `/api`, sign-in required)

| Method | Path | Access |
|--------|------|--------|
| GET | `/dashboard/summary`, `/dashboard/charts` | `?range=all|24h|7d|30d|custom&from=YYYY-MM-DD&to=YYYY-MM-DD` |
| GET | `/analytics/attacks`, `/analytics/traffic`, `/analytics/model-performance` | |
| POST | `/simulation/start`, `/simulation/pause`, `/simulation/stop`, `/simulation/reset` | |
| GET | `/simulation/status` | |
| GET | `/system/model`, `/system/dataset` | any signed-in user |
| GET | `/system/email` | admin |
| POST | `/system/email/test`, `/system/email/digest` | admin |

## Known limitations (please read)

- **The simulation is a replay of dataset rows, not live traffic.** It samples 1,500 rows per file, so its share of attacks is much higher than real traffic.
- **The model is binary (BENIGN / ATTACK)**; it does not name the attack type. It was trained on a ~18% sample. A check on random dataset rows (not strictly held-out, so optimistic) detected 96-100% of most attack types but only about 72% of Bot, 62% of SQL Injection and 28% of Infiltration, which are rare in the data.
- Example flows on the Detection page are real dataset rows and may have been in the training data; they demonstrate the pipeline, not accuracy.
- CIC-IDS2017 is a lab dataset; accuracy on live networks is not guaranteed.
- The first dataset validation on the full dataset can take up to a minute; later ones are cached.
- Email needs an SMTP server you control; the digest needs an external scheduler.
- The Content-Security-Policy allows inline scripts; the dev server is not for production use; SQLite is used for simplicity.
- The interface was verified with automated DOM tests and a real server, but not by hand in every browser.
