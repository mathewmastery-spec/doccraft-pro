from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_my_tutor_is_completely_removed_from_app_entry_points():
    auth = (ROOT / "templates" / "auth.html").read_text(encoding="utf-8")
    workspace = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "dcTutorLauncher" not in auth + workspace
    assert "my_tutor.js" not in auth + workspace
    assert "my_tutor.css" not in auth + workspace
    assert not (ROOT / "static" / "my_tutor.js").exists()
    assert not (ROOT / "static" / "my_tutor.css").exists()


def test_ai_thinking_states_replace_the_generic_spinner():
    workspace = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "dc-thinking-card" in workspace
    assert "startThinkingStages" in workspace
    assert "Understanding your brief" in workspace
    assert "Building the structure" in workspace
    assert "setPreviewLoading()" in workspace
    assert 'class="spinner-wrap"' not in workspace
