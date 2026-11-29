"""E2E 목 서버: 가짜 채용 소스(원티드·사람인 API·ATS·회사 채용 페이지) + 웹훅 수신(슬랙·디스코드·텔레그램).

웹훅은 각 플랫폼의 실제 제한·형식 규칙으로 검사하고, 어기면 실제 서비스처럼 4xx 로 거절한다.
모든 요청은 기록되어 테스트가 GET /_records 로 읽는다. POST /_faults 로 실패를 주입한다.
"""
from __future__ import annotations

import html
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scenario as S  # noqa: E402

LOCK = threading.Lock()
RECORDS: list[dict] = []
FAULTS: dict = {}   # 예: {"greenhouse:acmeco": 500, "slack": 500, "wanted:1009": "hang", "telegram": 429}


# ---------------- 소스 응답 ----------------
def wanted_page(num: str):
    j = S.BY_REF.get(f"kr-w{num}")
    if not j:
        return 404, "text/html", "<h1>404</h1>"
    if j.get("http"):
        return j["http"], "text/html", "<h1>gone</h1>"
    if j.get("slow"):
        time.sleep(j["slow"])
    if j.get("broken"):
        return 200, "text/html; charset=utf-8", "<html><body><div id='app'>리뉴얼된 페이지 &nbsp; <b>깨진<i></body>"
    data = {"position": j["position"], "company": {"company_name": j["company"]}, "due_time": S.day(j["due"]),
            "address": {"location": "서울", "district": "강남구"}, "career": {"annual_from": 7, "annual_to": 15},
            "employment_type": "regular", "is_remote_work": False, "status": j.get("status", "active"),
            "main_tasks": S.body(j), "requirements": "• Kubernetes​ 운영 경험", "intro": "가상 회사 소개 &amp; 😀",
            "out_link": S.careers_url(j["ref"]) if j.get("out_link") else None}
    nd = json.dumps({"props": {"pageProps": {"initialData": data}}}, ensure_ascii=False)
    return 200, "text/html; charset=utf-8", f'<html><head></head><body><script id="__NEXT_DATA__" type="application/json">{nd}</script></body></html>'


def saramin(q: dict):
    if q.get("access-key", [""])[0] != S.SECRETS["SARAMIN_API_KEY"]:
        return 200, "application/json", json.dumps({"code": 2, "message": "invalid key"})
    if FAULTS.get("saramin"):
        return FAULTS["saramin"], "application/json", "{}"
    out = []
    for j in S.JOBS:
        if j["kind"] != "saramin":
            continue
        num = j["ref"].split("-")[1][1:]
        out.append({
            "url": S.public_url(j), "active": j.get("active", 1), "id": num,
            "company": {"detail": {"href": "x", "name": j["company"]}},
            "position": {"title": j["position"], "location": {"code": "101000", "name": "서울 &gt; 강남구"},
                         "job-type": {"code": "1", "name": "정규직"},
                         "experience-level": {"code": 2, "min": 7, "max": 0, "name": "경력7년↑"}},
            "keyword": f"MLOps,{S.body(j).splitlines()[0]}", "salary": {"code": "18", "name": "회사내규에 따름"},
            "expiration-timestamp": str(S.kst_midnight_ts(j["due"])) if j["due"] is not None else "",
            "close-type": {"code": j.get("close_type", "1"), "name": "접수마감일" if j.get("close_type", "1") == "1" else "상시"},
        })
    return 200, "application/json", json.dumps({"jobs": {"count": len(out), "total": str(len(out)), "job": out}},
                                               ensure_ascii=False)


def _board_jobs(kind: str, board: str):
    return [j for j in S.JOBS if j["kind"] == kind and j.get("board") == board]


def _gh(j: dict) -> dict:
    num = j["ref"].split("-")[1][1:]
    return {"id": int(num), "title": j["position"], "absolute_url": S.public_url(j), "company_name": j["company"],
            "location": {"name": j.get("location", "")}, "updated_at": "2026-11-01T00:00:00-05:00",
            "content": html.escape(f"<p>{S.body(j)}</p><ul><li>Kubernetes</li></ul>")}


def _lv(j: dict) -> dict:
    return {"id": S.uuid(j["ref"]), "text": j["position"], "hostedUrl": S.public_url(j),
            "applyUrl": S.public_url(j) + "/apply", "categories": {"location": j.get("location", ""),
                                                                    "commitment": "Full-time"},
            "descriptionPlain": S.body(j), "lists": [{"text": "Requirements", "content": "<li>Kubernetes</li>"}],
            "additionalPlain": "", "workplaceType": "hybrid"}


def _as(j: dict) -> dict:
    return {"id": S.uuid(j["ref"]), "title": j["position"], "jobUrl": S.public_url(j),
            "applyUrl": S.public_url(j) + "/application", "location": j.get("location", ""),
            "employmentType": "FullTime", "isRemote": False, "isListed": True, "descriptionPlain": S.body(j),
            "compensation": {"compensationTierSummary": j.get("comp", "")}}


def ats(kind: str, parts: list[str], q: dict):
    board = parts[0]
    f = FAULTS.get(f"{kind}:{board}")
    if f:
        return (f if isinstance(f, int) else 500), "application/json", '{"error":"fault"}'
    jobs = _board_jobs(kind, board)
    if not jobs:
        return 404, "application/json", '{"status":404,"error":"Job not found"}'
    if len(parts) >= 3 or (kind == "lever" and len(parts) == 2):
        jid = parts[-1]
        for j in jobs:
            if jid in (j["ref"].split("-")[1][1:], S.uuid(j["ref"])):
                if j.get("http"):
                    return j["http"], "application/json", '{"status":404,"error":"Job not found"}'
                return 200, "application/json", json.dumps({"greenhouse": _gh, "lever": _lv}[kind](j), ensure_ascii=False)
        return 404, "application/json", '{"status":404,"error":"Job not found"}'
    listed = [j for j in jobs if not j.get("unlisted") and not j.get("http")]
    if kind == "greenhouse":
        return 200, "application/json", json.dumps({"jobs": [_gh(j) for j in listed], "meta": {"total": len(listed)}},
                                                   ensure_ascii=False)
    if kind == "lever":
        return 200, "application/json", json.dumps([_lv(j) for j in listed], ensure_ascii=False)
    return 200, "application/json", json.dumps({"jobs": [_as(j) for j in listed]}, ensure_ascii=False)


def careers(ref: str):
    j = S.BY_REF.get(ref)
    if not j:
        return 404, "text/html", "<h1>Not found</h1>"
    if FAULTS.get(f"careers:{ref}"):
        return FAULTS[f"careers:{ref}"], "text/html", "<h1>error</h1>"
    # 일부러 지저분한 HTML: 선언 누락·엔티티·인라인 스크립트·주입 문구
    page = (f"<html><head><title>{html.escape(j['company'])} careers</title>"
            "<script>window.__track = 'x'</script></head><body>"
            f"<h1>{html.escape(j['position'])}</h1><p>{html.escape(S.body(j))}</p>"
            "<p>Apply &rarr; <a href='#apply'>Apply</a> &nbsp; 応募する</p></body></html>")
    return 200, "text/html; charset=utf-8", page


# ---------------- 웹훅 검사 ----------------
URL_RE = re.compile(r"^https?://[^\s<>\"']+$")


def check_slack(p: dict) -> list[str]:
    errs = []
    if not isinstance(p.get("text"), str) or not p["text"]:
        errs.append("missing fallback text")
    blocks = p.get("blocks") or []
    if len(blocks) > 50:
        errs.append(f"too many blocks {len(blocks)}")
    for b in blocks:
        t = b.get("type")
        if t == "header":
            tx = b["text"]
            if tx.get("type") != "plain_text" or len(tx.get("text", "")) > 150:
                errs.append("header invalid/too long")
        elif t == "section":
            tx = (b.get("text") or {}).get("text", "")
            if not tx or len(tx) > 3000:
                errs.append(f"section text len {len(tx)}")
            acc = b.get("accessory")
            if acc:
                if len(acc["text"]["text"]) > 75 or not acc["text"]["text"]:
                    errs.append("button text")
                if not URL_RE.match(acc.get("url", "")) or len(acc["url"]) > 3000:
                    errs.append(f"button url {acc.get('url')!r}")
        elif t == "context":
            els = b.get("elements") or []
            if not els or len(els) > 10 or any(len(e.get("text", "")) > 3000 or not e.get("text") for e in els):
                errs.append("context elements")
        elif t != "divider":
            errs.append(f"unknown block {t}")
    return errs


def check_discord(p: dict) -> list[str]:
    errs = []
    content, embeds = p.get("content") or "", p.get("embeds") or []
    if not content and not embeds:
        errs.append("Cannot send an empty message")
    if len(content) > 2000:
        errs.append("content > 2000")
    if len(embeds) > 10:
        errs.append("embeds > 10")
    total = 0
    for e in embeds:
        if len(e.get("title", "")) > 256:
            errs.append("embed title > 256")
        if len(e.get("description", "")) > 4096:
            errs.append("embed description > 4096")
        if e.get("url") and not URL_RE.match(e["url"]):
            errs.append(f"embed url {e['url']!r}")
        total += len(e.get("title", "")) + len(e.get("description", ""))
    if total > 6000:
        errs.append(f"embeds total {total} > 6000")
    return errs


TG_TAGS = {"b", "strong", "i", "em", "u", "ins", "s", "strike", "del", "a", "code", "pre", "tg-spoiler",
           "blockquote", "span"}


def check_telegram(p: dict) -> list[str]:
    errs = []
    if str(p.get("chat_id")) != S.TELEGRAM_CHAT_ID:
        errs.append("chat not found")
    text = p.get("text") or ""
    if p.get("parse_mode") == "HTML":
        stack = []
        for m in re.finditer(r"<(/?)([a-zA-Z-]+)([^>]*)>|<|&([a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);|&", text):
            if m.group(0) == "<":
                errs.append("can't parse entities: unexpected <"); break
            if m.group(0) == "&":
                errs.append("can't parse entities: bare &"); break
            if m.group(4):
                if m.group(4) not in ("lt", "gt", "amp", "quot") and not m.group(4).startswith("#"):
                    errs.append(f"unsupported entity &{m.group(4)};"); break
                continue
            close, tag = m.group(1), m.group(2).lower()
            if tag not in TG_TAGS:
                errs.append(f"unsupported tag <{tag}>"); break
            if close:
                if not stack or stack.pop() != tag:
                    errs.append(f"unbalanced </{tag}>"); break
            else:
                stack.append(tag)
                if tag == "a" and not re.search(r'href="https?://', m.group(3)):
                    errs.append("bad <a href>"); break
        if stack and not errs:
            errs.append(f"unclosed <{stack[-1]}>")
        visible = html.unescape(re.sub(r"<[^>]+>", "", text))
    else:
        visible = text
    if not visible.strip():
        errs.append("message text is empty")
    if len(visible) > 4096:
        errs.append(f"message is too long ({len(visible)})")
    return errs


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code: int, ctype: str, body: str | bytes):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _record(self, **kw):
        with LOCK:
            RECORDS.append({"t": time.time(), "method": self.command, "path": self.path, **kw})

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        parts = [p for p in u.path.split("/") if p]
        self._record(ua=self.headers.get("User-Agent", ""))
        if u.path == "/_health":
            return self._send(200, "text/plain", "ok")
        if u.path == "/_records":
            with LOCK:
                return self._send(200, "application/json", json.dumps(RECORDS, ensure_ascii=False))
        f = FAULTS.get(f"path:{u.path}")
        if f == "hang":
            time.sleep(60)
        try:
            if parts[:2] == ["wanted", "wd"]:
                return self._send(*wanted_page(parts[2]))
            if parts[:2] == ["saramin", "job-search"]:
                return self._send(*saramin(q))
            if parts[:3] == ["greenhouse", "v1", "boards"]:
                return self._send(*ats("greenhouse", [parts[3], *parts[4:]], q))
            if parts[:3] == ["lever", "v0", "postings"]:
                return self._send(*ats("lever", parts[3:], q))
            if parts[:3] == ["ashby", "posting-api", "job-board"]:
                return self._send(*ats("ashby", parts[3:], q))
            if parts[:1] == ["careers"] and len(parts) == 2:
                return self._send(*careers(parts[1]))
        except (BrokenPipeError, ConnectionResetError):
            return
        self._send(404, "text/plain", "no route")

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n).decode("utf-8", "replace")
        if u.path == "/_reset":
            with LOCK:
                RECORDS.clear()
                FAULTS.clear()
            return self._send(200, "application/json", "{}")
        if u.path == "/_faults":
            with LOCK:
                FAULTS.update(json.loads(raw or "{}"))
            return self._send(200, "application/json", json.dumps(FAULTS))
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            self._record(channel="?", body=raw, errors=["invalid json"])
            return self._send(400, "application/json", '{"ok":false,"error":"invalid_payload"}')
        if u.path.startswith("/hooks/slack/"):
            ch, ok_path = "slack", u.path == urlparse(S.SECRETS["SLACK_WEBHOOK_URL"]).path
            errs = check_slack(payload)
        elif u.path.startswith("/hooks/discord/"):
            ch, ok_path = "discord", u.path == urlparse(S.SECRETS["DISCORD_WEBHOOK_URL"]).path
            errs = check_discord(payload)
        elif re.match(r"^/telegram/bot[^/]+/sendMessage$", u.path):
            ch, ok_path = "telegram", u.path == f"/telegram/bot{S.SECRETS['TELEGRAM_BOT_TOKEN']}/sendMessage"
            errs = check_telegram(payload)
        else:
            return self._send(404, "text/plain", "no route")
        self._record(channel=ch, body=payload, errors=errs, ok_path=ok_path)
        fault = FAULTS.get(ch)
        if fault:
            return self._send(int(fault), "application/json", '{"ok":false,"description":"injected fault"}')
        if not ok_path:
            return self._send(401 if ch == "telegram" else 404, "application/json", '{"ok":false,"error":"no_service"}')
        if errs:
            return self._send(400, "application/json", json.dumps({"ok": False, "description": "; ".join(errs)}))
        if ch == "telegram":
            return self._send(200, "application/json", '{"ok":true,"result":{"message_id":1}}')
        if ch == "discord":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        return self._send(200, "text/plain", "ok")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"mock listening on :{port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
