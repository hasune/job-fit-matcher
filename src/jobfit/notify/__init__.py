"""알림 채널 디스패치. 사용자가 preferences.yaml 의 notify.channels 에서 고른 채널로 보낸다.

채널 하나가 실패해도 나머지는 계속 보내고, 실패 사실을 반환한다.
"""
from __future__ import annotations

from ..messages import m

import os

CHANNELS = ("email", "slack", "discord", "telegram")


def _env(k: str) -> str:
    return os.environ.get(k, "").split(" #")[0].strip()


def channel_status(settings) -> dict[str, bool]:
    from .email import configured
    return {
        "email": configured(settings),
        "slack": bool(_env("SLACK_WEBHOOK_URL")),
        "discord": bool(_env("DISCORD_WEBHOOK_URL")),
        "telegram": bool(_env("TELEGRAM_BOT_TOKEN") and _env("TELEGRAM_CHAT_ID")),
    }


def selected_channels(prefs: dict) -> list[str]:
    chans = ((prefs.get("notify") or {}).get("channels")) or ["email"]
    bad = [c for c in chans if c not in CHANNELS]
    if bad:
        raise SystemExit(m("bad_channel", bad=bad, ok=", ".join(CHANNELS)))
    return list(chans)


def dispatch(settings, digest: dict, channels: list[str], *, prefix: str = "", log=print) -> list[str]:
    from . import chat, email
    status = channel_status(settings)
    sent, errors = [], []
    for ch in channels:
        if not status.get(ch):
            errors.append(m("e_channel_unset", ch=ch))
            continue
        try:
            if ch == "email":
                email.send_digest(settings, digest, prefix=prefix)
            elif ch == "slack":
                chat.send_slack(_env("SLACK_WEBHOOK_URL"), digest)
            elif ch == "discord":
                chat.send_discord(_env("DISCORD_WEBHOOK_URL"), digest)
            elif ch == "telegram":
                chat.send_telegram(_env("TELEGRAM_BOT_TOKEN"), _env("TELEGRAM_CHAT_ID"), digest)
            sent.append(ch)
        except Exception as e:  # noqa: BLE001 — 채널 하나 실패가 전체를 막지 않게
            errors.append(f"{ch}: {e}")
    log(m("sent_result", ok=sent or "-") + (m("sent_errors", err=errors) if errors else ""))
    if not sent:
        raise RuntimeError(m("e_all_channels", detail="; ".join(errors)))
    return errors
