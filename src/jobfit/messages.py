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
    "usage_line": {"ko": "사용량: {minutes}분 · Claude 호출 {claude_calls}회 · API 요금 기준 약 ${api_equiv_usd} (구독 사용자는 사용 한도에서 차감)",
                   "en": "Usage: {minutes} min · {claude_calls} Claude calls · ≈${api_equiv_usd} at API prices (subscriptions draw from plan limits)",
                   "ja": "使用量: {minutes}分 · Claude 呼び出し {claude_calls}回 · API 料金換算 約${api_equiv_usd}（サブスクは利用枠から消費）"},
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
    # 오류 (브리핑 푸터에도 나올 수 있음)
    "e_claude_missing": {"ko": "Claude CLI를 찾을 수 없음: {bin}", "en": "Claude CLI not found: {bin}", "ja": "Claude CLI が見つかりません: {bin}"},
    "e_claude_timeout": {"ko": "claude -p 시간 초과", "en": "claude -p timed out", "ja": "claude -p がタイムアウト"},
    "e_claude_failed": {"ko": "claude -p 실패({code}): {detail}", "en": "claude -p failed ({code}): {detail}", "ja": "claude -p 失敗（{code}）: {detail}"},
    "e_claude_parse": {"ko": "claude 출력 파싱 실패: {detail}", "en": "could not parse claude output: {detail}", "ja": "claude 出力の解析に失敗: {detail}"},
    "e_claude_error": {"ko": "claude 오류: {detail}", "en": "claude error: {detail}", "ja": "claude エラー: {detail}"},
    "e_claude_nostruct": {"ko": "구조화 출력 없음: {detail}", "en": "no structured output: {detail}", "ja": "構造化出力なし: {detail}"},
    "e_launchctl": {"ko": "launchctl load 실패: {detail}", "en": "launchctl load failed: {detail}", "ja": "launchctl load 失敗: {detail}"},
    "e_os": {"ko": "지원하지 않는 OS: {os}", "en": "Unsupported OS: {os}", "ja": "未対応の OS: {os}"},
    "e_send_http": {"ko": "{what} 전송 실패: HTTP {code} {detail}", "en": "{what} send failed: HTTP {code} {detail}", "ja": "{what} 送信失敗: HTTP {code} {detail}"},
    "e_send": {"ko": "{what} 전송 실패: {detail}", "en": "{what} send failed: {detail}", "ja": "{what} 送信失敗: {detail}"},
    "e_all_channels": {"ko": "모든 알림 채널 발송 실패: {detail}", "en": "All notification channels failed: {detail}", "ja": "すべての通知チャネルで送信失敗: {detail}"},
    "e_smtp_missing": {"ko": "SMTP_HOST / SMTP_USER / NOTIFY_EMAIL 을 .env 에 설정하세요", "en": "Set SMTP_HOST / SMTP_USER / NOTIFY_EMAIL in .env",
                       "ja": ".env に SMTP_HOST / SMTP_USER / NOTIFY_EMAIL を設定してください"},
    "e_channel_unset": {"ko": "{ch}: 설정 없음 (.env 확인)", "en": "{ch}: not configured (check .env)", "ja": "{ch}: 未設定（.env を確認）"},
    "e_saramin_key": {"ko": "SARAMIN_API_KEY 가 .env 에 없습니다", "en": "SARAMIN_API_KEY is missing in .env", "ja": ".env に SARAMIN_API_KEY がありません"},
    "e_saramin_http": {"ko": "사람인 API HTTP {status}", "en": "Saramin API HTTP {status}", "ja": "サラミン API HTTP {status}"},
    "e_saramin_api": {"ko": "사람인 API 오류: {detail}", "en": "Saramin API error: {detail}", "ja": "サラミン API エラー: {detail}"},
    "e_no_keywords": {"ko": "검색 키워드가 없습니다 (preferences.keywords 또는 profile.search_keywords)",
                      "en": "No search keywords (preferences.keywords or profile.search_keywords)",
                      "ja": "検索キーワードがありません（preferences.keywords または profile.search_keywords）"},
    "e_ashby_gone": {"ko": "ashby {board}/{id}: 공고 없음(마감?)", "en": "ashby {board}/{id}: not found (closed?)", "ja": "ashby {board}/{id}: 求人なし（終了？）"},
    "e_ats_unknown": {"ko": "알 수 없는 ATS: {p}", "en": "Unknown ATS: {p}", "ja": "不明な ATS: {p}"},
    "e_ats_board": {"ko": "{p} 보드 {board}: HTTP {status}", "en": "{p} board {board}: HTTP {status}", "ja": "{p} ボード {board}: HTTP {status}"},
    "e_wanted_struct": {"ko": "wd/{id}: 페이지 구조가 바뀐 것 같습니다 ({what})", "en": "wd/{id}: page structure changed? ({what})",
                        "ja": "wd/{id}: ページ構造が変わった可能性（{what}）"},
    "e_wanted_403": {"ko": "원티드가 요청을 차단함(403). 우회하지 않고 중단합니다.", "en": "Wanted blocked the request (403). Stopping without any bypass.",
                     "ja": "Wanted がリクエストをブロック（403）。回避せずに中止します。"},
    "p_saramin": {"ko": "사람인: {e}", "en": "Saramin: {e}", "ja": "サラミン: {e}"},
    "p_wanted_empty": {"ko": "원티드: inputs/wanted_urls.txt 에 공고 링크가 없습니다", "en": "Wanted: no links in inputs/wanted_urls.txt",
                       "ja": "Wanted: inputs/wanted_urls.txt にリンクがありません"},
    "p_jobkorea": {"ko": "잡코리아: 공식 API 가 공공기관·학교 대상이라 웹 검색 단서로만 지원합니다",
                   "en": "JobKorea: its official API is for public institutions/schools — used as web-search leads only",
                   "ja": "JobKorea: 公式APIは公共機関・学校向けのため、Web検索の手がかりとしてのみ利用"},
    "p_websearch": {"ko": "웹 검색({code}): {e}", "en": "web search ({code}): {e}", "ja": "Web検索（{code}）: {e}"},
    "f_score": {"ko": "평가 실패 {site}/{id}: {e}", "en": "scoring failed {site}/{id}: {e}", "ja": "評価失敗 {site}/{id}: {e}"},
    "f_verify": {"ko": "회사 사이트 확인 실패 {company}: {e}", "en": "company-site check failed {company}: {e}", "ja": "企業サイト確認失敗 {company}: {e}"},
    "s_installed": {"ko": "등록 완료: 매일 {times} ({path})\n로그: {log}", "en": "Scheduled: daily at {times} ({path})\nLog: {log}",
                    "ja": "登録完了: 毎日 {times} ({path})\nログ: {log}"},
    "s_cron_head": {"ko": "crontab -e 로 아래 줄을 추가하세요:", "en": "Add these lines with `crontab -e`:",
                    "ja": "`crontab -e` で次の行を追加してください:"},
    "s_uninstall_other": {"ko": "Linux는 crontab -e 에서, Windows는 schtasks /Delete /TN jobfit-HHMM 으로 지우세요.",
                          "en": "On Linux remove the lines with `crontab -e`; on Windows use `schtasks /Delete /TN jobfit-HHMM`.",
                          "ja": "Linux は `crontab -e`、Windows は `schtasks /Delete /TN jobfit-HHMM` で削除してください。"},
    "s_none": {"ko": "등록된 스케줄이 없습니다.", "en": "No schedule is registered.", "ja": "登録されたスケジュールはありません。"},
    "s_removed": {"ko": "삭제 완료: {path}", "en": "Removed: {path}", "ja": "削除しました: {path}"},
    "s_status": {"ko": "등록됨: 매일 {times} ({path})", "en": "Scheduled: daily at {times} ({path})", "ja": "登録済み: 毎日 {times} ({path})"},
    "s_status_none": {"ko": "등록된 스케줄 없음 (macOS 외 OS는 crontab/schtasks 에서 확인)",
                      "en": "No schedule found (on Linux/Windows check crontab / schtasks)",
                      "ja": "スケジュールなし (Linux/Windows は crontab / schtasks で確認)"},
    "s_bad_time": {"ko": "잘못된 시각: {v} (HH:MM, 00:00~23:59)", "en": "Invalid time: {v} (use HH:MM, 00:00–23:59)",
                   "ja": "不正な時刻: {v} (HH:MM、00:00〜23:59)"},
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
