"""Regression guards for the first-visit DocCraft Pro welcome experience."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "templates" / "auth.html"


def test_auth_has_animated_discovery_intro_before_existing_sign_in():
    html = AUTH.read_text(encoding="utf-8")
    assert 'id="dcIntro"' in html
    assert 'id="dcIntroSkip"' in html
    assert "Your potential deserves" in html
    assert "Your story has" in html
    assert "Turn possibility into" in html
    assert html.index('id="dcIntro"') < html.index('id="authForm"')


def test_intro_is_first_visit_only_skippable_and_accessible():
    html = AUTH.read_text(encoding="utf-8")
    assert "localStorage.getItem('dcIntroSeen')" in html
    assert "localStorage.setItem('dcIntroSeen'" in html
    assert "skip.addEventListener('click',finish)" in html
    assert 'aria-label="Welcome to DocCraft Pro"' in html
    assert "prefers-reduced-motion: reduce" in html


def test_existing_secure_auth_flow_is_preserved():
    html = AUTH.read_text(encoding="utf-8")
    assert "'/api/auth/register'" in html
    assert ":'/api/auth/login'" in html
    assert "'/api/auth/session'" in html
    assert "sessionStorage.setItem('dcTutorJourneyV2','workspace')" in html
    assert "window.location.assign('/')" in html
