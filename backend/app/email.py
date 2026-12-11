import requests
from flask import current_app


def _send_via_sendgrid(to, subject, html):
    response = requests.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers={"Authorization": f"Bearer {current_app.config['SENDGRID_API_KEY']}"},
        json={
            "personalizations": [{"to": [{"email": to}]}],
            "from": {"email": current_app.config["SENDGRID_FROM"]},
            "subject": subject,
            "content": [{"type": "text/html", "value": html}],
        },
        timeout=10,
    )
    if not response.ok:
        current_app.logger.error("SendGrid email to %s failed: %s %s", to, response.status_code, response.text)
    return response.ok


def _send_via_resend(to, subject, html):
    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {current_app.config['RESEND_API_KEY']}"},
        json={"from": current_app.config["RESEND_FROM"], "to": [to], "subject": subject, "html": html},
        timeout=10,
    )
    if not response.ok:
        current_app.logger.error("Resend email to %s failed: %s %s", to, response.status_code, response.text)
    return response.ok


def send_email(to, subject, html):
    """Send an email via SendGrid's HTTP API, falling back to Resend when
    SendGrid is unset or refuses the request (an exhausted quota or a revoked
    key shouldn't silently stop every reset email). Returns False (and logs
    instead of raising) when nothing could send — e.g. local dev without a
    key set, or tests — so callers can fire-and-forget without every
    environment needing real email delivery."""
    config = current_app.config
    if config.get("SENDGRID_API_KEY") and config.get("SENDGRID_FROM"):
        try:
            if _send_via_sendgrid(to, subject, html):
                return True
        except requests.RequestException as exc:
            current_app.logger.error("SendGrid email to %s failed: %s", to, exc)
    else:
        current_app.logger.warning("SendGrid is not configured; skipping it for email to %s", to)
    if config.get("RESEND_API_KEY"):
        try:
            return _send_via_resend(to, subject, html)
        except requests.RequestException as exc:
            current_app.logger.error("Resend email to %s failed: %s", to, exc)
    return False
