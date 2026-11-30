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
    "run_limit": {"ko": "오늘 실행할 수 있는 횟수({n}회)를 모두 썼습니다. 그래도 실행하려면 --force 를 붙이세요.", "en": "You've reached today's run limit ({n}). Add --force to run anyway.", "ja": "本日の実行回数の上限（{n}回）に達しました。それでも実行する場合は --force を付けてください。"},
    "no_adapters": {"ko": "공고를 가져올 곳이 하나도 준비되지 않았습니다:", "en": "No job sources are ready:", "ja": "利用できる求人ソースがありません:"},
    # 진행
    "collecting": {"ko": "[{site}] 수집 중", "en": "[{site}] collecting", "ja": "[{site}] 収集中"},
    "failed": {"ko": "  실패: {msg}", "en": "  failed: {msg}", "ja": "  失敗: {msg}"},
    "skipped": {"ko": "  - 제외 {company} / {position}: {why}", "en": "  - skipped {company} / {position}: {why}",
                "ja": "  - 除外 {company} / {position}: {why}"},
    "scored": {"ko": "  {score:>3}점 {company} / {position}", "en": "  {score:>3} pts {company} / {position}",
               "ja": "  {score:>3}点 {company} / {position}"},
    "carried": {"ko": "  지난 실행에서 평가 {score}점 {company} / {position}", "en": "  scored in an earlier run: {score} pts {company} / {position}", "ja": "  前回の評価 {score}点 {company} / {position}"},
    "verifying": {"ko": "  회사 채용 페이지 확인 중: {company} / {position}", "en": "  checking the company's careers page: {company} / {position}", "ja": "  企業の採用ページを確認中: {company} / {position}"},
    "dry_run_head": {"ko": "===== 브리핑 미리보기 (발송하지 않음) =====", "en": "===== Briefing preview (not sent) =====", "ja": "===== ブリーフィングのプレビュー（送信なし） ====="},
    "html_preview": {"ko": "HTML 미리보기: {path}  (채널: {channels})", "en": "HTML preview: {path}  (channels: {channels})",
                     "ja": "HTML プレビュー: {path}（チャネル: {channels}）"},
    "compact_silent": {"ko": "오늘 브리핑은 이미 보냈고 새 추천이 없어 알림을 보내지 않았습니다.",
                       "en": "Today's briefing was already sent and there are no new matches — nothing sent.",
                       "ja": "本日のブリーフィングは送信済みで新着がないため、通知は送りませんでした。"},
    "sent_result": {"ko": "보낸 채널: {ok}", "en": "Sent to: {ok}", "ja": "送信先: {ok}"},
    "sent_errors": {"ko": " / 보내지 못한 채널: {err}", "en": " / couldn't send: {err}", "ja": " / 送信できず: {err}"},
    "saramin_search": {"ko": "  사람인 검색: {kw!r}", "en": "  Saramin search: {kw!r}", "ja": "  サラミン検索: {kw!r}"},
    "wanted_http": {"ko": "  wd/{id}: HTTP {status} (내려간 공고일 수 있음)", "en": "  wd/{id}: HTTP {status} (may have been taken down)",
                    "ja": "  wd/{id}: HTTP {status}（掲載終了の可能性）"},
    "lead_failed": {"ko": "  검색으로 찾은 공고를 확인하지 못함 {company}: {e}", "en": "  couldn't check a search result {company}: {e}", "ja": "  検索で見つかった求人を確認できず {company}: {e}"},
    "candidates": {"ko": "  검색 후보 {n}건", "en": "  {n} search candidates", "ja": "  検索候補 {n}件"},
    "skip_list": {"ko": "  건너뜀(공고 목록·검색 페이지): {url}", "en": "  skipped (a list or search page, not a posting): {url}", "ja": "  スキップ（一覧・検索ページ）: {url}"},
    "breakdown": {"ko": "  원티드 {w} · 채용 관리 시스템(ATS) {a} · 회사·허용 페이지 {d} · 채용 사이트 검색 결과 {l}", "en": "  Wanted {w} · applicant tracking systems (ATS) {a} · company/allowed pages {d} · job-board search results {l}", "ja": "  Wanted {w} · 採用管理システム（ATS） {a} · 企業・許可ページ {d} · 求人サイトの検索結果 {l}"},
    "ats_failed": {"ko": "  채용 페이지(ATS) 조회 실패 — 마감됐을 수 있음: {e}", "en": "  couldn't load the ATS posting (it may have closed): {e}", "ja": "  採用ページ（ATS）を取得できず — 募集終了の可能性: {e}"},
    "extract_failed": {"ko": "  공고 내용을 읽지 못함 {url}: {e}", "en": "  couldn't read the posting {url}: {e}", "ja": "  求人内容を読み取れず {url}: {e}"},
    "watch_check": {"ko": "  관심 기업 확인: {name}", "en": "  checking watched company: {name}", "ja": "  ウォッチ企業を確認: {name}"},
    "watch_failed": {"ko": "  실패 {name}: {e}", "en": "  failed {name}: {e}", "ja": "  失敗 {name}: {e}"},
    "watch_found": {"ko": "    모집 중 {n}건 (새 공고 {new})", "en": "    {n} open ({new} new)", "ja": "    募集中 {n}件（新着 {new}）"},
    "ats_board": {"ko": "  {name} ({provider}): 전체 {total} · 조건에 맞음 {hit} · 새 공고 {new}", "en": "  {name} ({provider}): {total} total · {hit} match · {new} new", "ja": "  {name} ({provider}): 全 {total} · 条件に合う {hit} · 新着 {new}"},
    "usage_line": {"ko": "사용량: {minutes}분 · Claude 호출 {claude_calls}회 · API 요금으로 치면 약 ${api_equiv_usd} (구독 중이면 요금 대신 사용 한도에서 차감)", "en": "Usage: {minutes} min · {claude_calls} Claude calls · about ${api_equiv_usd} at API prices (on a subscription, this counts toward your plan's limits instead)", "ja": "使用量: {minutes}分 · Claude 呼び出し {claude_calls}回 · API 料金換算で約${api_equiv_usd}（サブスクの場合は料金ではなく利用枠から消費）"},
    # CLI
    "profile_saved": {"ko": "저장: {path}  (출처: {src})", "en": "Saved: {path}  (from: {src})", "ja": "保存: {path}（元: {src}）"},
    "done": {"ko": "완료: 추천 {hits}건 · 다시 알림 {reminders}건 · 오류 {fails}건", "en": "Done: {hits} matches · {reminders} reminders · {fails} issues", "ja": "完了: おすすめ {hits}件 · 再通知 {reminders}件 · エラー {fails}件"},
    "test_sent": {"ko": "발송 완료 → {to}", "en": "Sent → {to}", "ja": "送信完了 → {to}"},
    "chk_channel": {"ko": "알림 채널 {ch}", "en": "channel {ch}", "ja": "通知チャネル {ch}"},
    "chk_country": {"ko": "국가 {c} · 알림 언어 {lang}", "en": "countries {c} · briefing language {lang}",
                    "ja": "国 {c} · 通知言語 {lang}"},
    "chk_times": {"ko": "알림 시각 {t}", "en": "notification times {t}", "ja": "通知時刻 {t}"},
    "chk_sources": {"ko": "공고 소스 하나 이상 켜짐", "en": "at least one job source enabled", "ja": "求人ソースが1つ以上有効"},
    # 필터·제외 사유 (메일 푸터에도 나옴)
    "r_closed": {"ko": "마감된 공고", "en": "closed", "ja": "募集終了"},
    "r_closed_company": {"ko": "회사 채용 페이지에서 마감됨", "en": "closed on the company's careers page", "ja": "企業の採用ページで募集終了"},
    "r_keyword": {"ko": "제외 키워드 '{kw}' 포함", "en": "contains excluded keyword '{kw}'", "ja": "除外キーワード「{kw}」を含む"},
    "r_company": {"ko": "제외한 기업({c})", "en": "excluded company ({c})", "ja": "除外企業（{c}）"},
    "r_years": {"ko": "경력 {y}년 이상 요구 (희망 최대 {max}년)", "en": "requires {y}+ years (your max is {max})", "ja": "経験{y}年以上が必要（希望上限 {max}年）"},
    "r_employment": {"ko": "근무 형태: {t}", "en": "employment type: {t}", "ja": "雇用形態: {t}"},
    "r_salary": {"ko": "연봉 {s}만 원 (희망 {min}만 원 미만)", "en": "salary below your minimum ({s} vs {min}, in 10,000 KRW)", "ja": "年収 {s}万ウォン（希望 {min}万ウォン未満）"},
    "r_remote": {"ko": "원격 근무 불가", "en": "not remote", "ja": "リモート不可"},
    # 오류 (브리핑 푸터에도 나올 수 있음)
    "e_claude_missing": {"ko": "Claude CLI를 찾을 수 없습니다: {bin}", "en": "Claude CLI not found: {bin}", "ja": "Claude CLI が見つかりません: {bin}"},
    "e_claude_timeout": {"ko": "Claude 응답 시간 초과", "en": "Claude took too long to respond", "ja": "Claude の応答がタイムアウトしました"},
    "e_claude_failed": {"ko": "Claude 실행 실패(코드 {code}): {detail}", "en": "Claude exited with an error (code {code}): {detail}", "ja": "Claude の実行に失敗（コード {code}）: {detail}"},
    "e_claude_parse": {"ko": "Claude 응답을 읽지 못함: {detail}", "en": "couldn't read Claude's response: {detail}", "ja": "Claude の応答を読み取れず: {detail}"},
    "e_claude_error": {"ko": "claude 오류: {detail}", "en": "claude error: {detail}", "ja": "claude エラー: {detail}"},
    "e_claude_nostruct": {"ko": "Claude 응답에 결과가 없음: {detail}", "en": "Claude's response had no result: {detail}", "ja": "Claude の応答に結果がありません: {detail}"},
    "e_launchctl": {"ko": "launchctl load 실패: {detail}", "en": "launchctl load failed: {detail}", "ja": "launchctl load 失敗: {detail}"},
    "e_os": {"ko": "지원하지 않는 OS: {os}", "en": "Unsupported OS: {os}", "ja": "未対応の OS: {os}"},
    "e_send_http": {"ko": "{what} 전송 실패: HTTP {code} {detail}", "en": "{what} send failed: HTTP {code} {detail}", "ja": "{what} 送信失敗: HTTP {code} {detail}"},
    "e_send": {"ko": "{what} 전송 실패: {detail}", "en": "{what} send failed: {detail}", "ja": "{what} 送信失敗: {detail}"},
    "e_all_channels": {"ko": "모든 알림 채널 발송 실패: {detail}", "en": "All notification channels failed: {detail}", "ja": "すべての通知チャネルで送信失敗: {detail}"},
    "e_smtp_missing": {"ko": "SMTP_HOST / SMTP_USER / NOTIFY_EMAIL 을 .env 에 설정하세요", "en": "Set SMTP_HOST / SMTP_USER / NOTIFY_EMAIL in .env",
                       "ja": ".env に SMTP_HOST / SMTP_USER / NOTIFY_EMAIL を設定してください"},
    "e_channel_unset": {"ko": "{ch}: .env 에 설정이 없습니다", "en": "{ch}: not set up in .env", "ja": "{ch}: .env に設定がありません"},
    "e_saramin_key": {"ko": "SARAMIN_API_KEY 가 .env 에 없습니다", "en": "SARAMIN_API_KEY is missing in .env", "ja": ".env に SARAMIN_API_KEY がありません"},
    "e_saramin_http": {"ko": "사람인 API HTTP {status}", "en": "Saramin API HTTP {status}", "ja": "サラミン API HTTP {status}"},
    "e_saramin_api": {"ko": "사람인 API 오류: {detail}", "en": "Saramin API error: {detail}", "ja": "サラミン API エラー: {detail}"},
    "e_no_keywords": {"ko": "검색 키워드가 없습니다 (preferences.keywords 또는 profile.search_keywords)",
                      "en": "No search keywords (preferences.keywords or profile.search_keywords)",
                      "ja": "検索キーワードがありません（preferences.keywords または profile.search_keywords）"},
    "e_ashby_gone": {"ko": "Ashby {board}/{id}: 공고가 없습니다(마감된 듯)", "en": "Ashby {board}/{id}: posting not found (probably closed)", "ja": "Ashby {board}/{id}: 求人がありません（募集終了の可能性）"},
    "e_ats_unknown": {"ko": "알 수 없는 ATS: {p}", "en": "Unknown ATS: {p}", "ja": "不明な ATS: {p}"},
    "e_ats_board": {"ko": "{p} 보드 {board}: HTTP {status}", "en": "{p} board {board}: HTTP {status}", "ja": "{p} ボード {board}: HTTP {status}"},
    "e_wanted_struct": {"ko": "wd/{id}: 페이지 구조가 바뀐 것 같습니다 ({what})", "en": "wd/{id}: page structure changed? ({what})",
                        "ja": "wd/{id}: ページ構造が変わった可能性（{what}）"},
    "e_wanted_403": {"ko": "원티드가 요청을 차단했습니다(403). 우회하지 않고 여기서 멈춥니다.", "en": "Wanted blocked the request (403). Stopping here — no workaround is attempted.", "ja": "Wanted にリクエストをブロックされました（403）。回避はせず、ここで中止します。"},
    "p_saramin": {"ko": "사람인: {e}", "en": "Saramin: {e}", "ja": "サラミン: {e}"},
    "p_wanted_empty": {"ko": "원티드: inputs/wanted_urls.txt 에 공고 링크가 없습니다", "en": "Wanted: no links in inputs/wanted_urls.txt",
                       "ja": "Wanted: inputs/wanted_urls.txt にリンクがありません"},
    "p_jobkorea": {"ko": "잡코리아: 공식 API가 공공기관·학교용이라 웹 검색으로 찾은 공고만 씁니다", "en": "JobKorea: its official API is only for public institutions and schools, so only postings found via web search are used", "ja": "JobKorea: 公式APIは公共機関・学校向けのため、Web検索で見つかった求人のみ利用します"},
    "p_websearch": {"ko": "웹 검색({code}): {e}", "en": "web search ({code}): {e}", "ja": "Web検索（{code}）: {e}"},
    "f_score": {"ko": "공고 평가 실패({site} {id}): {e}", "en": "couldn't score a posting ({site} {id}): {e}", "ja": "求人を評価できず（{site} {id}）: {e}"},
    "f_verify": {"ko": "회사 채용 페이지 확인 실패({company}): {e}", "en": "couldn't check the careers page ({company}): {e}", "ja": "企業の採用ページを確認できず（{company}）: {e}"},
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
    "s_status_none": {"ko": "등록된 스케줄이 없습니다 (Linux·Windows는 crontab / schtasks 에서 확인)", "en": "No schedule found (on Linux or Windows, check crontab / schtasks)", "ja": "登録されたスケジュールはありません（Linux・Windows は crontab / schtasks で確認）"},
    "s_bad_time": {"ko": "잘못된 시각: {v} (HH:MM, 00:00~23:59)", "en": "Invalid time: {v} (use HH:MM, 00:00–23:59)",
                   "ja": "不正な時刻: {v} (HH:MM、00:00〜23:59)"},
    "test_subject": {"ko": "[job-fit] 테스트 메일", "en": "[job-fit] Test email", "ja": "[job-fit] テストメール"},
    "test_body": {"ko": "메일 설정이 정상입니다. 이 메일이 보이면 브리핑도 받을 수 있습니다.", "en": "Your email settings work. If you can read this, your briefings will arrive too.", "ja": "メール設定は正常です。このメールが届いていれば、ブリーフィングも受け取れます。"},
    "h_prog": {"ko": "이력서에 맞는 채용 공고를 찾아 매일 브리핑으로 보내 줍니다", "en": "Finds job postings that fit your résumé and sends a daily briefing", "ja": "履歴書に合う求人を探して、毎日ブリーフィングでお届けします"},
    "h_profile": {"ko": "이력서 등 문서를 읽어 profile.yaml 만들기", "en": "read your résumé and other documents into profile.yaml", "ja": "履歴書などの書類を読み込み profile.yaml を作成"},
    "h_paths": {"ko": "파일 또는 폴더 (기본: inputs/)", "en": "files or folders (default: inputs/)", "ja": "ファイルまたはフォルダ（既定: inputs/）"},
    "h_run": {"ko": "공고를 모아 평가하고 브리핑 보내기", "en": "collect and score postings, then send the briefing", "ja": "求人を集めて評価し、ブリーフィングを送信"},
    "h_dry": {"ko": "보내지 않고 화면에만 미리보기", "en": "preview on screen without sending", "ja": "送信せず画面でプレビュー"},
    "h_force": {"ko": "하루 실행 횟수 제한을 무시", "en": "ignore the daily run limit", "ja": "1日の実行回数の上限を無視"},
    "h_test_mail": {"ko": "메일 설정 확인용 테스트 메일 보내기", "en": "send a test email to check your email settings", "ja": "メール設定確認用のテストメールを送信"},
    "h_doctor": {"ko": "설정 점검", "en": "check your setup", "ja": "設定をチェック"},
    "h_preview": {"ko": "가상 데이터로 브리핑 디자인 미리보기", "en": "preview the briefing design with made-up data", "ja": "架空データでブリーフィングのデザインをプレビュー"},
    "h_send": {"ko": "선택한 알림 채널로 실제로 보내기", "en": "actually send it to your chosen channels", "ja": "選んだ通知チャネルに実際に送信"},
    "h_channels": {"ko": "쉼표로 구분 (기본: preferences 의 notify.channels)", "en": "comma-separated (default: notify.channels in preferences)", "ja": "カンマ区切り（既定: preferences の notify.channels）"},
    "h_lang": {"ko": "ko | en | ja (기본: preferences 의 language)", "en": "ko | en | ja (default: language in preferences)", "ja": "ko | en | ja（既定: preferences の language）"},
    "h_country": {"ko": "kr | us | ca | au | jp — 해당 국가의 가상 데이터", "en": "kr | us | ca | au | jp — made-up data for that country", "ja": "kr | us | ca | au | jp — その国の架空データ"},
    "h_schedule": {"ko": "매일 자동 실행 등록·해제·확인", "en": "set up, remove or check the daily automatic run", "ja": "毎日の自動実行を登録・解除・確認"},
    "h_time": {"ko": "HH:MM, 여러 번 지정 가능 (기본: preferences 의 notify.times 또는 08:00)", "en": "HH:MM, can be given more than once (default: notify.times in preferences, or 08:00)", "ja": "HH:MM、複数指定可（既定: preferences の notify.times または 08:00）"},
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
    if not kw:
        return s
    s = s.format(**kw)
    if ui_lang() == "en":
        from .notify.i18n import en_number
        s = en_number(s)
    return s
