from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_premium_design_selection_launches_completion_assistant():
    gallery = (ROOT / "static" / "premium_templates.js").read_text(encoding="utf-8")
    assistant = (ROOT / "static" / "premium_design_assistant.js").read_text(encoding="utf-8")
    page = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "doccraft:premium-design-selected" in gallery
    assert "doccraft:premium-design-selected" in assistant
    assert "/static/premium_design_assistant.js?v=1" in page
    for template in ("premium-executive", "premium-aurora", "premium-creative", "premium-ats"):
        assert template in assistant


def test_completion_assistant_only_prompts_for_missing_visible_form_fields():
    assistant = (ROOT / "static" / "premium_design_assistant.js").read_text(encoding="utf-8")
    assert "querySelectorAll('input,textarea,select')" in assistant
    assert ".filter(empty)" in assistant
    assert "el.offsetParent !== null" in assistant
    assert "Your design is selected" in assistant
    assert "Skip for now" in assistant
    assert "Back" in assistant


def test_completion_assistant_syncs_answers_to_existing_form_without_generation_or_billing_calls():
    assistant = (ROOT / "static" / "premium_design_assistant.js").read_text(encoding="utf-8")
    assert "target.value = copy.value" in assistant
    assert "new Event('input'" in assistant
    assert "new Event('change'" in assistant
    assert "/api/" not in assistant
    assert "authorizeDocumentAction" not in assistant
    assert "authorizeLocalDocument" not in assistant


def test_premium_gallery_uses_real_cv_preview_artwork_and_accepts_profile_photos():
    gallery = (ROOT / "static" / "premium_templates.js").read_text(encoding="utf-8")
    for template in ("premium-executive", "premium-aurora", "premium-creative", "premium-ats"):
        artwork = ROOT / "static" / "images" / f"{template}.svg"
        assert artwork.exists()
        assert artwork.stat().st_size > 1000
    assert "premium-preview-frame" in gallery
    assert "/static/images/" in gallery
    assert "canvas.toDataURL('image/webp',.9)" in gallery
    assert 'accept="image/*"' in gallery
    assert "createImageBitmap(file)" in gallery
    assert "file.type.startsWith('image/')" in gallery
    assert "file.size>2*1024*1024" not in gallery
    assert ".tpl-classic,.tpl-modern" in gallery
