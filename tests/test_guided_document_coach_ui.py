from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_document_chat_uses_guided_choices_and_optional_skip():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "renderGuidedReply(options, ready)" in html
    assert "guided-reply-option" in html
    assert "Skip this" in html
    assert "workflow: 'document_builder'" in html
    assert "json.ready_to_generate" in html
    assert "approveGenerateBtn" in html
    assert "documentChatHistory" in html


def test_guided_choices_are_rendered_as_text_not_html():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "button.textContent = option" in html
    assert "button.innerHTML = option" not in html
