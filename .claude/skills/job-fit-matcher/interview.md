# Preference interview guide

Goal: learn what *this* person actually needs — not a fixed questionnaire. Ask in the user's language, **2–3 questions per turn**, offer sensible defaults ("most people at your stage pick X — OK?"), and skip modules that don't apply. Infer what you can from `profile.yaml` first and ask only to confirm. Write answers to `preferences.yaml` using the keys shown in `code`.

Order: **A. Stage → B. Core → C. Stage module → D. Country module(s) → E. Logistics** → read back a short summary and confirm.

---

## A. Career stage (decides everything else)
Infer from the profile, then confirm: `career_stage`
- `student` — still studying / internship hunting
- `new_grad` — graduating or <1 year
- `junior` — ~1–3 years
- `mid` — ~4–7 years
- `senior` — ~8+ years, individual contributor
- `lead` — tech lead / team lead / engineering manager
- `executive` — head of / director / VP / C-level
- `career_changer` — moving into a new field (bootcamp, different major, different industry)
- `returning` — coming back after a career break (parenting, health, military, study)

Also ask: `search_mode` — `active` (applying now) or `passive` (only exceptional fits). Passive → suggest a higher recommendation cutoff (`FIT_THRESHOLD` 80–85; ask it as "only show jobs scoring 80+?").

## B. Core (everyone)
1. **Direction** `direction` — the role(s) they want next, in their own words. If the documents were written for one specific application, generalize it.
2. **Track** `role_track` — `ic` / `manager` / `either` (skip for student/new_grad).
3. **Top 3 priorities** `priorities` (ordered) — pick from: compensation, growth/learning, work-life balance, job stability, company brand, mission/impact, tech stack, remote flexibility, team/culture, location/commute, visa/relocation support.
4. **Must-haves** `must_have` — conditions a job must satisfy (free text list).
5. **Deal-breakers** `deal_breakers` — anything that should sink a job (e.g. "on-call every week", "gambling industry", "fully on-site", "relocation").
6. **Industries** `industries: {prefer: [], avoid: []}` and **tech** `tech: {want: [], avoid: []}`.
7. **Company type/size** `company_size` — country-specific labels (see D).

## C. Stage modules (ask only the one that matches)
- **student / new_grad**: graduation date `graduation`; open to internships `employment_types` incl. `intern`; interest in structured programs (KR 공채/인턴십, JP 新卒一括採用, US new-grad/early-career programs) `entry_programs: true`; GPA/portfolio not needed. Do **not** exclude "신입/新卒/New Grad/Junior" — set `exclude_keywords` accordingly and `years: {min: 0, max: 2}`.
- **junior**: mentorship/onboarding importance (→ priorities), willingness for a stretch role `stretch_ok`, `years: {min: 0, max: 4}`.
- **mid**: specialize vs. broaden; scope growth (ownership, larger systems); `years: {min: 2, max: 8}`.
- **senior**: target level (Senior/Staff/Principal; 책임/수석; シニア/リード) `target_level`; scope (system/org-wide); `years: {min: 5, max: 20}`; exclude junior/new-grad postings.
- **lead**: team size managed / wanted `team_size`; people management vs. tech leadership; hiring involvement; `role_track: manager` or `either`.
- **executive**: org size, P&L / budget, reporting line, board exposure; recruiters/headhunters OK? `headhunter_ok`.
- **career_changer**: transferable skills to emphasize (write into `direction`), acceptable step back in level/pay `step_back_ok`, preference for training/apprenticeship programs.
- **returning**: length of the break (no need for reasons), preference for return-to-work programs, part-time/flexible hours `employment_types`/`work_style.hours`.

## D. Country modules (one per selected country)
Ask what affects whether they can and want to take the job there. Keys go under `countries.<code>`.

### 🇰🇷 Korea `kr`
- Employment: 정규직 / 계약직 / 계약직(정규직 전환) / 파견·도급(usually excluded) → `employment_types`
- Pay: minimum annual salary in 만원 `salary_min_manwon`; is "회사내규에 따름" acceptable (default yes); avoid 포괄임금제? `avoid: [포괄임금]` → `deal_breakers`
- Company type: 대기업 / 중견기업 / 중소기업 / 스타트업 / 외국계 / 공기업·공공기관 `company_size`
- New grads: 공채 vs 수시채용 interest; for men of service age — 병역 status (완료/면제/대상) and interest in 병역특례(전문연구요원·산업기능요원) `military_service`
- Location & commute: 시/구 level OK, max commute time `max_commute_min`; 재택/하이브리드 `remote`
- Hiring practices to flag (soft): 학력 제한, 연령 우대 표기, 과도한 과제 전형 — user decides whether to deprioritize

### 🇯🇵 Japan `jp`
- 新卒 or 中途 `jp_track`
- Japanese level `language_level.ja` (native / business (JLPT N1–N2) / conversational / none) and English level
- Visa / residence: has 在留資格 (type) or needs sponsorship `visa_sponsorship`, `work_authorization`
- Employment: 正社員 / 契約社員 / 派遣 (usually excluded) / 業務委託
- 年収 minimum `salary_min` (e.g. "JPY 8M"); 転勤 (relocation) OK? `relocation_ok`; overtime tolerance (残業) `work_style.overtime`
- Company type: 日系大手 / メガベンチャー / スタートアップ / 外資系 `company_size`

### 🇺🇸 United States `us`
- **Work authorization** `work_authorization`: citizen / green card / visa holder (H-1B, L-1, O-1, TN, E-3 …) / F-1 OPT or STEM OPT / needs new sponsorship → also set `visa_sponsorship`
- Compensation: target **base** and/or **total comp** (base + bonus + equity) `salary_min` e.g. "USD 180k base" / "USD 300k TC"; equity important? (→ priorities)
- Level mapping (e.g. Senior / Staff / Principal; L5/L6) `target_level`
- Remote / hybrid / on-site and metro areas `locations`; relocation OK? `relocation_ok`
- Security clearance (has / willing / no) — only if relevant to their field

### 🇨🇦 Canada `ca`
- Work authorization: citizen / PR / open work permit / employer-specific permit / needs LMIA or sponsorship
- French: required/OK? (Québec, federal roles) `language_level.fr`
- Salary in CAD `salary_min`; provinces/cities; remote within Canada

### 🇦🇺 Australia `au`
- Work rights: citizen / PR / working holiday / temporary skill visa (subclass 482) / needs sponsorship
- Permanent vs contract (day rate common in tech) — `employment_types` incl. `contract` and `salary_min` e.g. "AUD 180k + super" or "AUD 1,000/day"
- Cities (Sydney, Melbourne, Brisbane …) and remote within Australia

## E. Logistics
Countries & locations, briefing `language`, notification `notify.channels` and `notify.times`, companies to watch `watch_companies` (find ATS boards for US/CA/AU), recent days, recommendation cutoff ("show jobs scoring 75+ out of 100?").

## Read back
Summarize in 5–8 bullets (stage, direction, top priorities, must-haves, deal-breakers, countries & work authorization, pay floor, channels/times) and ask "Anything to change?" before saving.
