"""
Creates the initial admin user.

Every other way of creating a user (POST /api/users) requires an admin's
JWT - so there has to be one way to create the very first admin without
already having one. This script does that directly against the database,
outside the HTTP API, and is meant to be run once during setup.

Usage:
    python scripts/seed_admin.py --email admin@cyberguard.local --name "System Admin"

If --password is omitted, you will be prompted for it interactively
(hidden input, not visible in shell history or process listings).
"""

import argparse
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.auth.password import hash_password
from backend.core import create_app
from backend.core.extensions import db
from backend.models import User


def seed_admin(name: str, email: str, password: str):
    app = create_app()
    with app.app_context():
        existing = User.query.filter_by(email=email).first()
        if existing is not None:
            print(f"A user with email '{email}' already exists (role={existing.role}). No changes made.")
            return

        user = User(name=name, email=email, password_hash=hash_password(password), role="admin")
        db.session.add(user)
        db.session.commit()
        print(f"Admin user created: {email}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the initial admin user.")
    parser.add_argument("--name", default="System Admin")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", default=None, help="If omitted, you will be prompted.")
    args = parser.parse_args()

    entered_password = args.password or getpass.getpass("Admin password: ")
    seed_admin(args.name, args.email, entered_password)
