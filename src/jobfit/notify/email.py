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


def due_text(due: str | None) -> str:
    if not due:
        return "상시·채용시 마감 (예고 없이 내려갈 수 있음)"
    d = date.fromisoformat(due[:10])
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]}) 마감 · {dday(due)}"


def is_urgent(job) -> bool:
    d = days_left(job.due)
    return d is not None and 0 <= d <= URGENT_DAYS


def apply_text(job, v: dict | None) -> tuple[str, str]:
    """(설명, 지원 링크)"""
    site = SITE_NAMES.get(job.site, job.site)
    ch = (v or {}).get("apply_channel") or job.apply_type
    url = (v or {}).get("company_posting_url") or job.apply_url
    if ch == "company_site":
        return "회사 채용 사이트에서 지원", url or job.url
    if ch == "email":
        return "이메일 지원 (원문 확인)", job.url
    if ch == "platform":
        return f"{site}에서 바로 지원", job.url
    return "지원 경로 확인 필요", job.url


def verify_text(job, v: dict | None) -> tuple[str, str]:
    """(설명, 상태: ok | warn | none)"""
    if not v:
        return "회사 사이트 교차 확인 안 됨", "none"
    if v.get("mismatches"):
        diffs = [m if len(m) <= 90 else m[:88] + "…" for m in v["mismatches"][:3]]
        return "⚠ 플랫폼과 다름: " + " / ".join(diffs), "warn"
    if v.get("found_on_company_site"):
        dl = v.get("deadline") or "미기재"
        return f"✔ 회사 사이트에서 확인 (진행중 · 마감 {dl})", "ok"
    return "회사 사이트에서 공고를 찾지 못함 — 플랫폼 공고 기준", "none"


def _card_text(it) -> list[str]:
    j, s, v = it["job"], it["score"], it.get("verify")
    ap, link = apply_text(j, v)
    vt, _ = verify_text(j, v)
    tag = " (리마인더)" if it.get("reminder") else ""
    out = [f"[{dday(j.due)}] [{s['score']}점] {j.company} — {j.position}{tag}",
           f"  마감: {due_text(j.due)}",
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


def _card_html(it) -> str:
    e = html.escape
    j, s, v = it["job"], it["score"], it.get("verify")
    ap, link = apply_text(j, v)
    vt, state = verify_text(j, v)
    vcolor = {"ok": "#2b8a3e", "warn": "#c92a2a"}.get(state, "#868e96")
    urgent = is_urgent(j)
    badge_bg = "#e03131" if urgent else ("#495057" if j.due is None else "#1971c2")
    reasons = "".join(f"<li>{e(r)}</li>" for r in s.get("reasons", []))
    extra = f"<div style='font-size:12px;color:#495057'>참고: {e(v['note'])}</div>" if v and v.get("note") else ""
    rem = " <span style='font-size:12px;color:#868e96'>리마인더</span>" if it.get("reminder") else ""
    plat = (f" · <a href='{e(j.url)}' style='color:#868e96'>플랫폼 원문</a>" if link != j.url else "")
    return (
        "<div style='margin:0 0 14px;padding:14px 16px;border:1px solid #dee2e6;border-radius:8px'>"
        f"<div><span style='background:{badge_bg};color:#fff;border-radius:4px;padding:2px 8px;font-size:12px;"
        f"font-weight:700'>{e(dday(j.due))}</span> <span style='font-weight:700;color:#1c7ed6'>{s['score']}점</span>"
        f"{rem}</div>"
        f"<div style='font-size:16px;font-weight:700;margin:6px 0 2px'>{e(j.company)} — {e(j.position)}</div>"
        f"<div style='font-size:13px;color:#495057'>{e(due_text(j.due))} · {e(SITE_NAMES.get(j.site, j.site))}"
        f"{' · ' + e(j.location) if j.location else ''}</div>"
        f"<ul style='margin:8px 0;padding-left:18px;font-size:14px'>{reasons}"
        f"<li style='color:#e8590c'>우려: {e(s.get('concern', ''))}</li></ul>"
        + (f"<div style='font-size:13px;color:#343a40;margin-bottom:6px'>{e(s['summary'])}</div>" if s.get("summary") else "")
        + f"<div style='font-size:13px;color:{vcolor}'>{e(vt)}</div>{extra}"
        f"<div style='margin-top:8px;font-size:14px'><a href='{e(link)}' style='font-weight:700'>{e(ap)} →</a>{plat}</div>"
        "</div>")


def _section(title: str, items: list) -> tuple[list[str], str]:
    if not items:
        return [], ""
    t = [f"■ {title} ({len(items)})", ""] + [l for it in items for l in _card_text(it)]
    h = (f"<h2 style='font-size:17px;margin:26px 0 10px'>{html.escape(title)} "
         f"<span style='color:#868e96;font-weight:400'>{len(items)}</span></h2>" + "".join(_card_html(i) for i in items))
    return t, h


def render(hits: list[dict], failures: list[str], stats: dict, *,
           reminders: list[dict] = (), dropped: list[dict] = ()) -> tuple[str, str, str]:
    today = date.today()
    by_score = lambda x: -x["score"]["score"]  # noqa: E731
    urgent = sorted([h for h in hits if is_urgent(h["job"])] + list(reminders),
                    key=lambda x: (days_left(x["job"].due), by_score(x)))
    picks = sorted([h for h in hits if not is_urgent(h["job"]) and h["job"].due], key=by_score)
    rolling = sorted([h for h in hits if not h["job"].due], key=by_score)

    head = f"{today.month}/{today.day}({WEEKDAYS[today.weekday()]})"
    subject = f"[job-fit] {head} 추천 {len(hits)}건"
    if urgent:
        subject += f" · 마감 임박 {len(urgent)}건 (가장 빠른 {dday(urgent[0]['job'].due)})"
    if failures:
        subject += f" · ⚠ 실패 {len(failures)}"

    glance = (f"오늘 새 추천 {len(hits)}건 · 마감 임박 {len(urgent)}건 · 상시채용 {len(rolling)}건"
              f" · 임계값 {stats.get('threshold')}점")
    text = [f"job-fit 아침 브리핑 — {head}", glance, ""]
    font = "-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif"
    body = [f'<div style="font-family:{font};'
            f'max-width:680px;margin:auto;color:#212529">'
            
            f"<h1 style='font-size:20px;margin:0'>job-fit 아침 브리핑 <span style='color:#868e96;font-weight:400'>"
            f"{html.escape(head)}</span></h1><p style='color:#495057;margin:6px 0 0'>{html.escape(glance)}</p>"]
    for title, items in (("⏰ 마감 임박 (D-3 이내)", urgent), ("⭐ 오늘의 추천", picks),
                         ("♾ 상시·채용시 마감 — 빠른 지원 권장", rolling)):
        t, h = _section(title, items)
        text += t
        body.append(h)
    if not (hits or reminders):
        text.append("오늘은 임계값 이상 신규 공고가 없습니다.")
        body.append("<p style='margin-top:24px'>오늘은 임계값 이상 신규 공고가 없습니다.</p>")

    tail_t, tail_h = [], []
    for d in dropped:
        msg = f"제외: {d['job'].company} — {d['job'].position} ({d['reason']})"
        tail_t.append(msg)
        tail_h.append(f"<li>{html.escape(msg)}</li>")
    for f in failures:
        tail_t.append(f"⚠ 실패: {f}")
        tail_h.append(f"<li style='color:#c92a2a'>⚠ 실패: {html.escape(f)}</li>")
    foot = (f"수집 {stats.get('fetched', 0)} · 조건 필터 제외 {stats.get('filtered', 0)} · "
            f"Claude 평가 {stats.get('scored', 0)} · 회사 사이트 확인 {stats.get('verified', 0)}")
    text += ["", *tail_t, foot]
    body.append(f"<ul style='font-size:12px;color:#868e96;margin-top:28px'>{''.join(tail_h)}</ul>"
                f"<p style='font-size:12px;color:#868e96'>{html.escape(foot)}<br>"
                "개인 열람용 요약입니다. 수집 데이터를 재배포하지 마세요.</p></div>")
    return subject, "\n".join(text) + "\n", "".join(body)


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
