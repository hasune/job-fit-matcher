import pytest


@pytest.fixture(autouse=True)
def _ui_lang_ko(monkeypatch):
    """테스트는 한국어 메시지를 기준으로 검사한다 (CI 로캘과 무관하게)."""
    from jobfit.messages import set_ui_lang
    monkeypatch.setenv("JOBFIT_LANG", "ko")
    set_ui_lang(None)
    yield
    set_ui_lang(None)
