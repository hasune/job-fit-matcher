"""매일 정해진 시각(여러 개 가능)에 `jobfit run` 을 돌리는 OS 스케줄 등록.

시각은 preferences.yaml 의 notify.times (예: ["08:00", "18:00"]) 또는 --time 으로 정한다.
그날 첫 실행은 전체 브리핑, 이후 실행은 새 추천이 있을 때만 간결하게 보낸다.

macOS: ~/Library/LaunchAgents/com.jobfit.daily.plist (잠자기 중이면 깨어난 직후 실행)
Linux: crontab 한 줄을 출력(직접 `crontab -e` 에 추가)
Windows: schtasks 명령을 출력
"""
from __future__ import annotations

from .messages import m

import os
import platform
import plistlib
import shlex
import shutil
import subprocess
from pathlib import Path

LABEL = "com.jobfit.daily"


def _uv() -> str:
    # 스케줄러 환경에는 사용자 셸 PATH(.zshrc 등)가 없으므로 절대 경로를 쓴다
    return shutil.which("uv") or "uv"


def _cmd(root: Path) -> str:
    return f"cd {shlex.quote(str(root))} && {shlex.quote(_uv())} run jobfit run"


def plist_path() -> Path:
    return Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"


def parse_times(values: list[str]) -> list[tuple[int, int]]:
    out = []
    for v in values:
        try:
            hh, mm = (int(x) for x in str(v).strip().split(":"))
        except ValueError:
            raise ValueError(m("s_bad_time", v=v)) from None
        if not (0 <= hh < 24 and 0 <= mm < 60):
            raise ValueError(m("s_bad_time", v=v))
        out.append((hh, mm))
    return sorted(set(out))


def _fmt(times) -> str:
    return ", ".join(f"{h:02d}:{m:02d}" for h, m in times)


def build_plist(root: Path, times: list[tuple[int, int]]) -> bytes:
    logs = root / "data" / "logs"
    return plistlib.dumps({
        "Label": LABEL,
        # 로그인 셸(-l)로 실행해 PATH(uv, claude)와 Claude 로그인 정보를 그대로 쓴다
        "ProgramArguments": [os.environ.get("SHELL", "/bin/zsh"), "-lc", _cmd(root)],
        "StartCalendarInterval": [{"Hour": h, "Minute": m} for h, m in times],
        "StandardOutPath": str(logs / "daily.log"),
        "StandardErrorPath": str(logs / "daily.err.log"),
        # 등록 시점의 PATH 를 그대로 넣어 uv·claude 를 찾게 한다 (launchd 는 셸 설정을 읽지 않음)
        "EnvironmentVariables": {"JOBFIT_HOME": str(root), "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                                 "LANG": os.environ.get("LANG", "ko_KR.UTF-8")},
        "RunAtLoad": False,
    })


def install(root: Path, times: list[tuple[int, int]]) -> str:
    system = platform.system()
    if system == "Darwin":
        (root / "data" / "logs").mkdir(parents=True, exist_ok=True)
        p = plist_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            subprocess.run(["launchctl", "unload", str(p)], capture_output=True)
        p.write_bytes(build_plist(root, times))
        r = subprocess.run(["launchctl", "load", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(m("e_launchctl", detail=r.stderr.strip()))
        return m("s_installed", times=_fmt(times), path=p, log=root / "data/logs/daily.log")
    if system == "Linux":
        path = shlex.quote(os.environ.get("PATH", "/usr/bin:/bin"))
        lines = [f"{mi} {h} * * * PATH={path} JOBFIT_HOME={shlex.quote(str(root))} bash -lc {shlex.quote(_cmd(root))}"
                 f" >> {shlex.quote(str(root / 'data/logs/daily.log'))} 2>&1" for h, mi in times]
        (root / "data" / "logs").mkdir(parents=True, exist_ok=True)  # cron 리다이렉트 대상 폴더
        return m("s_cron_head") + "\n" + "\n".join(lines)
    if system == "Windows":
        uv = _uv()
        return "\n".join(f'schtasks /Create /SC DAILY /ST {h:02d}:{mi:02d} /TN "jobfit-{h:02d}{mi:02d}" '
                         f'/TR "cmd /c cd /d \\"{root}\\" && \\"{uv}\\" run jobfit run"' for h, mi in times)
    raise RuntimeError(m("e_os", os=system))


def uninstall() -> str:
    p = plist_path()
    if platform.system() != "Darwin":
        return m("s_uninstall_other")
    if not p.exists():
        return m("s_none")
    subprocess.run(["launchctl", "unload", str(p)], capture_output=True)
    p.unlink()
    return m("s_removed", path=p)


def status() -> str:
    p = plist_path()
    if platform.system() == "Darwin" and p.exists():
        d = plistlib.loads(p.read_bytes())["StartCalendarInterval"]
        d = d if isinstance(d, list) else [d]
        return m("s_status", times=_fmt([(x["Hour"], x["Minute"]) for x in d]), path=p)
    return m("s_status_none")
