"""수집 → 필터 → 평가 → 알림 → 기록."""
from __future__ import annotations

import os

from . import config
from .adapters.base import AdapterError
from .claude import ClaudeError
from .filters import reject_reason
from .notify import email
from .scoring import score_job
from .store import Store
from .verify import verify_job
from .adapters.base import Job


def build_adapters(prefs: dict, profile: dict, settings, log):
    sites = prefs.get("sites") or {}
    keywords = prefs.get("keywords") or profile.get("search_keywords") or []
    adapters, problems = [], []
    if sites.get("saramin"):
        from .adapters.saramin import SaraminAdapter
        try:
            adapters.append(SaraminAdapter(
                os.environ.get("SARAMIN_API_KEY", "").strip(), keywords=keywords[:8],
                locations=prefs.get("locations") or ["all"],
                job_types=prefs.get("employment_types") or [],
                days=int(prefs.get("recent_days", 7)), log=log))
        except AdapterError as e:
            problems.append(f"사람인: {e}")
    if sites.get("wanted"):
        from .adapters.wanted import WantedAdapter, read_ids
        ids = read_ids(config.INPUTS_DIR / "wanted_urls.txt")
        if ids:
            adapters.append(WantedAdapter(ids, delay=(settings.delay_min, settings.delay_max), log=log))
        elif not sites.get("websearch"):
            problems.append("원티드: inputs/wanted_urls.txt 에 공고 링크가 없습니다")
    if sites.get("websearch"):
        from .adapters.websearch import WebSearchAdapter
        try:
            adapters.append(WebSearchAdapter(
                keywords=keywords[:10], prefs=prefs, model=settings.model, claude_bin=settings.claude_bin,
                delay=(settings.delay_min, settings.delay_max), log=log))
        except AdapterError as e:
            problems.append(f"웹 검색: {e}")
    if sites.get("jobkorea"):
        problems.append("잡코리아: v0.2 에서 지원 예정")
    return adapters, problems


def run(*, dry_run: bool = False, force: bool = False, log=print) -> dict:
    settings = config.load_settings()
    prefs = config.load_yaml(config.PREFS_PATH)
    profile = config.load_yaml(config.PROFILE_PATH)
    if not profile:
        raise SystemExit("profile.yaml 이 없습니다. 먼저 `jobfit profile <문서 경로>` 를 실행하세요.")
    if not (prefs.get("sites") or {}):
        raise SystemExit("preferences.yaml 에 sites 를 하나 이상 켜 주세요 (preferences.example.yaml 참고).")

    store = Store(config.DATA_DIR / "jobfit.db")
    if not force and not dry_run and store.runs_today() >= settings.max_runs_per_day:
        raise SystemExit(f"오늘 실행 한도({settings.max_runs_per_day}회)를 넘었습니다. --force 로 무시할 수 있습니다.")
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
            kw = {"skip_wanted": lambda jid: store.was_sent("wanted", jid)} if ad.site == "websearch" else {}
            jobs = ad.fetch(settings.max_details, skip=lambda jid, s=ad.site: store.was_sent(
                "company" if s == "websearch" else s, jid), **kw)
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
                    sc = score_job(job, profile, prefs, model=settings.model, claude_bin=settings.claude_bin)
                except ClaudeError as e:
                    failures.append(f"평가 실패 {job.site}/{job.job_id}: {e}")
                    continue
                store.save_score(job.site, job.job_id, sc)
                stats["scored"] += 1
            log(f"  {sc['score']:>3}점 {job.company} / {job.position}")
            if sc["score"] >= settings.fit_threshold and not store.was_sent(job.site, job.job_id):
                hits.append({"job": job, "score": sc})

    # --- 지원처 확인: 회사 채용 사이트 교차 검증 (임계값 이상만) ---
    hits.sort(key=lambda h: -h["score"]["score"])
    dropped, kept = [], []
    stats["verified"] = 0
    for i, h in enumerate(hits):
        j = h["job"]
        v = store.get_verification(j.site, j.job_id)
        if v is None and j.site == "company":
            # 이미 회사 채용 페이지에서 직접 읽은 공고 → 별도 교차 확인 불필요
            v = {"apply_channel": "company_site", "company_posting_url": j.url, "found_on_company_site": True,
                 "status": "open" if j.status != "close" else "closed", "deadline": j.due or "상시",
                 "mismatches": [], "note": j.sections.get("지원 방법", "")}
        if v is None and settings.verify and i < settings.max_verify:
            log(f"  회사 사이트 확인: {j.company} / {j.position}")
            try:
                v = verify_job(j, model=settings.model, claude_bin=settings.claude_bin)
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
    for raw in store.sent_due_within(email.URGENT_DAYS):
        j = Job(**raw)
        if (j.site, j.job_id) in today_ids:
            continue
        sc = store.get_score(j.site, j.job_id)
        v = store.get_verification(j.site, j.job_id, max_age_hours=24 * 30)
        if sc and not (v and v.get("status") == "closed"):
            reminders.append({"job": j, "score": sc, "verify": v, "reminder": True})

    subject, text, html_body = email.render(hits, failures, stats, reminders=reminders, dropped=dropped)
    if dry_run:
        log("\n===== (dry-run) 메일 미리보기 =====\n" + subject + "\n\n" + text)
        preview = config.DATA_DIR / "last_digest.html"
        preview.write_text(html_body, "utf-8")
        log(f"HTML 미리보기: {preview}")
    else:
        email.send(settings, subject, text, html_body)  # 매일 브리핑은 신규가 없어도 발송
        store.mark_sent([(h["job"].site, h["job"].job_id) for h in hits])
        log(f"메일 발송: {settings.notify_email} (추천 {len(hits)}건, 리마인더 {len(reminders)}건)")
    stats.update(hits=len(hits), reminders=len(reminders), failures=failures)
    store.finish_run(run_id, "dry-run" if dry_run else "ok", stats)
    return stats
