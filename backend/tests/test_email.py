import requests

from app import email as email_module


class _Resp:
    def __init__(self, ok, status=200, text=""):
        self.ok = ok
        self.status_code = status
        self.text = text


def _configure(app, resend=True):
    app.config["SENDGRID_API_KEY"] = "sg-key"
    app.config["SENDGRID_FROM"] = "exp@example.com"
    app.config["RESEND_API_KEY"] = "resend-key" if resend else None
    app.config["RESEND_FROM"] = "onboarding@resend.dev"


def test_sendgrid_success_does_not_touch_resend(app, monkeypatch):
    _configure(app)
    urls = []
    monkeypatch.setattr(email_module.requests, "post", lambda url, **kw: urls.append(url) or _Resp(True))
    with app.app_context():
        assert email_module.send_email("a@example.com", "Hi", "<p>x</p>") is True
    assert urls == ["https://api.sendgrid.com/v3/mail/send"]


def test_falls_back_to_resend_when_sendgrid_refuses(app, monkeypatch):
    _configure(app)
    urls = []

    def fake_post(url, **kw):
        urls.append(url)
        return _Resp("sendgrid" not in url, 401, "Maximum credits exceeded")

    monkeypatch.setattr(email_module.requests, "post", fake_post)
    with app.app_context():
        assert email_module.send_email("a@example.com", "Hi", "<p>x</p>") is True
    assert urls == ["https://api.sendgrid.com/v3/mail/send", "https://api.resend.com/emails"]


def test_returns_false_when_every_provider_fails(app, monkeypatch):
    _configure(app)
    monkeypatch.setattr(email_module.requests, "post", lambda url, **kw: _Resp(False, 401))
    with app.app_context():
        assert email_module.send_email("a@example.com", "Hi", "<p>x</p>") is False


def test_network_error_on_sendgrid_still_falls_back(app, monkeypatch):
    _configure(app)

    def fake_post(url, **kw):
        if "sendgrid" in url:
            raise requests.ConnectionError("down")
        return _Resp(True)

    monkeypatch.setattr(email_module.requests, "post", fake_post)
    with app.app_context():
        assert email_module.send_email("a@example.com", "Hi", "<p>x</p>") is True


def test_nothing_configured_returns_false(app):
    app.config["SENDGRID_API_KEY"] = None
    app.config["RESEND_API_KEY"] = None
    with app.app_context():
        assert email_module.send_email("a@example.com", "Hi", "<p>x</p>") is False
