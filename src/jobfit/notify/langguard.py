"""브리핑 출력 언어 가드: Claude 가 만든 필드에 다른 언어(문자 체계)가 섞여 나가지 않게 한다.

프롬프트에서 출력 언어를 지정하지만, 모델이 프로필 언어를 따라가거나 예전에 캐시된 값이
남아 있을 수 있어 렌더링 직전에 한 번 더 거른다.
- 생성 필드(메모·불일치·이유·우려·요약): 출력 언어에 없는 문자 체계가 남으면 버린다.
- 원문 필드(회사명·직무명·근무지): 원문 표기는 그대로 두되, 다른 문자 체계로 덧붙인
  괄호 주석만 지운다. 예) "Software Architect (페이지 요약상 …)" → "Software Architect"
문자 체계로만 판별한다(한자는 한·중·일 공통이라 판단하지 않음).
"""
from __future__ import annotations

import re

HANGUL = re.compile(r"[ᄀ-ᇿ㄰-㆏가-힯]")
KANA = re.compile(r"[぀-ヿㇰ-ㇿｦ-ﾟ]")

# 출력 언어별로 나오면 안 되는 문자 체계 (ko 는 일본어 버튼명 인용 등이 자연스러워 제한 없음)
FOREIGN = {"ko": (), "en": (HANGUL, KANA), "ja": (HANGUL,)}

OPEN, CLOSE = "(（[［", ")）]］"
ROLLING = {"상시", "상시채용", "수시", "채용시", "채용시 마감", "상시/미정", "상시/채용시 마감",
           "随時", "随時募集", "rolling", "open", "ongoing", "asap", "until filled"}


def foreign(text: str, lang: str) -> bool:
    return any(p.search(text or "") for p in FOREIGN.get(lang, ()))


def generated(text: str, lang: str) -> str:
    """생성 필드: 다른 문자 체계 괄호 주석은 지우고, 그래도 섞여 있으면 빈 문자열."""
    s = original(text, lang)
    return "" if foreign(s, lang) else s


def generated_list(items, lang: str) -> list[str]:
    return [x for x in (generated(i, lang) for i in items or []) if x]


def _segments(s: str):
    """최상위 괄호 구간 단위로 나눈다: [(텍스트, 괄호여부)]. 중첩 괄호는 바깥 구간에 포함."""
    out, buf, depth = [], "", 0
    for ch in s:
        if ch in OPEN:
            if depth == 0 and buf:
                out.append((buf, False)); buf = ""
            depth += 1
        buf += ch
        if ch in CLOSE and depth:
            depth -= 1
            if depth == 0:
                out.append((buf, True)); buf = ""
    if buf:
        out.append((buf, depth > 0))
    return out


def original(text: str, lang: str) -> str:
    """원문 필드: 본문 표기는 유지, 다른 문자 체계로 된 괄호 주석만 제거(본문 자체가 그 문자면 유지)."""
    s = " ".join((text or "").split())
    if not FOREIGN.get(lang):
        return s
    segs = _segments(s)
    if foreign("".join(t for t, p in segs if not p), lang):  # 원문이 그 언어 → 건드리지 않음
        return s
    kept = "".join(t for t, p in segs if not (p and foreign(t, lang)))
    return " ".join(kept.split()).rstrip(" ,;·/-")


def brief(text: str) -> str:
    """요약 표(한눈에 보기)용: 괄호 속 별칭·부가 설명을 뗀 짧은 이름. 예) "株式会社A (A Inc.)" → "株式会社A"."""
    s = " ".join((text or "").split())
    kept = " ".join("".join(t for t, p in _segments(s) if not p).split()).rstrip(" ,;·/-")
    return kept or s


def is_rolling(deadline: str | None) -> bool:
    d = (deadline or "").strip().lower()
    return d in ROLLING or d.startswith("상시") or d.startswith("随時")
