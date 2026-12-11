"""Regression guards for the additive SaaS visual refresh."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFRESH = ROOT / "static" / "saas_refresh.css"


def test_refresh_stylesheet_is_loaded_after_existing_app_styles():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert '/static/saas_refresh.css?v=1' in html
    assert html.index('/static/saas_refresh.css?v=1') > html.index('/static/premium_templates.css')


def test_auth_screen_uses_the_shared_refresh_stylesheet():
    html = (ROOT / "templates" / "auth.html").read_text(encoding="utf-8")
    assert '<body class="dc-saas-auth">' in html
    assert '/static/saas_refresh.css?v=1' in html


def test_refresh_is_additive_and_preserves_light_accessible_controls():
    css = REFRESH.read_text(encoding="utf-8")
    assert "body:not(.dc-saas-auth)" in css
    assert "body.dc-saas-auth" in css
    assert "prefers-reduced-motion:reduce" in css
    assert "#formContent input:focus" in css
    assert ".preview-bar" in css


def test_premium_gallery_has_responsive_and_accessible_controls():
    css = REFRESH.read_text(encoding="utf-8")
    assert ".premium-gallery summary:hover" in css
    assert ".premium-design-card:focus-visible" in css
    assert "@media(max-width:640px)" in css
    assert "position:fixed" in css
    assert "@media print" in css


def test_auth_layout_collapses_to_one_column_on_tablets():
    css = REFRESH.read_text(encoding="utf-8")
    assert "@media(max-width:860px)" in css
    assert "body.dc-saas-auth .layout{grid-template-columns:1fr" in css


def test_existing_premium_gallery_and_photo_workflow_remain_loaded():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    js = (ROOT / "static" / "premium_templates.js").read_text(encoding="utf-8")
    assert '/static/premium_templates.js?v=1' in html
    assert "premium-executive" in js
    assert "premium-aurora" in js
    assert "premium-creative" in js
    assert "premium-ats" in js
    assert "premiumProfilePhoto" in js
    assert "setTemplate(btn.dataset.template,picker)" in js


def test_review_and_edit_navigation_never_consumes_wallet_credits():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    start = html.index("function setMobileWorkspace(view)")
    end = html.index("let previewVisible", start)
    navigation = html[start:end]
    assert "authorizeDocumentAction" not in navigation
    assert "scheduleWorkspaceSave()" in navigation
    toggle_start = html.index("function toggleMobilePreview()")
    toggle_end = html.index("// Progressive Web App installation support", toggle_start)
    toggle = html[toggle_start:toggle_end]
    assert "authorizeDocumentAction" not in toggle
    assert "previewVisible = !previewVisible" in toggle


def test_my_work_button_opens_a_dedicated_saved_workspace_library():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="myWorkTrigger"' in html
    assert 'onclick="openSavedWorkspaces()"' in html
    assert 'id="savedWorkspacesDialog"' in html
    assert 'role="dialog"' in html and 'aria-modal="true"' in html


def test_saved_workspace_library_lists_local_and_all_account_workspaces():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "localStorage.length" in html
    assert "fetch('/api/workspaces'" in html
    assert "openSavedWorkspace(item.key, item.label)" in html
    assert "filterSavedWorkspaces(this.value)" in html
    assert ".slice(0,12)" not in html
    assert "workspaceTabs.length < 12" not in html


def test_opening_the_current_saved_workspace_restores_cloud_copy_without_fake_tab():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    start = html.index("async function openSavedWorkspace")
    end = html.index("document.getElementById('savedWorkspacesDialog')?.addEventListener", start)
    opener = html[start:end]
    assert "fetch('/api/workspace?key='" in opener
    assert "restoreWorkspaceSnapshot(snapshot)" in opener
    assert "__reload__" not in opener


def test_my_work_is_inside_more_menu_without_a_duplicate_navigation_tab():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="myWorkTrigger"' not in html
    assert 'id="savedWorkspacesDialog"' not in html
    assert 'id="workspaceNavMenu"' in html
    assert '<h3>My Work</h3>' in html
    assert 'id="savedWorkspacesList"' in html
    assert 'id="savedWorkspacesSearch"' in html


def test_saved_workspaces_can_be_renamed_and_deleted_from_more():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "renameSavedWorkspace(item.key,item.label)" in html
    assert "deleteSavedWorkspace(item.key,item.label)" in html
    assert "method:'PUT'" in html
    assert "method:'DELETE'" in html
    assert "workspaceTabs=workspaceTabs.filter(tab=>tab.key!==key)" in html
    assert "if (!menu.hidden) openSavedWorkspaces()" in html