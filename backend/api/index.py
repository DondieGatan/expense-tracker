"""Vercel serverless entrypoint.

Vercel's Python runtime looks for a WSGI callable named ``app`` in ``api/*.py``.
The Flask app factory lives one directory up, so add that to the import path.
"""
import os
import sys

from werkzeug.middleware.proxy_fix import ProxyFix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402

app = create_app()
# Vercel overwrites X-Forwarded-For with the visitor's address, so one hop is safe to trust. Without this every
# visitor would share one rate-limit bucket.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
