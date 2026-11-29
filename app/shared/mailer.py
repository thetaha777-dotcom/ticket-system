import base64
import json
import logging
import smtplib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from email.message import EmailMessage as MimeMessage
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings

log = logging.getLogger("biletflow.mail")


@dataclass
class Email:
    to: str
    subject: str
    text: str
    html: str | None = None
    attachments: list[tuple[str, str, bytes]] = field(default_factory=list)   # (filename, mime type, content)


outbox: list[Email] = []
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="mail")


def _send_smtp(msg: Email) -> None:
    mime = MimeMessage()
    mime["From"] = settings.email_from
    mime["To"] = msg.to
    mime["Subject"] = msg.subject
    mime.set_content(msg.text)
    if msg.html:
        mime.add_alternative(msg.html, subtype="html")
    for filename, mime_type, content in msg.attachments:
        maintype, _, subtype = mime_type.partition("/")
        mime.add_attachment(content, maintype=maintype, subtype=subtype or "octet-stream", filename=filename)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(mime)
    except Exception as exc:
        log.warning("Could not send email to %s (%s): %s", msg.to, msg.subject, exc)


def _send_resend(msg: Email) -> None:
    if not settings.resend_api_key:
        log.error("Cannot send email to %s (%s): RESEND_API_KEY is not configured", msg.to, msg.subject)
        return

    payload: dict[str, object] = {
        "from": settings.email_from,
        "to": [msg.to],
        "subject": msg.subject,
        "text": msg.text,
    }
    if msg.html:
        payload["html"] = msg.html
    if msg.attachments:
        payload["attachments"] = [
            {
                "filename": filename,
                "content": base64.b64encode(content).decode("ascii"),
                "content_type": mime_type,
            }
            for filename, mime_type, content in msg.attachments
        ]

    request = Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.resend_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read())
        log.info("Email sent to %s (%s), Resend id=%s", msg.to, msg.subject, result.get("id"))
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        log.error("Resend rejected email to %s (%s), HTTP %s: %s", msg.to, msg.subject, exc.code, details)
    except URLError as exc:
        log.error("Could not reach Resend for email to %s (%s): %s", msg.to, msg.subject, exc.reason)
    except (OSError, ValueError):
        log.exception("Could not process Resend response for email to %s (%s)", msg.to, msg.subject)


def send_email(msg: Email) -> None:
    backend = settings.email_backend
    if backend == "memory":
        outbox.append(msg)
    elif backend == "smtp":
        _executor.submit(_send_smtp, msg)
    elif backend == "resend":
        _executor.submit(_send_resend, msg)
    elif backend == "console":
        names = ", ".join(a[0] for a in msg.attachments) or "-"
        log.info("EMAIL to=%s subject=%r attachments=%s\n%s", msg.to, msg.subject, names, msg.text)
    else:
        log.error("Cannot send email to %s (%s): unsupported EMAIL_BACKEND=%r", msg.to, msg.subject, backend)
