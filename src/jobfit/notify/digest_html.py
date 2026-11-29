"""아침 브리핑 HTML (메일 클라이언트 호환: table 레이아웃 + 인라인 스타일, flex/grid/외부 CSS 없음).

구성: 헤더 → 숫자 타일 3개 → 한눈에 보기 표 → 섹션별 카드 → 제외·실패·통계 푸터
"""
from __future__ import annotations

from html import escape as e

from .i18n import t

# 따옴표 없이 쓴다: 스타일 속성이 작은따옴표라 따옴표가 들어가면 속성이 끊긴다
FONT = ("-apple-system,BlinkMacSystemFont,Apple SD Gothic Neo,Malgun Gothic,"
        "Noto Sans KR,Segoe UI,Roboto,Helvetica,Arial,sans-serif")
C = {  # 팔레트
    "bg": "#f1f3f5", "card": "#ffffff", "line": "#e9ecef", "text": "#212529", "sub": "#495057",
    "muted": "#868e96", "navy": "#1b2a41", "blue": "#1c7ed6", "green": "#2b8a3e", "red": "#e03131",
    "orange": "#e8590c", "amber_bg": "#fff4e6", "amber": "#d9480f", "gray": "#868e96",
    "ok_bg": "#ebfbee", "warn_bg": "#fff5f5", "none_bg": "#f8f9fa",
}


def _clip(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def dday_color(days: int | None) -> str:
    if days is None:
        return C["gray"]
    if days <= 3:
        return C["red"]
    if days <= 7:
        return C["orange"]
    return C["blue"]


def score_color(score: int) -> str:
    return C["green"] if score >= 85 else (C["blue"] if score >= 75 else C["sub"])


def _pill(text: str, bg: str, fg: str = "#ffffff", size: int = 12) -> str:
    return (f"<span style='display:inline-block;background:{bg};color:{fg};border-radius:10px;"
            f"padding:2px 8px;font-size:{size}px;font-weight:700;line-height:16px;white-space:nowrap'>{e(text)}</span>")


def _tile(num: int, label: str, color: str) -> str:
    return (f"<td width='33%' align='center' style='padding:14px 6px;background:{C['card']};"
            f"border:1px solid {C['line']};border-radius:8px'>"
            f"<div style='font-size:26px;font-weight:800;color:{color};line-height:30px'>{num}</div>"
            f"<div style='font-size:12px;color:{C['sub']};margin-top:2px'>{e(label)}</div></td>")


def _overview(rows: list[dict], lang: str = "ko") -> str:
    if not rows:
        return ""
    trs = []
    for i, r in enumerate(rows):
        bg = C["card"] if i % 2 == 0 else "#fafbfc"
        trs.append(
            f"<tr style='background:{bg}'>"
            f"<td width='64' style='padding:9px 8px;border-top:1px solid {C['line']}'>"
            f"{_pill(r['dday'], dday_color(r['days']))}</td>"
            f"<td width='40' align='right' style='padding:9px 8px;border-top:1px solid {C['line']};"
            f"font-weight:800;color:{score_color(r['score'])};font-size:15px'>{r['score']}</td>"
            f"<td style='padding:9px 8px;border-top:1px solid {C['line']}'>"
            f"<div style='font-size:14px;color:{C['text']};font-weight:600;line-height:20px'>"
            f"{e(_clip(r['position'], 42))}</div>"
            f"<div style='font-size:12px;color:{C['muted']};line-height:18px'>{(r.get('flag') + ' ') if r.get('flag') else ''}{e(_clip(r['company'], 24))}"
            f" · {e(r['where'])}{(' · ' + t(lang, 'reminder')) if r['reminder'] else ''}</div></td></tr>")
    return (_h2(t(lang, "sec_overview"), len(rows), C["navy"])
            + f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' "
              f"style='border:1px solid {C['line']};border-radius:8px;border-collapse:separate;"
              f"overflow:hidden;background:{C['card']}'>"
            + f"<tr style='background:{C['none_bg']}'>"
              f"<td style='padding:7px 8px;font-size:11px;color:{C['muted']}'>{e(t(lang, 'col_due'))}</td>"
              f"<td align='right' style='padding:7px 8px;font-size:11px;color:{C['muted']}'>{e(t(lang, 'col_score'))}</td>"
              f"<td style='padding:7px 8px;font-size:11px;color:{C['muted']}'>{e(t(lang, 'col_pos'))}</td></tr>"
            + "".join(trs) + "</table>")


def _h2(title: str, count: int, color: str) -> str:
    return (f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='margin:28px 0 10px'>"
            f"<tr><td width='4' style='background:{color};border-radius:2px'></td>"
            f"<td style='padding-left:10px;font-size:17px;font-weight:800;color:{C['text']}'>{e(title)}"
            f" <span style='color:{C['muted']};font-weight:500'>{count}</span></td></tr></table>")


def _card(c: dict, lang: str = "ko") -> str:
    reasons = "".join(
        f"<tr><td width='18' valign='top' style='color:{C['green']};font-weight:800;font-size:14px;"
        f"line-height:21px'>✓</td><td style='font-size:14px;line-height:21px;color:{C['text']}'>{e(r)}</td></tr>"
        for r in c["reasons"])
    vstate = c["verify_state"]
    vbg = {"ok": C["ok_bg"], "warn": C["warn_bg"]}.get(vstate, C["none_bg"])
    vfg = {"ok": C["green"], "warn": C["red"]}.get(vstate, C["muted"])
    vlist = "".join(f"<div style='font-size:12px;color:{C['sub']};line-height:18px'>· {e(_clip(d, 90))}</div>"
                    for d in c["verify_items"])
    note = (f"<div style='font-size:12px;color:{C['sub']};margin-top:4px;line-height:18px'>"
            f"{e(t(lang, 'note'))}: {e(_clip(c['note'], 110))}</div>") if c["note"] else ""
    summary = (f"<div style='font-size:13px;color:{C['sub']};line-height:20px;margin:10px 0 0'>"
               f"{e(_clip(c['summary'], 160))}</div>") if c["summary"] else ""
    secondary = (f"<a href='{e(c['platform_url'])}' style='font-size:12px;color:{C['muted']};"
                 f"text-decoration:underline'>{e(t(lang, 'platform_original'))}</a>") if c["platform_url"] else ""
    rem = f" {_pill(t(lang, 'reminder'), '#f1f3f5', C['sub'], 11)}" if c["reminder"] else ""
    return (
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' "
        f"style='background:{C['card']};border:1px solid {C['line']};border-radius:10px;margin:0 0 12px'>"
        f"<tr><td width='64' valign='top' align='center' style='padding:16px 0 16px 10px'>"
        f"{_pill(c['dday'], dday_color(c['days']), size=12)}"
        f"<div style='font-size:28px;font-weight:800;color:{score_color(c['score'])};line-height:34px;"
        f"margin-top:10px'>{c['score']}</div><div style='font-size:11px;color:{C['muted']}'>{e(t(lang, 'fit'))}</div></td>"
        f"<td valign='top' style='padding:16px 16px 16px 10px'>"
        f"<div style='font-size:13px;color:{C['muted']}'>{(c.get('flag') + ' ') if c.get('flag') else ''}{e(c['company'])}{rem}</div>"
        f"<div style='font-size:16px;font-weight:800;color:{C['text']};line-height:23px;margin:2px 0 4px'>"
        f"{e(c['position'])}</div>"
        f"<div style='font-size:12px;color:{C['sub']}'>{e(' · '.join(x for x in c['meta'] if x))}</div>"
        f"<table role='presentation' cellpadding='0' cellspacing='0' style='margin-top:10px'>{reasons}</table>"
        f"<div style='background:{C['amber_bg']};border-radius:6px;padding:7px 10px;margin-top:8px;"
        f"font-size:13px;line-height:19px;color:{C['amber']}'><b>{e(t(lang, 'concern'))}</b>&nbsp; {e(c['concern'])}</div>"
        f"{summary}"
        f"<div style='background:{vbg};border-radius:6px;padding:7px 10px;margin-top:10px'>"
        f"<div style='font-size:12px;font-weight:700;color:{vfg}'>{e(c['verify_title'])}</div>{vlist}{note}</div>"
        f"<table role='presentation' cellpadding='0' cellspacing='0' style='margin-top:12px'><tr>"
        f"<td style='background:{C['navy']};border-radius:6px'>"
        f"<a href='{e(c['apply_url'])}' style='display:inline-block;padding:9px 16px;font-size:13px;"
        f"font-weight:700;color:#ffffff;text-decoration:none;white-space:nowrap'>{e(c['apply_label'])} →</a>"
        f"</td></tr></table>"
        + (f"<div style='margin-top:8px'>{secondary}</div>" if secondary else "")
        + "</td></tr></table>")


def render_html(*, lang: str = "ko", head: str, title: str = "", tiles: list[tuple[int, str, str]], overview: list[dict],
                sections: list[tuple[str, str, list[dict]]], empty_msg: str | None,
                footer_items: list[tuple[str, bool]], foot: str) -> str:
    tiles_row = "<td width='8'></td>".join(_tile(n, label, C[color]) for n, label, color in tiles)
    body = [
        f"<div style='background:{C['bg']};padding:24px 0;font-family:{FONT};color:{C['text']}'>",
        "<table role='presentation' align='center' width='100%' cellpadding='0' cellspacing='0' "
        "style='max-width:640px;margin:0 auto'><tr><td style='padding:0 12px'>",
        # 헤더
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' "
        f"style='background:{C['navy']};border-radius:10px'><tr><td style='padding:20px 22px'>"
        f"<div style='font-size:12px;color:#adb5bd;letter-spacing:1px'>JOB-FIT BRIEFING</div>"
        f"<div style='font-size:22px;font-weight:800;color:#ffffff;margin-top:4px'>{e(title)}</div>"
        f"<div style='font-size:14px;color:#dee2e6;margin-top:2px'>{e(head)}</div></td></tr></table>",
        # 타일
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='margin-top:12px'>"
        f"<tr>{tiles_row}</tr></table>",
        _overview(overview, lang),
    ]
    for title, color, cards in sections:
        if cards:
            body.append(_h2(title, len(cards), C[color]) + "".join(_card(c, lang) for c in cards))
    if empty_msg:
        body.append(f"<div style='background:{C['card']};border:1px solid {C['line']};border-radius:10px;"
                    f"padding:22px;margin-top:16px;text-align:center;color:{C['sub']};font-size:14px'>"
                    f"{e(empty_msg)}</div>")
    if footer_items:
        lis = "".join(f"<div style='font-size:12px;line-height:19px;color:{C['red'] if bad else C['muted']}'>"
                      f"{'⚠ ' if bad else '· '}{e(t)}</div>" for t, bad in footer_items)
        body.append(f"<div style='margin-top:24px;padding-top:12px;border-top:1px solid #dee2e6'>{lis}</div>")
    body.append(f"<div style='font-size:12px;color:{C['muted']};margin-top:12px;line-height:19px'>{e(foot)}<br>"
                f"{e(t(lang, 'disclaimer'))}</div>")
    body.append("</td></tr></table></div>")
    return "".join(body)
