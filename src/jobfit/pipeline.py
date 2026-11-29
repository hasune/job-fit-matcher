"""수집 → 필터 → 평가 → 알림 → 기록."""
from __future__ import annotations

import os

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
                    problems.append(f"사람인: {e}")
            if sites.get("wanted"):
                from .adapters.wanted import WantedAdapter, read_ids
                ids = read_ids(config.INPUTS_DIR / "wanted_urls.txt")
                if ids:
                    adapters.append(WantedAdapter(ids, delay=delay, log=log))
                elif not sites.get("websearch"):
                    problems.append("원티드: inputs/wanted_urls.txt 에 공고 링크가 없습니다")
            if sites.get("jobkorea"):
                problems.append("잡코리아: 공식 API 가 공공기관·학교 대상이라 웹 검색 단서로만 지원합니다")
        if sites.get("websearch", code != "kr"):
            from .adapters.websearch import WebSearchAdapter
            try:
                adapters.append(WebSearchAdapter(
                    keywords=keywords[:10], prefs=prefs, model=settings.model, claude_bin=settings.claude_bin,
                    delay=delay, log=log, country=code, locations=cfg["locations"]))
            except AdapterError as e:
                problems.append(f"웹 검색({code}): {e}")
        watch = _watch_entries(prefs, code)
        ats_watch = [c for c in watch if c.get("ats")]
        web_watch = [c for c in watch if not c.get("ats")]
        if ats_watch:
            from .adapters.ats import ATSWatchAdapter
            adapters.append(ATSWatchAdapter(ats_watch, keywords=keywords, log=log))
        if web_watch:
            from .adapters.watch import WatchAdapter
            adapters.append(WatchAdapter(web_watch, keywords=keywords[:10], prefs=prefs, model=settings.model,
                                         claude_bin=settings.claude_bin, log=log, country=code))
    return adapters, problems


def run(*, dry_run: bool = False, force: bool = False, log=print) -> dict:
    settings = config.load_settings()
    prefs = config.load_yaml(config.PREFS_PATH)
    profile = config.load_yaml(config.PROFILE_PATH)
    if not profile:
        raise SystemExit("profile.yaml 이 없습니다. 먼저 `jobfit profile <문서 경로>` 를 실행하세요.")
    from .countries import country_codes
    if not (any((prefs.get("sites") or {}).values()) or prefs.get("watch_companies")
            or any(c != "kr" for c in country_codes(prefs))):
        raise SystemExit("preferences.yaml: enable at least one source (sites / watch_companies) — "
                         "see preferences.example.yaml")

    store = Store(config.DATA_DIR / "jobfit.db")
    times = ((prefs.get("notify") or {}).get("times")) or []
    max_runs = max(settings.max_runs_per_day, len(times) + 1)  # 예약 횟수 + 수동 1회 여유
    if not force and not dry_run and store.runs_today() >= max_runs:
        raise SystemExit(f"오늘 실행 한도({max_runs}회)를 넘었습니다. --force 로 무시할 수 있습니다.")
    channels = selected_channels(prefs)
    from .notify.i18n import norm_lang
    lang = norm_lang(prefs.get("language"))
    compact = store.briefed_today() and not dry_run
    run_id = store.start_run("dry-run" if dry_run else "running")

    adapters, failures = build_adapters(prefs, profile, settings, log)
    if not adapters:
        store.finish_run(run_id, "failed", {"failures": failures})
        raise SystemExit("사용 가능한 사이트가 없습니다:\n- " + "\n- ".join(failures))

    stats = {"fetched": 0, "filtered": 0, "scored": 0, "threshold": settings.fit_threshold}
    hits = []
    for ad in adapters:
        log(f"[{ad.site}] 수집 중")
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
        except (AdapterError, OSError) as e:
            failures.append(f"{ad.site}: {config.redact(str(e))}")
            log(f"  실패: {failures[-1]}")
            continue
        stats["fetched"] += len(jobs)
        for job in jobs:
            store.upsert_job(job)  # 원문 스냅샷 보관 (공고가 내려가도 로컬에 남음)
            why = reject_reason(job, prefs)
            if why:
                stats["filtered"] += 1
                log(f"  - 제외 {job.company} / {job.position}: {why}")
                continue
            sc = store.get_score(job.site, job.job_id)
            if sc is None:
                try:
                    sc = score_job(job, profile, prefs, model=settings.model, claude_bin=settings.claude_bin, lang=lang)
                except ClaudeError as e:
                    failures.append(f"평가 실패 {job.site}/{job.job_id}: {e}")
                    continue
                store.save_score(job.site, job.job_id, sc)
                stats["scored"] += 1
            log(f"  {sc['score']:>3}점 {job.company} / {job.position}")
            if sc["score"] >= settings.fit_threshold and not store.was_sent(job.site, job.job_id):
                hits.append({"job": job, "score": sc})

    # --- 이전 실행에서 평가만 하고 아직 안 보낸 고득점 공고 이어받기 ---
    in_hits = {(h["job"].site, h["job"].job_id) for h in hits}
    for raw, sc in store.pending_hits(settings.fit_threshold):
        j = Job(**raw)
        if (j.site, j.job_id) not in in_hits and not store.is_closed(j.site, j.job_id) \
                and reject_reason(j, prefs) is None:
            hits.append({"job": j, "score": sc})
            log(f"  이어받음 {sc['score']}점 {j.company} / {j.position}")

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
                 "note": j.sections.get("참고", "")}
        if v is None and j.site in ("company", "greenhouse", "lever", "ashby"):
            # 이미 회사 채용 페이지에서 직접 읽은 공고 → 별도 교차 확인 불필요
            v = {"apply_channel": "company_site", "company_posting_url": j.url, "found_on_company_site": True,
                 "status": "open" if j.status != "close" else "closed", "deadline": j.due or "상시",
                 "mismatches": [], "note": j.sections.get("지원 방법", "")}
        if v is None and settings.verify and i < settings.max_verify:
            log(f"  회사 사이트 확인: {j.company} / {j.position}")
            try:
                v = verify_job(j, model=settings.model, claude_bin=settings.claude_bin, lang=lang)
                store.save_verification(j.site, j.job_id, v)
                stats["verified"] += 1
            except ClaudeError as e:
                failures.append(f"회사 사이트 확인 실패 {j.company}: {e}")
        h["verify"] = v
        if v and v.get("status") == "closed":
            dropped.append({"job": j, "reason": "회사 사이트 기준 마감"})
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
        log("\n===== (dry-run) 브리핑 미리보기 =====\n" + digest["subject"] + "\n\n" + digest["text"])
        preview = config.DATA_DIR / "last_digest.html"
        preview.write_text(email.html_of(digest), "utf-8")
        log(f"HTML 미리보기: {preview}  (채널: {', '.join(channels)})")
        status = "dry-run"
    elif compact and not hits:
        log("오늘 브리핑은 이미 보냈고 새 추천이 없어 알림을 보내지 않았습니다.")
        status = "ok-silent"
    else:
        # 그날 첫 실행 = 전체 브리핑(신규가 없어도 발송), 이후 실행 = 새 추천만 간결하게
        channel_errors = dispatch(settings, digest, channels, log=log)
        failures += channel_errors
        store.mark_sent([(h["job"].site, h["job"].job_id) for h in hits])
        status = "ok"
    stats.update(hits=len(hits), reminders=len(reminders) if not compact else 0, failures=failures,
                 mode="compact" if compact else "briefing")
    store.finish_run(run_id, status, stats)
    return stats
