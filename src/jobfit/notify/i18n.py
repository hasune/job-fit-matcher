"""알림 문구 다국어 (ko / en / ja). 새 언어는 이 표에 키를 채우면 된다."""
from __future__ import annotations

import re
from datetime import date

LANGS = ("ko", "en", "ja")
LANG_NAMES = {"ko": "한국어", "en": "English", "ja": "日本語"}
# Claude 출력(핏 이유·우려·요약·확인 메모) 언어 지시용
LLM_LANG = {"ko": "한국어", "en": "English", "ja": "日本語"}

COUNTRY_FLAGS = {"kr": "🇰🇷", "us": "🇺🇸", "ca": "🇨🇦", "au": "🇦🇺", "jp": "🇯🇵"}
COUNTRY_NAMES = {
    "ko": {"kr": "한국", "us": "미국", "ca": "캐나다", "au": "호주", "jp": "일본"},
    "en": {"kr": "Korea", "us": "United States", "ca": "Canada", "au": "Australia", "jp": "Japan"},
    "ja": {"kr": "韓国", "us": "アメリカ", "ca": "カナダ", "au": "オーストラリア", "jp": "日本"},
}

T: dict[str, dict[str, str]] = {
    # 문구 원칙(docs/WORDING.md): 독자 언어의 평범한 말로 — '임계값·필터·스코어링·verified' 같은 내부 용어 금지.
    "ko": {
        "weekdays": "월화수목금토일",
        "date_short": "{m}/{d}({wd})",
        "date_head": "{y}. {m}. {d}. ({wd})",
        "brand": "JOB-FIT BRIEFING",
        "title": "아침 채용 브리핑", "title_compact": "새 추천 공고",
        "subject": "[job-fit] {date} 추천 공고 {n}건", "subject_compact": "[job-fit] {date} 새 추천 공고 {n}건",
        "subject_urgent": " · 마감 임박 {n}건(가장 빠른 마감 {dday})", "subject_fail": " · 오류 {n}건",
        "tile_hits": "새 추천", "tile_urgent": "마감 임박", "tile_rolling": "상시채용",
        "sec_overview": "한눈에 보기", "sec_urgent": "마감 임박 (3일 이내)", "sec_picks": "오늘의 추천",
        "sec_rolling": "상시채용 · 채용 시 마감 — 되도록 빨리 지원하세요",
        "col_due": "마감", "col_score": "점수", "col_pos": "포지션 · 회사 · 지원처",
        "rolling": "상시", "dday0": "D-DAY", "closed": "마감",
        "due_on": "{date} 마감", "due_rolling": "상시채용",
        "due_rolling_long": "상시채용 (예고 없이 마감될 수 있음)",
        "fit": "적합도", "points": "점", "concern": "아쉬운 점", "note": "참고", "summary": "요약",
        "lead_note": "{src}에서 찾은 공고입니다. 원문은 확인하지 못했으니(검색 결과 기준) 지원 전에 직접 확인해 주세요.",
        "reminder": "다시 알림", "platform_original": "공고 원문",
        "apply_company": "회사 사이트에서 지원", "apply_email": "이메일로 지원 (방법은 원문 참고)",
        "apply_platform": "{site}에서 바로 지원", "apply_unknown": "지원 방법은 원문에서 확인",
        "where_company": "회사 사이트",
        "v_none": "회사 채용 페이지에서는 아직 확인하지 않음", "v_warn": "⚠ 회사 채용 페이지와 내용이 다릅니다",
        "v_ok": "✔ 회사 채용 페이지에서도 모집 중 · 마감 {deadline}", "v_unknown_deadline": "정보 없음", "v_rolling": "상시",
        "v_notfound": "회사 채용 페이지에서는 찾지 못해 채용 사이트 공고를 기준으로 안내합니다",
        "empty": "오늘은 추천 기준({threshold}점 이상)을 넘는 새 공고가 없습니다.",
        "dropped": "제외: {company} — {position} ({reason})", "failed": "오류: {msg}",
        "foot_counts": "살펴본 공고 {fetched}건", "foot_sep": ": ",
        "foot_filtered": "희망 조건과 맞지 않아 제외 {n}", "foot_new": "새로 평가 {n}",
        "foot_reused": "이전에 평가한 공고 {n}", "foot_score_failed": "평가하지 못함 {n}",
        "foot_rule": "추천 기준 {threshold}점 이상 (100점 만점)", "foot_verified": "회사 채용 페이지 확인 {n}건",
        "disclaimer": "개인용으로 정리한 요약입니다. 공고 내용을 다른 곳에 다시 올리거나 공유하지 말아 주세요.",
        "glance": "새 추천 {hits} · 마감 임박 {urgent} · 상시채용 {rolling}",
        "more": "나머지 {n}건은 메일 브리핑에서 확인하세요",
        "label_due": "마감", "label_fit": "맞는 점", "label_apply": "지원", "label_check": "확인 결과",
    },
    "en": {
        "weekdays": "Mon Tue Wed Thu Fri Sat Sun",
        "date_short": "{mon} {d} ({wd})",
        "date_head": "{wd}, {mon} {d}, {y}",
        "brand": "JOB-FIT BRIEFING",
        "title": "Morning Job Briefing", "title_compact": "New Matches",
        "subject": "[job-fit] {date} · {n} matches", "subject_compact": "[job-fit] {date} · {n} new matches",
        "subject_urgent": " · {n} closing soon (soonest {dday})", "subject_fail": " · {n} issues",
        "tile_hits": "New matches", "tile_urgent": "Closing soon", "tile_rolling": "Open until filled",
        "sec_overview": "At a glance", "sec_urgent": "Closing soon (within 3 days)", "sec_picks": "Today's picks",
        "sec_rolling": "Open until filled — apply early",
        "col_due": "Due", "col_score": "Score", "col_pos": "Role · Company · Apply via",
        "rolling": "Rolling", "dday0": "Due today", "closed": "Closed",
        "due_on": "Due {date}", "due_rolling": "Open until filled",
        "due_rolling_long": "Open until filled (may close without notice)",
        "fit": "fit", "points": "", "concern": "Concern", "note": "Note", "summary": "Summary",
        "lead_note": "Found on {src}. We couldn't open the original listing (this is based on search results), so please check it before applying.",
        "reminder": "Reminder", "platform_original": "Original listing",
        "apply_company": "Apply on company site", "apply_email": "Apply by email (see listing)",
        "apply_platform": "Apply on {site}", "apply_unknown": "See listing for how to apply",
        "where_company": "Company site",
        "v_none": "Not yet checked on the company's careers page", "v_warn": "⚠ Doesn't match the company's careers page",
        "v_ok": "✔ Also open on the company's careers page · deadline: {deadline}", "v_unknown_deadline": "not listed",
        "v_rolling": "none (open until filled)",
        "v_notfound": "Not found on the company's careers page; details are from the job board listing",
        "empty": "Nothing new scored {threshold} or higher today.",
        "dropped": "Skipped: {company} — {position} ({reason})", "failed": "Error: {msg}",
        "foot_counts": "Jobs reviewed: {fetched}", "foot_sep": " — ",
        "foot_filtered": "{n} didn't match your preferences", "foot_new": "{n} newly scored",
        "foot_reused": "{n} scored earlier", "foot_score_failed": "{n} couldn't be scored",
        "foot_rule": "Shown if scored {threshold}+ out of 100", "foot_verified": "{n} checked on company careers pages",
        "disclaimer": "This summary is for your personal use. Please don't repost or share the job listings in it.",
        "glance": "{hits} new · {urgent} closing soon · {rolling} open until filled",
        "more": "{n} more in the email briefing",
        "label_due": "Due", "label_fit": "Why it fits", "label_apply": "Apply", "label_check": "Status",
    },
    "ja": {
        "weekdays": "月火水木金土日",
        "date_short": "{m}/{d}({wd})",
        "date_head": "{y}年{m}月{d}日({wd})",
        "brand": "JOB-FIT BRIEFING",
        "title": "朝の求人ブリーフィング", "title_compact": "新着おすすめ求人",
        "subject": "[job-fit] {date} おすすめ求人{n}件", "subject_compact": "[job-fit] {date} 新着おすすめ求人{n}件",
        "subject_urgent": " · 締切間近{n}件（最短: {dday}）", "subject_fail": " · エラー{n}件",
        "tile_hits": "新着おすすめ", "tile_urgent": "締切間近", "tile_rolling": "随時募集",
        "sec_overview": "一覧", "sec_urgent": "締切間近（3日以内）", "sec_picks": "本日のおすすめ",
        "sec_rolling": "随時募集 — お早めのご応募をおすすめします",
        "col_due": "締切", "col_score": "点数", "col_pos": "職種 · 企業 · 応募先",
        "rolling": "随時", "dday0": "本日締切", "closed": "締切",
        "due_on": "{date} 締切", "due_rolling": "随時募集",
        "due_rolling_long": "随時募集（予告なく終了する場合があります）",
        "fit": "適合度", "points": "点", "concern": "気になる点", "note": "補足", "summary": "概要",
        "lead_note": "{src}で見つかった求人です。原文は確認できていないため（検索結果に基づく）、応募前にご確認ください。",
        "reminder": "再通知", "platform_original": "掲載ページ",
        "apply_company": "企業サイトで応募", "apply_email": "メールで応募（方法は掲載ページを参照）",
        "apply_platform": "{site}で応募", "apply_unknown": "応募方法は掲載ページでご確認ください",
        "where_company": "企業サイト",
        "v_none": "企業の採用ページでは未確認", "v_warn": "⚠ 企業の採用ページと内容が異なります",
        "v_ok": "✔ 企業の採用ページでも募集中 · 締切 {deadline}", "v_unknown_deadline": "記載なし", "v_rolling": "随時",
        "v_notfound": "企業の採用ページでは見つからなかったため、求人サイトの掲載内容に基づいています",
        "empty": "おすすめ基準（{threshold}点以上）を満たす新着求人は、本日はありませんでした。",
        "dropped": "除外: {company} — {position}（{reason}）", "failed": "エラー: {msg}",
        "foot_counts": "確認した求人 {fetched}件", "foot_sep": "：",
        "foot_filtered": "希望条件に合わず除外 {n}", "foot_new": "新たに評価 {n}",
        "foot_reused": "評価済み {n}", "foot_score_failed": "評価できず {n}",
        "foot_rule": "おすすめ基準 {threshold}点以上（100点満点）", "foot_verified": "企業の採用ページで確認 {n}件",
        "disclaimer": "個人利用のためにまとめた内容です。求人情報の転載・共有はご遠慮ください。",
        "glance": "新着 {hits} · 締切間近 {urgent} · 随時募集 {rolling}",
        "more": "ほか{n}件はメールでご確認ください",
        "label_due": "締切", "label_fit": "合う点", "label_apply": "応募", "label_check": "確認結果",
    },
}

MONTHS_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def norm_lang(lang: str | None) -> str:
    lang = (lang or "ko").lower()[:2]
    return lang if lang in T else "ko"


_SINGULAR = {"matches": "match", "issues": "issue", "reminders": "reminder", "jobs": "job", "calls": "call",
             "candidates": "candidate", "pages": "page"}
_ONE = re.compile(r"(?<![\d.,])1 (new |search )?(" + "|".join(_SINGULAR) + r")\b")


def en_number(s: str) -> str:
    """영어 단수: '1 matches' → '1 match' (표의 문구는 복수형으로 쓴다)."""
    return _ONE.sub(lambda x: f"1 {x[1] or ''}{_SINGULAR[x[2]]}", s)


def t(lang: str, key: str, **kw) -> str:
    s = T[norm_lang(lang)].get(key) or T["en"][key]
    s = s.format(**kw) if kw else s
    return en_number(s) if norm_lang(lang) == "en" and kw else s


def _wd(lang: str, d: date) -> str:
    w = T[norm_lang(lang)]["weekdays"]
    return w.split()[d.weekday()] if " " in w else w[d.weekday()]


def fmt_date(lang: str, d: date, key: str = "date_short") -> str:
    return t(lang, key, y=d.year, m=d.month, d=d.day, mon=MONTHS_EN[d.month - 1], wd=_wd(lang, d))
