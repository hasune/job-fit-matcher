"""아침 브리핑 HTML — 무채색 기본, 포인트 색 하나.

디자인 원칙
- 흰 배경·검정/회색 텍스트·얇은 구분선. 위계는 글자 크기·굵기·여백으로 만든다(박스 배경색 없음).
- 포인트 색(ACCENT) 하나는 '정말 봐야 할 곳'에만: 마감 임박(D-3 이내)과 회사 사이트와 내용이 다른 경고.
  나머지 D-day·상시·점수는 무채색 숫자/텍스트.
- 메일 클라이언트 호환: table 레이아웃 + 인라인 스타일(외부 CSS·flex·grid 없음), 버튼은 bgcolor 속성도 같이
  (Outlook), 순백/순흑 대신 거의 흰색·거의 검정 → 다크 모드 자동 반전(Gmail·Outlook)에서도 대비 유지.
"""
from __future__ import annotations

from html import escape as e

from .i18n import t

# 따옴표 없이 쓴다: 스타일 속성이 작은따옴표라 따옴표가 들어가면 속성이 끊긴다
FONT = ("-apple-system,BlinkMacSystemFont,Apple SD Gothic Neo,Hiragino Sans,Malgun Gothic,"
        "Noto Sans KR,Noto Sans JP,Segoe UI,Roboto,Helvetica,Arial,sans-serif")
INK, SUB, MUTED, LINE, PAPER = "#1a1a1a", "#4a4a4a", "#8a8a8a", "#e6e6e6", "#ffffff"
ACCENT = "#c92a2a"  # 유일한 포인트 색
URGENT_DAYS = 3


def _clip(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def is_urgent(days: int | None) -> bool:
    return days is not None and days <= URGENT_DAYS


def _dday(text: str, days: int | None, size: int = 13) -> str:
    color, weight = (ACCENT, 700) if is_urgent(days) else (MUTED, 600)
    return (f"<span style='font-size:{size}px;font-weight:{weight};color:{color};white-space:nowrap;"
            f"letter-spacing:0.2px'>{e(text)}</span>")


def _section(title: str, count: int) -> str:
    return (f"<div style='margin:36px 0 4px;padding-bottom:8px;border-bottom:1px solid {INK};"
            f"font-size:13px;font-weight:700;color:{INK};letter-spacing:0.3px'>{e(title)}"
            f"<span style='color:{MUTED};font-weight:400'>&nbsp;&nbsp;{count}</span></div>")


def _summary_line(tiles: list[tuple[int, str, str]]) -> str:
    parts = []
    for n, label, kind in tiles:
        color = ACCENT if kind == "red" and n else INK
        parts.append(f"<span style='white-space:nowrap'><b style='color:{color};font-size:15px'>{n}</b>"
                     f"&nbsp;<span style='color:{SUB}'>{e(label)}</span></span>")
    return (f"<div style='font-size:13px;line-height:22px;margin-top:14px'>"
            + f"<span style='color:{LINE}'>&nbsp;&nbsp;|&nbsp;&nbsp;</span>".join(parts) + "</div>")


def _overview(rows: list[dict], lang: str = "ko") -> str:
    if not rows:
        return ""
    rule = lambda i: f"border-top:1px solid {LINE}" if i else "border-top:0"  # noqa: E731 — 첫 줄은 섹션 선과 겹치지 않게
    trs = "".join(
        f"<tr><td width='60' valign='top' style='padding:9px 0;{rule(i)}'>{_dday(r['dday'], r['days'], 12)}</td>"
        f"<td width='30' valign='top' align='right' style='padding:9px 10px 9px 0;{rule(i)};"
        f"font-size:13px;font-weight:700;color:{INK}'>{r['score']}</td>"
        f"<td valign='top' style='padding:9px 0;{rule(i)}'>"
        f"<div style='font-size:14px;color:{INK};line-height:20px'>{e(_clip(r['position'], 48))}</div>"
        f"<div style='font-size:12px;color:{MUTED};line-height:18px'>{(r.get('flag') + ' ') if r.get('flag') else ''}"
        f"{e(_clip(r['company'], 28))} · {e(r['where'])}{(' · ' + e(t(lang, 'reminder'))) if r['reminder'] else ''}</div></td></tr>"
        for i, r in enumerate(rows))
    return (_section(t(lang, "sec_overview"), len(rows))
            + f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='border-collapse:collapse'>"
            + trs + "</table>")


def _card(c: dict, lang: str = "ko", first: bool = False) -> str:
    reasons = "".join(
        f"<tr><td width='14' valign='top' style='font-size:14px;line-height:21px;color:{MUTED}'>–</td>"
        f"<td style='font-size:14px;line-height:21px;color:{INK}'>{e(r)}</td></tr>" for r in c["reasons"])
    warn = c["verify_state"] == "warn"
    vtitle = (f"<span style='color:{ACCENT};font-weight:700'>{e(c['verify_title'])}</span>" if warn
              else f"<span style='color:{MUTED}'>{e(c['verify_title'])}</span>")
    vlist = "".join(f"<div style='font-size:12px;color:{SUB};line-height:18px'>· {e(_clip(d, 90))}</div>"
                    for d in c["verify_items"])
    note = (f"<div style='font-size:12px;color:{MUTED};line-height:18px'>{e(t(lang, 'note'))}: "
            f"{e(_clip(c['note'], 170))}</div>") if c["note"] else ""
    summary = (f"<div style='font-size:13px;color:{SUB};line-height:20px;margin-top:8px'>"
               f"{e(_clip(c['summary'], 160))}</div>") if c["summary"] else ""
    concern = (f"<div style='font-size:13px;line-height:20px;color:{SUB};margin-top:6px'>"
               f"<b style='color:{INK}'>{e(t(lang, 'concern'))}</b>&nbsp; {e(c['concern'])}</div>") if c["concern"] else ""
    secondary = (f"&nbsp;&nbsp;<a href='{e(c['platform_url'])}' style='font-size:12px;color:{MUTED};"
                 f"text-decoration:underline'>{e(t(lang, 'platform_original'))}</a>") if c["platform_url"] else ""
    rem = (f"&nbsp;·&nbsp;<span style='color:{SUB};font-weight:600'>{e(t(lang, 'reminder'))}</span>"
           if c["reminder"] else "")
    top = "border-top:0" if first else f"border-top:1px solid {LINE}"
    return (
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='border-collapse:collapse'>"
        f"<tr><td width='58' valign='top' style='padding:18px 0;{top}'>"
        f"<div style='font-size:26px;font-weight:700;color:{INK};line-height:30px'>{c['score']}</div>"
        f"<div style='margin-top:4px'>{_dday(c['dday'], c['days'], 12)}</div></td>"
        f"<td valign='top' style='padding:18px 0 18px 6px;{top}'>"
        f"<div style='font-size:12px;color:{MUTED};line-height:18px'>{(c.get('flag') + ' ') if c.get('flag') else ''}"
        f"{e(c['company'])}{rem}</div>"
        f"<div style='font-size:16px;font-weight:700;color:{INK};line-height:23px;margin:2px 0 2px'>{e(c['position'])}</div>"
        f"<div style='font-size:12px;color:{MUTED};line-height:18px'>{e(' · '.join(x for x in c['meta'] if x))}</div>"
        f"<table role='presentation' cellpadding='0' cellspacing='0' style='margin-top:10px'>{reasons}</table>"
        f"{concern}{summary}"
        f"<div style='font-size:12px;line-height:18px;margin-top:10px'>{vtitle}</div>{vlist}{note}"
        f"<table role='presentation' cellpadding='0' cellspacing='0' style='margin-top:12px'><tr>"
        f"<td bgcolor='{INK}' style='background:{INK};border-radius:4px'>"
        f"<a href='{e(c['apply_url'])}' style='display:inline-block;padding:8px 14px;font-size:13px;"
        f"font-weight:600;color:{PAPER};text-decoration:none;white-space:nowrap'>{e(c['apply_label'])} →</a></td>"
        f"<td style='padding-left:4px'>{secondary}</td></tr></table>"
        "</td></tr></table>")


def render_html(*, lang: str = "ko", head: str, title: str = "", tiles: list[tuple[int, str, str]], overview: list[dict],
                sections: list[tuple[str, str, list[dict]]], empty_msg: str | None,
                footer_items: list[tuple[str, bool]], foot: str) -> str:
    body = [
        f"<div style='background:{PAPER};padding:28px 0;font-family:{FONT};color:{INK}'>",
        "<table role='presentation' align='center' width='100%' cellpadding='0' cellspacing='0' "
        "style='max-width:620px;margin:0 auto'><tr><td style='padding:0 18px'>",
        f"<div style='font-size:11px;color:{MUTED};letter-spacing:1.5px'>JOB-FIT</div>"
        f"<div style='font-size:24px;font-weight:700;color:{INK};line-height:32px;margin-top:2px'>{e(title)}</div>"
        f"<div style='font-size:13px;color:{MUTED}'>{e(head)}</div>",
        _summary_line(tiles),
        _overview(overview, lang),
    ]
    for title_, _color, cards in sections:
        if cards:
            body.append(_section(title_, len(cards)) + "".join(_card(c, lang, i == 0) for i, c in enumerate(cards)))
    if empty_msg:
        body.append(f"<div style='margin-top:28px;padding:20px 0;border-top:1px solid {LINE};border-bottom:1px solid {LINE};"
                    f"text-align:center;color:{SUB};font-size:14px'>{e(empty_msg)}</div>")
    if footer_items:
        lis = "".join(f"<div style='font-size:12px;line-height:19px;color:{SUB if bad else MUTED}'>"
                      f"{'<b>!</b>&nbsp; ' if bad else '·&nbsp; '}{e(x)}</div>" for x, bad in footer_items)
        body.append(f"<div style='margin-top:32px;padding-top:12px;border-top:1px solid {LINE}'>{lis}</div>")
    body.append(f"<div style='font-size:11px;color:{MUTED};margin-top:14px;line-height:18px'>{e(foot).replace(chr(10), '<br>')}<br>"
                f"{e(t(lang, 'disclaimer'))}</div>")
    body.append("</td></tr></table></div>")
    return "".join(body)
