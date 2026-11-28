"""`claude -p` 헤드리스 호출 래퍼.

- 도구 비활성화(--tools "")로 공고 본문 속 프롬프트 인젝션이 도구 실행으로 번지지 않게 한다.
- --json-schema 로 구조화 출력을 강제하고 결과의 structured_output 을 읽는다.
- 사용자의 Claude Code 로그인(구독) 또는 ANTHROPIC_API_KEY 를 그대로 사용한다.
"""
from __future__ import annotations

import json
import subprocess


class ClaudeError(RuntimeError):
    pass


def ask_json(prompt: str, schema: dict, *, model: str = "sonnet",
             claude_bin: str = "claude", system: str | None = None,
             timeout: int = 300) -> dict:
    cmd = [claude_bin, "-p", "--output-format", "json",
           "--json-schema", json.dumps(schema, ensure_ascii=False),
           "--tools", "", "--model", model, "--max-turns", "3"]
    if system:
        cmd += ["--append-system-prompt", system]
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                              timeout=timeout)
    except FileNotFoundError as e:
        raise ClaudeError(f"Claude CLI를 찾을 수 없음: {claude_bin}") from e
    except subprocess.TimeoutExpired as e:
        raise ClaudeError("claude -p 시간 초과") from e
    if proc.returncode != 0:
        raise ClaudeError(f"claude -p 실패({proc.returncode}): {proc.stderr[-500:] or proc.stdout[-500:]}")
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise ClaudeError(f"claude 출력 파싱 실패: {proc.stdout[:300]}") from e
    if out.get("is_error"):
        raise ClaudeError(f"claude 오류: {str(out.get('result'))[:300]}")
    data = out.get("structured_output")
    if data is None:
        # 구버전 CLI 대비: result 텍스트에서 JSON 추출
        text = str(out.get("result", ""))
        s, e = text.find("{"), text.rfind("}")
        if s < 0:
            raise ClaudeError(f"구조화 출력 없음: {text[:300]}")
        data = json.loads(text[s:e + 1])
    return data
