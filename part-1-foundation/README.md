# CyberGuard AI — Part 1: Foundation

Graduation project — Arab American University (AAUP).
An AI-based **Intrusion Detection System** (detection + alerting only, never
blocking). This archive is **Part 1 of 3** and contains the secure
foundation the later parts are built on.

| Part | Scope |
|------|-------|
| **1 (this archive)** | Authentication, roles, database, user management, activity log, system health, bilingual UI |
| 2 | Machine-learning pipeline (CIC-IDS2017 + Random Forest), Threat Detection, Alerts |
| 3 | Dashboard KPIs, Simulation, Analytics, final design and presentation |

## What is implemented in Part 1

- **Authentication:** hashed passwords (Werkzeug), JWT sessions with expiry and logout, automatic lockout after repeated failed sign-ins (default 5 attempts / 15 minutes).
- **Role-based access control:** `admin` and `analyst`, enforced in the backend (401 for a missing/invalid token, 403 for the wrong role).
- **User management (admin only):** create, list, edit, disable, enable.
- **Activity log:** sign-ins, failures and user changes are recorded and viewable.
- **System health:** API and database status read live from the server.
- **Settings:** per-user appearance and language, and an admin-editable system name.
- **Frontend:** English / Arabic (full RTL), light / dark theme, responsive layout.
- **Security headers** (CSP, X-Frame-Options, nosniff, Referrer-Policy) and configurable CORS.
- **Database:** SQLite via SQLAlchemy - tables `users`, `activity_logs`, `system_settings`.

Not in this part (by design): ML model, detection, alerts, analytics, simulation.

## Run it

Requires Python 3.10+.

```bash
python -m venv venv
# Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # Windows: copy .env.example .env
python scripts/init_db.py       # creates the database tables
python scripts/seed_admin.py --name "Admin" --email admin@cyberguard.local --password "ChooseAStrongPass1"

python app.py                   # then open http://localhost:5000
```

Sign in with the admin you just created. Create an `analyst` user from the
**Users** page to see the role restrictions (analysts cannot open Users).

## Run the tests

```bash
python -m pytest -q             # 66 tests
```

## API overview (all under `/api`)

| Method | Path | Access |
|--------|------|--------|
| POST | `/auth/login` | public |
| POST | `/auth/logout` | signed-in |
| GET | `/auth/me` | signed-in |
| POST, GET | `/users` | admin |
| PATCH | `/users/<id>`, `/users/<id>/disable`, `/users/<id>/enable` | admin |
| GET | `/logs/activity` | signed-in |
| GET | `/system/health`, `/system/status` | public |
| GET | `/system/settings` | signed-in |
| PATCH | `/system/settings` | admin |

## Project layout

```
app.py                 entry point (serves the API and the frontend)
backend/
  core/                app factory, config, extensions
  auth/                password hashing, JWT callbacks, role decorator
  models/              User, ActivityLog, SystemSetting
  routes/              thin HTTP layer
  services/            business logic
  utils/               validation, responses, errors, logging
frontend/              pages, JS, CSS, en/ar translations
scripts/               init_db.py, seed_admin.py
tests/                 pytest suite
```

## Known limitations

- SQLite is used for simplicity; the ORM allows switching databases later.
- Page bootstrap scripts are inline, so the Content-Security-Policy allows `'unsafe-inline'` scripts. Moving them to external files is a planned hardening step.
- Web fonts load from Google Fonts, so the first load needs internet access (the UI falls back to system fonts otherwise).
