"""Regression guards for the additive SaaS visual refresh."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFRESH = ROOT / "static" / "saas_refresh.css"


def test_refresh_stylesheet_is_loaded_after_existing_app_styles():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert '/static/saas_refresh.css?v=6' in html
    assert html.index('/static/saas_refresh.css?v=6') > html.index('/static/premium_templates.css')


def test_auth_screen_uses_the_shared_refresh_stylesheet():
    html = (ROOT / "templates" / "auth.html").read_text(encoding="utf-8")
    assert '<body class="dc-saas-auth">' in html
    assert '/static/saas_refresh.css?v=6' in html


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
    assert '/static/premium_templates.js?v=2' in html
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


def test_saved_workspace_library_is_a_third_creation_workspace():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="pane-work"' in html
    assert "switchTab('work',this)" in html
    assert 'id="savedWorkspacesList"' in html
    assert 'id="savedWorkspacesSearch"' in html
    assert "localStorage.length" in html
    assert "fetch('/api/workspaces'" in html
    assert "openSavedWorkspace(item.key,item.label)" in html
    assert "filterSavedWorkspaces(this.value)" in html
    assert "if (pane === 'work') openSavedWorkspaces();" in html
    assert ".slice(0,12)" not in html
    assert "workspaceTabs.length < 12" not in html


def test_opening_a_saved_workspace_restores_cloud_copy_without_dialog_or_fake_tab():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    start = html.index("async function openSavedWorkspace(key, label)")
    end = html.index("function toggleWorkspaceMenu()", start)
    opener = html[start:end]
    assert "fetch('/api/workspace?key='" in opener
    assert "restoreWorkspaceSnapshot(snapshot)" in opener
    assert "__reload__" not in opener
    assert "savedWorkspacesDialog" not in html

def test_my_work_is_a_third_creation_choice_not_a_more_menu_section():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert '.workspace-more-label{font-family:"Caveat",cursive;font-size:22px;font-weight:700;line-height:1;color:var(--text2)!important;' in html
    assert ".workspace-nav-trigger:hover .workspace-more-label" in html
    assert 'id="myWorkTrigger"' not in html
    assert 'id="savedWorkspacesDialog"' not in html
    menu_start = html.index('id="workspaceNavMenu"')
    menu_end = html.index('id="workspaceNavSettings"', menu_start)
    menu = html[menu_start:menu_end]
    assert 'id="pane-work"' in html
    assert 'id="savedWorkspacesList"' in html
    assert 'id="savedWorkspacesSearch"' in html
    assert '<h3>My Work</h3>' not in menu
    assert "switchTab('work',this)" in html


def test_saved_workspaces_can_be_renamed_and_deleted_from_more():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "renameSavedWorkspace(item.key,item.label)" in html
    assert "deleteSavedWorkspace(item.key,item.label)" in html
    assert "method:'PUT'" in html
    assert "method:'DELETE'" in html
    assert "workspaceTabs=workspaceTabs.filter(tab=>tab.key!==key)" in html
    assert "if (pane === 'work') openSavedWorkspaces();" in html

def test_forms_use_full_general_layout_on_desktop_and_guided_single_field_flow_on_mobile():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "@media(max-width:680px)" in html
    assert "dc-mobile-form-mode" in html
    assert "dc-mobile-form-guide" in html
    assert "dc-mobile-form-footer" in html
    assert "buildSteps()" in html
    assert "mobileQuery.matches" in html
    assert "generate.click()" in html
    assert "dcFocusStudio" not in html
    assert "dc-focus-launch" not in html


def test_decorative_signature_frame_is_removed_completely():
    css = REFRESH.read_text(encoding="utf-8")
    app = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    auth = (ROOT / "templates" / "auth.html").read_text(encoding="utf-8")
    assert "--dc-frame-teal" not in css
    assert "body::before" not in css
    assert "body::after" not in css
    assert "/static/saas_refresh.css?v=6" in app
    assert "/static/saas_refresh.css?v=6" in auth


def test_premium_gallery_has_international_modal_layout_and_polished_previews():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    js = (ROOT / "static" / "premium_templates.js").read_text(encoding="utf-8")
    assert '/static/premium_templates.js?v=2' in html
    assert 'width:min(1120px,calc(100vw - 56px))' in js
    assert 'grid-template-columns:repeat(4,minmax(0,1fr))' in js
    assert 'grid-template-columns:repeat(2,minmax(0,1fr))' in js
    assert 'premium-gallery[open]::before' in js
    assert '★ PREMIUM' in js
    assert "gallery.addEventListener('keydown'" in js
    assert "document.addEventListener('click'" in js
    for design in ("executive", "aurora", "creative", "ats"):
        svg = (ROOT / "static" / "images" / f"premium-{design}.svg").read_text(encoding="utf-8")
        assert 'id="headshot"' in svg
        assert 'id="portraitBg"' in svg
        assert 'clip-path="url(#headshot)"' in svg


def test_first_impression_explains_the_value_and_ai_workflow():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "Make your next" in html
    assert "move with confidence." in html
    assert "review your draft" in html
    assert "I’m DocCraft AI." in html
    assert "One useful question at a time" in html
    assert "Helpful AI assistance in your workspace" in html
    assert "doccraft-living-headline-script" not in html
    assert 'class="hero-achievement-image"' in html
    assert 'https://images.openai.com/static-rsc-4/vnsngBj5ETlC8htEus46wFp_548DilhiskvmtblL3xTyfxNNqUds32dMgVfGeXGnWpl_I4N2lr7I1G_ZQWiI79i2zbTHk08uWMl922NTizXP7PmwJqwRgwdjTcatfd-ZIr-KbO1zA6XCacxXfoLmk9QuzlSZSUqTti_qEDs22iE?purpose=inline' in html


def test_document_review_and_export_open_an_editable_portal():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="documentEditorPortal"' in html
    assert 'id="dcEditorCanvas"' in html
    assert "openDocumentEditor('preview')" in html
    assert "openDocumentEditor('export')" in html
    assert "sheet.contentEditable='true'" in html
    assert "function saveDocumentEditor(exportPdf)" in html
    assert "manualDocumentHtml" in html
    assert "sanitizeDocumentEditorHtml" in html


def test_cover_letter_type_selector_is_explicitly_shown_and_labelled():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="clTypePills"' in html
    assert 'Cover letter type' in html
    assert "clTypePills.hidden = tool !== 'cover_letter'" in html
    assert "clTypePills.style.display = tool === 'cover_letter' ? 'flex' : 'none'" in html


def test_career_launch_cl_mark_remains_visible_after_theme_overrides():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert '<span>CL</span>' in html
    assert 'Keep the Career Launch “CL” identity visible' in html
    assert '.career-hero-mark span{display:block!important;background:none!important;color:#4b328d!important' in html


def test_mobile_experience_includes_file_and_choice_controls_in_guided_form():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "const controlsSelector='input:not([type=hidden]):not([type=button]):not([type=submit]):not([type=reset]),textarea,select';" in html
    assert 'input[type="file"]' in html
    assert 'input[type="checkbox"]' in html
    assert 'input[type="radio"]' in html


def test_mobile_writing_preview_and_editor_have_responsive_layout_rules():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="doccraft-international-mobile-experience"' in html
    for selector in (
        '#pane-chat.is-open .messages',
        '#pane-chat.is-open .msg-bubble',
        '#pane-chat.is-open .chat-input-area textarea',
        '.preview-actions button',
        '.dc-editor-canvas #docSheet',
        '#formContent.dc-mobile-form-mode .dc-mobile-form-footer',
    ):
        assert selector in html


def test_my_work_menu_uses_compact_icon_led_heading():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'class="workspace-nav-library-icon"' in html
    assert '<h3>My Work</h3>' in html
    assert '<p>Your saved documents</p>' in html
    assert 'workspace-library-pane' in html



def test_saved_workspace_opens_directly_and_mobile_shows_document_preview():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    start = html.index("async function openSavedWorkspace(key, label)")
    end = html.index("function toggleWorkspaceMenu()", start)
    opener = html[start:end]
    assert "else openTool('resume');" in opener
    assert "await switchWorkspaceTab(key);" in opener
    assert "showGeneratedDocumentOnMobile();" in opener
    assert "window.matchMedia('(max-width: 768px)').matches" in opener


def test_doccraft_care_is_accessible_from_more_without_an_in_workspace_card():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="careOpen"' in html
    assert '<b>DocCraft Care</b>' in html
    assert 'onclick="toggleWorkspaceSettings()"' in html
    assert 'class="care-invite" id="careOpen"' not in html
    assert '<b>Help &amp; Support</b>' not in html


def test_form_mode_takes_over_the_workspace_and_hides_distractions():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "doccraft-form-focus" in html
    assert "pane === 'form'" in html
    assert "tool === 'cover_letter' || tool === 'org_letter'" in html
    assert "body.doccraft-form-focus .navbar{display:flex!important" in html
    assert "body.doccraft-form-focus .navbar>.nav-workspaces{display:flex!important" in html
    assert 'data-mode-choice="career"' in html
    assert "document.body.classList.remove('doccraft-form-focus')" in html
    assert "body.doccraft-form-focus .right-panel" in html
    assert "body.doccraft-form-focus #pane-form.active{display:flex!important}" in html
    assert "overscroll-behavior:contain" in html


def test_form_focus_keeps_a_clear_user_control_to_switch_to_ai_or_home():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'onclick="exitFormFocusToAI()"' in html
    assert "function exitFormFocusToAI()" in html
    assert 'onclick="returnToWorkspaceHome()"' in html
    assert "switchTab('chat', chatButton)" in html


def test_doccraft_ai_uses_compact_professional_header_and_minimize_action():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="chatWindowTitle">DocCraft AI</strong>' in html
    assert 'One useful question at a time' in html
    assert 'Minimise assistant. Your work is saved.' in html
    assert 'closeDocumentChat(false)' in html
    assert 'scheduleWorkspaceSave();' in html


def test_mobile_ai_composer_does_not_open_keyboard_until_user_taps():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "if (open) {" in html
    assert "composer?.blur();" in html
    assert "input.blur();" in html
    assert '#pane-chat.is-open .chat-prompt-hint{display:none!important}' in html
    assert '#pane-chat.is-open .chat-input-area textarea#userInput' in html


def test_ai_chat_remains_full_screen_and_guided_followups_fit_mobile():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="doccraft-ai-focus-workspace"' in html
    assert '#pane-chat.is-open .messages{flex:1 1 0;min-height:0' in html
    assert '#pane-chat .guided-form-page input' in html
    assert '#pane-chat .guided-reply-options{display:grid' in html


def test_branded_welcome_loader_is_accessible_and_has_a_safe_failsafe():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="dcWelcomeLoader"' in html
    assert 'Your next chapter starts here.' in html
    assert 'Preparing your creative workspace.' in html
    assert "DOMContentLoaded" in html
    assert "window.setTimeout(hide,6500)" in html
    assert 'id="doccraft-motion-loading-system"' in html


def test_operation_loaders_use_distinct_states_for_generation_workspaces_and_exploration():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'id="dcOperationLoader"' in html
    assert "data-kind=\"generate\"" in html
    assert "Crafting your document" in html
    assert "Opening your workspace" in html
    assert "Preparing your discovery space" in html
    assert "window.fetch=function(input,init)" in html
    assert "return result.finally(finish)" in html
    assert "prefers-reduced-motion:reduce" in html
    assert "doccraft-reduced-motion" in html


def test_doccraft_ai_workspace_has_compact_tools_sidebar_and_large_chat_area():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    css = REFRESH.read_text(encoding="utf-8")
    assert 'class="dc-chat-sidebar" aria-label="DocCraft tools"' in html
    assert 'class="dc-chat-main"' in html
    assert 'class="dc-chat-nav is-current"' in html
    assert 'onclick="closeDocumentChat(true);"' in html
    assert "switchTab('work',document.querySelector" in html
    assert "openDocumentEditor('preview')" in html
    assert "grid-template-columns:238px minmax(0,1fr)" in html
    assert "@media(max-width:760px)" in html
    assert ".dc-chat-sidebar{" in html
    assert "flex-direction:column!important" in css
    assert "dc-chat-nav>span:last-child{display:block!important}" in css
    assert 'id="messages"' in html
    assert 'id="userInput"' in html
    assert 'id="approveGenerateBtn"' in html


def test_doccraft_ai_sidebar_preserves_existing_document_tool_routes():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    for tool in ("resume", "cover_letter", "portfolio", "org_letter"):
        assert f"openTool('{tool}')" in html
    assert "closeDocumentChat(false)" in html
    assert "function closeDocumentChat(returnToForm)" in html


def test_career_launch_is_a_distinct_top_level_workspace():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert 'data-mode-choice="documents"' in html
    assert 'data-mode-choice="career"' in html
    assert 'data-mode-choice="launch"' in html
    assert 'onclick="selectWorkspace(\'launch\')"' in html
    assert "if (careerHome) careerHome.hidden = nextMode !== 'launch';" in html
    assert "const active = state.workspaceMode === 'documents'" in html


def test_career_launch_session_returns_to_its_own_workspace():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    assert "state.workspaceMode = 'launch';" in html
    assert "switchProductMode('launch');" in html
    assert "state.careerLaunchActive && state.workspaceMode === 'launch'" in html


def test_chat_workspace_has_a_chatgpt_style_sidebar_canvas_and_composer():
    css = REFRESH.read_text(encoding="utf-8")
    assert "ChatGPT-style writing workspace" in css
    assert "#pane-chat.is-open .chat-window" in css
    assert "grid-template-columns:252px minmax(0,1fr)" in css
    assert "border-radius:24px!important" in css
    assert "@media(max-width:760px)" in css


def test_form_navigation_is_prominent_and_keeps_full_page_form_mode():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    css = REFRESH.read_text(encoding="utf-8")
    assert 'data-pane-nav="form"' in html
    assert 'class="dc-chat-nav dc-chat-form-nav"' in html
    assert 'onclick="closeDocumentChat(true);"' in html
    assert "body.doccraft-form-focus #pane-form" in html
    assert "body.doccraft-form-focus #formContent" in css
    assert "dc-chat-form-nav" in css


def test_career_launch_has_a_visible_four_step_diagram_and_complete_intake_layout():
    html = (ROOT / "templates" / "doccraft.html").read_text(encoding="utf-8")
    css = REFRESH.read_text(encoding="utf-8")
    assert 'class="career-flow-diagram"' in html
    for label in ("Decode", "Map", "Identify", "Prepare"):
        assert f">{label}<" in html
    assert "#careerLaunchHome .career-intelligence-workspace" in css
    assert "#careerLaunchHome .career-intake-panel" in css
    assert "#careerLaunchHome .career-flow-node" in css


def test_mobile_doccraft_navigation_is_a_vertical_labelled_column():
    css = REFRESH.read_text(encoding="utf-8")
    assert "flex-direction:column!important" in css
    assert "dc-chat-nav>span:last-child{display:block!important}" in css
    assert "max-height:38dvh!important" in css
