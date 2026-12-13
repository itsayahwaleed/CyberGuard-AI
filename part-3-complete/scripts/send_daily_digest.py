"""
Send the daily alert digest email (alerts created in the last 24 hours).

Run once a day, e.g.
  Windows: Task Scheduler -> action "python scripts/send_daily_digest.py" (start in the project folder)
  Linux/macOS: cron  0 8 * * *  cd /path/to/project && python scripts/send_daily_digest.py

It does nothing unless an admin enabled the daily digest in Settings and
SMTP is configured in .env.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core import create_app
from backend.services.email_service import EmailService
from backend.services.system_setting_service import SystemSettingService
from backend.utils.exceptions import AppError


def main() -> int:
    app = create_app()
    with app.app_context():
        if SystemSettingService.get_all()["email_daily_digest_enabled"] != "true":
            print("Daily digest is disabled in Settings - nothing sent.")
            return 0
        try:
            result = EmailService.send_digest()
        except AppError as exc:
            print(f"Digest not sent: {exc.message}")
            return 1
        print(f"Digest sent to {', '.join(result['sent_to'])}: {result['alerts']} alert(s), {result['open']} open.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
