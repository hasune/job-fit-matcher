"""메일 채널 (SMTP, 표준 라이브러리). 비밀번호는 로그에 남기지 않는다."""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage

from .digest import URGENT_DAYS, build_digest, dday, effective_due  # noqa: F401  (하위 호환)
from .digest_html import render_html


def html_of(d: dict) -> str:
    return render_html(lang=d.get("lang", "ko"), head=d["head"], title=d["title"], tiles=d["tiles"], overview=d["overview"],
                       sections=d["sections"], empty_msg=d["empty"], footer_items=d["footer_items"], foot=d["foot"])


def render(hits, failures, stats, *, reminders=(), dropped=(), compact=False, lang="ko") -> tuple[str, str, str]:
    d = build_digest(hits, failures, stats, reminders=reminders, dropped=dropped, compact=compact, lang=lang)
    return d["subject"], d["text"], html_of(d)


def configured(settings) -> bool:
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password and settings.notify_email)


def send_digest(settings, d: dict, *, prefix: str = ""):
    send(settings, prefix + d["subject"], d["text"], html_of(d))


def send(settings, subject: str, text: str, html_body: str):
    if not (settings.smtp_host and settings.notify_email and settings.smtp_user):
        raise RuntimeError("SMTP_HOST / SMTP_USER / NOTIFY_EMAIL 을 .env 에 설정하세요")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = settings.notify_email
    msg.set_content(text)
    msg.add_alternative(html_body, subtype="html")
    ctx = ssl.create_default_context()
    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, 465, context=ctx, timeout=30) as s:
            s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as s:
            s.starttls(context=ctx)
            s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
