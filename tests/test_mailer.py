import base64
import json

from app.shared import mailer


def test_resend_sends_email_content_and_attachments(monkeypatch):
    sent = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return b'{"id":"email-id"}'

    def fake_urlopen(request, timeout):
        sent["request"] = request
        sent["timeout"] = timeout
        return Response()

    monkeypatch.setattr(mailer.settings, "resend_api_key", "re_test_key")
    monkeypatch.setattr(mailer.settings, "email_from", "BiletFlow <tickets@example.com>")
    monkeypatch.setattr(mailer, "urlopen", fake_urlopen)

    mailer._send_resend(
        mailer.Email(
            to="attendee@example.com",
            subject="Your ticket",
            text="Ticket attached",
            html="<p>Ticket attached</p>",
            attachments=[("ticket.ics", "text/calendar", b"BEGIN:VCALENDAR")],
        )
    )

    request = sent["request"]
    payload = json.loads(request.data)
    assert request.full_url == "https://api.resend.com/emails"
    assert request.get_header("Authorization") == "Bearer re_test_key"
    assert sent["timeout"] == 15
    assert payload["from"] == "BiletFlow <tickets@example.com>"
    assert payload["to"] == ["attendee@example.com"]
    assert payload["subject"] == "Your ticket"
    assert payload["text"] == "Ticket attached"
    assert payload["html"] == "<p>Ticket attached</p>"
    assert payload["attachments"] == [
        {
            "filename": "ticket.ics",
            "content": base64.b64encode(b"BEGIN:VCALENDAR").decode("ascii"),
            "content_type": "text/calendar",
        }
    ]
