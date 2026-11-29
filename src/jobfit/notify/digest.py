"""채널 공통 브리핑 데이터 생성 (메일·슬랙·디스코드·텔레그램이 같은 내용을 각자 형식으로 렌더링).

섹션: ⏰ 마감 임박(D-3, 이전 발송분 리마인더) → ⭐ 오늘의 추천 → ♾ 상시·채용시 마감
D-day 는 플랫폼·회사 사이트 마감일 중 빠른 날짜 기준.
"""
from __future__ import annotations

from datetime import date

SITE_NAMES = {"saramin": "사람인", "wanted": "원티드", "jobkorea": "잡코리아", "company": "회사 채용 사이트",
              "lead": "검색 단서", "peoplenjob": "피플앤잡"}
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


def build_digest(hits: list[dict], failures: list[str], stats: dict, *,
                 reminders: list[dict] = (), dropped: list[dict] = (), compact: bool = False) -> dict:
    """채널 공통 브리핑 데이터. compact=True 는 하루 중 추가 실행용(새 추천만, 리마인더 제외)."""
    today = date.today()
    hits = [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in hits]
    reminders = [] if compact else [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in reminders]
    by_score = lambda x: -x["score"]["score"]  # noqa: E731
    urgent = sorted([h for h in hits if is_urgent(h["due"])] + reminders,
                    key=lambda x: (days_left(x["due"]), by_score(x)))
    picks = sorted([h for h in hits if not is_urgent(h["due"]) and h["due"]],
                   key=lambda x: (by_score(x), days_left(x["due"])))
    rolling = sorted([h for h in hits if not h["due"]], key=by_score)
    sections = [("⏰ 마감 임박 (D-3 이내)", "red", urgent), ("⭐ 오늘의 추천", "blue", picks),
                ("♾ 상시·채용시 마감 — 빠른 지원 권장", "gray", rolling)]

    wd = WEEKDAYS[today.weekday()]
    head = f"{today.year}. {today.month}. {today.day}. ({wd})"
    title = "새 추천 공고" if compact else "아침 채용 브리핑"
    subject = f"[job-fit] {today.month}/{today.day}({wd}) " + ("새 추천" if compact else "추천") + f" {len(hits)}건"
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
    text = [f"job-fit {title} — {head}",
            f"새 추천 {len(hits)} · 마감 임박 {len(urgent)} · 상시채용 {len(rolling)}", ""]
    for t, _, items in sections:
        text += _section_text(t, items)
    if empty:
        text.append(empty)
    text += ["", *[t for t, _ in footer_items], foot]
    return {
        "subject": subject, "title": title, "head": head,
        "counts": {"hits": len(hits), "urgent": len(urgent), "rolling": len(rolling)},
        "tiles": [(len(hits), "새 추천", "blue"), (len(urgent), "마감 임박", "red"), (len(rolling), "상시채용", "gray")],
        "overview": [{"dday": dday(it["due"]), "days": days_left(it["due"]), "score": it["score"]["score"],
                      "company": it["job"].company, "position": it["job"].position,
                      "reminder": bool(it.get("reminder")), "where": _where(it)} for it in ordered],
        "sections": [(t, c, [_card_data(it) for it in items]) for t, c, items in sections],
        "empty": empty, "footer_items": footer_items, "foot": foot,
        "failures": list(failures), "text": "\n".join(text) + "\n",
    }
