"""
Email alerts (SMTP).

- The SMTP server and credentials come from environment variables
  (.env). The password is never stored in the database, never returned
  by any API, and never written to logs.
- What is sent, and to whom, is controlled by admin-editable settings:
  email_notifications_enabled, email_notify_level (critical | high | all),
  email_recipients, email_daily_digest_enabled.
- Sending never breaks detection: failures are logged (activity log) and
  swallowed. By default alert emails are sent on a background thread, and
  are rate-limited so a burst of alerts cannot flood a mailbox.
"""

import collections
import html
import smtplib
import ssl
import threading
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import current_app

from backend.services.activity_log_service import ActivityLogService
from backend.services.system_setting_service import SystemSettingService
from backend.utils.exceptions import ServiceUnavailableError, ValidationError

SEVERITY_LEVELS = {
    "critical": {"Critical"},
    "high": {"High", "Critical"},
    "all": {"Low", "Medium", "High", "Critical"},
}
_SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}

# In-process rolling-minute limit: at most EMAIL_MAX_PER_MINUTE alert emails.
_recent_sends = collections.deque()
_recent_lock = threading.Lock()


def _allow_send() -> bool:
    limit = int(current_app.config.get("EMAIL_MAX_PER_MINUTE", 10))
    now = datetime.now(timezone.utc).timestamp()
    with _recent_lock:
        while _recent_sends and now - _recent_sends[0] > 60:
            _recent_sends.popleft()
        if len(_recent_sends) >= limit:
            return False
        _recent_sends.append(now)
        return True


class EmailError(Exception):
    """Delivery failed. The message is safe to show to an admin (no secrets)."""


def _cfg(key, default=""):
    return current_app.config.get(key, default)


class EmailService:
    # ------------------------------------------------------------ status
    @staticmethod
    def is_configured() -> bool:
        host = (_cfg("SMTP_HOST") or "").strip().lower()
        placeholder = host in ("", "localhost-placeholder") or host.endswith("example.com")
        sender = _cfg("ALERT_EMAIL_FROM") or _cfg("SMTP_USERNAME")
        return bool(host) and not placeholder and bool(sender)

    @staticmethod
    def recipients() -> list:
        stored = SystemSettingService.get_all().get("email_recipients", "")
        raw = stored or _cfg("ALERT_EMAIL_TO") or ""
        return [r.strip() for r in raw.replace(";", ",").split(",") if r.strip() and "example.com" not in r]

    @staticmethod
    def status() -> dict:
        s = SystemSettingService.get_all()
        return {
            "configured": EmailService.is_configured(),
            "host": _cfg("SMTP_HOST") or None,
            "port": _cfg("SMTP_PORT"),
            "use_tls": bool(_cfg("SMTP_USE_TLS", True)),
            "sender": _cfg("ALERT_EMAIL_FROM") or _cfg("SMTP_USERNAME") or None,
            "password_set": bool(_cfg("SMTP_PASSWORD")),   # a boolean only - never the value
            "enabled": s["email_notifications_enabled"] == "true",
            "level": s["email_notify_level"],
            "digest_enabled": s["email_daily_digest_enabled"] == "true",
            "recipients": EmailService.recipients(),
        }

    # ---------------------------------------------------------- delivery
    @staticmethod
    def _deliver(message: EmailMessage) -> None:
        host, port = _cfg("SMTP_HOST"), int(_cfg("SMTP_PORT", 587))
        try:
            with smtplib.SMTP(host, port, timeout=10) as server:
                if _cfg("SMTP_USE_TLS", True):
                    server.starttls(context=ssl.create_default_context())
                if _cfg("SMTP_USERNAME"):
                    server.login(_cfg("SMTP_USERNAME"), _cfg("SMTP_PASSWORD"))
                server.send_message(message)
        except smtplib.SMTPAuthenticationError:
            raise EmailError("SMTP authentication failed - check SMTP_USERNAME / SMTP_PASSWORD.")
        except smtplib.SMTPRecipientsRefused:
            raise EmailError("The SMTP server refused the recipient address(es).")
        except (smtplib.SMTPException, OSError) as exc:
            raise EmailError(f"Could not send via {host}:{port} ({type(exc).__name__}).")

    @staticmethod
    def _build(subject: str, text: str, html_body: str, recipients: list) -> EmailMessage:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = _cfg("ALERT_EMAIL_FROM") or _cfg("SMTP_USERNAME")
        msg["To"] = ", ".join(recipients)
        msg.set_content(text)
        msg.add_alternative(html_body, subtype="html")
        return msg

    @staticmethod
    def _send_and_log(message: EmailMessage, kind: str, app) -> bool:
        with app.app_context():
            try:
                EmailService._deliver(message)
                ActivityLogService.log(action="email_sent", user_id=None,
                                       description=f"{kind} email sent to {message['To']}.", ip_address=None)
                return True
            except EmailError as exc:
                ActivityLogService.log(action="email_failed", user_id=None,
                                       description=f"{kind} email failed: {exc}", ip_address=None)
                return False
            except Exception:   # never let an unexpected error escape a background thread
                app.logger.exception("Unexpected error while sending email")
                return False

    # ------------------------------------------------------ alert emails
    @staticmethod
    def should_notify(severity: str) -> bool:
        s = SystemSettingService.get_all()
        return (s["email_notifications_enabled"] == "true"
                and severity in SEVERITY_LEVELS[s["email_notify_level"]])

    @staticmethod
    def notify_alert(alert: dict, detection: dict) -> bool:
        """Returns True if an email was scheduled/sent, False if skipped."""
        if alert is None or not EmailService.should_notify(alert["severity"]):
            return False
        recipients = EmailService.recipients()
        if not EmailService.is_configured() or not recipients:
            current_app.logger.warning("Alert email skipped: SMTP not configured or no recipients.")
            return False
        if not _allow_send():
            ActivityLogService.log(action="email_throttled", user_id=None,
                                   description=f"Alert {alert['display_id']} not emailed: rate limit reached.", ip_address=None)
            return False

        text, body = _alert_email_bodies(alert, detection, _cfg("APP_BASE_URL", "http://localhost:5000"))
        message = EmailService._build(f"[CyberGuard AI] {alert['severity']} alert {alert['display_id']}",
                                      text, body, recipients)
        app = current_app._get_current_object()
        run_async = current_app.config.get("EMAIL_SEND_ASYNC", not current_app.config.get("TESTING", False))
        if run_async:
            threading.Thread(target=EmailService._send_and_log, args=(message, "Alert", app), daemon=True).start()
            return True
        return EmailService._send_and_log(message, "Alert", app)

    # ------------------------------------------------- admin-triggered
    @staticmethod
    def _require_ready() -> list:
        if not EmailService.is_configured():
            raise ValidationError("SMTP is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USERNAME, "
                                  "SMTP_PASSWORD and ALERT_EMAIL_FROM in the .env file, then restart.")
        recipients = EmailService.recipients()
        if not recipients:
            raise ValidationError("No recipients. Add at least one email address in Settings.")
        return recipients

    @staticmethod
    def send_test() -> dict:
        recipients = EmailService._require_ready()
        text = "This is a test email from CyberGuard AI. If you can read it, alert emails will reach you."
        body = f"<p>{html.escape(text)}</p>"
        message = EmailService._build("[CyberGuard AI] Test email", text, body, recipients)
        try:
            EmailService._deliver(message)
        except EmailError as exc:
            raise ServiceUnavailableError(str(exc))
        return {"sent_to": recipients}

    @staticmethod
    def send_digest(hours: int = 24) -> dict:
        from backend.models import Alert

        recipients = EmailService._require_ready()
        since = datetime.now(timezone.utc) - timedelta(hours=hours)
        alerts = (Alert.query.filter(Alert.created_at >= since.replace(tzinfo=None)).all())
        alerts.sort(key=lambda a: (_SEVERITY_ORDER.get(a.severity, 9), -(a.id or 0)))
        by_sev = {}
        for a in alerts:
            by_sev[a.severity] = by_sev.get(a.severity, 0) + 1
        open_count = sum(1 for a in alerts if a.status != "resolved")
        text, body = _digest_bodies(alerts[:10], by_sev, len(alerts), open_count, hours,
                                    _cfg("APP_BASE_URL", "http://localhost:5000"))
        message = EmailService._build(f"[CyberGuard AI] Daily digest - {len(alerts)} alert(s) in {hours}h",
                                      text, body, recipients)
        try:
            EmailService._deliver(message)
        except EmailError as exc:
            raise ServiceUnavailableError(str(exc))
        return {"alerts": len(alerts), "open": open_count, "by_severity": by_sev, "sent_to": recipients}


# ------------------------------------------------------------------ content
def _alert_email_bodies(alert: dict, detection: dict, base_url: str):
    rows = [
        ("Alert", alert["display_id"]),
        ("Detection", alert["detection_display_id"]),
        ("Severity", alert["severity"]),
        ("Confidence", f"{detection['confidence']:.1%}" if detection.get("confidence") is not None else "n/a"),
        ("Source", f"{detection.get('source_ip') or '?'}:{detection.get('source_port') or '?'}"),
        ("Destination", f"{detection.get('destination_ip') or '?'}:{detection.get('destination_port') or '?'}"),
        ("Protocol", detection.get("protocol") or "n/a"),
        ("Time", alert["created_at"]),
    ]
    link = f"{base_url.rstrip('/')}/alerts.html"
    text = f"{alert['title']}\n\n" + "\n".join(f"{k}: {v}" for k, v in rows) + f"\n\nOpen: {link}\n"
    trs = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#667'>{html.escape(k)}</td>"
                  f"<td style='padding:4px 0'><b>{html.escape(str(v))}</b></td></tr>" for k, v in rows)
    body = (f"<div style='font-family:Arial,sans-serif'><h3>{html.escape(alert['title'])}</h3>"
            f"<table>{trs}</table><p><a href='{html.escape(link)}'>Open in CyberGuard AI</a></p>"
            f"<p style='color:#889;font-size:12px'>Detection and alerting only - CyberGuard AI never blocks traffic.</p></div>")
    return text, body


def _digest_bodies(top, by_sev, total, open_count, hours, base_url):
    lines = [f"{total} alert(s) in the last {hours} hours, {open_count} not yet resolved."]
    for sev in ("Critical", "High", "Medium", "Low"):
        lines.append(f"  {sev}: {by_sev.get(sev, 0)}")
    lines.append("")
    for a in top:
        lines.append(f"- [{a.severity}] ALT-{a.created_at.year if a.created_at else 0}-{a.id:06d} {a.title} ({a.status})")
    link = f"{base_url.rstrip('/')}/alerts.html"
    text = "\n".join(lines) + f"\n\nOpen: {link}\n"
    li = "".join(f"<li>[{html.escape(a.severity)}] {html.escape(a.title)} ({html.escape(a.status)})</li>" for a in top)
    counts = ", ".join(f"{s}: {by_sev.get(s, 0)}" for s in ("Critical", "High", "Medium", "Low"))
    body = (f"<div style='font-family:Arial,sans-serif'><h3>Daily digest</h3>"
            f"<p>{total} alert(s) in the last {hours} hours, {open_count} not yet resolved.<br>{counts}</p>"
            f"<ul>{li}</ul><p><a href='{html.escape(link)}'>Open in CyberGuard AI</a></p></div>")
    return text, body
