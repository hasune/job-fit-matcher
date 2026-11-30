"""수집 → 필터 → 평가 → 알림 → 기록."""
from __future__ import annotations

from .messages import m, set_ui_lang

import os
import re
from datetime import date

from . import config
from .adapters.base import AdapterError
from .claude import ClaudeError
from .filters import reject_reason
from .notify import dispatch, email, selected_channels
from .notify.digest import URGENT_DAYS, build_digest
from .scoring import score_job
from .store import Store
from .verify import verify_job
from .adapters.base import Job


def _watch_entries(prefs: dict, code: str) -> list[dict]:
    """관심 기업 → 해당 국가 항목. 최상위 목록에서 country 미지정 항목은 첫 번째 국가로 본다."""
    from .countries import country_cfg, country_codes
    first = country_codes(prefs)[0]
    norm = lambda c: c if isinstance(c, dict) else {"name": str(c)}  # noqa: E731
    out = [{**norm(c), "country": code} for c in (prefs.get("watch_companies") or [])
           if (norm(c).get("country") or first) == code]
    out += [{**norm(c), "country": code} for c in country_cfg(prefs, code)["watch_companies"]]
    return out


def build_adapters(prefs: dict, profile: dict, settings, log):
    from .countries import country_cfg, country_codes
    sites = prefs.get("sites") or {}
    base_kw = prefs.get("keywords") or profile.get("search_keywords") or []
    adapters, problems = [], []
    delay = (settings.delay_min, settings.delay_max)
    for code in country_codes(prefs):
        cfg = country_cfg(prefs, code)
        keywords = cfg["keywords"] or base_kw
        if code == "kr":
            if sites.get("saramin"):
                from .adapters.saramin import SaraminAdapter
                try:
                    adapters.append(SaraminAdapter(
                        os.environ.get("SARAMIN_API_KEY", "").strip(), keywords=keywords[:8],
                        locations=cfg["locations"] or ["all"], job_types=prefs.get("employment_types") or [],
                        days=int(prefs.get("recent_days", 7)), log=log))
                except AdapterError as e:
                    problems.append(m("p_saramin", e=e))
            if sites.get("wanted"):
                from .adapters.wanted import WantedAdapter, read_ids
                ids = read_ids(config.INPUTS_DIR / "wanted_urls.txt")
                if ids:
                    adapters.append(WantedAdapter(ids, delay=delay, log=log))
                elif not sites.get("websearch"):
                    problems.append(m("p_wanted_empty"))
            if sites.get("jobkorea"):
                problems.append(m("p_jobkorea"))
        if sites.get("websearch", code != "kr"):
            from .adapters.websearch import WebSearchAdapter
            try:
                adapters.append(WebSearchAdapter(
                    keywords=keywords[:10], prefs=prefs, model=settings.model, claude_bin=settings.claude_bin,
                    delay=delay, log=log, country=code, locations=cfg["locations"]))
            except AdapterError as e:
                problems.append(m("p_websearch", code=code, e=e))
        watch = _watch_entries(prefs, code)
        ats_watch = [c for c in watch if c.get("ats")]
        web_watch = [c for c in watch if not c.get("ats")]
        if ats_watch:
            from .adapters.ats import ATSWatchAdapter
            adapters.append(ATSWatchAdapter(ats_watch, keywords=keywords, delay=delay, log=log))
        if web_watch:
            from .adapters.watch import WatchAdapter
            adapters.append(WatchAdapter(web_watch, keywords=keywords[:10], prefs=prefs, model=settings.model,
                                         claude_bin=settings.claude_bin, log=log, country=code))
    return adapters, problems


# 같은 공고가 여러 출처에서 나올 때 남길 쪽 (회사 원문·ATS > 원티드 > 사람인 > 기타 > 검색 단서)
SITE_PRIORITY = {"company": 0, "greenhouse": 0, "lever": 0, "ashby": 0, "wanted": 1, "saramin": 2,
                 "peoplenjob": 3, "lead": 9}
_CORP = re.compile(r"\(주\)|㈜|주식회사|株式会社|\b(inc|corp|co|ltd|llc|gmbh|k\.k)\b\.?", re.I)


def same_posting_key(job) -> str:
    """출처가 달라도 같은 공고로 볼 키: 회사명(법인 표기 제거)+직무명, 공백·기호 무시."""
    norm = lambda s: re.sub(r"[\W_]+", "", _CORP.sub("", s or "").lower())  # noqa: E731
    return f"{norm(job.company)}|{norm(job.position)}"


def dedupe(hits: list[dict]) -> tuple[list[dict], list[tuple[str, str]]]:
    """같은 (site, job_id) 또는 같은 회사·직무 → 하나만 남긴다. 반환: (남긴 목록, 합쳐진 공고의 (site, job_id))."""
    best: dict[str, dict] = {}
    merged: list[tuple[str, str]] = []
    for h in hits:
        k = same_posting_key(h["job"])
        cur = best.get(k)
        if cur is None:
            best[k] = h
            continue
        a, b = cur["job"], h["job"]
        keep_new = (SITE_PRIORITY.get(b.site, 5), -h["score"]["score"]) < (SITE_PRIORITY.get(a.site, 5), -cur["score"]["score"])
        loser = cur if keep_new else h
        if keep_new:
            best[k] = h
        if (loser["job"].site, loser["job"].job_id) != (best[k]["job"].site, best[k]["job"].job_id):
            merged.append((loser["job"].site, loser["job"].job_id))
    return list(best.values()), merged


def _short(msg: str, n: int = 160) -> str:
    """브리핑에 싣는 실패 문구: 한 줄·짧게 (원시 출력·JSON 은 로그에만)."""
    s = " ".join(str(msg).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _lead_note(url: str, lang: str) -> str:
    """검색 단서 공고의 안내 문구(출력 언어). 플랫폼 이름이 다른 언어면 도메인으로 표기."""
    from urllib.parse import urlparse

    from .adapters.websearch import platform_name
    from .notify.i18n import t
    from .notify.langguard import foreign
    src = platform_name(url)
    if foreign(src, lang):
        src = urlparse(url).netloc.removeprefix("www.")
    return t(lang, "lead_note", src=src)


def run(*, dry_run: bool = False, force: bool = False, log=print) -> dict:
    settings = config.load_settings()
    prefs = config.load_yaml(config.PREFS_PATH)
    profile = config.load_yaml(config.PROFILE_PATH)
    set_ui_lang(prefs.get("language"))
    if not profile:
        raise SystemExit(m("no_profile"))
    from .countries import country_codes
    if not (any((prefs.get("sites") or {}).values()) or prefs.get("watch_companies")
            or any(c != "kr" for c in country_codes(prefs))):
        raise SystemExit(m("no_source"))

    store = Store(config.DATA_DIR / "jobfit.db")
    times = ((prefs.get("notify") or {}).get("times")) or []
    max_runs = max(settings.max_runs_per_day, len(times) + 1)  # 예약 횟수 + 수동 1회 여유
    if not force and not dry_run and store.runs_today() >= max_runs:
        raise SystemExit(m("run_limit", n=max_runs))
    channels = selected_channels(prefs)
    from .notify.i18n import norm_lang
    lang = norm_lang(prefs.get("language"))
    compact = store.briefed_today() and not dry_run
    run_id = store.start_run("dry-run" if dry_run else "running")
    from .claude import USAGE, reset_usage
    import time as _time
    reset_usage()
    t_start = _time.monotonic()

    adapters, failures = build_adapters(prefs, profile, settings, log)
    if not adapters:
        store.finish_run(run_id, "failed", {"failures": failures})
        raise SystemExit(m("no_adapters") + "\n- " + "\n- ".join(failures))

    stats = {"fetched": 0, "filtered": 0, "scored": 0, "reused": 0, "score_failed": 0, "threshold": settings.fit_threshold}
    hits = []
    for ad in adapters:
        log(m("collecting", site=ad.site))
        try:
            kw = {}
            if ad.site.startswith(("websearch", "watch")):
                # 웹 검색·관심 기업은 여러 출처(회사 사이트·단서·피플앤잡·ATS)의 공고를 만든다
                skip = lambda jid: any(store.skip(s, jid) for s in  # noqa: E731
                                       ("company", "lead", "peoplenjob", "greenhouse", "lever", "ashby"))
                if ad.site.startswith("websearch"):
                    kw = {"skip_wanted": lambda jid: store.skip("wanted", jid)}
            elif ad.site == "ats":
                skip = store.skip  # (site, job_id)
            else:
                skip = lambda jid, s=ad.site: store.skip(s, jid)  # noqa: E731
            jobs = ad.fetch(settings.max_details, skip=skip, **kw)
        except Exception as e:  # noqa: BLE001 — 소스 하나의 실패(Claude 오류·파싱·네트워크)가 브리핑 전체를 막지 않게
            msg = str(e) if isinstance(e, (AdapterError, ClaudeError, OSError)) else f"{type(e).__name__}: {e}"
            failures.append(f"{ad.site}: {config.redact(_short(msg))}")
            log(m("failed", msg=failures[-1]))
            continue
        failures += [config.redact(x) for x in getattr(ad, "problems", [])]
        stats["fetched"] += len(jobs)
        for job in jobs:
            store.upsert_job(job)  # 원문 스냅샷 보관 (공고가 내려가도 로컬에 남음)
            why = reject_reason(job, prefs)
            if why:
                stats["filtered"] += 1
                log(m("skipped", company=job.company, position=job.position, why=why))
                continue
            sc = store.get_score(job.site, job.job_id)
            if sc is None:
                try:
                    sc = score_job(job, profile, prefs, model=settings.model, claude_bin=settings.claude_bin, lang=lang)
                except ClaudeError as e:
                    failures.append(m("f_score", site=job.site, id=job.job_id, e=_short(str(e))))
                    stats["score_failed"] += 1
                    continue
                store.save_score(job.site, job.job_id, sc)
                stats["scored"] += 1
            else:
                stats["reused"] += 1  # 이전 실행에서 평가한 점수 재사용 (브리핑 집계: 수집 = 제외+신규+재사용+실패)
            log(m("scored", score=sc["score"], company=job.company, position=job.position))
            if sc["score"] >= settings.fit_threshold and not store.was_sent(job.site, job.job_id):
                hits.append({"job": job, "score": sc})

    # --- 이전 실행에서 평가만 하고 아직 안 보낸 고득점 공고 이어받기 ---
    in_hits = {(h["job"].site, h["job"].job_id) for h in hits}
    for raw, sc in store.pending_hits(settings.fit_threshold):
        j = Job(**raw)
        if (j.site, j.job_id) not in in_hits and not store.is_closed(j.site, j.job_id) \
                and reject_reason(j, prefs) is None:
            hits.append({"job": j, "score": sc})
            log(m("carried", score=sc["score"], company=j.company, position=j.position))

    # --- 같은 공고 합치기 (같은 실행에서 두 소스가 같은 공고를 가져온 경우 포함) ---
    hits, merged = dedupe(hits)

    # --- 지원처 확인: 회사 채용 사이트 교차 검증 (임계값 이상만) ---
    hits.sort(key=lambda h: -h["score"]["score"])
    dropped, kept = [], []
    stats["verified"] = 0
    for i, h in enumerate(hits):
        j = h["job"]
        v = store.get_verification(j.site, j.job_id)
        if v is None and j.site == "lead":
            # 단서 확인 단계에서 이미 회사 공식 페이지를 찾아봤고 못 찾은 공고
            v = {"apply_channel": "platform", "company_posting_url": "", "found_on_company_site": False,
                 "status": "unknown", "deadline": "", "mismatches": [],
                 "note": _lead_note(j.url, lang)}
        if v is None and j.site in ("company", "greenhouse", "lever", "ashby"):
            # 이미 회사 채용 페이지에서 직접 읽은 공고 → 별도 교차 확인 불필요
            v = {"apply_channel": "company_site", "company_posting_url": j.url, "found_on_company_site": True,
                 "status": "open" if j.status != "close" else "closed", "deadline": j.due or "rolling",
                 "mismatches": [], "note": j.sections.get("지원 방법", "")}
        if v is None and settings.verify and i < settings.max_verify:
            log(m("verifying", company=j.company, position=j.position))
            try:
                v = verify_job(j, model=settings.model, claude_bin=settings.claude_bin, lang=lang)
                store.save_verification(j.site, j.job_id, v)
                stats["verified"] += 1
            except ClaudeError as e:
                failures.append(m("f_verify", company=j.company, e=_short(str(e))))
        h["verify"] = v
        from .notify.digest import effective_due
        due = effective_due(j, v)
        if v and v.get("status") == "closed":
            dropped.append({"job": j, "reason": m("r_closed_company")})
        elif due and due < date.today().isoformat():
            dropped.append({"job": j, "reason": m("r_closed")})
        else:
            kept.append(h)
    hits = kept

    # --- 리마인더: 이전에 보낸 공고 중 마감 D-3 이내 ---
    today_ids = {(h["job"].site, h["job"].job_id) for h in hits}
    reminders = []
    for raw in store.sent_due_within(URGENT_DAYS):
        j = Job(**raw)
        if (j.site, j.job_id) in today_ids:
            continue
        sc = store.get_score(j.site, j.job_id)
        v = store.get_verification(j.site, j.job_id, max_age_hours=24 * 30)
        if sc and not (v and v.get("status") == "closed"):
            reminders.append({"job": j, "score": sc, "verify": v, "reminder": True})

    digest = build_digest(hits, failures, stats, reminders=reminders, dropped=dropped, compact=compact, lang=lang)
    if dry_run:
        log("\n" + m("dry_run_head") + "\n" + digest["subject"] + "\n\n" + digest["text"])
        preview = config.DATA_DIR / "last_digest.html"
        preview.write_text(email.html_of(digest), "utf-8")
        log(m("html_preview", path=preview, channels=", ".join(channels)))
        status = "dry-run"
    elif compact and not hits:
        log(m("compact_silent"))
        status = "ok-silent"
    else:
        # 그날 첫 실행 = 전체 브리핑(신규가 없어도 발송), 이후 실행 = 새 추천만 간결하게
        try:
            channel_errors = dispatch(settings, digest, channels, log=log)
        except RuntimeError as e:  # 모든 채널 실패 → 발송 기록 없이 종료(다음 실행에서 다시 보냄)
            store.finish_run(run_id, "failed", {**stats, "failures": failures + [config.redact(str(e))]})
            raise SystemExit(config.redact(str(e))) from None
        failures += channel_errors
        # 합쳐진 중복 공고도 보낸 것으로 기록 → 다음 날 다른 출처로 다시 오지 않게
        store.mark_sent([(h["job"].site, h["job"].job_id) for h in hits] + merged)
        status = "ok"
    stats["usage"] = {"minutes": round((_time.monotonic() - t_start) / 60, 1), "claude_calls": USAGE["calls"],
                      "claude_minutes": round(USAGE["seconds"] / 60, 1),
                      "api_equiv_usd": round(USAGE["cost_usd"], 2),
                      "by_kind": {k: {"calls": v["calls"], "usd": round(v["cost_usd"], 3)}
                                  for k, v in USAGE["by_kind"].items()}}
    log(m("usage_line", **{k: stats["usage"][k] for k in ("minutes", "claude_calls", "api_equiv_usd")}))
    stats.update(hits=len(hits), reminders=len(reminders) if not compact else 0, failures=failures,
                 mode="compact" if compact else "briefing")
    store.finish_run(run_id, status, stats)
    return stats
