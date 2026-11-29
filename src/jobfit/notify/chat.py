"""슬랙·디스코드·텔레그램 채널. 같은 브리핑 데이터(digest.build_digest)를 각 메신저 형식으로 렌더링한다.

비밀 값(웹훅 URL, 봇 토큰)은 오류 메시지·로그에 넣지 않는다.
"""
from __future__ import annotations

from ..messages import m

import html
import json
import time
import urllib.error
import urllib.request

from .i18n import t

# 메일과 같은 원칙: 강조는 마감 임박(D-3 이내) 한 곳에만. 나머지는 이모지·색 없이 텍스트로.
URGENT_MARK = "🔴"


def _urgent(days) -> bool:
    return days is not None and days <= 3


def _mark(days) -> str:
    return f"{URGENT_MARK} " if _urgent(days) else ""


def _cards(d: dict):
    for title, _color, cards in d["sections"]:
        for i, c in enumerate(cards):
            yield (title if i == 0 else None), c


def _meta(c: dict) -> str:
    return " · ".join(x for x in [c["company"], *c["meta"][:2]] if x)


def _verify_line(c: dict) -> str:
    line = c["verify_title"]
    if c["verify_items"]:
        line += ": " + " / ".join(c["verify_items"])
    return line


def _post_json(url: str, payload: dict, what: str):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(m("e_send_http", what=what, code=e.code, detail=detail)) from None
    except urllib.error.URLError as e:
        raise RuntimeError(m("e_send", what=what, detail=e.reason)) from None


# ---------------- Slack (Incoming Webhook, Block Kit) ----------------
def slack_payload(d: dict, max_cards: int = 15) -> dict:
    L = d.get("lang", "ko")
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": f"{d['title']} · {d['head']}"[:150]}},
        {"type": "context", "elements": [{"type": "mrkdwn", "text":
            d.get("glance", "")}]},
    ]
    shown = 0
    for sec_title, c in _cards(d):
        if shown >= max_cards:
            break
        if sec_title:
            blocks += [{"type": "divider"}, {"type": "section", "text": {"type": "mrkdwn", "text": f"*{sec_title}*"}}]
        reasons = "\n".join(f"· {r}" for r in c["reasons"])
        rem = f"  _{t(L, 'reminder')}_" if c["reminder"] else ""
        dd = f"*{c['dday']}*" if _urgent(c["days"]) else c["dday"]
        txt = (f"{_mark(c['days'])}{dd} · {c['score']}{t(L, 'points')}  "
               f"*<{c['apply_url']}|{c['position']}>*{rem}\n{_meta(c)}\n{reasons}\n"
               f"{t(L, 'concern')}: {c['concern']}\n_{_verify_line(c)}_")
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": txt[:2900]},
                       "accessory": {"type": "button", "text": {"type": "plain_text", "text": c["apply_label"][:30]},
                                     "url": c["apply_url"]}})
        shown += 1
    total = sum(len(cs) for _, _, cs in d["sections"])
    if total > shown:
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": t(L, "more", n=total - shown)}]})
    if d["empty"]:
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": d["empty"]}})
    tail = [("! " if bad else "· ") + t for t, bad in d["footer_items"]] + [d["foot"]]
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": "\n".join(tail)[:2900]}]})
    return {"text": d["subject"], "blocks": blocks[:50]}


def send_slack(webhook_url: str, d: dict):
    _post_json(webhook_url, slack_payload(d), "Slack")


# ---------------- Discord (Webhook, embeds) ----------------
DISCORD_URGENT, DISCORD_NEUTRAL = 0xC92A2A, 0x4F545C  # 임박만 포인트 색, 나머지는 무채색


def discord_payloads(d: dict) -> list[dict]:
    L = d.get("lang", "ko")
    embeds = []
    for _sec, c in _cards(d):
        reasons = "\n".join(f"· {r}" for r in c["reasons"])
        embeds.append({
            "title": f"{_mark(c['days'])}{c['dday']} · {c['score']}{t(L, 'points')} · {c['position']}"[:256],
            "url": c["apply_url"],
            "color": DISCORD_URGENT if _urgent(c["days"]) else DISCORD_NEUTRAL,
            "description": (f"{_meta(c)}{('  · ' + t(L, 'reminder')) if c['reminder'] else ''}\n{reasons}\n"
                            f"{t(L, 'concern')}: {c['concern']}\n*{_verify_line(c)}*\n[{c['apply_label']} →]({c['apply_url']})")[:4000],
        })
    head = f"**{d['title']}** · {d['head']}\n{d.get('glance', '')}"
    if d["empty"]:
        head += f"\n{d['empty']}"
    tail = "\n".join([("! " if bad else "· ") + t for t, bad in d["footer_items"]] + [d["foot"]])
    # 디스코드 제한: 메시지당 embed 10개, 합계 6000자
    msgs, cur, size = [], [], 0
    for e in embeds:
        n = len(e["title"]) + len(e["description"])
        if cur and (len(cur) == 10 or size + n > 5500):
            msgs.append(cur)
            cur, size = [], 0
        cur.append(e)
        size += n
    if cur:
        msgs.append(cur)
    payloads = [{"content": head[:1900], "embeds": msgs[0] if msgs else []}]
    payloads += [{"embeds": m} for m in msgs[1:]]
    payloads.append({"content": tail[:1900]})
    return payloads


def send_discord(webhook_url: str, d: dict):
    for p in discord_payloads(d):
        _post_json(webhook_url, p, "Discord")
        time.sleep(0.6)  # 웹훅 rate limit 여유


# ---------------- Telegram (Bot API sendMessage, HTML) ----------------
def telegram_messages(d: dict, limit: int = 3800) -> list[str]:
    L = d.get("lang", "ko")
    e = html.escape
    parts = [f"<b>{e(d['title'])}</b> · {e(d['head'])}\n"
             f"{e(d.get('glance', ''))}"]
    for sec_title, c in _cards(d):
        block = f"\n<b>{e(sec_title)}</b>\n" if sec_title else ""
        reasons = "\n".join(f"· {e(r)}" for r in c["reasons"])
        dd = f"<b>{e(c['dday'])}</b>" if _urgent(c["days"]) else e(c["dday"])
        block += (f"\n{_mark(c['days'])}{dd} · {c['score']}{e(t(L, 'points'))} "
                  f"<a href=\"{e(c['apply_url'], quote=True)}\">{e(c['position'])}</a>"
                  f"{(' <i>' + e(t(L, 'reminder')) + '</i>') if c['reminder'] else ''}\n{e(_meta(c))}\n{reasons}\n"
                  f"{e(t(L, 'concern'))}: {e(c['concern'])}\n<i>{e(_verify_line(c))}</i>")
        parts.append(block)
    if d["empty"]:
        parts.append("\n" + e(d["empty"]))
    parts.append("\n" + "\n".join(e(("! " if bad else "· ") + t) for t, bad in d["footer_items"])
                 + "\n" + e(d["foot"]))
    msgs, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) > limit:
            msgs.append(cur)
            cur = ""
        cur += p[:limit]
    if cur:
        msgs.append(cur)
    return msgs


def send_telegram(bot_token: str, chat_id: str, d: dict):
    from ..adapters.http import endpoint
    url = f"{endpoint('TELEGRAM', 'https://api.telegram.org')}/bot{bot_token}/sendMessage"
    for m in telegram_messages(d):
        _post_json(url, {"chat_id": chat_id, "text": m, "parse_mode": "HTML",
                         "disable_web_page_preview": True}, "Telegram")
        time.sleep(0.4)
