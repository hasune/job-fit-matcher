<div align="center">

# 🎯 job-fit-matcher

**English** · [한국어](README.ko.md) · [日本語](README.ja.md)

**A Claude Code skill that reads your résumé, finds jobs that actually fit your career, double-checks them on the company's own careers page, and sends you a daily briefing — in your language, on your channel.**

🇰🇷 Korea · 🇺🇸 United States · 🇨🇦 Canada · 🇦🇺 Australia · 🇯🇵 Japan — briefings in English · 한국어 · 日本語

[![CI](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-d97757)

<img src="docs/images/briefing-scroll-en.gif" width="560" alt="Morning job briefing email (sample data)">

</div>

> Ever bookmarked a perfect job "to apply tomorrow" — and found it gone the next morning?
> This skill started from exactly that. New postings arrive fast, deadlines show as D-day, and if the job board disagrees with the company's own careers page, you get a warning.

## ✨ What it does

| | |
|---|---|
| 🧠 **Career-level fit, not keyword matching** | Claude scores each posting 0–100 on stack, domain, seniority, growth, and your preferences — with **3 reasons it fits and 1 concern**. |
| 🔎 **Verified on the company's careers page** | Postings found on job boards are re-checked on the official careers page (or ATS): still open? same deadline? same requirements? If the company already closed it, it's dropped. |
| ⏰ **D-day first** | Closing soon (≤3 days) → today's picks → open-ended. When the board and the company disagree on the deadline, the **earlier** one wins. Jobs you saw before come back as reminders when the deadline nears. |
| 🌏 **Pick countries and language** | Korea, US, Canada, Australia, Japan (any mix). Briefing and Claude's write-ups in English, Korean, or Japanese. Visa sponsorship is taken into account for jobs abroad. |
| 📮 **Your channel, your schedule** | Email, Slack, Discord, Telegram — one or several, once or several times a day. The first briefing of the day is the full digest; later ones only when something new shows up. |
| 🧭 **Asks the right questions** | A structured interview adapts to your career stage (student, new grad, junior → senior, lead, executive, career changer, returning) and each country's hiring culture — work authorization, base vs total comp, 新卒/中途, 正社員, 포괄임금, 병역특례 … — and scoring weights follow your stage and priorities. |
| 👀 **Watch companies** | List the companies you care about; their careers pages are checked on every run. |
| 🔒 **Runs on your machine** | Résumé, accounts, and tokens stay local. No server, no sign-up. |

<table><tr>
<td><img src="docs/images/briefing-en.png" width="420" alt="Desktop email"></td>
<td><img src="docs/images/mobile-en.png" width="240" alt="Mobile email"></td>
</tr></table>

<sub>All companies and postings in the screenshots are fictional sample data.</sub>

## 🚀 5-minute setup

**You need**: [Claude Code](https://claude.com/claude-code) (logged-in `claude` CLI), [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.10+

```bash
git clone https://github.com/hasune/job-fit-matcher && cd job-fit-matcher
uv sync
claude
```
Then just say:
```
Find jobs that fit me
```
The skill walks you through it: résumé path → confirm your profile → countries, language, visa, preferences, channels, times → preview → send → **"Want this every morning?"**

<details>
<summary>Use the CLI directly (without the skill)</summary>

```bash
cp .env.example .env                          # channel credentials (never committed)
cp preferences.example.yaml preferences.yaml  # countries, language, filters, channels, times
uv run jobfit profile ~/path/to/resume/       # PDF/DOCX/MD → profile.yaml (review & edit)
uv run jobfit doctor                          # check setup
uv run jobfit preview-mail --send --country us --lang en   # sample briefing to your channels
uv run jobfit run --dry-run                   # real search & scoring, no notifications
uv run jobfit run                             # send
uv run jobfit schedule install                # run daily at notify.times
```
</details>

## ⚙️ How it works

```
 résumé / CV / cover letter ───► profile (you confirm)
 preference interview ─────────► preferences.yaml  (countries, language, visa, filters, channels)
                │
                ▼
 discover ── web search · ATS public APIs · watched companies · (KR) Saramin API, Wanted links
                │
                ▼
 your must-haves (deadline, salary, employment type, exclusions) ──► Claude rates the fit
                │
                ▼  only jobs scoring 75+ (adjustable)
 double-check on the company's careers page (still open? deadline? differences? where to apply)
                │
                ▼
 briefing ──► email / Slack / Discord / Telegram   +  local SQLite history
```

- Scoring and verification call `claude -p` with your Claude Code login (no separate API key).
- Scoring runs with **all tools disabled**; verification may only **search and read web pages**. Instructions hidden in a posting can't trigger actions, and nothing logs in, applies, or submits forms.
- Already-scored jobs aren't re-scored; already-sent jobs aren't re-sent. Posting text is kept locally, so you can still read it after the listing disappears.

## 📡 Sources

Principle: **official APIs first; job boards are leads; the original comes from the company's own careers page.** No blocking is ever bypassed.

| Source | Countries | Needs | How |
|---|---|---|---|
| 🔎 Web search (`websearch`) | all | nothing | Search engines find postings; company careers pages and ATS pages are read directly. LinkedIn, Indeed, Glassdoor, SEEK, doda, JobKorea, Remember, … are used **as leads only** — the same job is looked up on the company's official page |
| 👀 Watched companies (`watch_companies`) | all | nothing | Official careers pages checked on every run |
| 🧩 ATS public APIs | 🇺🇸🇨🇦🇦🇺 and more | nothing | Greenhouse, Lever, Ashby documented public job-board APIs — exact text, no AI call. Use `ats: greenhouse:<board>` |
| Saramin (`saramin`) | 🇰🇷 | [API key](https://oapi.saramin.co.kr) | Official job search API |
| Wanted (`wanted`) | 🇰🇷 | nothing | Detail pages of postings found by search or pasted by you |
| PeopleNJob | 🇰🇷 (foreign firms) | nothing | robots.txt explicitly allows AI agents on job pages → reads that single page |

## 📮 Channels & schedule

`preferences.yaml`:
```yaml
language: en                        # en | ko | ja
countries:
  us: { locations: ["Seattle", "Remote in US"] }
  jp: { locations: ["東京"] }
visa_sponsorship: true
notify:
  channels: [email, telegram]       # email, slack, discord, telegram
  times: ["08:00", "18:00"]
```

| Channel | `.env` |
|---|---|
| Email | `NOTIFY_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (Gmail: app password) |
| Slack | `SLACK_WEBHOOK_URL` (Incoming Webhooks) |
| Discord | `DISCORD_WEBHOOK_URL` (Channel settings → Integrations → Webhooks) |
| Telegram | `TELEGRAM_BOT_TOKEN` (@BotFather), `TELEGRAM_CHAT_ID` |

Scheduling: macOS launchd (runs right after wake if the Mac was asleep), Linux cron, Windows Task Scheduler commands are printed for you.

## 💸 Usage & cost

Measured on real runs (Nov 2026, model `sonnet`). With a Claude **Pro/Max subscription** there's no per-call bill — runs draw from your plan's usage limits. With an **API key**, the figures below are what you pay.

| Run | Time | Claude calls | ≈ API cost |
|---|---|---|---|
| 🇰🇷 Korea, web search + 1 watched company | 8.3 min | 20 | $2.25 |
| 🇺🇸 US, web search + 2 ATS boards | 5.9 min | 26 | $1.66 |

Per step (approx.): discovery search $0.6–1.1 · reading a page $0.04–0.05 · scoring $0.03–0.04 per job · lead lookup / watched company / careers-page check $0.2–0.3 each · **ATS boards (Greenhouse/Lever/Ashby): free** (official API, no AI). Already-scored jobs are never re-scored, so later runs are cheaper.

A daily run is typically **5–15 minutes and $1.5–3 at API prices** (~$45–90/month). To reduce it: lower `MAX_DETAILS` / `MAX_VERIFY` in `.env`, watch companies via `ats:` boards instead of AI browsing, raise the minimum score `FIT_THRESHOLD` (fewer careers-page checks), or set `JOBFIT_MODEL=haiku`. Every run prints its usage, and it's stored in `data/jobfit.db`.

## 🔒 Privacy & security
- `.env`, `inputs/`, `profile.yaml`, `preferences.yaml`, `data/` are git-ignored.
- Secrets (passwords, webhooks, tokens, API keys) are never printed to logs or notifications.
- Your résumé and posting text are sent to your own Claude account for scoring.

## ⚖️ Site policies — please read
**You are responsible for complying with each site's terms and robots.txt.** This tool is built for low-volume, personal job search only; it has no feature to redistribute or share collected data, and it must not be used that way. Policies change — re-check before use. What we verified (Nov 2026):

- **Greenhouse / Lever / Ashby**: documented public job-board APIs, no auth for reading published postings.
- **Wanted (KR)**: robots.txt disallows `/api/` and `/search`; headless browsers are blocked (HTTP 403), and the terms forbid defeating technical measures. → No automated browsing; only `/wd/{id}` detail pages, with an honest user agent, random 3–7 s delays, max 20 per run, stop on 403.
- **Saramin (KR)**: official Open API only (key must not be shared; no resale).
- **JobKorea (KR)**: official API is for public institutions/schools → used as search leads only.
- **LinkedIn, Indeed, Glassdoor, SEEK, Remember, Jobplanet, Rocketpunch, doda, Rikunabi, BizReach, Wantedly, Green, …**: pages are **not fetched**; search-result snippets are used as leads and the job is looked up on the company's site.
- **PeopleNJob (KR)**: robots.txt explicitly allows AI agents on `/jobs/*`.

Details per site (Korean): [README.ko.md](README.ko.md#사이트-이용-정책-2026-11-확인--반드시-읽어-주세요)

## 🗺 Roadmap
- [x] Profile extraction & preference interview, Claude fit scoring
- [x] Web search, ATS public APIs, watched companies, Saramin API, Wanted links
- [x] Careers-page cross-check, D-day briefing
- [x] Email / Slack / Discord / Telegram, multiple runs per day
- [x] Korea, US, Canada, Australia, Japan · English, Korean, Japanese
- [ ] Official aggregator APIs with free keys (e.g. Adzuna)
- [x] Localized CLI messages (en / ko / ja)
- [x] Merge duplicate postings across sources · Docker E2E test suite
- [ ] Learn from your feedback on past matches

**Optional MCP integrations** (opt-in — everything keeps working without them; [design notes](docs/DESIGN.md#mcp-연계-로드맵-설계-메모))
1. [ ] **Gmail MCP** — send the briefing through your Gmail connection (no SMTP / app password)
2. [ ] **Google Calendar MCP** — add deadlines of jobs you star to your calendar
3. [ ] **Notion / Google Sheets MCP** — track applications (interested → applied → interview → result)

## 🤝 Contributing
Bug reports, ideas, new country packs, sources and channels are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md), especially the **no-bypass collection rules**.

If this helped your job search, a ⭐ helps other job seekers find it too.

## 📄 License
[MIT](LICENSE) · Design notes: [docs/DESIGN.md](docs/DESIGN.md) · Original spec (Korean): [SPEC.md](SPEC.md)
