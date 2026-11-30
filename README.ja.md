<div align="center">

# 🎯 job-fit-matcher

[English](README.md) · [한국어](README.ko.md) · **日本語**

**履歴書を読み、キャリアに本当に合う求人だけを選び、企業の採用ページで裏取りしたうえで、毎朝あなたの言語・チャネルで届ける Claude Code スキル**

🇯🇵 日本 · 🇰🇷 韓国 · 🇺🇸 アメリカ · 🇨🇦 カナダ · 🇦🇺 オーストラリア — ブリーフィングは 日本語 · English · 한국어

[![CI](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml/badge.svg)](https://github.com/hasune/job-fit-matcher/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-d97757)

<img src="docs/images/briefing-ja.png" width="560" alt="朝の求人ブリーフィング（サンプルデータ）">

</div>

> 「明日応募しよう」と思っていた求人が、翌朝には消えていた——そんな経験はありませんか？
> このスキルはその悔しさから生まれました。新着はすぐに、締切は D-day で、求人サイトと企業の採用ページの内容が違えば警告まで。

## ✨ できること

| | |
|---|---|
| 🧠 **キーワードではなくキャリア視点の評価** | Claude が技術スタック・ドメイン・レベル・成長性・希望条件で 0〜100 点を付け、**合う理由3行＋懸念1行**を書きます。 |
| 🔎 **企業の採用ページで照合** | 求人サイトで見つけた求人を、企業の公式採用ページ（自社サイト、HERP・Greenhouse などの ATS）で再確認。募集中か、締切・要件は同じかをチェックし、企業側で終了していれば除外します。 |
| ⏰ **締切ファースト** | 締切間近（3日以内）→ 今日のおすすめ → 随時募集。締切が食い違う場合は**早いほう**を採用。以前届いた求人も締切が近づけばリマインドします。 |
| 🌏 **国と言語を選べる** | 日本・韓国・アメリカ・カナダ・オーストラリア（複数可）。ブリーフィングと Claude の評価文は日本語・英語・韓国語。海外求人はビザスポンサーの有無も考慮します。 |
| 📮 **好きなチャネル・時間に** | メール・Slack・Discord・Telegram から選択（複数可）、1日何回でも。その日の最初は全体ブリーフィング、以降は新着があるときだけ届きます。 |
| 🧭 **あなたに合った質問** | キャリア段階（学生・新卒・ジュニア〜シニア・リード・エグゼクティブ・キャリアチェンジ・復職）と各国の採用文化（新卒/中途・正社員・在留資格・転勤、就労資格・ベース/TC など）に合わせて体系的にヒアリングし、評価の重みも段階と優先順位に合わせます。 |
| 👀 **気になる企業をウォッチ** | 指定した企業の公式採用ページを実行のたびに直接チェックします。 |
| 🔒 **自分のPCだけで動作** | 履歴書・アカウント・トークンはローカルのみ。サーバーも会員登録もありません。 |

<sub>画像内の企業・求人はすべて架空のサンプルデータです。</sub>

## 🚀 5分でセットアップ

**必要なもの**: [Claude Code](https://claude.com/claude-code)（ログイン済みの `claude` CLI）、[uv](https://docs.astral.sh/uv/getting-started/installation/)、Python 3.10+

```bash
git clone https://github.com/hasune/job-fit-matcher && cd job-fit-matcher
uv sync
claude
```
Claude Code で次のように話しかけるだけです。
```
自分に合う求人を探して
```
スキルが順番に案内します: 履歴書のパス → プロフィール確認 → 国・言語・ビザ・希望条件・通知チャネル・時刻 → プレビュー → 送信 → **「毎朝自動で受け取りますか？」**

<details>
<summary>スキルを使わず CLI で直接実行する</summary>

```bash
cp .env.example .env                          # 通知チャネルの認証情報（コミットされません）
cp preferences.example.yaml preferences.yaml  # 国・言語・条件・チャネル・時刻
uv run jobfit profile ~/path/to/resume/       # PDF/DOCX/MD → profile.yaml（確認して修正）
uv run jobfit doctor                          # 設定チェック
uv run jobfit preview-mail --send --country jp --lang ja   # サンプルを各チャネルへ
uv run jobfit run --dry-run                   # 実際に検索・評価（通知なし）
uv run jobfit run                             # 送信
uv run jobfit schedule install                # notify.times に毎日自動実行
```
</details>

## ⚙️ しくみ

```
 履歴書・職務経歴書・自己PR ───► プロフィール（本人が確認）
 希望条件ヒアリング ──────────► preferences.yaml（国・言語・ビザ・条件・チャネル）
                │
                ▼
 求人探索 ── Web検索 · ATS公開API · ウォッチ企業 ·（韓国）サラミンAPI・Wantedリンク
                │
                ▼
 希望条件で絞り込み（締切・年収・雇用形態・除外）──► Claude による適合度評価
                │
                ▼  おすすめ基準（既定 75 点）以上のみ
 企業の公式採用ページで照合（募集中？締切？相違点・応募先）
                │
                ▼
 ブリーフィング ──► メール / Slack / Discord / Telegram  ＋ ローカル SQLite に記録
```

- 評価と照合は、あなたの Claude Code ログインで `claude -p` を呼び出します（別途 API キー不要）。
- 評価は**すべてのツールを無効化**、照合は**Web検索とページ閲覧のみ許可**。求人本文に隠れた指示が操作につながることはなく、ログイン・応募・フォーム送信も行いません。
- 評価済みの求人は再評価せず、送信済みの求人は再送しません。求人本文はローカルに残るので、掲載が終わっても読み返せます。

## 📡 求人ソース

原則: **公式APIを優先し、求人サイトは手がかりとしてのみ使い、原文は企業の公式採用ページから。** ブロックの回避は一切行いません。

| ソース | 国 | 必要なもの | 方式 |
|---|---|---|---|
| 🔎 Web検索 (`websearch`) | 全て | なし | 検索エンジンで求人を探し、企業の採用ページ・ATS は直接読む。doda・リクナビ・ビズリーチ・Green・Wantedly・LinkedIn・Indeed などは**手がかりのみ**（ページは開かず、同じ求人を企業サイトで確認） |
| 👀 ウォッチ企業 (`watch_companies`) | 全て | なし | 実行のたびに公式採用ページを直接チェック |
| 🧩 ATS 公開API | 🇺🇸🇨🇦🇦🇺 など | なし | Greenhouse・Lever・Ashby の公開求人API — 原文を正確に、AI 呼び出しなしで。`ats: greenhouse:<board>` で指定 |
| サラミン (`saramin`) | 🇰🇷 | [APIキー](https://oapi.saramin.co.kr) | 公式求人検索API |
| Wanted (`wanted`) | 🇰🇷 | なし | 検索で見つけた／自分で貼った求人の詳細ページのみ |

## 📮 通知チャネルとスケジュール

`preferences.yaml`:
```yaml
language: ja                        # ja | en | ko
countries:
  jp: { locations: ["東京", "フルリモート"] }
visa_sponsorship: false
notify:
  channels: [email, slack]          # email, slack, discord, telegram
  times: ["08:00", "18:00"]
```

| チャネル | `.env` |
|---|---|
| メール | `NOTIFY_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`（Gmail はアプリパスワード） |
| Slack | `SLACK_WEBHOOK_URL`（Incoming Webhooks） |
| Discord | `DISCORD_WEBHOOK_URL`（チャンネル設定 → 連携サービス → ウェブフック） |
| Telegram | `TELEGRAM_BOT_TOKEN`（@BotFather）, `TELEGRAM_CHAT_ID` |

自動実行: macOS は launchd（スリープ中ならスリープ解除直後に実行）、Linux は cron、Windows はタスクスケジューラのコマンドを表示します。

## 💸 使用量とコスト

実際の実行で計測した値です（2026年11月、モデル `sonnet`）。Claude **Pro/Max のサブスクリプション**なら呼び出しごとの課金はなく、プランの利用枠から消費されます。**API キー**の場合は下記がそのまま料金です。

| 実行 | 時間 | Claude 呼び出し | API 料金換算 |
|---|---|---|---|
| 🇰🇷 韓国、Web検索 + ウォッチ企業1社 | 8.3分 | 20回 | 約 $2.25 |
| 🇺🇸 アメリカ、Web検索 + ATS ボード2つ | 5.9分 | 26回 | 約 $1.66 |

ステップ別（目安）: 求人探索の検索 $0.6〜1.1 · ページ読み取り $0.04〜0.05 · 適合度評価 1件 $0.03〜0.04 · 手がかり確認／ウォッチ企業／採用ページ照合 各 $0.2〜0.3 · **ATS ボード（Greenhouse・Lever・Ashby）は無料**（公式API、AI 呼び出しなし）。評価済みの求人は再評価しないため、回を重ねるほど安くなります。

1日1回で通常 **5〜15分、API 料金換算 $1.5〜3**（月 $45〜90）程度です。抑えるには `.env` の `MAX_DETAILS`・`MAX_VERIFY` を下げる、ウォッチ企業を `ats:` ボードで指定する、おすすめ基準の点数 `FIT_THRESHOLD` を上げる（確認する求人が減る）、`JOBFIT_MODEL=haiku` にする、などが有効です。使用量は毎回表示され、`data/jobfit.db` に記録されます。

## 🔒 プライバシーとセキュリティ
- `.env`, `inputs/`, `profile.yaml`, `preferences.yaml`, `data/` は git の管理対象外です。
- 秘密情報（パスワード・Webhook・トークン・APIキー）はログや通知に出力しません。
- 履歴書と求人本文は、評価のためにあなた自身の Claude アカウントへ送信されます。

## ⚖️ サイトの利用規約について — 必ずお読みください
**各サイトの利用規約と robots.txt の遵守は利用者の責任です。** 本ツールは個人の求職目的・少量の取得のみを想定しており、収集データの再配布・共有機能はなく、そのような使い方をしてはいけません。規約は変わることがあるため、利用前にご自身で確認してください。確認済みの内容（2026年11月）:

- **Greenhouse / Lever / Ashby**: 公開求人の閲覧は認証不要の公開API として文書化されています。
- **doda・リクナビ・ビズリーチ・マイナビ・エン転職・Green・Wantedly・LinkedIn・Indeed など**: ページは**取得しません**。検索結果のスニペットを手がかりにし、同じ求人を企業サイトで確認します。
- **HERP**: robots.txt で求人詳細のパスは禁止されていません（企業の採用ページとして扱います）。
- 韓国のサイトの詳細は [README.ko.md](README.ko.md#사이트-이용-정책-2026-11-확인--반드시-읽어-주세요) を参照してください。

## 🗺 ロードマップ
- [x] プロフィール抽出・希望条件ヒアリング、Claude による適合度評価
- [x] Web検索、ATS 公開API、ウォッチ企業、サラミンAPI、Wanted リンク
- [x] 採用ページとの照合、D-day ブリーフィング
- [x] メール・Slack・Discord・Telegram、1日複数回の自動実行
- [x] 韓国・アメリカ・カナダ・オーストラリア・日本 · 日本語・英語・韓国語
- [ ] 無料キーで使える公式集約API（Adzuna など）
- [x] CLI メッセージの多言語化（日本語・英語・韓国語）
- [x] 複数ソース間の重複求人の統合 · Docker E2E テスト環境
- [ ] 過去の推薦へのフィードバックから学習

**MCP 連携（オプション）** — 使いたい人だけ有効にするオプトイン。なくても今まで通り動きます（[設計メモ](docs/DESIGN.md#mcp-연계-로드맵-설계-메모)）
1. [ ] **Gmail MCP** — 接続済みの Gmail でブリーフィングを送信（SMTP・アプリパスワード不要）
2. [ ] **Google Calendar MCP** — 気になる求人の締切をカレンダーに登録
3. [ ] **Notion / Google Sheets MCP** — 応募状況（気になる→応募→面接→結果）を記録

## 🤝 コントリビュート
バグ報告・アイデア・新しい国／ソース／チャネルの追加を歓迎します（日本語の Issue・PR も歓迎）。[CONTRIBUTING.md](CONTRIBUTING.md) の**ブロック回避をしない収集ルール**をご確認ください。

転職活動の役に立ったら ⭐ をお願いします。ほかの求職者に届く力になります。

## 📄 ライセンス
[MIT](LICENSE) · 設計メモ: [docs/DESIGN.md](docs/DESIGN.md) · 元の仕様（韓国語）: [SPEC.md](SPEC.md)
