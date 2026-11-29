"""아침 다이제스트 메일 (SMTP, 표준 라이브러리). 비밀번호는 로그에 남기지 않는다.

구성
  1. 한눈에 보기   — 오늘 새 추천 N건 · 마감 임박 N건 · 사이트 상태
  2. ⏰ 마감 임박   — D-3 이내 (오늘 추천 + 이전에 보낸 공고 리마인더)
  3. ⭐ 오늘의 추천 — 점수순
  4. ♾ 상시·채용시 마감 — 예고 없이 내려갈 수 있어 빠른 지원 권장
  5. 확인 결과 마감/불일치로 제외된 공고, 실패한 사이트, 수집 통계
"""
from __future__ import annotations

import html
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

SITE_NAMES = {"saramin": "사람인", "wanted": "원티드", "jobkorea": "잡코리아", "company": "회사 채용 사이트"}
WEEKDAYS = "월화수목금토일"
URGENT_DAYS = 3


def days_left(due: str | None) -> int | None:
    try:
        return (date.fromisoformat(due[:10]) - date.today()).days
    except (TypeError, ValueError):
        return None


def dday(due: str | None) -> str:
    d = days_left(due)
    if due is None or d is None:
        return "상시"
    return "D-DAY" if d == 0 else (f"D-{d}" if d > 0 else "마감")


def _due_short(due: str | None) -> str:
    if not due:
        return "상시·채용시 마감"
    d = date.fromisoformat(due[:10])
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]}) 마감"


def due_text(due: str | None) -> str:
    if not due:
        return "상시·채용시 마감 (예고 없이 내려갈 수 있음)"
    d = date.fromisoformat(due[:10])
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]}) 마감 · {dday(due)}"


def is_urgent(due: str | None) -> bool:
    d = days_left(due)
    return d is not None and 0 <= d <= URGENT_DAYS


def effective_due(job, v: dict | None) -> str | None:
    """플랫폼 마감일과 회사 사이트 마감일 중 더 빠른 날짜 (지원은 빠른 쪽 기준으로 준비해야 함)."""
    dates = []
    for d in (job.due, (v or {}).get("deadline")):
        try:
            dates.append(date.fromisoformat(str(d)[:10]).isoformat())
        except ValueError:
            pass
    return min(dates) if dates else None


def apply_text(job, v: dict | None) -> tuple[str, str]:
    """(설명, 지원 링크)"""
    site = SITE_NAMES.get(job.site, job.site)
    ch = (v or {}).get("apply_channel") or job.apply_type
    url = (v or {}).get("company_posting_url") or job.apply_url
    if ch == "company_site":
        return "회사 사이트에서 지원", url or job.url
    if ch == "email":
        return "이메일 지원 (원문 확인)", job.url
    if ch == "platform":
        return f"{site}에서 바로 지원", job.url
    return "지원 경로 확인 필요", job.url


def _card_text(it) -> list[str]:
    j, s, v = it["job"], it["score"], it.get("verify")
    ap, link = apply_text(j, v)
    vt, _, vitems = _verify_parts(v)
    if vitems:
        vt += ": " + " / ".join(vitems)
    tag = " (리마인더)" if it.get("reminder") else ""
    out = [f"[{dday(it['due'])}] [{s['score']}점] {j.company} — {j.position}{tag}",
           f"  마감: {due_text(it['due'])}",
           *[f"  • 핏: {r}" for r in s.get("reasons", [])],
           f"  • 우려: {s.get('concern', '')}"]
    if s.get("summary"):
        out.append(f"  • 요약: {s['summary']}")
    out += [f"  • 지원: {ap} → {link}", f"  • 확인: {vt}"]
    if v and v.get("note"):
        out.append(f"  • 참고: {v['note']}")
    if link != j.url:
        out.append(f"  • 플랫폼 원문: {j.url}")
    return out + [""]


def _verify_parts(v: dict | None) -> tuple[str, str, list[str]]:
    """(제목, 상태 ok|warn|none, 세부 항목)"""
    if not v:
        return "회사 사이트 교차 확인 안 됨", "none", []
    if v.get("mismatches"):
        return "⚠ 회사 채용 사이트 내용과 다름", "warn", list(v["mismatches"][:3])
    if v.get("found_on_company_site"):
        return f"✔ 회사 채용 사이트에서 확인 · 진행중 · 마감 {v.get('deadline') or '미기재'}", "ok", []
    return "회사 사이트에서 공고를 찾지 못함 — 플랫폼 공고 기준", "none", []


def _card_data(it) -> dict:
    j, s, v = it["job"], it["score"], it.get("verify")
    label, link = apply_text(j, v)
    vt, vs, vitems = _verify_parts(v)
    return {
        "dday": dday(it["due"]), "days": days_left(it["due"]), "score": s["score"],
        "company": j.company, "position": j.position, "reminder": bool(it.get("reminder")),
        "meta": [_due_short(it["due"]), j.location, SITE_NAMES.get(j.site, j.site)],
        "reasons": s.get("reasons", []), "concern": s.get("concern", ""), "summary": s.get("summary", ""),
        "verify_title": vt, "verify_state": vs, "verify_items": vitems, "note": (v or {}).get("note", ""),
        "apply_label": label, "apply_url": link, "platform_url": j.url if link != j.url else "",
    }


def _where(it) -> str:
    j, v = it["job"], it.get("verify")
    ch = (v or {}).get("apply_channel") or j.apply_type
    return "회사 사이트" if ch == "company_site" else SITE_NAMES.get(j.site, j.site)


def _section_text(title: str, items: list) -> list[str]:
    if not items:
        return []
    return [f"■ {title} ({len(items)})", ""] + [l for it in items for l in _card_text(it)]


def render(hits: list[dict], failures: list[str], stats: dict, *,
           reminders: list[dict] = (), dropped: list[dict] = ()) -> tuple[str, str, str]:
    from .digest_html import render_html

    today = date.today()
    hits = [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in hits]
    reminders = [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in reminders]
    by_score = lambda x: -x["score"]["score"]  # noqa: E731
    urgent = sorted([h for h in hits if is_urgent(h["due"])] + reminders,
                    key=lambda x: (days_left(x["due"]), by_score(x)))
    picks = sorted([h for h in hits if not is_urgent(h["due"]) and h["due"]],
                   key=lambda x: (by_score(x), days_left(x["due"])))
    rolling = sorted([h for h in hits if not h["due"]], key=by_score)
    sections = [("⏰ 마감 임박 (D-3 이내)", "red", urgent), ("⭐ 오늘의 추천", "blue", picks),
                ("♾ 상시·채용시 마감 — 빠른 지원 권장", "gray", rolling)]

    head = f"{today.year}. {today.month}. {today.day}. ({WEEKDAYS[today.weekday()]})"
    subject = f"[job-fit] {today.month}/{today.day}({WEEKDAYS[today.weekday()]}) 추천 {len(hits)}건"
    if urgent:
        subject += f" · 마감 임박 {len(urgent)}건 (가장 빠른 {dday(urgent[0]['due'])})"
    if failures:
        subject += f" · ⚠ 실패 {len(failures)}"

    footer_items = [(f"제외: {d['job'].company} — {d['job'].position} ({d['reason']})", False) for d in dropped]
    footer_items += [(f"실패: {f}", True) for f in failures]
    foot = (f"수집 {stats.get('fetched', 0)} · 조건 필터 제외 {stats.get('filtered', 0)} · "
            f"Claude 평가 {stats.get('scored', 0)} · 회사 사이트 확인 {stats.get('verified', 0)} · "
            f"임계값 {stats.get('threshold')}점")
    empty = None if (hits or reminders) else "오늘은 임계값 이상 신규 공고가 없습니다."

    ordered = urgent + picks + rolling
    html_body = render_html(
        head=head,
        tiles=[(len(hits), "새 추천", "blue"), (len(urgent), "마감 임박", "red"), (len(rolling), "상시채용", "gray")],
        overview=[{"dday": dday(it["due"]), "days": days_left(it["due"]), "score": it["score"]["score"],
                   "company": it["job"].company, "position": it["job"].position,
                   "reminder": bool(it.get("reminder")), "where": _where(it)} for it in ordered],
        sections=[(t, c, [_card_data(it) for it in items]) for t, c, items in sections],
        empty_msg=empty, footer_items=footer_items, foot=foot)

    text = [f"job-fit 아침 브리핑 — {head}",
            f"새 추천 {len(hits)} · 마감 임박 {len(urgent)} · 상시채용 {len(rolling)}", ""]
    for t, _, items in sections:
        text += _section_text(t, items)
    if empty:
        text.append(empty)
    text += ["", *[t for t, _ in footer_items], foot]
    return subject, "\n".join(text) + "\n", html_body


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
