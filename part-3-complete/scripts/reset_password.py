"""
Reset (change) the password of an existing user from the command line.

Usage (run from the project root):
    python scripts/reset_password.py --email admin@cyberguard.local
    python scripts/reset_password.py --email admin@cyberguard.local --password "NewStrongPass1"

If --password is omitted you are prompted (typing is hidden), which keeps
the password out of your shell history. The change is recorded in the
activity log. Part 1 has no "forgot password" or in-app change-password
screen yet, so this is the supported way to change a password.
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
from backend.services.activity_log_service import ActivityLogService
from backend.services.user_service import MIN_PASSWORD_LENGTH


def reset_password(email: str, new_password: str) -> int:
    if len(new_password) < MIN_PASSWORD_LENGTH:
        print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long. No changes made.")
        return 1

    app = create_app()
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if user is None:
            print(f"No user with email '{email}'. No changes made.")
            return 1

        user.password_hash = hash_password(new_password)
        db.session.commit()
        ActivityLogService.log(
            action="password_reset_cli",
            user_id=user.id,
            description=f"Password changed for {email} via scripts/reset_password.py.",
            ip_address="local-cli",
        )
        print(f"Password updated for {email}.")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Change an existing user's password.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", default=None, help="If omitted, you will be prompted.")
    args = parser.parse_args()

    if args.password:
        new_password = args.password
    else:
        new_password = getpass.getpass("New password: ")
        if new_password != getpass.getpass("Repeat new password: "):
            print("Passwords do not match. No changes made.")
            sys.exit(1)

    sys.exit(reset_password(args.email, new_password))
