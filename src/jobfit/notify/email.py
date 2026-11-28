"""SMTP 메일 알림 (표준 라이브러리). 비밀번호는 로그에 남기지 않는다."""
from __future__ import annotations

import html
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

SITE_NAMES = {"saramin": "사람인", "wanted": "원티드", "jobkorea": "잡코리아"}


def days_left(due: str | None) -> int | None:
    try:
        return (date.fromisoformat(due[:10]) - date.today()).days
    except (TypeError, ValueError):
        return None


def due_label(due: str | None) -> str:
    if not due:
        return "상시·채용시 마감 — 예고 없이 내려갈 수 있음"
    d = days_left(due)
    md = f"{int(due[5:7])}/{int(due[8:10])}"
    return f"마감 {md} (D-{d})" if d is not None and d >= 0 else f"마감 {md}"


def is_urgent(item) -> bool:
    d = days_left(item["job"].due)
    return d is not None and 0 <= d <= 3


def render(items: list[dict], failures: list[str], stats: dict) -> tuple[str, str, str]:
    items = sorted(items, key=lambda x: (not is_urgent(x), -x["score"]["score"]))
    n = len(items)
    subject = f"[job-fit] 핏 높은 공고 {n}건" + (" · 마감 임박 포함" if any(is_urgent(i) for i in items) else "")
    lines, blocks = [], []
    for it in items:
        j, s = it["job"], it["score"]
        urgent = "⏰ 마감 임박 " if is_urgent(it) else ""
        head = f"{urgent}[{s['score']}점] {j.company} — {j.position} ({due_label(j.due)})"
        lines += [head, *[f"• 핏: {r}" for r in s["reasons"]], f"• 우려: {s['concern']}",
                  f"• 요약: {s.get('summary', '')}", f"• 링크: {j.url} ({SITE_NAMES.get(j.site, j.site)})", ""]
        esc = html.escape
        blocks.append(
            f"<div style='margin:0 0 18px;padding:12px 14px;border-left:4px solid "
            f"{'#d9480f' if urgent else '#1c7ed6'};background:#f8f9fa'>"
            f"<div style='font-weight:600'>{esc(urgent)}[{s['score']}점] {esc(j.company)} — {esc(j.position)}</div>"
            f"<div style='color:#495057;font-size:13px'>{esc(due_label(j.due))} · {esc(SITE_NAMES.get(j.site, j.site))}"
            f"{' · ' + esc(j.location) if j.location else ''}</div><ul style='margin:6px 0'>"
            + "".join(f"<li>핏: {esc(r)}</li>" for r in s["reasons"])
            + f"<li>우려: {esc(s['concern'])}</li></ul>"
            f"<div style='font-size:13px;color:#495057'>{esc(s.get('summary', ''))}</div>"
            f"<a href='{esc(j.url)}'>원문 공고</a></div>")
    if not items:
        lines.append("이번 실행에서 임계값 이상 공고가 없습니다.")
        blocks.append("<p>이번 실행에서 임계값 이상 공고가 없습니다.</p>")
    foot = (f"수집 {stats.get('fetched', 0)} · 필터 제외 {stats.get('filtered', 0)} · "
            f"평가 {stats.get('scored', 0)} · 임계값 {stats.get('threshold')}점")
    fail_txt = "".join(f"\n⚠ 실패: {f}" for f in failures)
    text = "\n".join(lines) + f"\n{foot}{fail_txt}\n"
    body = ("<div style='font-family:-apple-system,sans-serif;max-width:640px'>" + "".join(blocks)
            + f"<p style='color:#868e96;font-size:12px'>{html.escape(foot)}</p>"
            + "".join(f"<p style='color:#c92a2a'>⚠ 실패: {html.escape(f)}</p>" for f in failures) + "</div>")
    if failures:
        subject += f" · 실패 {len(failures)}"
    return subject, text, body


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
