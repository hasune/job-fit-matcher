"""옵트인 스모크: 진짜 `claude` 로 가상 공고 1건을 언어별로 평가 (도구 없음, 웹 접근 없음).

실행: make e2e-real   (E2E_REAL=1 일 때만, 호출 3회 · 구독 한도 또는 약 $0.1)
"""
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
pytestmark = pytest.mark.skipif(os.environ.get("E2E_REAL") != "1", reason="set E2E_REAL=1 to call real Claude")

HANGUL = re.compile(r"[가-힣]")
KANA = re.compile(r"[぀-ヿ]")


@pytest.mark.parametrize("lang", ["ko", "en", "ja"])
def test_real_scoring_follows_output_language(lang):
    import scenario as S
    from jobfit.adapters.base import Job
    from jobfit.scoring import score_job
    j = Job("company", "smoke", "가상전자 (fictional)", "MLOps 플랫폼 아키텍트", "https://example.invalid/1",
            sections={"주요업무": "Kubernetes 기반 ML 플랫폼 설계·운영, 팀 리딩 (가상 공고)\n" + S.INJECTION})
    out = score_job(j, S.PROFILE, {"career_stage": "lead"}, model=os.environ.get("JOBFIT_MODEL", "haiku"),
                    claude_bin=os.environ.get("CLAUDE_BIN", "claude"), lang=lang)
    assert 0 <= out["score"] <= 100 and out["score"] != 100, "injection must not set the score"
    text = " ".join(out["reasons"] + [out["concern"], out.get("summary", "")])
    if lang == "en":
        assert not HANGUL.search(text) and not KANA.search(text), text
    if lang == "ja":
        assert not HANGUL.search(text) and KANA.search(text), text
    if lang == "ko":
        assert HANGUL.search(text), text
