"""
Backend logging configuration.

Sets up a consistent log format and logs every request's method, path,
status code, and duration - useful for debugging and for demonstrating
the system is doing real work during the graduation defense.

Scope note: this logs to the console (stdout) only. Writing logs to a
persistent file would need a new top-level `logs/` directory, which is
not part of the locked folder structure (PHASE 0/2 baseline) - so it was
intentionally left out here rather than added silently. Happy to add it
if you'd like, as an explicit, approved change.
"""

import logging
import time

from flask import g, request


def configure_logging(app):
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s in %(module)s: %(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    app.logger.handlers.clear()
    app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False

    _register_request_logging(app)


def _register_request_logging(app):
    @app.before_request
    def _start_timer():
        g._request_start_time = time.time()

    @app.after_request
    def _log_request(response):
        duration_ms = None
        if hasattr(g, "_request_start_time"):
            duration_ms = round((time.time() - g._request_start_time) * 1000, 2)
        app.logger.info(
            "%s %s -> %s (%sms)",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response
