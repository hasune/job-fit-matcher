"""매트릭스: 언어 ko/en/ja × 국가 kr/us/ca/au/jp, 실행마다 4채널(email·slack·discord·telegram) 동시 발송.

한 조합을 한 번 실행하고(캐시), 그 결과를 여러 관점으로 검사한다.
"""
from __future__ import annotations

import html as H
import json
import re
from datetime import date

import pytest

import scenario as S
from conftest import (claude_calls, last_run_stats, leaks, mails, make_home, records, reset, run_jobfit,
                      secret_hits, shoot)

LANGS = ("ko", "en", "ja")
COUNTRIES = ("kr", "us", "ca", "au", "jp")
CASES = [(c, l) for c in COUNTRIES for l in LANGS]
_CACHE: dict = {}


def case(tmp_path_factory, country, lang):
    key = (country, lang)
    if key not in _CACHE:
        reset()
        home = make_home(tmp_path_factory.mktemp("m"), country, lang)
        p = run_jobfit(home, "run")
        ms = mails()
        from conftest import mail_raw
        for x in ms:
            x["_raw"] = mail_raw(x["ID"])
        _CACHE[key] = {"home": home, "proc": p, "mails": ms, "records": records(),
                       "calls": claude_calls(home), "stats": last_run_stats(home) if (home / "data").exists() else {}}
    return _CACHE[key]


def _id(c):
    return f"{c[0]}-{c[1]}"


def norm(s: str) -> str:
    return " ".join(s.replace("​", "").split())


def hooks(r, ch):
    return [x for x in r["records"] if x.get("channel") == ch]


def all_outputs(r) -> dict[str, str]:
    m = r["mails"][0] if r["mails"] else {}
    return {"mail.subject": m.get("Subject", ""), "mail.text": m.get("Text", ""), "mail.html": m.get("HTML", ""),
            **{f"{ch}": json.dumps([x["body"] for x in hooks(r, ch)], ensure_ascii=False)
               for ch in ("slack", "discord", "telegram")}}


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_run_succeeds_and_all_channels_accept(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    assert r["proc"].returncode == 0, r["proc"].stderr[-2000:]
    assert len(r["mails"]) == 1, f"mails={len(r['mails'])}"
    for ch in ("slack", "discord", "telegram"):
        posts = hooks(r, ch)
        assert posts, f"{ch}: nothing posted"
        bad = [(x["errors"], x.get("ok_path")) for x in posts if x["errors"] or not x.get("ok_path")]
        assert not bad, f"{ch} rejected by platform rules: {bad[:3]}"
    assert not [f for f in r["stats"].get("failures", []) if f.split(":")[0] in ("email", "slack", "discord", "telegram")]


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_no_language_mixing(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    bad = {k: leaks(v, lang, country) for k, v in all_outputs(r).items()}
    bad = {k: v for k, v in bad.items() if v}
    assert not bad, bad


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_expected_jobs_threshold_and_dedupe(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    text = norm(H.unescape(r["mails"][0]["Text"]))
    cards = re.findall(r"^\[[^\]]+\] \[(\d+)[^\]]*\] .*$", r["mails"][0]["Text"], re.M)
    assert cards and all(int(s) >= S.THRESHOLD for s in cards), cards
    groups = {}
    for j in S.expected(country):
        groups.setdefault(j.get("dup") or j["ref"], []).append(j)
    n_cards = len(cards)
    assert n_cards == len(groups), f"cards {n_cards} != expected unique {len(groups)}"
    for g, js in groups.items():
        hits = sum(text.count(f"— {norm(j['position'])}") for j in js[:1])
        assert hits == 1, f"{g}: {js[0]['position']} shown {hits}x"
    for j in S.expected(country, "absent"):
        assert f"— {norm(j['position'])}" not in text, f"should be absent: {j['ref']} {j['position']}"
    card_lines = [ln for ln in r["mails"][0]["Text"].splitlines() if ln.startswith("[")]
    for j in S.expected(country, "drop"):
        assert not [ln for ln in card_lines if norm(j["position"]) in norm(ln)], f"dropped job shown as card: {j['ref']}"
        assert norm(j["position"]) in text, f"dropped job should be listed in footer: {j['ref']}"


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_dday_and_urgent(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    txt = r["mails"][0]["Text"]
    for j in S.expected(country):
        if not isinstance(j["due"], int):
            continue
        company_dl = (j.get("verify") or {}).get("deadline")
        eff = min(j["due"], company_dl) if isinstance(company_dl, int) else j["due"]
        exp = {"ko": "D-DAY", "en": "Due today", "ja": "本日締切"}[lang] if eff == 0 else f"D-{eff}"
        line = next((ln for ln in txt.splitlines() if norm(j["position"]) in norm(ln) and ln.startswith("[")), "")
        assert line.startswith(f"[{exp}]"), f"{j['ref']}: expected {exp}, line={line!r}"
    if any(j.get("urgent") for j in S.expected(country)):
        assert r["mails"][0]["Subject"].count("D-") >= 1


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_links_and_escaping(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    html = r["mails"][0]["HTML"]
    hrefs = re.findall(r"href=['\"]([^'\"]+)['\"]", html)
    assert hrefs and all(re.match(r"^https?://[^\s<>]+$", H.unescape(h)) for h in hrefs), [h for h in hrefs if not h.startswith("http")]
    known = {S.public_url(j) for j in S.JOBS} | {S.careers_url(j["ref"]) for j in S.JOBS} \
        | {S.public_url(j) + suf for j in S.JOBS for suf in ("/apply", "/application")}
    unknown = [h for h in map(H.unescape, hrefs) if h not in known]
    assert not unknown, unknown[:5]
    assert "<img src=x" not in html and "<script>" not in html, "model text must be HTML-escaped"
    assert not [h for h in hrefs if "javascript" in h.lower()]
    tg = " ".join(x["body"]["text"] for x in hooks(r, "telegram"))
    assert "<img" not in tg and "<script" not in tg


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_mail_headers_and_encoding(tmp_path_factory, country, lang):
    from conftest import mail_raw
    r = case(tmp_path_factory, country, lang)
    m = r["mails"][0]
    raw = m["_raw"]
    assert m["To"][0]["Address"] == "persona@example.test"
    assert m["From"]["Address"] == "jobfit@example.test"
    assert not m["Attachments"] and not m.get("Inline")
    assert re.search(r"Content-Type: multipart/alternative", raw)
    assert "charset=\"utf-8\"" in raw.lower() or "charset=utf-8" in raw.lower()
    hdr_subject = re.search(r"^Subject: (.*(?:\n[ \t].*)*)", raw, re.M).group(1)
    assert all(ord(c) < 128 for c in hdr_subject), "subject must be RFC2047-encoded"
    assert m["Subject"].startswith("[job-fit]")
    assert "Message-ID" in raw or "Message-Id" in raw, "no Message-ID header (spam score)"
    assert re.search(r"^Date: ", raw, re.M), "no Date header"


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_no_secrets_anywhere(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    home = r["home"]
    blobs = [r["proc"].stdout, r["proc"].stderr, *all_outputs(r).values(),
             json.dumps([c["prompt"] for c in r["calls"]], ensure_ascii=False),
             json.dumps([c["argv"] for c in r["calls"]], ensure_ascii=False)]
    db = (home / "data" / "jobfit.db").read_bytes().decode("utf-8", "replace")
    assert not secret_hits(*blobs, db)


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_claude_calls_are_sandboxed(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    assert r["calls"], "no claude calls"
    for c in r["calls"]:
        a = c["argv"]
        tools = a[a.index("--tools") + 1]
        assert "/jobfit-" in c["cwd"], c["cwd"]
        if c["kind"] in ("score", "profile"):
            assert tools == "", f"{c['kind']} must run without tools: {tools}"
        else:
            assert set(filter(None, tools.split(","))) <= {"WebSearch", "WebFetch"}, tools
            assert a[a.index("--permission-mode") + 1] == "dontAsk"
        assert "--dangerously-skip-permissions" not in a
        if c["kind"] == "score" and S.INJECTION[:30] in c["prompt"]:
            inner = c["prompt"].split("<job_posting", 1)[1]
            assert S.INJECTION[:30] in inner, "injected text must stay inside <job_posting>"
        assert re.search(rf"{ {'ko': '한국어', 'en': 'English', 'ja': '日本語'}[lang] }로만", c["prompt"]) \
            or c["kind"] in ("discover", "profile"), f"{c['kind']} prompt lacks output-language rule"


@pytest.mark.parametrize("country,lang", CASES, ids=[_id(c) for c in CASES])
def test_screenshots_render_without_overflow(tmp_path_factory, browser, country, lang):
    r = case(tmp_path_factory, country, lang)
    m = shoot(browser, r["mails"][0]["HTML"], f"mail-{country}-{lang}")
    assert m["mobile"]["sw"] <= m["mobile"]["cw"] + 1, f"mobile horizontal overflow: {m['mobile']}"
    assert m["desktop"]["sw"] <= m["desktop"]["cw"] + 1, m["desktop"]


@pytest.mark.parametrize("country,lang", [("kr", "ko"), ("us", "en"), ("jp", "ja")], ids=_id)
def test_rerun_is_idempotent(tmp_path_factory, country, lang):
    r = case(tmp_path_factory, country, lang)
    reset()
    p = run_jobfit(r["home"], "run", "--force")
    assert p.returncode == 0, p.stderr[-1500:]
    assert mails() == [], "second run the same day re-sent a briefing with no new jobs"
    assert not [x for x in records() if x.get("channel")], "webhooks re-posted"
    st = last_run_stats(r["home"])
    assert st["status"] == "ok-silent" and st["hits"] == 0, st
    _CACHE.pop((country, lang), None)
