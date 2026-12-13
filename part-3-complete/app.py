"""
CyberGuard AI - application entry point.

Run with:
    python app.py

This must be run from the project root (CyberGuard-AI/) so that the
`backend` package can be imported correctly.

Frontend serving (added alongside the PHASE 7+ frontend): the static
frontend (frontend/pages, frontend/static, frontend/i18n) is served by
this same Flask app/process, on the same origin as the /api/* routes,
so the frontend's API client can use plain relative fetch('/api/...')
calls with zero CORS configuration. This wiring lives here (not inside
backend/core/create_app()) specifically so create_app() - used by the
whole pytest suite - stays pure API-only and unaffected by anything
frontend-related.
"""

import os

from flask import send_from_directory

from backend.core import create_app

app = create_app()

_FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")


@app.route("/")
def _frontend_index():
    """Public landing page."""
    return send_from_directory(os.path.join(_FRONTEND_DIR, "pages"), "landing.html")


@app.route("/<path:page_name>.html")
def _frontend_page(page_name):
    """Serves frontend/pages/<page_name>.html for any *.html request
    (e.g. /login.html, /dashboard.html) - every page is a real static
    file, not a server-rendered template."""
    return send_from_directory(os.path.join(_FRONTEND_DIR, "pages"), f"{page_name}.html")


@app.route("/assets/<path:filename>")
def _frontend_assets(filename):
    """Serves frontend/static/{css,js,img}/... under /assets/*."""
    return send_from_directory(os.path.join(_FRONTEND_DIR, "static"), filename)


@app.route("/i18n/<path:filename>")
def _frontend_i18n(filename):
    """Serves frontend/i18n/{en,ar}.json - fetched at runtime by static/js/i18n.js."""
    return send_from_directory(os.path.join(_FRONTEND_DIR, "i18n"), filename)


if __name__ == "__main__":
    # Local-only by default: binding to 0.0.0.0 would expose the app (and,
    # in debug mode, the interactive debugger) to everyone on the network.
    # Set HOST=0.0.0.0 in .env only if you deliberately want LAN access.
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")))
