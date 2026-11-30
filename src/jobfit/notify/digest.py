"""채널 공통 브리핑 데이터 생성 (메일·슬랙·디스코드·텔레그램이 같은 내용을 각자 형식으로 렌더링).

섹션: ⏰ 마감 임박(D-3, 이전 발송분 리마인더) → ⭐ 오늘의 추천 → ♾ 상시·채용시 마감
D-day 는 플랫폼·회사 사이트 마감일 중 빠른 날짜 기준. 문구는 i18n(ko/en/ja).
"""
from __future__ import annotations

from datetime import date

from .i18n import COUNTRY_FLAGS, fmt_date, norm_lang, t
from .langguard import brief, generated, generated_list, is_rolling, original

SITE_NAMES = {
    "ko": {"saramin": "사람인", "wanted": "원티드", "jobkorea": "잡코리아", "company": "회사 채용 사이트",
           "lead": "웹 검색", "peoplenjob": "피플앤잡"},
    "en": {"saramin": "Saramin", "wanted": "Wanted", "jobkorea": "JobKorea", "company": "Company site",
           "lead": "Web search", "peoplenjob": "PeopleNJob", "greenhouse": "Greenhouse", "lever": "Lever",
           "ashby": "Ashby", "adzuna": "Adzuna"},
    "ja": {"saramin": "サラミン", "wanted": "Wanted", "jobkorea": "JobKorea", "company": "企業サイト",
           "lead": "Web検索", "peoplenjob": "PeopleNJob"},
}
URGENT_DAYS = 3


def site_name(lang: str, site: str) -> str:
    return SITE_NAMES.get(norm_lang(lang), {}).get(site) or SITE_NAMES["en"].get(site) or site


_MULTI = {"on": False}  # 이번 브리핑에 여러 나라 공고가 섞였을 때만 국기 표시 (장식 최소화)


def _flag(job) -> str:
    return COUNTRY_FLAGS.get(getattr(job, "country", ""), "") if _MULTI["on"] else ""


def platform_label(job, lang: str) -> str:
    """지원할 플랫폼 이름. 검색 단서 공고는 '검색 단서'가 아니라 실제 플랫폼(잡코리아·LinkedIn 등)."""
    if job.site == "lead":
        from urllib.parse import urlparse

        from ..adapters.websearch import platform_name
        from .langguard import foreign
        name = platform_name(job.url)
        return urlparse(job.url).netloc.removeprefix("www.") if foreign(name, lang) else name
    return site_name(lang, job.site)


def days_left(due: str | None) -> int | None:
    try:
        return (date.fromisoformat(due[:10]) - date.today()).days
    except (TypeError, ValueError):
        return None


def dday(due: str | None, lang: str = "ko") -> str:
    d = days_left(due)
    if due is None or d is None:
        return t(lang, "rolling")
    return t(lang, "dday0") if d == 0 else (f"D-{d}" if d > 0 else t(lang, "closed"))


def _due_short(due: str | None, lang: str = "ko") -> str:
    from ..adapters.base import normalize_date
    iso = normalize_date(due)
    if not iso:
        return t(lang, "due_rolling")
    return t(lang, "due_on", date=fmt_date(lang, date.fromisoformat(iso)))


def due_text(due: str | None, lang: str = "ko") -> str:
    if not due:
        return t(lang, "due_rolling_long")
    return f"{_due_short(due, lang)} · {dday(due, lang)}"


def is_urgent(due: str | None) -> bool:
    d = days_left(due)
    return d is not None and 0 <= d <= URGENT_DAYS


def effective_due(job, v: dict | None) -> str | None:
    """플랫폼 마감일과 회사 사이트 마감일 중 더 빠른 날짜 (지원은 빠른 쪽 기준으로 준비해야 함)."""
    dates = []
    from ..adapters.base import normalize_date
    for d in (job.due, (v or {}).get("deadline")):
        if normalize_date(d):
            dates.append(normalize_date(d))
    return min(dates) if dates else None


def apply_text(job, v: dict | None, lang: str = "ko") -> tuple[str, str]:
    """(설명, 지원 링크)"""
    ch = (v or {}).get("apply_channel") or job.apply_type
    url = (v or {}).get("company_posting_url") or job.apply_url
    if ch == "company_site":
        return t(lang, "apply_company"), url or job.url
    if ch == "email":
        return t(lang, "apply_email"), job.url
    if ch == "platform":
        return t(lang, "apply_platform", site=platform_label(job, lang)), job.url
    return t(lang, "apply_unknown"), job.url


def _verify_deadline(d: str | None, lang: str) -> str:
    """회사 사이트 기준 마감 표기: 날짜는 언어별 형식, 상시는 언어별 라벨, 그 외는 '미기재'."""
    d = (d or "").strip()
    if is_rolling(d):
        return t(lang, "v_rolling")
    from ..adapters.base import normalize_date
    iso = normalize_date(d)
    return fmt_date(lang, date.fromisoformat(iso)) if iso else t(lang, "v_unknown_deadline")


def _verify_parts(v: dict | None, lang: str = "ko") -> tuple[str, str, list[str]]:
    """(제목, 상태 ok|warn|none, 세부 항목)"""
    if not v:
        return t(lang, "v_none"), "none", []
    mism = generated_list(v.get("mismatches"), lang)[:3]
    if mism:
        return t(lang, "v_warn"), "warn", mism
    if v.get("found_on_company_site"):
        return t(lang, "v_ok", deadline=_verify_deadline(v.get("deadline"), lang)), "ok", []
    return t(lang, "v_notfound"), "none", []


def _clean(it, lang: str) -> dict:
    """출력 언어 가드를 거친 표시용 필드 (원문 필드는 주석만 제거, 생성 필드는 다른 언어면 제외)."""
    j, s, v = it["job"], it["score"], it.get("verify") or {}
    return {"company": original(j.company, lang), "position": original(j.position, lang),
            "location": original(j.location, lang),
            "reasons": generated_list(s.get("reasons"), lang), "concern": generated(s.get("concern", ""), lang),
            "summary": generated(s.get("summary", ""), lang), "note": generated(v.get("note", ""), lang)}


def _card_text(it, lang: str) -> list[str]:
    j, s, v = it["job"], it["score"], it.get("verify")
    ap, link = apply_text(j, v, lang)
    vt, _, vitems = _verify_parts(v, lang)
    if vitems:
        vt += ": " + " / ".join(vitems)
    tag = f" ({t(lang, 'reminder')})" if it.get("reminder") else ""
    flag = _flag(j)
    c = _clean(it, lang)
    out = [f"[{dday(it['due'], lang)}] [{s['score']}{t(lang, 'points')}] {flag} {c['company']} — {c['position']}{tag}".replace("  ", " "),
           f"  {t(lang, 'label_due')}: {due_text(it['due'], lang)}",
           *[f"  • {t(lang, 'label_fit')}: {r}" for r in c["reasons"]],
           f"  • {t(lang, 'concern')}: {c['concern']}"]
    if c["summary"]:
        out.append(f"  • {t(lang, 'summary')}: {c['summary']}")
    out += [f"  • {t(lang, 'label_apply')}: {ap} → {link}", f"  • {t(lang, 'label_check')}: {vt}"]
    if c["note"]:
        out.append(f"  • {t(lang, 'note')}: {c['note']}")
    if link != j.url:
        out.append(f"  • {t(lang, 'platform_original')}: {j.url}")
    return out + [""]


def _card_data(it, lang: str) -> dict:
    j, s, v = it["job"], it["score"], it.get("verify")
    label, link = apply_text(j, v, lang)
    vt, vs, vitems = _verify_parts(v, lang)
    flag = _flag(j)
    c = _clean(it, lang)
    return {
        "dday": dday(it["due"], lang), "days": days_left(it["due"]), "score": s["score"],
        "company": c["company"], "position": c["position"], "reminder": bool(it.get("reminder")), "flag": flag,
        "meta": [_due_short(it["due"], lang), c["location"], site_name(lang, j.site)],
        "reasons": c["reasons"], "concern": c["concern"], "summary": c["summary"],
        "verify_title": vt, "verify_state": vs, "verify_items": vitems, "note": c["note"],
        "apply_label": label, "apply_url": link, "platform_url": j.url if link != j.url else "",
    }


def _where(it, lang: str) -> str:
    j, v = it["job"], it.get("verify")
    ch = (v or {}).get("apply_channel") or j.apply_type
    return t(lang, "where_company") if ch == "company_site" else platform_label(j, lang)


def foot_text(stats: dict, lang: str) -> str:
    """브리핑 맨 아래 집계 두 줄. 1줄: 살펴본 공고 = 조건 제외 + 새로 평가 + 이전 평가 + 평가 실패 (숫자가 맞아떨어짐).
    2줄: 추천 기준 점수와 회사 채용 페이지 확인 수. 0인 항목은 생략."""
    parts = [t(lang, key, n=stats.get(stat) or 0)
             for key, stat in (("foot_filtered", "filtered"), ("foot_new", "scored"), ("foot_reused", "reused"),
                               ("foot_score_failed", "score_failed")) if stats.get(stat)]
    line1 = t(lang, "foot_counts", fetched=stats.get("fetched", 0))
    if parts:
        line1 += t(lang, "foot_sep") + " · ".join(parts)
    line2 = [t(lang, "foot_rule", threshold=stats["threshold"])] if stats.get("threshold") is not None else []
    if stats.get("verified"):
        line2.append(t(lang, "foot_verified", n=stats["verified"]))
    return "\n".join(x for x in (line1, " · ".join(line2)) if x)


def build_digest(hits: list[dict], failures: list[str], stats: dict, *,
                 reminders: list[dict] = (), dropped: list[dict] = (), compact: bool = False,
                 lang: str = "ko") -> dict:
    """채널 공통 브리핑 데이터. compact=True 는 하루 중 추가 실행용(새 추천만, 리마인더 제외)."""
    lang = norm_lang(lang)
    _MULTI["on"] = len({getattr(x["job"], "country", "") for x in [*hits, *reminders]}) > 1
    today = date.today()
    hits = [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in hits]
    reminders = [] if compact else [{**h, "due": effective_due(h["job"], h.get("verify"))} for h in reminders]
    by_score = lambda x: -x["score"]["score"]  # noqa: E731
    urgent = sorted([h for h in hits if is_urgent(h["due"])] + reminders,
                    key=lambda x: (days_left(x["due"]), by_score(x)))
    picks = sorted([h for h in hits if not is_urgent(h["due"]) and h["due"]],
                   key=lambda x: (by_score(x), days_left(x["due"])))
    rolling = sorted([h for h in hits if not h["due"]], key=by_score)
    sections = [(t(lang, "sec_urgent"), "red", urgent), (t(lang, "sec_picks"), "blue", picks),
                (t(lang, "sec_rolling"), "gray", rolling)]

    head = fmt_date(lang, today, "date_head")
    title = t(lang, "title_compact" if compact else "title")
    subject = t(lang, "subject_compact" if compact else "subject", date=fmt_date(lang, today), n=len(hits))
    if urgent:
        subject += t(lang, "subject_urgent", n=len(urgent), dday=dday(urgent[0]["due"], lang))
    if failures:
        subject += t(lang, "subject_fail", n=len(failures))

    footer_items = [(t(lang, "dropped", company=original(d["job"].company, lang), position=original(d["job"].position, lang), reason=d["reason"]), False)
                    for d in dropped]
    footer_items += [(t(lang, "failed", msg=f), True) for f in failures]
    foot = foot_text(stats, lang)
    empty = None if (hits or reminders) else t(lang, "empty", threshold=stats.get("threshold") or 75)
    glance = t(lang, "glance", hits=len(hits), urgent=len(urgent), rolling=len(rolling))

    ordered = urgent + picks + rolling
    text = [f"job-fit · {title} — {head}", glance, ""]
    for title_, _, items in sections:
        if items:
            text += [f"■ {title_} ({len(items)})", ""] + [ln for it in items for ln in _card_text(it, lang)]
    if empty:
        text.append(empty)
    text += ["", *[x for x, _ in footer_items], foot]
    return {
        "lang": lang, "subject": subject, "title": title, "head": head, "glance": glance,
        "counts": {"hits": len(hits), "urgent": len(urgent), "rolling": len(rolling)},
        "tiles": [(len(hits), t(lang, "tile_hits"), "blue"), (len(urgent), t(lang, "tile_urgent"), "red"),
                  (len(rolling), t(lang, "tile_rolling"), "gray")],
        "overview": [{"dday": dday(it["due"], lang), "days": days_left(it["due"]), "score": it["score"]["score"],
                      "company": brief(original(it["job"].company, lang)), "position": original(it["job"].position, lang),
                      "flag": _flag(it["job"]),
                      "reminder": bool(it.get("reminder")), "where": _where(it, lang)} for it in ordered],
        "sections": [(ti, c, [_card_data(it, lang) for it in items]) for ti, c, items in sections],
        "empty": empty, "footer_items": footer_items, "foot": foot,
        "failures": list(failures), "text": "\n".join(text) + "\n",
    }
