from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_premium_gallery_has_gold_star_and_document_preview_cards():
    js = (ROOT / "static" / "premium_templates.js").read_text(encoding="utf-8")
    assert 'class="premium-star"' in js
    assert "color:#e6ad23" in js
    assert "premium-card-select" in js
    assert "premium-preview-frame" in js
    assert "static/images/" in js
    assert "premium-executive" in js
    assert "premium-aurora" in js
    assert "premium-creative" in js
    assert "premium-ats" in js


def test_potential_lab_cards_have_distinct_editorial_visual_system():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="premium-potential-lab-cards-mobile"' in html
    assert "#potentialLabHome .potential-capability-card:nth-child(3n+2)" in html
    assert "#potentialLabHome .potential-capability-card.is-featured" in html
    assert "#potentialLabHome .potential-capability-card:focus-visible" in html
    for capability in ("Know Your Potential", "Discover Opportunities", "Find Courses", "Connect With People", "Build Your Advancement Path", "Turn Potential Into Action", "Stay Ahead"):
        assert capability in html


def test_potential_lab_and_career_forms_are_readable_on_mobile():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "@media(max-width:560px)" in html
    assert "#potentialLabHome .potential-lab-field textarea,#potentialLabHome .potential-lab-field input{min-height:48px;font-size:16px}" in html
    assert "#careerLaunchHome .career-meta-fields{grid-template-columns:1fr}" in html
    assert "#careerLaunchHome .career-meta-fields input,#careerLaunchHome .career-meta-fields select" in html
