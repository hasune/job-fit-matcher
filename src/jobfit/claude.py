"""`claude -p` 헤드리스 호출 래퍼.

- 도구 비활성화(--tools "")로 공고 본문 속 프롬프트 인젝션이 도구 실행으로 번지지 않게 한다.
- --json-schema 로 구조화 출력을 강제하고 결과의 structured_output 을 읽는다.
- 사용자의 Claude Code 로그인(구독) 또는 ANTHROPIC_API_KEY 를 그대로 사용한다.
"""
from __future__ import annotations

from .messages import m

import json
import os
import subprocess
import tempfile
import time

# 실행 단위 사용량 집계 (pipeline 이 실행마다 reset_usage → 결과를 stats 에 기록)
USAGE: dict = {}


def reset_usage():
    USAGE.clear()
    USAGE.update(calls=0, seconds=0.0, cost_usd=0.0, input_tokens=0, output_tokens=0, by_kind={})


reset_usage()


def _record(out: dict, elapsed: float, kind: str):
    u = out.get("usage") or {}
    USAGE["calls"] += 1
    USAGE["seconds"] += elapsed
    USAGE["cost_usd"] += float(out.get("total_cost_usd") or 0)
    USAGE["input_tokens"] += int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0) \
        + int(u.get("cache_creation_input_tokens") or 0)
    USAGE["output_tokens"] += int(u.get("output_tokens") or 0)
    k = USAGE["by_kind"].setdefault(kind, {"calls": 0, "seconds": 0.0, "cost_usd": 0.0})
    k["calls"] += 1
    k["seconds"] += elapsed
    k["cost_usd"] += float(out.get("total_cost_usd") or 0)


class ClaudeError(RuntimeError):
    """사용자에게 보이는 메시지는 짧게(원시 모델 출력·JSON 은 넣지 않음)."""


def _brief(text: str, n: int = 120) -> str:
    s = " ".join((text or "").split())
    if s.startswith(("{", "[")):
        return f"({len(text)} bytes)"
    return s if len(s) <= n else s[: n - 1] + "…"


def ask_json(prompt: str, schema: dict, *, model: str = "sonnet",
             claude_bin: str = "claude", system: str | None = None,
             tools: tuple[str, ...] = (), max_turns: int = 3,
             timeout: int = 300, kind: str = "other") -> dict:
    """tools 가 비어 있으면 도구 없이, 있으면 그 도구만 허용(그 외 전부 차단)한다."""
    cmd = [claude_bin, "-p", "--output-format", "json",
           "--json-schema", json.dumps(schema, ensure_ascii=False),
           "--tools", ",".join(tools), "--model", model, "--max-turns", str(max_turns)]
    if tools:
        cmd += ["--allowedTools", ",".join(tools), "--permission-mode", "dontAsk"]
    if system:
        cmd += ["--append-system-prompt", system]
    cap = os.environ.get("JOBFIT_CLAUDE_TIMEOUT", "").strip()
    if cap.isdigit():  # 호출당 최대 대기 시간(초) 상한 — 느린 환경·테스트용
        timeout = min(timeout, int(cap))
    try:
        # 빈 임시 폴더에서 실행 → 프로젝트 파일·설정이 컨텍스트에 섞이지 않음
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="jobfit-") as cwd:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                                  timeout=timeout, cwd=cwd)
    except FileNotFoundError as e:
        raise ClaudeError(m("e_claude_missing", bin=claude_bin)) from e
    except subprocess.TimeoutExpired as e:
        raise ClaudeError(m("e_claude_timeout")) from e
    if proc.returncode != 0:
        raise ClaudeError(m("e_claude_failed", code=proc.returncode, detail=_brief((proc.stderr.strip().splitlines() or proc.stdout.strip().splitlines() or [""])[-1])))
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise ClaudeError(m("e_claude_parse", detail=f"({len(proc.stdout)} bytes)")) from e
    _record(out, time.monotonic() - t0, kind)
    if out.get("is_error"):
        raise ClaudeError(m("e_claude_error", detail=_brief(str(out.get("result")))))
    data = out.get("structured_output")
    if data is None:
        # 구버전 CLI 대비: result 텍스트에서 JSON 추출
        text = str(out.get("result", ""))
        s, e = text.find("{"), text.rfind("}")
        if s < 0:
            raise ClaudeError(m("e_claude_nostruct", detail=f"({len(text)} chars)"))
        try:
            data = json.loads(text[s:e + 1])
        except json.JSONDecodeError as err:
            raise ClaudeError(m("e_claude_nostruct", detail=f"({len(text)} chars)")) from err
    return data
