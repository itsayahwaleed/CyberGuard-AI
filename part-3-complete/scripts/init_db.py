"""
Initializes the SQLite database by creating every table defined in
backend/models/, using the current, locked database schema.

Usage (from the project root):
    python scripts/init_db.py
"""

import os
import sys

# Allow running this script directly (adds project root to sys.path).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core import create_app
from backend.core.extensions import db
from backend.models import User, Detection, Alert, ActivityLog, ModelMetrics, SystemSetting  # noqa: F401


def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        tables = sorted(db.metadata.tables.keys())
        print("Database initialized at:", app.config["SQLALCHEMY_DATABASE_URI"])
        print("Tables created:", tables)


if __name__ == "__main__":
    init_db()
