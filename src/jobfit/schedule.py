"""매일 정해진 시각에 `jobfit run` 을 돌리는 OS 스케줄 등록.

macOS: ~/Library/LaunchAgents/com.jobfit.daily.plist (잠자기 중이면 깨어난 직후 실행)
Linux: crontab 한 줄을 출력(직접 `crontab -e` 에 추가)
Windows: schtasks 명령을 출력
"""
from __future__ import annotations

import os
import platform
import plistlib
import shlex
import subprocess
from pathlib import Path

LABEL = "com.jobfit.daily"


def _cmd(root: Path) -> str:
    return f"cd {shlex.quote(str(root))} && uv run jobfit run"


def plist_path() -> Path:
    return Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"


def build_plist(root: Path, hour: int, minute: int) -> bytes:
    logs = root / "data" / "logs"
    return plistlib.dumps({
        "Label": LABEL,
        # 로그인 셸(-l)로 실행해 PATH(uv, claude)와 Claude 로그인 정보를 그대로 쓴다
        "ProgramArguments": [os.environ.get("SHELL", "/bin/zsh"), "-lc", _cmd(root)],
        "StartCalendarInterval": {"Hour": hour, "Minute": minute},
        "StandardOutPath": str(logs / "daily.log"),
        "StandardErrorPath": str(logs / "daily.err.log"),
        "EnvironmentVariables": {"JOBFIT_HOME": str(root)},
        "RunAtLoad": False,
    })


def install(root: Path, hour: int = 8, minute: int = 0) -> str:
    system = platform.system()
    if system == "Darwin":
        (root / "data" / "logs").mkdir(parents=True, exist_ok=True)
        p = plist_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            subprocess.run(["launchctl", "unload", str(p)], capture_output=True)
        p.write_bytes(build_plist(root, hour, minute))
        r = subprocess.run(["launchctl", "load", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"launchctl load 실패: {r.stderr.strip()}")
        return f"등록 완료: 매일 {hour:02d}:{minute:02d} ({p})\n로그: {root}/data/logs/daily.log"
    if system == "Linux":
        line = f"{minute} {hour} * * * JOBFIT_HOME={shlex.quote(str(root))} bash -lc {shlex.quote(_cmd(root))} >> {root}/data/logs/daily.log 2>&1"
        return "crontab -e 로 아래 한 줄을 추가하세요:\n" + line
    if system == "Windows":
        return (f'schtasks /Create /SC DAILY /ST {hour:02d}:{minute:02d} /TN "jobfit-daily" '
                f'/TR "cmd /c cd /d {root} && uv run jobfit run"')
    raise RuntimeError(f"지원하지 않는 OS: {system}")


def uninstall() -> str:
    p = plist_path()
    if platform.system() != "Darwin":
        return "Linux는 crontab -e 에서, Windows는 schtasks /Delete /TN jobfit-daily 로 지우세요."
    if not p.exists():
        return "등록된 스케줄이 없습니다."
    subprocess.run(["launchctl", "unload", str(p)], capture_output=True)
    p.unlink()
    return f"삭제 완료: {p}"


def status() -> str:
    p = plist_path()
    if platform.system() == "Darwin" and p.exists():
        d = plistlib.loads(p.read_bytes())["StartCalendarInterval"]
        return f"등록됨: 매일 {d['Hour']:02d}:{d['Minute']:02d} ({p})"
    return "등록된 스케줄 없음 (macOS 외 OS는 crontab/schtasks 에서 확인)"
