# Contributing

Thanks for your interest! Bug reports, docs, new country packs, sources, and notification channels are all welcome. (한국어·日本語 이슈/PR도 환영합니다.)

## Dev setup
```bash
git clone https://github.com/hasune/job-fit-matcher && cd job-fit-matcher
uv sync
uv run pytest
uv run jobfit preview-mail --country us --lang en   # sample briefing → data/sample_digest_us_en.html
```
For real runs, follow the README quick start. `--dry-run` never sends notifications.

## Layout
```
src/jobfit/
  countries.py   country packs: search sources, lead-only platforms, ATS hints
  adapters/      sources — websearch (all countries), watch (company careers pages),
                 ats (Greenhouse/Lever/Ashby public APIs), saramin (KR API), wanted (KR)
  filters.py     hard filters before scoring
  scoring.py     claude -p fit scoring (all tools disabled)
  verify.py      careers-page cross-check (WebSearch/WebFetch only)
  notify/        digest.py (channel-neutral data) + i18n.py → email / slack / discord / telegram
  pipeline.py    discover → filter → score → verify → notify → record
  schedule.py    launchd / cron / schtasks
.claude/skills/job-fit-matcher/SKILL.md   conversational entry point
```

## Collection rules (must-follow)
This project can stay public only if every source respects the sites it touches.
1. **Official APIs first.** Otherwise only paths allowed by robots.txt, with an honest User-Agent, low volume, random delays.
2. **Never bypass blocking.** No UA spoofing, headless-detection evasion, IP rotation, CAPTCHA solving, or login bypass.
3. Job boards whose terms are unclear are **leads only**: use search-result snippets, then find the job on the company's own careers page. Add them to `LEAD_DOMAINS` in `countries.py`.
4. In your PR, cite the robots.txt / terms / API docs you checked and the date. Update the README "Site policies" section.

## Adding a country
1. Add an entry to `COUNTRIES` in `countries.py` (search language, typical sources, ATS hints) and the country's job boards to `LEAD_DOMAINS`.
2. Add names to `COUNTRY_NAMES` / `COUNTRY_FLAGS` in `notify/i18n.py`.
3. If the country has an official API with free personal access, add an adapter under `adapters/` implementing `fetch(limit, skip) -> list[Job]` (raise `AdapterError` on failure — other sources still deliver).
4. Add sample data to `notify/sample.py` and a test.

## Adding a briefing language
Add a block to `T` in `notify/i18n.py` (copy `en`), plus `LLM_LANG` and `LANG_NAMES`. Run `uv run jobfit preview-mail --lang <code>` and attach a screenshot to the PR.

## Adding a notification channel
Render the dict from `notify.digest.build_digest()` in a new module under `notify/`, then wire it into `CHANNELS` / `dispatch` in `notify/__init__.py`. Include tests for the messenger's length/count limits.

## Test data
Never put real job postings in bulk or anyone's résumé into tests or screenshots — use fictional data like `notify/sample.py`.
