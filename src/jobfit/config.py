"""설정 로드: .env(비밀/숫자 설정) + preferences.yaml(검색 선호)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(os.environ.get("JOBFIT_HOME", Path.cwd()))
DATA_DIR = ROOT / "data"
INPUTS_DIR = ROOT / "inputs"
PROFILE_PATH = ROOT / "profile.yaml"
PREFS_PATH = ROOT / "preferences.yaml"

SECRET_KEYS = ("SMTP_PASSWORD", "WANTED_PW", "JOBKOREA_PW", "SARAMIN_PW", "SARAMIN_API_KEY",
               "SLACK_WEBHOOK_URL", "DISCORD_WEBHOOK_URL", "TELEGRAM_BOT_TOKEN")


def _int(name: str, default: int) -> int:
    v = os.environ.get(name, "").split("#")[0].strip()
    return int(v) if v else default


def _str(name: str, default: str = "") -> str:
    v = os.environ.get(name, "")
    # .env 인라인 주석 허용
    v = v.split(" #")[0].strip()
    return v or default


@dataclass
class Settings:
    notify_email: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = field(default="", repr=False)
    smtp_from: str = ""
    fit_threshold: int = 75
    model: str = "sonnet"
    claude_bin: str = "claude"
    max_details: int = 20
    max_runs_per_day: int = 2
    verify: bool = True
    max_verify: int = 8
    delay_min: float = 3
    delay_max: float = 7


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    return Settings(
        notify_email=_str("NOTIFY_EMAIL"),
        smtp_host=_str("SMTP_HOST"),
        smtp_port=_int("SMTP_PORT", 587),
        smtp_user=_str("SMTP_USER"),
        smtp_password=_str("SMTP_PASSWORD"),
        smtp_from=_str("SMTP_FROM"),
        fit_threshold=_int("FIT_THRESHOLD", 75),
        model=_str("JOBFIT_MODEL", "sonnet"),
        claude_bin=_str("CLAUDE_BIN", "claude"),
        max_details=_int("MAX_DETAILS", 20),
        max_runs_per_day=_int("MAX_RUNS_PER_DAY", 2),
        verify=_str("VERIFY_COMPANY_SITE", "true").lower() not in ("0", "false", "no"),
        max_verify=_int("MAX_VERIFY", 8),
        delay_min=_int("DELAY_MIN_SEC", 3),
        delay_max=_int("DELAY_MAX_SEC", 7),
    )


def redact(text: str) -> str:
    """로그·알림에 비밀 값이 새지 않도록 치환."""
    for k in SECRET_KEYS:
        v = os.environ.get(k)
        if v and len(v) >= 4:
            text = text.replace(v, "***")
    return text


def load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
