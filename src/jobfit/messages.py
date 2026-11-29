"""CLI 메시지 다국어 (ko / en / ja).

UI 언어: preferences.yaml 의 language → 없으면 JOBFIT_LANG → 시스템 로캘(LANG) → en.
"""
from __future__ import annotations

import os

_UI = {"lang": None}

M: dict[str, dict[str, str]] = {
    # 설정·오류
    "bad_country": {"ko": "지원하지 않는 국가: {bad} (가능: {ok})", "en": "Unsupported country: {bad} (supported: {ok})",
                    "ja": "未対応の国: {bad}（対応: {ok}）"},
    "bad_channel": {"ko": "알 수 없는 알림 채널: {bad} (가능: {ok})", "en": "Unknown notification channel: {bad} (available: {ok})",
                    "ja": "不明な通知チャネル: {bad}（利用可能: {ok}）"},
    "no_profile": {"ko": "profile.yaml 이 없습니다. 먼저 `jobfit profile <문서 경로>` 를 실행하세요.",
                   "en": "profile.yaml not found. Run `jobfit profile <path to your résumé>` first.",
                   "ja": "profile.yaml がありません。先に `jobfit profile <履歴書のパス>` を実行してください。"},
    "no_source": {"ko": "preferences.yaml: 공고 소스를 하나 이상 켜 주세요 (sites / watch_companies) — preferences.example.yaml 참고",
                  "en": "preferences.yaml: enable at least one source (sites / watch_companies) — see preferences.example.yaml",
                  "ja": "preferences.yaml: 求人ソースを1つ以上有効にしてください（sites / watch_companies）— preferences.example.yaml を参照"},
    "run_limit": {"ko": "오늘 실행 한도({n}회)를 넘었습니다. --force 로 무시할 수 있습니다.",
                  "en": "Daily run limit ({n}) reached. Use --force to override.",
                  "ja": "本日の実行上限（{n}回）に達しました。--force で無視できます。"},
    "no_adapters": {"ko": "사용 가능한 소스가 없습니다:", "en": "No usable sources:", "ja": "利用できるソースがありません:"},
    # 진행
    "collecting": {"ko": "[{site}] 수집 중", "en": "[{site}] collecting", "ja": "[{site}] 収集中"},
    "failed": {"ko": "  실패: {msg}", "en": "  failed: {msg}", "ja": "  失敗: {msg}"},
    "skipped": {"ko": "  - 제외 {company} / {position}: {why}", "en": "  - skipped {company} / {position}: {why}",
                "ja": "  - 除外 {company} / {position}: {why}"},
    "scored": {"ko": "  {score:>3}점 {company} / {position}", "en": "  {score:>3} pts {company} / {position}",
               "ja": "  {score:>3}点 {company} / {position}"},
    "carried": {"ko": "  이어받음 {score}점 {company} / {position}", "en": "  carried over {score} pts {company} / {position}",
                "ja": "  引き継ぎ {score}点 {company} / {position}"},
    "verifying": {"ko": "  회사 사이트 확인: {company} / {position}", "en": "  checking company site: {company} / {position}",
                  "ja": "  企業サイト確認: {company} / {position}"},
    "dry_run_head": {"ko": "===== (dry-run) 브리핑 미리보기 =====", "en": "===== (dry-run) briefing preview =====",
                     "ja": "===== (dry-run) ブリーフィングのプレビュー ====="},
    "html_preview": {"ko": "HTML 미리보기: {path}  (채널: {channels})", "en": "HTML preview: {path}  (channels: {channels})",
                     "ja": "HTML プレビュー: {path}（チャネル: {channels}）"},
    "compact_silent": {"ko": "오늘 브리핑은 이미 보냈고 새 추천이 없어 알림을 보내지 않았습니다.",
                       "en": "Today's briefing was already sent and there are no new matches — nothing sent.",
                       "ja": "本日のブリーフィングは送信済みで新着がないため、通知は送りませんでした。"},
    "sent_result": {"ko": "알림 발송: 성공 {ok}", "en": "Notifications: sent {ok}", "ja": "通知送信: 成功 {ok}"},
    "sent_errors": {"ko": " / 실패 {err}", "en": " / failed {err}", "ja": " / 失敗 {err}"},
    "saramin_search": {"ko": "  사람인 검색: {kw!r}", "en": "  Saramin search: {kw!r}", "ja": "  サラミン検索: {kw!r}"},
    "wanted_http": {"ko": "  wd/{id}: HTTP {status} (내려간 공고일 수 있음)", "en": "  wd/{id}: HTTP {status} (may have been taken down)",
                    "ja": "  wd/{id}: HTTP {status}（掲載終了の可能性）"},
    "lead_failed": {"ko": "  단서 확인 실패 {company}: {e}", "en": "  lead check failed {company}: {e}",
                    "ja": "  手がかり確認に失敗 {company}: {e}"},
    "candidates": {"ko": "  검색 후보 {n}건", "en": "  {n} search candidates", "ja": "  検索候補 {n}件"},
    "skip_list": {"ko": "  건너뜀(목록/검색 페이지): {url}", "en": "  skipped (list/search page): {url}",
                  "ja": "  スキップ（一覧・検索ページ）: {url}"},
    "breakdown": {"ko": "  원티드 {w} · ATS API {a} · 공식/허용 페이지 {d} · 플랫폼 단서 {l}",
                  "en": "  Wanted {w} · ATS API {a} · official/allowed pages {d} · board leads {l}",
                  "ja": "  Wanted {w} · ATS API {a} · 公式/許可ページ {d} · 求人サイトの手がかり {l}"},
    "ats_failed": {"ko": "  ATS 조회 실패(마감 가능): {e}", "en": "  ATS lookup failed (maybe closed): {e}",
                   "ja": "  ATS 取得失敗（募集終了の可能性）: {e}"},
    "extract_failed": {"ko": "  추출 실패 {url}: {e}", "en": "  extraction failed {url}: {e}", "ja": "  抽出失敗 {url}: {e}"},
    "watch_check": {"ko": "  관심 기업 확인: {name}", "en": "  watching: {name}", "ja": "  ウォッチ企業を確認: {name}"},
    "watch_failed": {"ko": "  실패 {name}: {e}", "en": "  failed {name}: {e}", "ja": "  失敗 {name}: {e}"},
    "watch_found": {"ko": "    진행 중 {n}건 (신규 {new})", "en": "    {n} open ({new} new)", "ja": "    募集中 {n}件（新着 {new}）"},
    "ats_board": {"ko": "  {name} ({provider}): 전체 {total} · 조건 일치 {hit} · 신규 {new}",
                  "en": "  {name} ({provider}): {total} total · {hit} matching · {new} new",
                  "ja": "  {name} ({provider}): 全 {total} · 条件一致 {hit} · 新着 {new}"},
    # CLI
    "profile_saved": {"ko": "저장: {path}  (출처: {src})", "en": "Saved: {path}  (from: {src})", "ja": "保存: {path}（元: {src}）"},
    "done": {"ko": "완료: {stats}", "en": "Done: {stats}", "ja": "完了: {stats}"},
    "test_sent": {"ko": "발송 완료 → {to}", "en": "Sent → {to}", "ja": "送信完了 → {to}"},
    "chk_channel": {"ko": "알림 채널 {ch}", "en": "channel {ch}", "ja": "通知チャネル {ch}"},
    "chk_country": {"ko": "국가 {c} · 알림 언어 {lang}", "en": "countries {c} · briefing language {lang}",
                    "ja": "国 {c} · 通知言語 {lang}"},
    "chk_times": {"ko": "알림 시각 {t}", "en": "notification times {t}", "ja": "通知時刻 {t}"},
    "chk_sources": {"ko": "공고 소스 하나 이상", "en": "at least one source", "ja": "求人ソース1つ以上"},
    # 필터·제외 사유 (메일 푸터에도 나옴)
    "r_closed": {"ko": "마감된 공고", "en": "closed", "ja": "募集終了"},
    "r_closed_company": {"ko": "회사 사이트 기준 마감", "en": "closed on company site", "ja": "企業サイトで募集終了"},
    "r_keyword": {"ko": "제외 키워드: {kw}", "en": "excluded keyword: {kw}", "ja": "除外キーワード: {kw}"},
    "r_company": {"ko": "제외 기업: {c}", "en": "excluded company: {c}", "ja": "除外企業: {c}"},
    "r_years": {"ko": "요구 연차 {y}년+ > 희망 최대 {max}년", "en": "requires {y}+ yrs > your max {max}",
                "ja": "必要経験 {y}年以上 > 希望上限 {max}年"},
    "r_employment": {"ko": "근무형태: {t}", "en": "employment type: {t}", "ja": "雇用形態: {t}"},
    "r_salary": {"ko": "연봉 {s}만원 < 희망 {min}만원", "en": "salary {s} (10k KRW) < your min {min}",
                 "ja": "年収 {s}万ウォン < 希望 {min}万ウォン"},
    "r_remote": {"ko": "원격 근무 아님", "en": "not remote", "ja": "リモート不可"},
}


def set_ui_lang(lang: str | None):
    _UI["lang"] = lang


def ui_lang() -> str:
    lang = _UI["lang"] or os.environ.get("JOBFIT_LANG") or os.environ.get("LANG", "")
    lang = (lang or "en").lower()[:2]
    return lang if lang in ("ko", "en", "ja") else "en"


def m(key: str, **kw) -> str:
    row = M[key]
    s = row.get(ui_lang()) or row["en"]
    return s.format(**kw) if kw else s
