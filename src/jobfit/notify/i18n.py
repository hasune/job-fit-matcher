"""알림 문구 다국어 (ko / en / ja). 새 언어는 이 표에 키를 채우면 된다."""
from __future__ import annotations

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
    "ko": {
        "weekdays": "월화수목금토일",
        "date_short": "{m}/{d}({wd})",
        "date_head": "{y}. {m}. {d}. ({wd})",
        "brand": "JOB-FIT BRIEFING",
        "title": "아침 채용 브리핑", "title_compact": "새 추천 공고",
        "subject": "[job-fit] {date} 추천 {n}건", "subject_compact": "[job-fit] {date} 새 추천 {n}건",
        "subject_urgent": " · 마감 임박 {n}건 (가장 빠른 {dday})", "subject_fail": " · ⚠ 실패 {n}",
        "tile_hits": "새 추천", "tile_urgent": "마감 임박", "tile_rolling": "상시채용",
        "sec_overview": "한눈에 보기", "sec_urgent": "⏰ 마감 임박 (D-3 이내)", "sec_picks": "⭐ 오늘의 추천",
        "sec_rolling": "♾ 상시·채용시 마감 — 빠른 지원 권장",
        "col_due": "마감", "col_score": "점수", "col_pos": "포지션 · 회사 · 지원처",
        "rolling": "상시", "dday0": "D-DAY", "closed": "마감",
        "due_on": "{date} 마감", "due_rolling": "상시·채용시 마감",
        "due_rolling_long": "상시·채용시 마감 (예고 없이 내려갈 수 있음)",
        "fit": "적합도", "points": "점", "concern": "우려", "note": "참고", "summary": "요약",
        "lead_note": "{src} 공고 — 원문 미확인(검색 결과 기준). 지원 전 원문을 확인하세요.",
        "reminder": "리마인더", "platform_original": "플랫폼 원문",
        "apply_company": "회사 사이트에서 지원", "apply_email": "이메일 지원 (원문 확인)",
        "apply_platform": "{site}에서 바로 지원", "apply_unknown": "지원 경로 확인 필요",
        "where_company": "회사 사이트",
        "v_none": "회사 사이트 교차 확인 안 됨", "v_warn": "⚠ 회사 채용 사이트 내용과 다름",
        "v_ok": "✔ 회사 채용 사이트에서 확인 · 진행중 · 마감 {deadline}", "v_unknown_deadline": "미기재", "v_rolling": "상시",
        "v_notfound": "회사 사이트에서 공고를 찾지 못함 — 플랫폼 공고 기준",
        "empty": "오늘은 임계값 이상 신규 공고가 없습니다.",
        "dropped": "제외: {company} — {position} ({reason})", "failed": "실패: {msg}",
        "foot": "수집 {fetched} · 조건 필터 제외 {filtered} · Claude 평가 {scored} · 회사 사이트 확인 {verified} · 임계값 {threshold}점",
        "disclaimer": "개인 열람용 요약입니다. 수집 데이터를 재배포하지 마세요.",
        "glance": "새 추천 {hits} · 마감 임박 {urgent} · 상시채용 {rolling}",
        "more": "외 {n}건은 메일 브리핑에서 확인",
        "label_due": "마감", "label_fit": "핏", "label_apply": "지원", "label_check": "확인",
    },
    "en": {
        "weekdays": "Mon Tue Wed Thu Fri Sat Sun",
        "date_short": "{mon} {d} ({wd})",
        "date_head": "{wd}, {mon} {d}, {y}",
        "brand": "JOB-FIT BRIEFING",
        "title": "Morning Job Briefing", "title_compact": "New Matches",
        "subject": "[job-fit] {date} · {n} matches", "subject_compact": "[job-fit] {date} · {n} new matches",
        "subject_urgent": " · {n} closing soon (earliest {dday})", "subject_fail": " · ⚠ {n} failed",
        "tile_hits": "New matches", "tile_urgent": "Closing soon", "tile_rolling": "Open-ended",
        "sec_overview": "At a glance", "sec_urgent": "⏰ Closing soon (within 3 days)", "sec_picks": "⭐ Today's picks",
        "sec_rolling": "♾ No fixed deadline — apply early",
        "col_due": "Due", "col_score": "Score", "col_pos": "Role · Company · Apply via",
        "rolling": "Open", "dday0": "D-DAY", "closed": "Closed",
        "due_on": "Due {date}", "due_rolling": "No fixed deadline",
        "due_rolling_long": "No fixed deadline (may close without notice)",
        "fit": "fit", "points": "", "concern": "Concern", "note": "Note", "summary": "Summary",
        "lead_note": "{src} posting — original not checked (based on search results). Check it before applying.",
        "reminder": "Reminder", "platform_original": "Original listing",
        "apply_company": "Apply on company site", "apply_email": "Apply by email (see listing)",
        "apply_platform": "Apply on {site}", "apply_unknown": "Check how to apply",
        "where_company": "Company site",
        "v_none": "Not cross-checked on company site", "v_warn": "⚠ Differs from the company careers page",
        "v_ok": "✔ Verified on company careers page · open · due {deadline}", "v_unknown_deadline": "n/a", "v_rolling": "open-ended",
        "v_notfound": "Not found on company site — based on platform listing",
        "empty": "No new matches above your threshold today.",
        "dropped": "Skipped: {company} — {position} ({reason})", "failed": "Failed: {msg}",
        "foot": "Collected {fetched} · filtered {filtered} · scored by Claude {scored} · verified {verified} · threshold {threshold}",
        "disclaimer": "Personal summary. Please don't redistribute collected data.",
        "glance": "{hits} new · {urgent} closing soon · {rolling} open-ended",
        "more": "{n} more in the email briefing",
        "label_due": "Due", "label_fit": "Fit", "label_apply": "Apply", "label_check": "Check",
    },
    "ja": {
        "weekdays": "月火水木金土日",
        "date_short": "{m}/{d}({wd})",
        "date_head": "{y}年{m}月{d}日({wd})",
        "brand": "JOB-FIT BRIEFING",
        "title": "朝の求人ブリーフィング", "title_compact": "新着おすすめ求人",
        "subject": "[job-fit] {date} おすすめ{n}件", "subject_compact": "[job-fit] {date} 新着おすすめ{n}件",
        "subject_urgent": " · 締切間近{n}件 (最短 {dday})", "subject_fail": " · ⚠ 失敗{n}",
        "tile_hits": "新着おすすめ", "tile_urgent": "締切間近", "tile_rolling": "随時募集",
        "sec_overview": "ひと目でチェック", "sec_urgent": "⏰ 締切間近 (3日以内)", "sec_picks": "⭐ 今日のおすすめ",
        "sec_rolling": "♾ 随時募集 — お早めに応募を",
        "col_due": "締切", "col_score": "スコア", "col_pos": "職種 · 企業 · 応募先",
        "rolling": "随時", "dday0": "本日締切", "closed": "締切",
        "due_on": "{date} 締切", "due_rolling": "随時募集",
        "due_rolling_long": "随時募集 (予告なく終了する場合あり)",
        "fit": "適合度", "points": "点", "concern": "懸念", "note": "メモ", "summary": "概要",
        "lead_note": "{src} の求人 — 原文未確認(検索結果ベース)。応募前に原文をご確認ください。",
        "reminder": "リマインド", "platform_original": "掲載元",
        "apply_company": "企業サイトで応募", "apply_email": "メールで応募 (掲載元を確認)",
        "apply_platform": "{site}で応募", "apply_unknown": "応募方法を確認",
        "where_company": "企業サイト",
        "v_none": "企業サイトでの照合なし", "v_warn": "⚠ 企業の採用ページと内容が異なります",
        "v_ok": "✔ 企業の採用ページで確認 · 募集中 · 締切 {deadline}", "v_unknown_deadline": "記載なし", "v_rolling": "随時",
        "v_notfound": "企業サイトで見つからず — 掲載元の情報に基づく",
        "empty": "本日はしきい値以上の新着求人はありません。",
        "dropped": "除外: {company} — {position} ({reason})", "failed": "失敗: {msg}",
        "foot": "収集 {fetched} · 条件で除外 {filtered} · Claude評価 {scored} · 企業サイト確認 {verified} · しきい値 {threshold}点",
        "disclaimer": "個人閲覧用の要約です。収集データを再配布しないでください。",
        "glance": "新着 {hits} · 締切間近 {urgent} · 随時募集 {rolling}",
        "more": "ほか{n}件はメールで確認",
        "label_due": "締切", "label_fit": "適合", "label_apply": "応募", "label_check": "確認",
    },
}

MONTHS_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def norm_lang(lang: str | None) -> str:
    lang = (lang or "ko").lower()[:2]
    return lang if lang in T else "ko"


def t(lang: str, key: str, **kw) -> str:
    s = T[norm_lang(lang)].get(key) or T["en"][key]
    return s.format(**kw) if kw else s


def _wd(lang: str, d: date) -> str:
    w = T[norm_lang(lang)]["weekdays"]
    return w.split()[d.weekday()] if " " in w else w[d.weekday()]


def fmt_date(lang: str, d: date, key: str = "date_short") -> str:
    return t(lang, key, y=d.year, m=d.month, d=d.day, mon=MONTHS_EN[d.month - 1], wd=_wd(lang, d))
