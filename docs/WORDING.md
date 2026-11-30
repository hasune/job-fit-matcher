# 사용자 문구 점검 — 전/후 (ko · en · ja)

사용자에게 보이는 문구(메일·채팅 브리핑, CLI 출력·도움말, 오류 메시지, README·SKILL.md)를 3개 언어로 점검했습니다.

## 원칙

1. 내부 용어(임계값·필터·스코어링·verified·파싱·dry-run 등)는 쓰지 않고 독자의 말로 씁니다. 예: 임계값 → **추천 기준 75점 이상**, しきい値 → **おすすめ基準 75点以上**, threshold → **Shown if scored 75+ out of 100**.
2. 번역투를 피하고 그 언어 원어민이 쓰는 표현으로 씁니다. 일본어는 비즈니스 메일 어조(〜ください, 〜おすすめします), 영어는 원어민 기준(Due today, Open until filled)입니다.
3. 집계 줄은 숫자가 맞아떨어지게 씁니다. 살펴본 공고 = 희망 조건으로 제외 + 새로 평가 + 이전에 평가한 공고 + 평가하지 못함. 0인 항목은 생략합니다.
4. 영어는 1일 때 단수로 씁니다(1 match, 1 reminder — `i18n.en_number`).
5. 고지문도 딱딱한 금지문 대신 부탁하는 말투로 다듬었습니다.
6. 같은 원칙은 `tests/test_wording.py` 가 검사합니다(내부 용어 금지, 집계 합계, CLI 도움말 언어).

## 집계 줄 (메일 맨 아래)

| 언어 | 전 | 후 |
|---|---|---|
| 한국어 | 수집 22 · 조건 필터 제외 10 · Claude 평가 4 · 회사 사이트 확인 3 · 임계값 75점 | 살펴본 공고 22건: 희망 조건과 맞지 않아 제외 10 · 새로 평가 4 · 이전에 평가한 공고 7 · 평가하지 못함 1<br>추천 기준 75점 이상 (100점 만점) · 회사 채용 페이지 확인 3건 |
| English | Collected 22 · filtered 10 · scored by Claude 4 · verified 3 · threshold 75 | Jobs reviewed: 22 — 10 didn't match your preferences · 4 newly scored · 7 scored earlier · 1 couldn't be scored<br>Shown if scored 75+ out of 100 · 3 checked on company careers pages |
| 日本語 | 収集 22 · 条件で除外 10 · Claude評価 4 · 企業サイト確認 3 · しきい値 75点 | 確認した求人 22件：希望条件に合わず除外 10 · 新たに評価 4 · 評価済み 7 · 評価できず 1<br>おすすめ基準 75点以上（100点満点） · 企業の採用ページで確認 3件 |

이전 줄은 재사용한 점수(7)와 평가 실패(1)가 빠져 있어 22 ≠ 10 + 4 였습니다. 이제 `pipeline.py` 가 `reused`·`score_failed` 를 따로 셉니다.

## 브리핑 문구 (메일·슬랙·디스코드·텔레그램 공통, `notify/i18n.py`)

### 한국어

| 키 | 전 | 후 |
|---|---|---|
| `subject` | [job-fit] {date} 추천 {n}건 | [job-fit] {date} 추천 공고 {n}건 |
| `subject_compact` | [job-fit] {date} 새 추천 {n}건 | [job-fit] {date} 새 추천 공고 {n}건 |
| `subject_urgent` |  · 마감 임박 {n}건 (가장 빠른 {dday}) |  · 마감 임박 {n}건(가장 빠른 마감 {dday}) |
| `subject_fail` |  · ⚠ 실패 {n} |  · 오류 {n}건 |
| `sec_urgent` | 마감 임박 (D-3 이내) | 마감 임박 (3일 이내) |
| `sec_rolling` | 상시·채용시 마감 — 빠른 지원 권장 | 상시채용 · 채용 시 마감 — 되도록 빨리 지원하세요 |
| `due_rolling` | 상시·채용시 마감 | 상시채용 |
| `due_rolling_long` | 상시·채용시 마감 (예고 없이 내려갈 수 있음) | 상시채용 (예고 없이 마감될 수 있음) |
| `concern` | 우려 | 아쉬운 점 |
| `lead_note` | {src} 공고 — 원문 미확인(검색 결과 기준). 지원 전 원문을 확인하세요. | {src}에서 찾은 공고입니다. 원문은 확인하지 못했으니(검색 결과 기준) 지원 전에 직접 확인해 주세요. |
| `reminder` | 리마인더 | 다시 알림 |
| `platform_original` | 플랫폼 원문 | 공고 원문 |
| `apply_email` | 이메일 지원 (원문 확인) | 이메일로 지원 (방법은 원문 참고) |
| `apply_unknown` | 지원 경로 확인 필요 | 지원 방법은 원문에서 확인 |
| `v_none` | 회사 사이트 교차 확인 안 됨 | 회사 채용 페이지에서는 아직 확인하지 않음 |
| `v_warn` | ⚠ 회사 채용 사이트 내용과 다름 | ⚠ 회사 채용 페이지와 내용이 다릅니다 |
| `v_ok` | ✔ 회사 채용 사이트에서 확인 · 진행중 · 마감 {deadline} | ✔ 회사 채용 페이지에서도 모집 중 · 마감 {deadline} |
| `v_unknown_deadline` | 미기재 | 정보 없음 |
| `v_notfound` | 회사 사이트에서 공고를 찾지 못함 — 플랫폼 공고 기준 | 회사 채용 페이지에서는 찾지 못해 채용 사이트 공고를 기준으로 안내합니다 |
| `empty` | 오늘은 임계값 이상 신규 공고가 없습니다. | 오늘은 추천 기준({threshold}점 이상)을 넘는 새 공고가 없습니다. |
| `failed` | 실패: {msg} | 오류: {msg} |
| `disclaimer` | 개인 열람용 요약입니다. 수집 데이터를 재배포하지 마세요. | 개인용으로 정리한 요약입니다. 공고 내용을 다른 곳에 다시 올리거나 공유하지 말아 주세요. |
| `more` | 외 {n}건은 메일 브리핑에서 확인 | 나머지 {n}건은 메일 브리핑에서 확인하세요 |
| `label_fit` | 핏 | 맞는 점 |
| `label_check` | 확인 | 확인 결과 |

### English

| 키 | 전 | 후 |
|---|---|---|
| `subject_urgent` |  · {n} closing soon (earliest {dday}) |  · {n} closing soon (soonest {dday}) |
| `subject_fail` |  · ⚠ {n} failed |  · {n} issues |
| `tile_rolling` | Open-ended | Open until filled |
| `sec_rolling` | No fixed deadline — apply early | Open until filled — apply early |
| `rolling` | Open | Rolling |
| `dday0` | D-DAY | Due today |
| `due_rolling` | No fixed deadline | Open until filled |
| `due_rolling_long` | No fixed deadline (may close without notice) | Open until filled (may close without notice) |
| `lead_note` | {src} posting — original not checked (based on search results). Check it before applying. | Found on {src}. We couldn't open the original listing (this is based on search results), so please check it before applying. |
| `apply_unknown` | Check how to apply | See listing for how to apply |
| `v_none` | Not cross-checked on company site | Not yet checked on the company's careers page |
| `v_warn` | ⚠ Differs from the company careers page | ⚠ Doesn't match the company's careers page |
| `v_ok` | ✔ Verified on company careers page · open · due {deadline} | ✔ Also open on the company's careers page · deadline: {deadline} |
| `v_unknown_deadline` | n/a | not listed |
| `v_rolling` | open-ended | none (open until filled) |
| `v_notfound` | Not found on company site — based on platform listing | Not found on the company's careers page; details are from the job board listing |
| `empty` | No new matches above your threshold today. | Nothing new scored {threshold} or higher today. |
| `failed` | Failed: {msg} | Error: {msg} |
| `disclaimer` | Personal summary. Please don't redistribute collected data. | This summary is for your personal use. Please don't repost or share the job listings in it. |
| `glance` | {hits} new · {urgent} closing soon · {rolling} open-ended | {hits} new · {urgent} closing soon · {rolling} open until filled |
| `label_fit` | Fit | Why it fits |
| `label_check` | Check | Status |

### 日本語

| 키 | 전 | 후 |
|---|---|---|
| `subject` | [job-fit] {date} おすすめ{n}件 | [job-fit] {date} おすすめ求人{n}件 |
| `subject_compact` | [job-fit] {date} 新着おすすめ{n}件 | [job-fit] {date} 新着おすすめ求人{n}件 |
| `subject_urgent` |  · 締切間近{n}件 (最短 {dday}) |  · 締切間近{n}件（最短: {dday}） |
| `subject_fail` |  · ⚠ 失敗{n} |  · エラー{n}件 |
| `sec_overview` | ひと目でチェック | 一覧 |
| `sec_urgent` | 締切間近 (3日以内) | 締切間近（3日以内） |
| `sec_picks` | 今日のおすすめ | 本日のおすすめ |
| `sec_rolling` | 随時募集 — お早めに応募を | 随時募集 — お早めのご応募をおすすめします |
| `col_score` | スコア | 点数 |
| `due_rolling_long` | 随時募集 (予告なく終了する場合あり) | 随時募集（予告なく終了する場合があります） |
| `concern` | 懸念 | 気になる点 |
| `note` | メモ | 補足 |
| `lead_note` | {src} の求人 — 原文未確認(検索結果ベース)。応募前に原文をご確認ください。 | {src}で見つかった求人です。原文は確認できていないため（検索結果に基づく）、応募前にご確認ください。 |
| `reminder` | リマインド | 再通知 |
| `platform_original` | 掲載元 | 掲載ページ |
| `apply_email` | メールで応募 (掲載元を確認) | メールで応募（方法は掲載ページを参照） |
| `apply_unknown` | 応募方法を確認 | 応募方法は掲載ページでご確認ください |
| `v_none` | 企業サイトでの照合なし | 企業の採用ページでは未確認 |
| `v_ok` | ✔ 企業の採用ページで確認 · 募集中 · 締切 {deadline} | ✔ 企業の採用ページでも募集中 · 締切 {deadline} |
| `v_notfound` | 企業サイトで見つからず — 掲載元の情報に基づく | 企業の採用ページでは見つからなかったため、求人サイトの掲載内容に基づいています |
| `empty` | 本日はしきい値以上の新着求人はありません。 | おすすめ基準（{threshold}点以上）を満たす新着求人は、本日はありませんでした。 |
| `dropped` | 除外: {company} — {position} ({reason}) | 除外: {company} — {position}（{reason}） |
| `failed` | 失敗: {msg} | エラー: {msg} |
| `disclaimer` | 個人閲覧用の要約です。収集データを再配布しないでください。 | 個人利用のためにまとめた内容です。求人情報の転載・共有はご遠慮ください。 |
| `more` | ほか{n}件はメールで確認 | ほか{n}件はメールでご確認ください |
| `label_fit` | 適合 | 合う点 |
| `label_check` | 確認 | 確認結果 |

## CLI 출력·오류 메시지 (`messages.py`)

제외 사유(`r_*`)와 오류(`e_*`, `f_*`, `p_*`)는 메일 하단에도 실립니다. `h_*` 는 이번에 새로 만든 `jobfit --help` 도움말입니다. 전에는 한국어로만 나왔습니다.

### 한국어

| 키 | 전 | 후 |
|---|---|---|
| `run_limit` | 오늘 실행 한도({n}회)를 넘었습니다. --force 로 무시할 수 있습니다. | 오늘 실행할 수 있는 횟수({n}회)를 모두 썼습니다. 그래도 실행하려면 --force 를 붙이세요. |
| `no_adapters` | 사용 가능한 소스가 없습니다: | 공고를 가져올 곳이 하나도 준비되지 않았습니다: |
| `carried` |   이어받음 {score}점 {company} / {position} |   지난 실행에서 평가 {score}점 {company} / {position} |
| `verifying` |   회사 사이트 확인: {company} / {position} |   회사 채용 페이지 확인 중: {company} / {position} |
| `dry_run_head` | ===== (dry-run) 브리핑 미리보기 ===== | ===== 브리핑 미리보기 (발송하지 않음) ===== |
| `sent_result` | 알림 발송: 성공 {ok} | 보낸 채널: {ok} |
| `sent_errors` |  / 실패 {err} |  / 보내지 못한 채널: {err} |
| `lead_failed` |   단서 확인 실패 {company}: {e} |   검색으로 찾은 공고를 확인하지 못함 {company}: {e} |
| `skip_list` |   건너뜀(목록/검색 페이지): {url} |   건너뜀(공고 목록·검색 페이지): {url} |
| `breakdown` |   원티드 {w} · ATS API {a} · 공식/허용 페이지 {d} · 플랫폼 단서 {l} |   원티드 {w} · 채용 관리 시스템(ATS) {a} · 회사·허용 페이지 {d} · 채용 사이트 검색 결과 {l} |
| `ats_failed` |   ATS 조회 실패(마감 가능): {e} |   채용 페이지(ATS) 조회 실패 — 마감됐을 수 있음: {e} |
| `extract_failed` |   추출 실패 {url}: {e} |   공고 내용을 읽지 못함 {url}: {e} |
| `watch_found` |     진행 중 {n}건 (신규 {new}) |     모집 중 {n}건 (새 공고 {new}) |
| `ats_board` |   {name} ({provider}): 전체 {total} · 조건 일치 {hit} · 신규 {new} |   {name} ({provider}): 전체 {total} · 조건에 맞음 {hit} · 새 공고 {new} |
| `usage_line` | 사용량: {minutes}분 · Claude 호출 {claude_calls}회 · API 요금 기준 약 ${api_equiv_usd} (구독 사용자는 사용 한도에서 차감) | 사용량: {minutes}분 · Claude 호출 {claude_calls}회 · API 요금으로 치면 약 ${api_equiv_usd} (구독 중이면 요금 대신 사용 한도에서 차감) |
| `done` | 완료: {stats} | 완료: 추천 {hits}건 · 다시 알림 {reminders}건 · 오류 {fails}건 |
| `chk_sources` | 공고 소스 하나 이상 | 공고 소스 하나 이상 켜짐 |
| `r_closed_company` | 회사 사이트 기준 마감 | 회사 채용 페이지에서 마감됨 |
| `r_keyword` | 제외 키워드: {kw} | 제외 키워드 '{kw}' 포함 |
| `r_company` | 제외 기업: {c} | 제외한 기업({c}) |
| `r_years` | 요구 연차 {y}년+ > 희망 최대 {max}년 | 경력 {y}년 이상 요구 (희망 최대 {max}년) |
| `r_employment` | 근무형태: {t} | 근무 형태: {t} |
| `r_salary` | 연봉 {s}만원 < 희망 {min}만원 | 연봉 {s}만 원 (희망 {min}만 원 미만) |
| `r_remote` | 원격 근무 아님 | 원격 근무 불가 |
| `e_claude_missing` | Claude CLI를 찾을 수 없음: {bin} | Claude CLI를 찾을 수 없습니다: {bin} |
| `e_claude_timeout` | claude -p 시간 초과 | Claude 응답 시간 초과 |
| `e_claude_failed` | claude -p 실패({code}): {detail} | Claude 실행 실패(코드 {code}): {detail} |
| `e_claude_parse` | claude 출력 파싱 실패: {detail} | Claude 응답을 읽지 못함: {detail} |
| `e_claude_nostruct` | 구조화 출력 없음: {detail} | Claude 응답에 결과가 없음: {detail} |
| `e_channel_unset` | {ch}: 설정 없음 (.env 확인) | {ch}: .env 에 설정이 없습니다 |
| `e_ashby_gone` | ashby {board}/{id}: 공고 없음(마감?) | Ashby {board}/{id}: 공고가 없습니다(마감된 듯) |
| `e_wanted_403` | 원티드가 요청을 차단함(403). 우회하지 않고 중단합니다. | 원티드가 요청을 차단했습니다(403). 우회하지 않고 여기서 멈춥니다. |
| `p_jobkorea` | 잡코리아: 공식 API 가 공공기관·학교 대상이라 웹 검색 단서로만 지원합니다 | 잡코리아: 공식 API가 공공기관·학교용이라 웹 검색으로 찾은 공고만 씁니다 |
| `f_score` | 평가 실패 {site}/{id}: {e} | 공고 평가 실패({site} {id}): {e} |
| `f_verify` | 회사 사이트 확인 실패 {company}: {e} | 회사 채용 페이지 확인 실패({company}): {e} |
| `s_status_none` | 등록된 스케줄 없음 (macOS 외 OS는 crontab/schtasks 에서 확인) | 등록된 스케줄이 없습니다 (Linux·Windows는 crontab / schtasks 에서 확인) |
| `test_subject` | — | [job-fit] 테스트 메일 |
| `test_body` | — | 메일 설정이 정상입니다. 이 메일이 보이면 브리핑도 받을 수 있습니다. |
| `h_prog` | — | 이력서에 맞는 채용 공고를 찾아 매일 브리핑으로 보내 줍니다 |
| `h_profile` | — | 이력서 등 문서를 읽어 profile.yaml 만들기 |
| `h_paths` | — | 파일 또는 폴더 (기본: inputs/) |
| `h_run` | — | 공고를 모아 평가하고 브리핑 보내기 |
| `h_dry` | — | 보내지 않고 화면에만 미리보기 |
| `h_force` | — | 하루 실행 횟수 제한을 무시 |
| `h_test_mail` | — | 메일 설정 확인용 테스트 메일 보내기 |
| `h_doctor` | — | 설정 점검 |
| `h_preview` | — | 가상 데이터로 브리핑 디자인 미리보기 |
| `h_send` | — | 선택한 알림 채널로 실제로 보내기 |
| `h_channels` | — | 쉼표로 구분 (기본: preferences 의 notify.channels) |
| `h_lang` | — | ko \| en \| ja (기본: preferences 의 language) |
| `h_country` | — | kr \| us \| ca \| au \| jp — 해당 국가의 가상 데이터 |
| `h_schedule` | — | 매일 자동 실행 등록·해제·확인 |
| `h_time` | — | HH:MM, 여러 번 지정 가능 (기본: preferences 의 notify.times 또는 08:00) |

### English

| 키 | 전 | 후 |
|---|---|---|
| `run_limit` | Daily run limit ({n}) reached. Use --force to override. | You've reached today's run limit ({n}). Add --force to run anyway. |
| `no_adapters` | No usable sources: | No job sources are ready: |
| `carried` |   carried over {score} pts {company} / {position} |   scored in an earlier run: {score} pts {company} / {position} |
| `verifying` |   checking company site: {company} / {position} |   checking the company's careers page: {company} / {position} |
| `dry_run_head` | ===== (dry-run) briefing preview ===== | ===== Briefing preview (not sent) ===== |
| `sent_result` | Notifications: sent {ok} | Sent to: {ok} |
| `sent_errors` |  / failed {err} |  / couldn't send: {err} |
| `lead_failed` |   lead check failed {company}: {e} |   couldn't check a search result {company}: {e} |
| `skip_list` |   skipped (list/search page): {url} |   skipped (a list or search page, not a posting): {url} |
| `breakdown` |   Wanted {w} · ATS API {a} · official/allowed pages {d} · board leads {l} |   Wanted {w} · applicant tracking systems (ATS) {a} · company/allowed pages {d} · job-board search results {l} |
| `ats_failed` |   ATS lookup failed (maybe closed): {e} |   couldn't load the ATS posting (it may have closed): {e} |
| `extract_failed` |   extraction failed {url}: {e} |   couldn't read the posting {url}: {e} |
| `watch_check` |   watching: {name} |   checking watched company: {name} |
| `ats_board` |   {name} ({provider}): {total} total · {hit} matching · {new} new |   {name} ({provider}): {total} total · {hit} match · {new} new |
| `usage_line` | Usage: {minutes} min · {claude_calls} Claude calls · ≈${api_equiv_usd} at API prices (subscriptions draw from plan limits) | Usage: {minutes} min · {claude_calls} Claude calls · about ${api_equiv_usd} at API prices (on a subscription, this counts toward your plan's limits instead) |
| `done` | Done: {stats} | Done: {hits} matches · {reminders} reminders · {fails} issues (1건이면 '1 match', '1 reminder' 처럼 단수로) |
| `chk_sources` | at least one source | at least one job source enabled |
| `r_closed_company` | closed on company site | closed on the company's careers page |
| `r_keyword` | excluded keyword: {kw} | contains excluded keyword '{kw}' |
| `r_company` | excluded company: {c} | excluded company ({c}) |
| `r_years` | requires {y}+ yrs > your max {max} | requires {y}+ years (your max is {max}) |
| `r_salary` | salary {s} (10k KRW) < your min {min} | salary below your minimum ({s} vs {min}, in 10,000 KRW) |
| `e_claude_timeout` | claude -p timed out | Claude took too long to respond |
| `e_claude_failed` | claude -p failed ({code}): {detail} | Claude exited with an error (code {code}): {detail} |
| `e_claude_parse` | could not parse claude output: {detail} | couldn't read Claude's response: {detail} |
| `e_claude_nostruct` | no structured output: {detail} | Claude's response had no result: {detail} |
| `e_channel_unset` | {ch}: not configured (check .env) | {ch}: not set up in .env |
| `e_ashby_gone` | ashby {board}/{id}: not found (closed?) | Ashby {board}/{id}: posting not found (probably closed) |
| `e_wanted_403` | Wanted blocked the request (403). Stopping without any bypass. | Wanted blocked the request (403). Stopping here — no workaround is attempted. |
| `p_jobkorea` | JobKorea: its official API is for public institutions/schools — used as web-search leads only | JobKorea: its official API is only for public institutions and schools, so only postings found via web search are used |
| `f_score` | scoring failed {site}/{id}: {e} | couldn't score a posting ({site} {id}): {e} |
| `f_verify` | company-site check failed {company}: {e} | couldn't check the careers page ({company}): {e} |
| `s_status_none` | No schedule found (on Linux/Windows check crontab / schtasks) | No schedule found (on Linux or Windows, check crontab / schtasks) |
| `test_subject` | — | [job-fit] Test email |
| `test_body` | — | Your email settings work. If you can read this, your briefings will arrive too. |
| `h_prog` | — | Finds job postings that fit your résumé and sends a daily briefing |
| `h_profile` | — | read your résumé and other documents into profile.yaml |
| `h_paths` | — | files or folders (default: inputs/) |
| `h_run` | — | collect and score postings, then send the briefing |
| `h_dry` | — | preview on screen without sending |
| `h_force` | — | ignore the daily run limit |
| `h_test_mail` | — | send a test email to check your email settings |
| `h_doctor` | — | check your setup |
| `h_preview` | — | preview the briefing design with made-up data |
| `h_send` | — | actually send it to your chosen channels |
| `h_channels` | — | comma-separated (default: notify.channels in preferences) |
| `h_lang` | — | ko \| en \| ja (default: language in preferences) |
| `h_country` | — | kr \| us \| ca \| au \| jp — made-up data for that country |
| `h_schedule` | — | set up, remove or check the daily automatic run |
| `h_time` | — | HH:MM, can be given more than once (default: notify.times in preferences, or 08:00) |

### 日本語

| 키 | 전 | 후 |
|---|---|---|
| `run_limit` | 本日の実行上限（{n}回）に達しました。--force で無視できます。 | 本日の実行回数の上限（{n}回）に達しました。それでも実行する場合は --force を付けてください。 |
| `no_adapters` | 利用できるソースがありません: | 利用できる求人ソースがありません: |
| `carried` |   引き継ぎ {score}点 {company} / {position} |   前回の評価 {score}点 {company} / {position} |
| `verifying` |   企業サイト確認: {company} / {position} |   企業の採用ページを確認中: {company} / {position} |
| `dry_run_head` | ===== (dry-run) ブリーフィングのプレビュー ===== | ===== ブリーフィングのプレビュー（送信なし） ===== |
| `sent_result` | 通知送信: 成功 {ok} | 送信先: {ok} |
| `sent_errors` |  / 失敗 {err} |  / 送信できず: {err} |
| `lead_failed` |   手がかり確認に失敗 {company}: {e} |   検索で見つかった求人を確認できず {company}: {e} |
| `breakdown` |   Wanted {w} · ATS API {a} · 公式/許可ページ {d} · 求人サイトの手がかり {l} |   Wanted {w} · 採用管理システム（ATS） {a} · 企業・許可ページ {d} · 求人サイトの検索結果 {l} |
| `ats_failed` |   ATS 取得失敗（募集終了の可能性）: {e} |   採用ページ（ATS）を取得できず — 募集終了の可能性: {e} |
| `extract_failed` |   抽出失敗 {url}: {e} |   求人内容を読み取れず {url}: {e} |
| `ats_board` |   {name} ({provider}): 全 {total} · 条件一致 {hit} · 新着 {new} |   {name} ({provider}): 全 {total} · 条件に合う {hit} · 新着 {new} |
| `usage_line` | 使用量: {minutes}分 · Claude 呼び出し {claude_calls}回 · API 料金換算 約${api_equiv_usd}（サブスクは利用枠から消費） | 使用量: {minutes}分 · Claude 呼び出し {claude_calls}回 · API 料金換算で約${api_equiv_usd}（サブスクの場合は料金ではなく利用枠から消費） |
| `done` | 完了: {stats} | 完了: おすすめ {hits}件 · 再通知 {reminders}件 · エラー {fails}件 |
| `chk_sources` | 求人ソース1つ以上 | 求人ソースが1つ以上有効 |
| `r_closed_company` | 企業サイトで募集終了 | 企業の採用ページで募集終了 |
| `r_keyword` | 除外キーワード: {kw} | 除外キーワード「{kw}」を含む |
| `r_company` | 除外企業: {c} | 除外企業（{c}） |
| `r_years` | 必要経験 {y}年以上 > 希望上限 {max}年 | 経験{y}年以上が必要（希望上限 {max}年） |
| `r_salary` | 年収 {s}万ウォン < 希望 {min}万ウォン | 年収 {s}万ウォン（希望 {min}万ウォン未満） |
| `e_claude_timeout` | claude -p がタイムアウト | Claude の応答がタイムアウトしました |
| `e_claude_failed` | claude -p 失敗（{code}）: {detail} | Claude の実行に失敗（コード {code}）: {detail} |
| `e_claude_parse` | claude 出力の解析に失敗: {detail} | Claude の応答を読み取れず: {detail} |
| `e_claude_nostruct` | 構造化出力なし: {detail} | Claude の応答に結果がありません: {detail} |
| `e_channel_unset` | {ch}: 未設定（.env を確認） | {ch}: .env に設定がありません |
| `e_ashby_gone` | ashby {board}/{id}: 求人なし（終了？） | Ashby {board}/{id}: 求人がありません（募集終了の可能性） |
| `e_wanted_403` | Wanted がリクエストをブロック（403）。回避せずに中止します。 | Wanted にリクエストをブロックされました（403）。回避はせず、ここで中止します。 |
| `p_jobkorea` | JobKorea: 公式APIは公共機関・学校向けのため、Web検索の手がかりとしてのみ利用 | JobKorea: 公式APIは公共機関・学校向けのため、Web検索で見つかった求人のみ利用します |
| `f_score` | 評価失敗 {site}/{id}: {e} | 求人を評価できず（{site} {id}）: {e} |
| `f_verify` | 企業サイト確認失敗 {company}: {e} | 企業の採用ページを確認できず（{company}）: {e} |
| `s_status_none` | スケジュールなし (Linux/Windows は crontab / schtasks で確認) | 登録されたスケジュールはありません（Linux・Windows は crontab / schtasks で確認） |
| `test_subject` | — | [job-fit] テストメール |
| `test_body` | — | メール設定は正常です。このメールが届いていれば、ブリーフィングも受け取れます。 |
| `h_prog` | — | 履歴書に合う求人を探して、毎日ブリーフィングでお届けします |
| `h_profile` | — | 履歴書などの書類を読み込み profile.yaml を作成 |
| `h_paths` | — | ファイルまたはフォルダ（既定: inputs/） |
| `h_run` | — | 求人を集めて評価し、ブリーフィングを送信 |
| `h_dry` | — | 送信せず画面でプレビュー |
| `h_force` | — | 1日の実行回数の上限を無視 |
| `h_test_mail` | — | メール設定確認用のテストメールを送信 |
| `h_doctor` | — | 設定をチェック |
| `h_preview` | — | 架空データでブリーフィングのデザインをプレビュー |
| `h_send` | — | 選んだ通知チャネルに実際に送信 |
| `h_channels` | — | カンマ区切り（既定: preferences の notify.channels） |
| `h_lang` | — | ko \| en \| ja（既定: preferences の language） |
| `h_country` | — | kr \| us \| ca \| au \| jp — その国の架空データ |
| `h_schedule` | — | 毎日の自動実行を登録・解除・確認 |
| `h_time` | — | HH:MM、複数指定可（既定: preferences の notify.times または 08:00） |

## 그 밖의 곳

| 위치 | 전 | 후 |
|---|---|---|
| `jobfit test-mail` | 한국어 고정 "[job-fit] 테스트 메일 / SMTP 설정이 정상입니다." | 사용자 언어로: "메일 설정이 정상입니다. 이 메일이 보이면 브리핑도 받을 수 있습니다." / "Your email settings work. If you can read this, your briefings will arrive too." / "メール設定は正常です。このメールが届いていれば、ブリーフィングも受け取れます。" |
| `jobfit run` 마지막 줄 | `완료: {'fetched': 22, 'filtered': 10, …}` (내부 dict 그대로) | `완료: 추천 3건 · 다시 알림 1건 · 오류 0건` / `Done: 3 matches · 1 reminders · 0 issues` / `完了: おすすめ 3件 · 再通知 1件 · エラー 0件` |
| `jobfit --help` | 한국어 고정 | preferences 의 language (없으면 JOBFIT_LANG → LANG) |
| README 흐름도 (ko) | 조건 필터 / 임계값(기본 75점) 이상만 / 교차 확인 | 희망 조건으로 거르기 / 추천 기준(기본 75점) 이상만 / 회사 공식 채용 페이지에서 다시 확인 |
| README 흐름도 (en) | hard filters / only ≥ threshold (default 75) / cross-check | your must-haves / only jobs scoring 75+ (adjustable) / double-check on the company's careers page |
| README 흐름도 (ja) | 条件フィルタ / しきい値（既定 75 点）以上のみ | 希望条件で絞り込み / おすすめ基準（既定 75 点）以上のみ |
| README 비용 절감 안내 (3개 언어) | `FIT_THRESHOLD` 를 높이거나 | 추천 기준 점수 `FIT_THRESHOLD` 를 높이거나 (설정 이름은 바꿔야 할 때만 보여 줌) |
| 카드의 출처 표시 (검색으로 찾은 공고) | 검색 단서 / Search lead / 検索結果 | 웹 검색 / Web search / Web検索 |
| `.env.example` | `FIT_THRESHOLD=75` (설명 없음), "임계값 이상 공고만" | "추천 기준 점수(0~100). 이 점수 이상인 공고만 브리핑에 실립니다", "추천 기준을 넘은 공고만" |
| SKILL.md · interview.md | "Adjust `FIT_THRESHOLD`", "threshold" | 사용자에게는 "추천 기준 점수(75점 이상)" 같은 평범한 말로 말하라는 규칙 추가, 질문 예시도 "only show jobs scoring 80+?" 로 |

## 그대로 둔 것과 이유

- **D-day 표기(D-3)**: 한국어 독자에게 자연스럽고, 영어·일본어 독자도 숫자로 바로 읽힙니다. 다만 당일은 영어 `Due today`, 일본어 `本日締切`로 씁니다(한국어는 `D-DAY` 유지).
- **README 기능 이름 '회사 사이트 교차 확인' / cross-check**: 한국어 '교차 확인', 영어 'cross-check' 모두 일상어라 유지했습니다. 메일 본문에서는 더 쉬운 '회사 채용 페이지에서 확인'으로 씁니다.
- **CLI 진행 로그의 ATS**: 처음 나올 때 '채용 관리 시스템(ATS)'으로 풀어 썼습니다. 소스 이름(Greenhouse·Lever·Ashby)과 같이 나오는 곳은 그대로 둡니다.
- **설정 키 이름(`FIT_THRESHOLD` 등)**: 사용자가 직접 고쳐야 하는 이름이라 바꾸지 않았습니다. 대신 설명을 붙였습니다.
- **코드 주석·개발 문서(DESIGN.md, SPEC.md, e2e/BUGS.md)**: 개발자 대상이라 대상에서 뺐습니다.
