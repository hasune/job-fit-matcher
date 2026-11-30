"""jobfit CLI."""
from __future__ import annotations

from .messages import m, set_ui_lang

import argparse
import sys
from pathlib import Path

from . import config


def main(argv=None):
    settings = config.load_settings()
    set_ui_lang(config.load_yaml(config.PREFS_PATH).get("language"))  # 도움말도 사용자 언어로
    ap = argparse.ArgumentParser(prog="jobfit", description=m("h_prog"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("profile", help=m("h_profile"))
    p.add_argument("paths", nargs="*", type=Path, help=m("h_paths"))
    r = sub.add_parser("run", help=m("h_run"))
    r.add_argument("--dry-run", action="store_true", help=m("h_dry"))
    r.add_argument("--force", action="store_true", help=m("h_force"))
    sub.add_parser("test-mail", help=m("h_test_mail"))
    sub.add_parser("doctor", help=m("h_doctor"))
    pm = sub.add_parser("preview-mail", help=m("h_preview"))
    pm.add_argument("--send", action="store_true", help=m("h_send"))
    pm.add_argument("--channels", help=m("h_channels"))
    pm.add_argument("--lang", help=m("h_lang"))
    pm.add_argument("--country", default="kr", help=m("h_country"))
    sc = sub.add_parser("schedule", help=m("h_schedule"))
    sc.add_argument("action", choices=["install", "uninstall", "status"])
    sc.add_argument("--time", action="append", help=m("h_time"))
    a = ap.parse_args(argv)

    if a.cmd == "profile":
        from .profile import extract_profile, save_profile
        paths = a.paths or [config.INPUTS_DIR]
        prof = extract_profile(paths, model=settings.model, claude_bin=settings.claude_bin)
        save_profile(prof, config.PROFILE_PATH)
        print(m("profile_saved", path=config.PROFILE_PATH, src=", ".join(prof["_sources"])))
    elif a.cmd == "run":
        from .pipeline import run
        stats = run(dry_run=a.dry_run, force=a.force)
        print(m("done", hits=stats.get("hits", 0), reminders=stats.get("reminders", 0),
                fails=len(stats.get("failures") or [])))
    elif a.cmd == "test-mail":
        from .notify.email import send
        body = m("test_body")
        send(settings, m("test_subject"), body, f"<p>{body}</p>")
        print(m("test_sent", to=settings.notify_email))
    elif a.cmd == "preview-mail":
        from .notify import dispatch, selected_channels
        from .notify.digest import build_digest
        from .notify.email import html_of
        from .notify.i18n import norm_lang
        from .notify.sample import sample_digest, sample_global
        prefs = config.load_yaml(config.PREFS_PATH)
        lang = norm_lang(a.lang or prefs.get("language"))
        data = sample_digest() if a.country == "kr" else sample_global(a.country, lang)
        hits, failures, stats, reminders, dropped = data
        d = build_digest(hits, failures, stats, reminders=reminders, dropped=dropped, lang=lang)
        out = config.DATA_DIR / f"sample_digest_{a.country}_{lang}.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_of(d), "utf-8")
        print(f"{d['subject']}\nHTML: {out}")
        if a.send:
            chans = a.channels.split(",") if a.channels else selected_channels(prefs)
            d["subject"] = f"(sample {a.country.upper()}/{lang}) " + d["subject"]
            dispatch(settings, d, chans)
    elif a.cmd == "schedule":
        from . import schedule
        if a.action == "install":
            prefs = config.load_yaml(config.PREFS_PATH)
            times = a.time or ((prefs.get("notify") or {}).get("times")) or ["08:00"]
            try:
                print(schedule.install(config.ROOT.resolve(), schedule.parse_times(times)))
            except (ValueError, RuntimeError) as e:
                raise SystemExit(str(e)) from None
        else:
            print(getattr(schedule, a.action)())
    elif a.cmd == "doctor":
        import os
        import shutil
        prefs = config.load_yaml(config.PREFS_PATH)
        checks = [
            ("claude CLI", bool(shutil.which(settings.claude_bin))),
            ("profile.yaml", config.PROFILE_PATH.exists()),
            ("preferences.yaml", config.PREFS_PATH.exists()),
            (m("chk_sources"), any((prefs.get("sites") or {}).values()) or bool(prefs.get("watch_companies"))
             or any(c != "kr" for c in ((prefs.get("countries") or ["kr"]))) ),
            ("sites: " + ", ".join(k for k, v in (prefs.get("sites") or {}).items() if v), True),
        ]
        from .notify import channel_status, selected_channels
        st = channel_status(settings)
        for ch in selected_channels(prefs):
            checks.append((m("chk_channel", ch=ch), st[ch]))
        from .countries import country_codes
        from .notify.i18n import LANG_NAMES, norm_lang
        checks.append((m("chk_country", c=", ".join(country_codes(prefs)), lang=LANG_NAMES[norm_lang(prefs.get("language"))]), True))
        times = ((prefs.get("notify") or {}).get("times")) or ["08:00"]
        checks.append((m("chk_times", t=", ".join(times)), True))
        if (prefs.get("sites") or {}).get("saramin"):
            checks.append(("SARAMIN_API_KEY", bool(os.environ.get("SARAMIN_API_KEY"))))
        if (prefs.get("sites") or {}).get("wanted"):
            checks.append(("inputs/wanted_urls.txt", (config.INPUTS_DIR / "wanted_urls.txt").exists()))
        for name, ok in checks:
            print(f"{'✔' if ok else '✘'} {name}")
        sys.exit(0 if all(ok for _, ok in checks) else 1)


if __name__ == "__main__":
    main()
